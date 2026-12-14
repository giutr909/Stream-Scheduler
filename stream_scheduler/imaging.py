"""Preparação de imagens de miniatura para o YouTube (JPG/PNG, até 2 MB)."""

import io

from PIL import Image, ImageOps

from .errors import UserError
from .i18n import tr

MAX_BYTES = 2 * 1024 * 1024
MAX_SIZE = (1280, 720)
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "BMP", "GIF"}
MAX_PIXELS = 40_000_000  # ~ 8000x5000; acima disso é recusado (proteção contra "bombas")


def prepare_thumbnail(data: bytes) -> tuple[bytes, str]:
    """Valida a imagem e a converte para JPEG ≤ 1280x720 e ≤ 2 MB.

    A imagem é SEMPRE regravada: metadados (EXIF/XMP, ex.: localização GPS e número
    de série da câmera) nunca são enviados ao YouTube.
    Levanta UserError se o arquivo não for uma imagem válida.
    """
    try:
        # Só os leitores dos formatos aceitos analisam o arquivo (menos superfície de ataque).
        img = Image.open(io.BytesIO(data), formats=sorted(ALLOWED_FORMATS))
    except Exception as e:  # noqa: BLE001
        raise UserError(tr("Arquivo não é uma imagem válida. Use JPG, PNG, WEBP, BMP ou GIF")) from e
    # Confere formato e dimensões ANTES de decodificar os pixels.
    if img.format not in ALLOWED_FORMATS:
        raise UserError(tr("Formato não aceito. Use JPG, PNG, WEBP, BMP ou GIF"))
    if img.width * img.height > MAX_PIXELS:
        raise UserError(tr("Imagem com resolução grande demais (máx. 40 megapixels)"))
    if img.format == "JPEG":
        img.draft("RGB", (MAX_SIZE[0] * 2, MAX_SIZE[1] * 2))  # decodifica já reduzida: menos memória
    try:
        img.load()
    except Exception as e:  # noqa: BLE001
        raise UserError(tr("Arquivo de imagem corrompido")) from e

    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        background = Image.new("RGB", img.size, (0, 0, 0))
        img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1])
        img = background
    img.thumbnail(MAX_SIZE, Image.Resampling.LANCZOS)

    for quality in (92, 85, 75, 65, 50):
        out = io.BytesIO()
        img.save(out, "JPEG", quality=quality, optimize=True)  # sem exif=: nenhum metadado é copiado
        if out.tell() <= MAX_BYTES:
            return out.getvalue(), "image/jpeg"
    raise UserError(tr("Não foi possível reduzir a imagem para menos de 2 MB"))
