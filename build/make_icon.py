"""Gera o ícone do app (PNG para a bandeja e ICO para o executável/instalador)."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
S = 512  # desenha grande e reduz (antialias)


def draw() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Calendário vermelho
    d.rounded_rectangle((24, 56, S - 24, S - 24), radius=72, fill=(230, 33, 23))
    d.rounded_rectangle((24, 56, S - 24, 170), radius=72, fill=(176, 18, 12))
    d.rectangle((24, 120, S - 24, 170), fill=(176, 18, 12))
    for x in (150, S - 150):  # argolas
        d.rounded_rectangle((x - 22, 20, x + 22, 110), radius=22, fill=(245, 245, 245))
    # Botão play branco
    cx, cy, r = S // 2 + 14, 330, 110
    d.polygon([(cx - r * 0.75, cy - r), (cx - r * 0.75, cy + r), (cx + r, cy)], fill=(255, 255, 255))
    return img


def main() -> None:
    big = draw()
    png = ROOT / "stream_scheduler" / "assets" / "icon.png"
    png.parent.mkdir(parents=True, exist_ok=True)
    small = big.resize((256, 256), Image.Resampling.LANCZOS)
    small.save(png)
    small.save(ROOT / "stream_scheduler" / "static" / "icon.png")
    ico = ROOT / "build" / "icon.ico"
    big.save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Ícones gerados: {png}, {ico}", file=sys.stderr)


if __name__ == "__main__":
    main()
