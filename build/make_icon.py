"""Gera o ícone do app (PNG para a bandeja e ICO para o executável/instalador)."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
S = 512  # desenha grande e reduz (antialias)


def draw() -> Image.Image:
    """Calendário azul com o símbolo de transmissão (ponto e ondas).

    Cores e forma propositalmente diferentes do logotipo do YouTube (retângulo vermelho com
    triângulo branco), que as diretrizes de marca do Google proíbem imitar.
    """
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    body, head, white = (37, 99, 235), (29, 64, 175), (255, 255, 255)
    # Calendário
    d.rounded_rectangle((24, 56, S - 24, S - 24), radius=72, fill=body)
    d.rounded_rectangle((24, 56, S - 24, 170), radius=72, fill=head)
    d.rectangle((24, 120, S - 24, 170), fill=head)
    for x in (150, S - 150):  # argolas
        d.rounded_rectangle((x - 22, 20, x + 22, 110), radius=22, fill=(240, 244, 255))
    # Símbolo de transmissão: ponto central + duas ondas de cada lado
    cx, cy = S // 2, 330
    r = 34
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=white)
    for radius, width in ((88, 26), (142, 26)):
        box = (cx - radius, cy - radius, cx + radius, cy + radius)
        d.arc(box, 140, 220, fill=white, width=width)  # esquerda
        d.arc(box, -40, 40, fill=white, width=width)  # direita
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
