"""Product image storage.

Images arrive as data URLs from the browser. This avoids a `python-multipart`
dependency while still letting the seller upload real files; the decoded bytes
are written to `backend/media/products/` and served by FastAPI at `/media`.
"""

from __future__ import annotations

import base64
import binascii
import re
import uuid
from pathlib import Path

from fastapi import HTTPException, status

from app.core.config import settings

_DATA_URL = re.compile(r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.+)$", re.DOTALL)
_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
MAX_IMAGES = 5
MAX_IMAGE_BYTES = 3 * 1024 * 1024


def _matches_magic(data: bytes, extension: str) -> bool:
    if extension == "jpg":
        return data.startswith(b"\xff\xd8\xff")
    if extension == "png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if extension == "webp":
        return len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def save_product_images(data_urls: list[str] | None) -> list[str]:
    urls = data_urls or []
    if len(urls) > MAX_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Можно загрузить не более {MAX_IMAGES} фотографий",
        )

    products_dir = Path(settings.media_dir) / "products"
    products_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    for data_url in urls:
        match = _DATA_URL.match(data_url.strip())
        if match is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Некорректный формат фотографии",
            )
        mime, payload = match.group(1).lower(), match.group(2)
        extension = _EXTENSIONS.get(mime)
        if extension is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Поддерживаются только JPEG, PNG и WebP",
            )

        try:
            raw = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Не удалось прочитать фотографию",
            ) from exc

        if not raw:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Пустой файл фотографии",
            )
        if len(raw) > MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Каждая фотография должна быть не больше 3 МБ",
            )
        if not _matches_magic(raw, extension):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Содержимое файла не похоже на изображение",
            )

        filename = f"{uuid.uuid4().hex}.{extension}"
        (products_dir / filename).write_bytes(raw)
        saved.append(f"{settings.media_url_prefix.rstrip('/')}/products/{filename}")

    return saved
