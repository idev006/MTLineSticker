"""Shared lossless PNG writer for sticker outputs.

Pillow's ``optimize=True`` spent most of a sheet's processing time searching
for a few percent of file size. Level 6 zlib keeps the pixels identical and
LINE-sized stickers far below the 1 MB limit, at a fraction of the cost.
"""
from __future__ import annotations

import hashlib
import io
from pathlib import Path

import numpy as np
from PIL import Image

PNG_COMPRESS_LEVEL = 6


def encode_png(pixels: np.ndarray | Image.Image, mode: str | None = None) -> bytes:
    """Return lossless 72-dpi PNG bytes for an array or Pillow image."""
    image = pixels if isinstance(pixels, Image.Image) else Image.fromarray(pixels, mode=mode)
    buffer = io.BytesIO()
    image.save(buffer, format='PNG', dpi=(72, 72), compress_level=PNG_COMPRESS_LEVEL)
    return buffer.getvalue()


def save_png(pixels: np.ndarray | Image.Image, path: str | Path, mode: str | None = None) -> tuple[int, str]:
    """Write a PNG once and return its byte size and SHA-256 without rereading it."""
    data = encode_png(pixels, mode)
    Path(path).write_bytes(data)
    return len(data), hashlib.sha256(data).hexdigest()
