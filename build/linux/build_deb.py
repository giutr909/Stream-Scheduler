"""Gera o pacote .deb (Ubuntu e Debian) do Stream Scheduler.

Funciona tanto no Linux quanto no Windows (sem precisar de dpkg-deb), baixando
as dependências Python para Linux (manylinux x86_64) e montando o arquivo .deb
no formato padrão Debian (ar + control.tar.gz + data.tar.gz).

Uso:
  python build/linux/build_deb.py
  python build/linux/build_deb.py --arch amd64 --out dist/
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from stream_scheduler import config  # noqa: E402

# Versões de Python suportadas no Ubuntu 22.04 (3.10), Debian 12 (3.11),
# Ubuntu 24.04 (3.12) e Debian 13 / Ubuntu 24.10+ (3.13).
PYTHON_VERSIONS = ("3.10", "3.11", "3.12", "3.13")

# Pacotes fornecidos nativamente pelo apt (Depends no control) — não vão no vendor/.
SYSTEM_PACKAGES = {
    "pillow",
    "pil",
    "cryptography",
    "cffi",
    "pycparser",
    "python-xlib",
    "xlib",
    "pygobject",
    "gi",
    "pycairo",
    "cairo",
    # Dependências exclusivas de Windows/macOS (pywebview / pystray)
    "pythonnet",
    "clr-loader",
    "clr_loader",
    "pywin32",
    "pywin32-ctypes",
    "pyobjc",
    "pyobjc-core",
    "pyobjc-framework-cocoa",
    "pyobjc-framework-webkit",
    "pyobjc-framework-security",
}

# Pacotes que precisam de binários nativos por versão de Python (além dos fornecidos pelo apt).
MULTI_PYTHON_BINARY_PACKAGES = ("pydantic-core",)

ARCH_PLATFORMS = {
    "amd64": ["manylinux2014_x86_64", "manylinux_2_17_x86_64", "linux_x86_64"],
    "arm64": ["manylinux2014_aarch64", "manylinux_2_17_aarch64", "linux_aarch64"],
}


def _norm(name: str) -> str:
    return name.lower().replace("_", "-")


# Pacotes com marcadores dependentes de SO (ex.: pythonnet no Windows) que baixamos
# com --no-deps e complementamos com suas dependências Linux puras em Python.
NO_DEPS_PACKAGES = {"pywebview", "pystray"}
LINUX_EXTRA_DEPS = ["bottle>=0.13", "typing-extensions>=4.12", "six>=1.16"]
SDIST_PURE_PYTHON_DEPS = ["proxy-tools==0.1.0"]


def _read_requirements() -> tuple[list[str], list[str]]:
    normal_reqs: list[str] = []
    no_deps_reqs: list[str] = []
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pkg = line.split(">=")[0].split("==")[0].split("<")[0].split("~=")[0].strip()
        norm = _norm(pkg)
        if norm in SYSTEM_PACKAGES:
            continue
        if norm in NO_DEPS_PACKAGES:
            no_deps_reqs.append(line)
        else:
            normal_reqs.append(line)
    normal_reqs.extend(LINUX_EXTRA_DEPS)
    return normal_reqs, no_deps_reqs


def _pip_download(reqs: list[str], dest: Path, py_ver: str, platforms: list[str], no_deps: bool = False) -> None:
    cmd = [
        sys.executable, "-m", "pip", "download",
        "--quiet",
        "--disable-pip-version-check",
        "--only-binary=:all:",
        "--python-version", py_ver,
        "--implementation", "cp",
        "--dest", str(dest),
    ]
    if no_deps:
        cmd.append("--no-deps")
    for plat in platforms:
        cmd.extend(["--platform", plat])
    cmd.extend(reqs)
    subprocess.run(cmd, check=True)


def _wheel_dist_name(whl: Path) -> str:
    # Formato PEP 427: {distribution}-{version}(-{build})?-{python}-{abi}-{platform}.whl
    return _norm(whl.name.split("-", 1)[0])


def _extract_wheels(wheel_dir: Path, vendor_dir: Path) -> list[tuple[str, str, str]]:
    """Extrai wheels para vendor_dir e devolve metadados (name, version, license_text) para avisos."""
    vendor_dir.mkdir(parents=True, exist_ok=True)
    vendor_root = vendor_dir.resolve()
    notices: dict[str, tuple[str, str, str]] = {}

    for whl in sorted(wheel_dir.glob("*.whl")):
        dist_key = _wheel_dist_name(whl)
        if dist_key in SYSTEM_PACKAGES:
            continue
        with zipfile.ZipFile(whl) as zf:
            dist_name = dist_key
            dist_ver = ""
            license_texts: list[str] = []
            for info in zf.infolist():
                name = info.filename
                if name.endswith("/"):
                    continue
                # Ignora scripts binários de CLI e arquivos .data
                if ".data/" in name:
                    continue
                # Mantém só o documento de descoberta do YouTube (economiza ~25 MB).
                if "googleapiclient/discovery_cache/documents/" in name and not name.endswith("youtube.v3.json"):
                    continue
                # Ignora extensões nativas do charset_normalizer (o fallback em Python puro funciona em todas as versões).
                if name.startswith("charset_normalizer/") and name.endswith(".so"):
                    continue
                # Ignora extensão C do protobuf (usamos PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python).
                if name.startswith("google/_upb/") and name.endswith(".so"):
                    continue
                # Ignora DLLs do WebView2/Windows embutidas no wheel universal do pywebview.
                if name.startswith("webview/lib/"):
                    continue

                if name.endswith(".dist-info/METADATA"):
                    meta = zf.read(info).decode("utf-8", errors="replace")
                    for line in meta.splitlines():
                        if line.startswith("Name: "):
                            dist_name = line[6:].strip()
                        elif line.startswith("Version: "):
                            dist_ver = line[9:].strip()
                if ".dist-info/" in name:
                    lower = name.lower()
                    if any(k in lower for k in ("license", "licence", "copying", "notice", "authors")):
                        license_texts.append(zf.read(info).decode("utf-8", errors="replace").strip())
                    continue

                target = (vendor_root / name).resolve()
                if not target.is_relative_to(vendor_root):
                    raise RuntimeError(f"Caminho inválido no wheel {whl.name}: {name!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(zf.read(info))

            if dist_key not in notices:
                notices[dist_key] = (dist_name, dist_ver, "\n\n".join(license_texts))

    return [notices[k] for k in sorted(notices)]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _audit_pinned_specs(specs: list[str], tmp_path: Path, label: str) -> None:
    """Audita especificações fixas (name==version) com pip-audit antes ou depois da extração."""
    if importlib.util.find_spec("pip_audit") is None:
        raise SystemExit("pip-audit não encontrado neste ambiente Python. Instale com: pip install pip-audit")
    if not specs:
        return
    req_file = tmp_path / f"audit-{label}.txt"
    req_file.write_text("\n".join(specs) + "\n", encoding="utf-8")
    print(f"Verificando vulnerabilidades conhecidas ({label}, pip-audit)...")
    subprocess.run(
        [sys.executable, "-m", "pip_audit", "-r", str(req_file),
         "--no-deps", "--disable-pip", "--progress-spinner", "off"],
        check=True,
    )


def _audit_vendor_packages(notices: list[tuple[str, str, str]], tmp_path: Path) -> None:
    """Audita as versões exatas das dependências extraídas para o .deb com pip-audit."""
    missing = [name for name, ver, _ in notices if not name or not ver]
    if missing:
        raise SystemExit(f"Wheel sem metadados de versão válidos (auditoria abortada): {missing}")
    pinned = [f"{name}=={ver}" for name, ver, _ in notices]
    _audit_pinned_specs(pinned, tmp_path, "deb-vendor")


def _write_third_party_notices(notices: list[tuple[str, str, str]], out_path: Path) -> None:
    parts = [
        "Stream Scheduler — avisos de terceiros (pacote Linux .deb)\n",
        "O Stream Scheduler é distribuído sob a GNU GPL v3 (arquivo LICENSE).\n"
        "O pacote .deb inclui os componentes Python abaixo em /usr/lib/stream-scheduler/vendor,\n"
        "além de utilizar bibliotecas nativas do sistema (GTK 3, WebKit2GTK, PyGObject, Pillow,\n"
        "cryptography e AppIndicator) instaladas via apt.\n",
    ]
    for name, version, text in notices:
        parts.append("=" * 78 + f"\n{name} {version}\n" + "=" * 78)
        parts.append(text if text else "(veja os metadados do pacote no PyPI)")
    parts += [
        "=" * 78 + "\nInter (fonte da interface, stream_scheduler/static/fonts)\nLicença: OFL-1.1\n" + "=" * 78,
        (ROOT / "stream_scheduler" / "static" / "fonts" / "OFL.txt").read_text(encoding="utf-8").strip(),
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def _generate_icons(stage_root: Path) -> None:
    """Gera ícones PNG em múltiplos tamanhos para o tema hicolor do Linux."""
    sys.path.insert(0, str(ROOT / "build"))
    import make_icon  # noqa: E402
    from PIL import Image  # noqa: E402

    big = make_icon.draw()
    for size in (48, 64, 128, 256, 512):
        dest = stage_root / "usr" / "share" / "icons" / "hicolor" / f"{size}x{size}" / "apps" / "stream-scheduler.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        img = big if size == 512 else big.resize((size, size), Image.Resampling.LANCZOS)
        img.save(dest)


def _copy_app_sources(app_dir: Path) -> None:
    app_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "run.py", app_dir / "run.py")
    src_pkg = ROOT / "stream_scheduler"
    dst_pkg = app_dir / "stream_scheduler"
    shutil.copytree(
        src_pkg,
        dst_pkg,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )


def _create_launcher(stage_root: Path) -> None:
    launcher = stage_root / "usr" / "bin" / "stream-scheduler"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_bytes(
        (
            "#!/bin/sh\n"
            "set -e\n"
            'APP_DIR="/usr/lib/stream-scheduler"\n'
            "export STREAM_SCHEDULER_PACKAGED=1\n"
            'export PYTHONPATH="${APP_DIR}:${APP_DIR}/vendor${PYTHONPATH:+:${PYTHONPATH}}"\n'
            "export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python\n"
            'exec python3 "${APP_DIR}/run.py" "$@"\n'
        ).encode("utf-8")
    )


def _create_desktop_entry(stage_root: Path) -> None:
    desktop = stage_root / "usr" / "share" / "applications" / "stream-scheduler.desktop"
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_bytes(
        (
            "[Desktop Entry]\n"
            "Version=1.0\n"
            "Type=Application\n"
            f"Name={config.APP_NAME}\n"
            "GenericName=Agendador de transmissões do YouTube\n"
            "Comment=Agendador de transmissões ao vivo do YouTube\n"
            "Exec=/usr/bin/stream-scheduler\n"
            "Icon=stream-scheduler\n"
            "Terminal=false\n"
            "Categories=AudioVideo;Video;Network;\n"
            "Keywords=youtube;live;stream;scheduler;transmissao;\n"
            "StartupNotify=true\n"
            "StartupWMClass=Stream Scheduler\n"
        ).encode("utf-8")
    )


def _create_doc_files(stage_root: Path, notices: list[tuple[str, str, str]]) -> None:
    doc_dir = stage_root / "usr" / "share" / "doc" / "stream-scheduler"
    doc_dir.mkdir(parents=True, exist_ok=True)
    (doc_dir / "copyright").write_bytes(
        (
            "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n"
            "Upstream-Name: Stream Scheduler\n"
            "Source: https://github.com/giutr909/Stream-Scheduler\n"
            "\n"
            "Files: *\n"
            "Copyright: Stream Scheduler contributors\n"
            "License: GPL-3\n"
            " This program is free software: you can redistribute it and/or modify\n"
            " it under the terms of the GNU General Public License version 3 as\n"
            " published by the Free Software Foundation.\n"
            " .\n"
            " On Debian and Ubuntu systems, the complete text of the GNU General\n"
            " Public License version 3 can be found in `/usr/share/common-licenses/GPL-3'.\n"
        ).encode("utf-8")
    )
    for fname in ("LICENSE", "TERMS.md", "PRIVACY.md"):
        src = ROOT / fname
        if src.exists():
            shutil.copy2(src, doc_dir / fname)
    # Traduções dos termos de uso e da política de privacidade (inglês e espanhol).
    for src in sorted((ROOT / "docs" / "legal").glob("*.md")):
        shutil.copy2(src, doc_dir / src.name)
    _write_third_party_notices(notices, doc_dir / "THIRD-PARTY-NOTICES.txt")


def _build_tar_gz(root_dir: Path, executable_relpaths: set[str], mtime: int) -> tuple[bytes, int, list[str]]:
    """Empacota root_dir em tar.gz no padrão Debian e calcula tamanho (KiB) + md5sums."""
    buf = io.BytesIO()
    total_bytes = 0
    md5sums: list[str] = []

    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tf:
        # Diretório raiz "./"
        root_info = tarfile.TarInfo(name="./")
        root_info.type = tarfile.DIRTYPE
        root_info.mode = 0o755
        root_info.uid = 0
        root_info.gid = 0
        root_info.uname = "root"
        root_info.gname = "root"
        root_info.mtime = mtime
        tf.addfile(root_info)

        all_paths = sorted(root_dir.rglob("*"), key=lambda p: p.relative_to(root_dir).as_posix())
        for path in all_paths:
            rel = path.relative_to(root_dir).as_posix()
            ti = tarfile.TarInfo(name=f"./{rel}")
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "root"
            ti.mtime = mtime
            if path.is_dir():
                ti.type = tarfile.DIRTYPE
                ti.mode = 0o755
                tf.addfile(ti)
            else:
                data = path.read_bytes()
                total_bytes += len(data)
                md5 = hashlib.md5(data).hexdigest()
                md5sums.append(f"{md5}  {rel}")
                ti.type = tarfile.REGTYPE
                ti.size = len(data)
                ti.mode = 0o755 if rel in executable_relpaths else 0o644
                tf.addfile(ti, io.BytesIO(data))

    installed_kib = max(1, (total_bytes + 1023) // 1024)
    return buf.getvalue(), installed_kib, md5sums


def _build_control_tar_gz(version: str, arch: str, installed_kib: int, md5sums: list[str], mtime: int) -> bytes:
    control_text = (
        "Package: stream-scheduler\n"
        f"Version: {version}\n"
        "Section: video\n"
        "Priority: optional\n"
        f"Architecture: {arch}\n"
        "Maintainer: Stream Scheduler <https://github.com/giutr909/Stream-Scheduler>\n"
        "Homepage: https://github.com/giutr909/Stream-Scheduler\n"
        f"Installed-Size: {installed_kib}\n"
        "Depends: python3 (>= 3.10), python3 (<< 3.14), "
        "python3-gi, python3-gi-cairo, python3-pil, python3-cryptography, python3-xlib, "
        "gir1.2-gtk-3.0, gir1.2-webkit2-4.1 | gir1.2-webkit2-4.0, "
        "gir1.2-ayatanaappindicator3-0.1 | gir1.2-appindicator3-0.1\n"
        "Recommends: libnotify-bin, zenity | kdialog\n"
        "Description: Agendador de transmissões ao vivo do YouTube\n"
        " Stream Scheduler é um aplicativo desktop local para agendar, iniciar e\n"
        " encerrar transmissões ao vivo no YouTube via YouTube Data API v3.\n"
        " .\n"
        " Roda localmente em 127.0.0.1 com janela nativa (WebKit2GTK) e ícone na\n"
        " bandeja do sistema, sem telemetria.\n"
    ).encode("utf-8")

    postinst_text = (
        "#!/bin/sh\n"
        "set -e\n"
        'if [ "$1" = "configure" ]; then\n'
        "    if command -v update-desktop-database >/dev/null 2>&1; then\n"
        "        update-desktop-database -q /usr/share/applications || true\n"
        "    fi\n"
        "    if command -v gtk-update-icon-cache >/dev/null 2>&1; then\n"
        "        gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true\n"
        "    fi\n"
        "fi\n"
        "exit 0\n"
    ).encode("utf-8")

    postrm_text = (
        "#!/bin/sh\n"
        "set -e\n"
        'if [ "$1" = "remove" ] || [ "$1" = "purge" ]; then\n'
        "    if command -v update-desktop-database >/dev/null 2>&1; then\n"
        "        update-desktop-database -q /usr/share/applications || true\n"
        "    fi\n"
        "    if command -v gtk-update-icon-cache >/dev/null 2>&1; then\n"
        "        gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true\n"
        "    fi\n"
        "fi\n"
        "exit 0\n"
    ).encode("utf-8")

    md5_text = ("\n".join(md5sums) + "\n").encode("utf-8")

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tf:
        root_info = tarfile.TarInfo(name="./")
        root_info.type = tarfile.DIRTYPE
        root_info.mode = 0o755
        root_info.uid = 0
        root_info.gid = 0
        root_info.uname = "root"
        root_info.gname = "root"
        root_info.mtime = mtime
        tf.addfile(root_info)

        files = [
            ("./control", control_text, 0o644),
            ("./md5sums", md5_text, 0o644),
            ("./postinst", postinst_text, 0o755),
            ("./postrm", postrm_text, 0o755),
        ]
        for name, data, mode in files:
            ti = tarfile.TarInfo(name=name)
            ti.type = tarfile.REGTYPE
            ti.mode = mode
            ti.size = len(data)
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "root"
            ti.mtime = mtime
            tf.addfile(ti, io.BytesIO(data))

    return buf.getvalue()


def _write_ar_member(out: io.BufferedWriter, name: str, data: bytes, mtime: int) -> None:
    header = (
        f"{name:<16}"
        f"{mtime:<12}"
        f"{0:<6}"
        f"{0:<6}"
        f"{'100644':<8}"
        f"{len(data):<10}"
        "`\n"
    ).encode("ascii")
    assert len(header) == 60, f"Cabeçalho ar inválido: {len(header)}"
    out.write(header)
    out.write(data)
    if len(data) % 2 == 1:
        out.write(b"\n")


def _write_deb(deb_path: Path, control_tar_gz: bytes, data_tar_gz: bytes, mtime: int) -> None:
    deb_path.parent.mkdir(parents=True, exist_ok=True)
    with open(deb_path, "wb") as out:
        out.write(b"!<arch>\n")
        _write_ar_member(out, "debian-binary", b"2.0\n", mtime)
        _write_ar_member(out, "control.tar.gz", control_tar_gz, mtime)
        _write_ar_member(out, "data.tar.gz", data_tar_gz, mtime)


def build_deb(arch: str, out_dir: Path) -> Path:
    if arch not in ARCH_PLATFORMS:
        raise SystemExit(f"Arquitetura não suportada: {arch}. Use: {', '.join(ARCH_PLATFORMS)}")
    platforms = ARCH_PLATFORMS[arch]
    version = config.APP_VERSION
    mtime = int(time.time())

    normal_reqs, no_deps_reqs = _read_requirements()
    print(f"Construindo Stream Scheduler {version} ({arch}) para Ubuntu/Debian...")

    with tempfile.TemporaryDirectory(prefix="stream-scheduler-deb-") as tmp:
        tmp_path = Path(tmp)
        wheel_dir = tmp_path / "wheels"
        stage_root = tmp_path / "stage"
        app_dir = stage_root / "usr" / "lib" / "stream-scheduler"
        vendor_dir = app_dir / "vendor"
        wheel_dir.mkdir()

        # 1. Baixa todas as dependências para Python 3.11 (versão base) + binários multi-Python.
        print("Baixando dependências Python para Linux...")
        _pip_download(normal_reqs, wheel_dir, "3.11", platforms)
        if no_deps_reqs:
            _pip_download(no_deps_reqs, wheel_dir, "3.11", platforms, no_deps=True)
        if SDIST_PURE_PYTHON_DEPS:
            # Audita a versão travada do sdist ANTES de executar pip wheel (build hooks).
            _audit_pinned_specs(SDIST_PURE_PYTHON_DEPS, tmp_path, "sdist-prebuild")
            subprocess.run(
                [sys.executable, "-m", "pip", "wheel", "--quiet", "--disable-pip-version-check",
                 "--no-deps", "--wheel-dir", str(wheel_dir), *SDIST_PURE_PYTHON_DEPS],
                check=True,
            )

        # Descobre a versão exata do pydantic-core baixada para buscar as demais versões de Python.
        pydantic_core_ver = None
        for whl in wheel_dir.glob("pydantic_core-*.whl"):
            parts = whl.name.split("-")
            if len(parts) >= 2:
                pydantic_core_ver = parts[1]
                break

        if pydantic_core_ver:
            for py_ver in PYTHON_VERSIONS:
                if py_ver == "3.11":
                    continue
                print(f"Baixando pydantic-core=={pydantic_core_ver} para Python {py_ver} ({arch})...")
                _pip_download([f"pydantic-core=={pydantic_core_ver}"], wheel_dir, py_ver, platforms)

        # 2. Extrai dependências para /usr/lib/stream-scheduler/vendor e audita vulnerabilidades.
        print("Extraindo dependências para vendor/...")
        notices = _extract_wheels(wheel_dir, vendor_dir)
        _audit_vendor_packages(notices, tmp_path)

        # 3. Copia código da aplicação e cria arquivos de integração Linux.
        print("Montando estrutura do pacote Debian...")
        _copy_app_sources(app_dir)
        _create_launcher(stage_root)
        _create_desktop_entry(stage_root)
        _generate_icons(stage_root)
        _create_doc_files(stage_root, notices)

        # 4. Gera data.tar.gz, control.tar.gz e o arquivo .deb final.
        print("Empacotando arquivo .deb...")
        data_tar_gz, installed_kib, md5sums = _build_tar_gz(
            stage_root,
            executable_relpaths={"usr/bin/stream-scheduler"},
            mtime=mtime,
        )
        control_tar_gz = _build_control_tar_gz(version, arch, installed_kib, md5sums, mtime)
        deb_path = out_dir / f"stream-scheduler_{version}_{arch}.deb"
        _write_deb(deb_path, control_tar_gz, data_tar_gz, mtime)

    size_mb = deb_path.stat().st_size / (1024 * 1024)
    print(f"Pacote .deb gerado com sucesso: {deb_path} ({size_mb:.2f} MB)")
    print(f"SHA-256: {_sha256(deb_path)}")
    return deb_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera pacote .deb do Stream Scheduler para Ubuntu/Debian")
    parser.add_argument("--arch", default="amd64", choices=sorted(ARCH_PLATFORMS), help="Arquitetura alvo (padrão: amd64)")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="Pasta de saída (padrão: dist/)")
    args = parser.parse_args()
    build_deb(args.arch, Path(args.out))


if __name__ == "__main__":
    main()
