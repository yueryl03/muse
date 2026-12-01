import io
from pathlib import Path

from PIL import Image, UnidentifiedImageError

PNG = b"\x89PNG\r\n\x1a\n"
JPEG = b"\xff\xd8\xff"
ALLOWED = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}
ALIASES = {
    "image/jpg": "image/jpeg",
    "image/pjpeg": "image/jpeg",
    "image/x-png": "image/png",
}


class UploadRejected(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def normalize_content_type(value: str | None) -> str:
    raw = (value or "").split(";", 1)[0].strip().lower()
    return ALIASES.get(raw, raw)


def sniff_image(data: bytes) -> str | None:
    if data.startswith(PNG):
        return "image/png"
    if data.startswith(JPEG):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def inspect_image(data: bytes, declared: str | None) -> tuple[str, int, int]:
    media_type = normalize_content_type(declared)
    sniffed = sniff_image(data)
    if media_type not in ALLOWED or sniffed != media_type:
        raise UploadRejected(
            415,
            "Upload a JPEG, PNG, or WebP image. The file type and contents must match.",
        )
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            width, height = image.size
            image_format = image.format
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise UploadRejected(
            415,
            "Upload a JPEG, PNG, or WebP image. The file could not be read.",
        ) from exc
    if image_format != ALLOWED[media_type] or width < 1 or height < 1:
        raise UploadRejected(
            415,
            "Upload a JPEG, PNG, or WebP image. The file type and contents must match.",
        )
    return media_type, width, height


def safe_filename(name: str | None) -> str:
    base = Path(name or "").name.replace("\x00", "").strip()
    if not base or base in {".", ".."}:
        return "reference"
    return base[:200]


def extension_for(media_type: str) -> str:
    return {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[media_type]
