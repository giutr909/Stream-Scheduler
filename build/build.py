"""Gera o executável (PyInstaller) e o instalador Windows (Inno Setup).

Uso:
  python build/build.py
  python build/build.py --skip-installer
  python build/build.py --legacy        build para Windows 8.1 / Server 2012 / 2012 R2 / 2016

O build --legacy usa um ambiente próprio (.venv-legacy) com o Python 3.12 mais recente (com as
correções de segurança), troca a UCRT pela redistribuível oficial do Windows SDK (roda sem a
KB2999226), confere os binários com build/legacy/check_win8_compat.py e gera
dist/StreamScheduler-Setup-<versão>-legacy.exe (Windows 8.1 / Server 2012 em diante).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
DIST_DIR = ROOT / "dist"


def _run(cmd: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, check=True, text=True, capture_output=capture)


LEGACY_PYTHON = "3.12"  # última série do CPython com Windows 8 como alvo (Py_WINVER 0x0602)


def _venv_python(venv: str = ".venv") -> Path:
    if sys.platform == "win32":
        return ROOT / venv / "Scripts" / "python.exe"
    return ROOT / venv / "bin" / "python"


def _find_legacy_python(explicit: str | None) -> str:
    """Python 3.12 para o build legacy: --python, depois uv (instala o patch mais recente), depois py."""
    if explicit:
        return explicit
    uv = shutil.which("uv")
    if uv:
        subprocess.run([uv, "python", "install", LEGACY_PYTHON], check=True)
        found = subprocess.run([uv, "python", "find", LEGACY_PYTHON], check=True, text=True,
                               capture_output=True).stdout.strip()
        if found:
            return found
    py = shutil.which("py")
    if py:
        found = subprocess.run([py, f"-{LEGACY_PYTHON}", "-c", "import sys; print(sys.executable)"],
                               text=True, capture_output=True).stdout.strip()
        if found:
            return found
    raise SystemExit(f"Python {LEGACY_PYTHON} não encontrado. Instale o uv (winget install astral-sh.uv) "
                     "ou passe --python <caminho do python.exe>.")


# Instaladores oficiais embutidos no instalador legacy (só rodam se o componente faltar).
LEGACY_REDIST = {
    # Evergreen Bootstrapper: instala o WebView2 certo para o sistema (109 no 8.1/2012/2012 R2).
    "MicrosoftEdgeWebview2Setup.exe": "https://go.microsoft.com/fwlink/p/?LinkId=2124703",
    # .NET Framework 4.8 (instalador web): a janela nativa precisa do 4.6.2+.
    "ndp48-web.exe": "https://go.microsoft.com/fwlink/?LinkId=2085155",
}


def _verify_microsoft_signature(path: Path) -> None:
    """Exige assinatura Authenticode válida da Microsoft Corporation (recusa arquivo adulterado)."""
    script = (f"$s = Get-AuthenticodeSignature -LiteralPath '{path}'; "
              "Write-Output $s.Status; Write-Output $s.SignerCertificate.Subject")
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                         check=True, text=True, capture_output=True).stdout.splitlines()
    status = out[0].strip() if out else ""
    subject = out[1].strip() if len(out) > 1 else ""
    if status != "Valid" or "O=Microsoft Corporation" not in subject:
        raise SystemExit(f"Assinatura inválida em {path.name}: {status} {subject}")


def _fetch_legacy_redist() -> None:
    import urllib.request

    redist = BUILD_DIR / "legacy" / "redist"
    redist.mkdir(parents=True, exist_ok=True)
    for name, url in LEGACY_REDIST.items():
        target = redist / name
        if not target.is_file():
            print(f"Baixando {name}...")
            tmp = target.with_suffix(".part")
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            tmp.replace(target)
        try:
            _verify_microsoft_signature(target)
        except SystemExit:
            target.unlink(missing_ok=True)
            raise
        print(f"{name}: assinatura da Microsoft verificada")


def _find_ucrt_redist() -> Path:
    """UCRT redistribuível (app-local) do Windows 10/11 SDK: ucrtbase.dll + api-ms-win-*.dll para x64."""
    base = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits" / "10" / "Redist"
    candidates = sorted((d for d in base.glob("10.*") if (d / "ucrt" / "DLLs" / "x64" / "ucrtbase.dll").is_file()),
                        key=lambda d: tuple(int(x) for x in d.name.split(".")), reverse=True)
    if (base / "ucrt" / "DLLs" / "x64" / "ucrtbase.dll").is_file():
        candidates.append(base)
    if not candidates:
        raise SystemExit("UCRT redistribuível não encontrada. Instale o Windows SDK "
                         "(winget install Microsoft.WindowsSDK.10.0.26100).")
    return candidates[0] / "ucrt" / "DLLs" / "x64"


def _find_iscc() -> Path | None:
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
    ]
    for path in candidates:
        if path.is_file():
            return path
    found = shutil.which("ISCC") or shutil.which("iscc")
    return Path(found) if found else None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera o executável e o instalador do Stream Scheduler")
    parser.add_argument("--skip-installer", action="store_true", help="gera apenas o executável (sem Inno Setup)")
    parser.add_argument("--legacy", action="store_true",
                        help="build para Windows 8.1 / Server 2012 / 2012 R2 / 2016")
    parser.add_argument("--python", help="(com --legacy) Python 3.12 usado para criar o .venv-legacy")
    args = parser.parse_args()

    if args.legacy and sys.platform != "win32":
        raise SystemExit("O build --legacy é só para Windows.")
    venv = ".venv-legacy" if args.legacy else ".venv"
    py = _venv_python(venv)
    if args.legacy and py.exists():
        current = _run([str(py), "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], capture=True).stdout.strip()
        if current != LEGACY_PYTHON:
            raise SystemExit(f"{venv} usa Python {current}; apague a pasta para recriar com {LEGACY_PYTHON}.")
    if not py.exists():
        print(f"Criando ambiente virtual {venv}...")
        base_python = _find_legacy_python(args.python) if args.legacy else sys.executable
        _run([base_python, "-m", "venv", venv])

    print("Instalando dependências...")
    _run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "--prefer-binary", "--upgrade", "pip", "setuptools"])
    _run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "--prefer-binary", "--upgrade",
          "-r", "requirements.txt", "pyinstaller", "pip-audit"])

    print("Verificando vulnerabilidades conhecidas nas dependências (pip-audit)...")
    # Audita o ambiente instalado inteiro (o que vai para o pacote, inclusive o PyInstaller).
    _run([str(py), "-m", "pip_audit", "--progress-spinner", "off"])

    version = _run(
        [str(py), "-c", "from stream_scheduler.config import APP_VERSION; print(APP_VERSION)"],
        capture=True,
    ).stdout.strip()
    print(f"Versão {version}")

    _run([str(py), str(BUILD_DIR / "make_icon.py")])

    dist_root = DIST_DIR / "legacy" if args.legacy else DIST_DIR
    work = BUILD_DIR / ("work-legacy" if args.legacy else "work")
    env = dict(os.environ)
    env.pop("STREAM_SCHEDULER_UCRT_DIR", None)
    if args.legacy:
        env["STREAM_SCHEDULER_UCRT_DIR"] = str(_find_ucrt_redist())
        print(f"UCRT redistribuível: {env['STREAM_SCHEDULER_UCRT_DIR']}")

    print("Empacotando com PyInstaller...")
    subprocess.run([
        str(py), "-m", "PyInstaller",
        "--noconfirm", "--clean", "--log-level", "WARN",
        "--distpath", str(dist_root), "--workpath", str(work),
        str(BUILD_DIR / "StreamScheduler.spec"),
    ], cwd=ROOT, check=True, env=env)

    app_dist = dist_root / "StreamScheduler"
    if args.legacy:
        print("Conferindo compatibilidade dos binários com Windows 8 / Server 2012...")
        _run([str(py), str(BUILD_DIR / "legacy" / "check_win8_compat.py"), str(app_dist)])
    print("Copiando licença, termos de uso, política de privacidade e avisos de terceiros...")
    for fname in ("LICENSE", "TERMS.md", "PRIVACY.md"):
        shutil.copy2(ROOT / fname, app_dist / fname)
    (app_dist / "legal").mkdir(exist_ok=True)
    for doc in sorted((ROOT / "docs" / "legal").glob("*.md")):
        shutil.copy2(doc, app_dist / "legal" / doc.name)
    # Termos mostrados pelo instalador, um por idioma. O Inno Setup só lê UTF-8 com BOM.
    (BUILD_DIR / "work").mkdir(exist_ok=True)
    for lang, src in (("pt-BR", ROOT / "TERMS.md"), ("en", ROOT / "docs" / "legal" / "TERMS.en.md"),
                      ("es", ROOT / "docs" / "legal" / "TERMS.es.md")):
        text = src.read_text(encoding="utf-8")
        (BUILD_DIR / "work" / f"TERMS.{lang}.txt").write_text(text, encoding="utf-8-sig", newline="\r\n")
    _run([str(py), str(BUILD_DIR / "collect_licenses.py"), str(app_dist / "THIRD-PARTY-NOTICES.txt")])
    print(f"Executável: {app_dist / 'StreamScheduler.exe'}")

    if args.skip_installer:
        return

    iscc = _find_iscc()
    if not iscc:
        raise SystemExit("Inno Setup 6 não encontrado. Instale com: winget install JRSoftware.InnoSetup")

    print("Gerando instalador...")
    iscc_args = [str(iscc), "/Q", f"/DAppVersion={version}"]
    if args.legacy:
        _fetch_legacy_redist()
        iscc_args.append("/DLegacy")
    _run(iscc_args + [str(BUILD_DIR / "installer.iss")])
    installer = DIST_DIR / f"StreamScheduler-Setup-{version}{'-legacy' if args.legacy else ''}.exe"
    print(f"Instalador: {installer}")
    if installer.exists():
        print(f"SHA-256: {_sha256(installer)}")


if __name__ == "__main__":
    main()
