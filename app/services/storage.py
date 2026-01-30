from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Tuple

from fastapi import UploadFile
from PIL import Image

from app.core.config import settings


ALLOWED_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp'}


def _ensure_upload_dir() -> Path:
    p = Path(settings.UPLOAD_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def validate_upload(file: UploadFile) -> None:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError(f'Unsupported media type: {file.content_type}')


async def save_upload(file: UploadFile, kind: str) -> Tuple[str, int, int | None, int | None]:
    """Save upload to local disk. Returns (relative_url, size_bytes, width, height)."""
    validate_upload(file)

    upload_dir = _ensure_upload_dir()
    ext = {
        'image/jpeg': '.jpg',
        'image/png': '.png',
        'image/webp': '.webp'
    }.get(file.content_type, '')

    name = f"{kind}_{secrets.token_hex(16)}{ext}"
    dest = upload_dir / name

    size = 0
    with open(dest, 'wb') as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
            if size > max_bytes:
                dest.unlink(missing_ok=True)
                raise ValueError(f'Payload too large (>{settings.MAX_UPLOAD_MB}MB)')
            out.write(chunk)

    width = height = None
    try:
        with Image.open(dest) as im:
            width, height = im.size
    except Exception:
        # If PIL can't open, we still keep file but won't set dims
        pass

    # URL served by FastAPI StaticFiles
    rel_url = f"{settings.BASE_URL}/static/uploads/{name}"
    return rel_url, size, width, height
