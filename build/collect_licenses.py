"""Gera THIRD-PARTY-NOTICES.txt com a licença de cada dependência empacotada no executável.

As licenças MIT, BSD e Apache-2.0 exigem que o aviso de copyright e o texto da licença acompanhem
a redistribuição. Percorre as dependências de requirements.txt (e as delas), mais o PyInstaller,
cujo bootloader vai dentro do .exe.

Uso: python build/collect_licenses.py <arquivo de saída>
"""

import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENSE_FILE = re.compile(r"(^|/)(licen[cs]e|copying|notice|authors)[^/]*$", re.I)


def _name(req: str) -> str:
    return re.split(r"[\s;<>=!~\[(]", req.strip(), maxsplit=1)[0]


def _closure(roots: list[str]) -> list[metadata.Distribution]:
    seen: dict[str, metadata.Distribution] = {}
    todo = list(roots)
    while todo:
        name = todo.pop()
        key = name.lower().replace("_", "-")
        if key in seen:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        seen[key] = dist
        for req in dist.requires or []:
            if "extra ==" in req:  # dependências opcionais não vão para o pacote
                continue
            todo.append(_name(req))
    return sorted(seen.values(), key=lambda d: d.metadata["Name"].lower())


def _license_of(dist: metadata.Distribution) -> str:
    md = dist.metadata
    if md.get("License-Expression"):
        return md["License-Expression"]
    classifiers = [c.split(" :: ")[-1] for c in md.get_all("Classifier") or [] if c.startswith("License ::")]
    lic = (md.get("License") or "").strip()
    if lic and len(lic) < 80:
        return lic
    return "; ".join(classifiers) or "veja o texto abaixo"


FONT_DIR = ROOT / "stream_scheduler" / "static" / "fonts"


def bundled_font_notice() -> list[str]:
    """Fonte embutida na interface (não é pacote Python): Inter, SIL Open Font License 1.1."""
    return ["=" * 78 + "\nInter (fonte da interface, stream_scheduler/static/fonts)\nLicença: OFL-1.1\n" + "=" * 78,
            (FONT_DIR / "OFL.txt").read_text(encoding="utf-8").strip()]


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "THIRD-PARTY-NOTICES.txt"
    roots = [_name(line) for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    roots.append("pyinstaller")

    parts = [
        "Stream Scheduler — avisos de terceiros\n",
        "O Stream Scheduler é distribuído sob a GNU GPL v3 (arquivo LICENSE).\n"
        "O executável inclui os componentes abaixo, cada um sob a sua própria licença.\n"
        "O WebView2 Runtime é um componente do Windows e não é redistribuído por este instalador.\n",
    ]
    for dist in _closure(roots):
        name, version = dist.metadata["Name"], dist.version
        parts.append("=" * 78 + f"\n{name} {version}\nLicença: {_license_of(dist)}\n" + "=" * 78)
        texts = []
        for f in dist.files or []:
            if LICENSE_FILE.search(str(f).replace("\\", "/")):
                try:
                    texts.append(Path(dist.locate_file(f)).read_text(encoding="utf-8", errors="replace").strip())
                except OSError:
                    pass
        parts.append("\n\n".join(texts) if texts else "(o pacote não traz arquivo de licença; veja os metadados acima)")
    parts += bundled_font_notice()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"Avisos de terceiros: {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
