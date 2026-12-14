"""Gera o executável (PyInstaller) e o instalador Windows (Inno Setup).

Uso:
  python build/build.py
  python build/build.py --skip-installer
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


def _venv_python() -> Path:
    if sys.platform == "win32":
        return ROOT / ".venv" / "Scripts" / "python.exe"
    return ROOT / ".venv" / "bin" / "python"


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
    args = parser.parse_args()

    py = _venv_python()
    if not py.exists():
        print("Criando ambiente virtual...")
        _run([sys.executable, "-m", "venv", ".venv"])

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

    print("Empacotando com PyInstaller...")
    _run([
        str(py), "-m", "PyInstaller",
        "--noconfirm", "--clean", "--log-level", "WARN",
        "--distpath", "dist", "--workpath", str(BUILD_DIR / "work"),
        str(BUILD_DIR / "StreamScheduler.spec"),
    ])

    app_dist = DIST_DIR / "StreamScheduler"
    print("Copiando licença, termos de uso, política de privacidade e avisos de terceiros...")
    for fname in ("LICENSE", "TERMS.md", "PRIVACY.md"):
        shutil.copy2(ROOT / fname, app_dist / fname)
    (app_dist / "legal").mkdir(exist_ok=True)
    for doc in sorted((ROOT / "docs" / "legal").glob("*.md")):
        shutil.copy2(doc, app_dist / "legal" / doc.name)
    # Termos mostrados pelo instalador, um por idioma. O Inno Setup só lê UTF-8 com BOM.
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
    _run([str(iscc), "/Q", f"/DAppVersion={version}", str(BUILD_DIR / "installer.iss")])
    installer = DIST_DIR / f"StreamScheduler-Setup-{version}.exe"
    print(f"Instalador: {installer}")
    if installer.exists():
        print(f"SHA-256: {_sha256(installer)}")


if __name__ == "__main__":
    main()
