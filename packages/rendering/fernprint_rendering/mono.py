from __future__ import annotations

import hashlib
from io import BytesIO

from PIL import Image


def rgba_to_mono_png(rgba: bytes, width: int, height: int, threshold: int = 128) -> bytes:
    img = Image.frombytes("RGBA", (width, height), rgba)
    gray = img.convert("L")
    mono = gray.point(lambda p: 0 if p < threshold else 255, mode="1")
    buf = BytesIO()
    mono.save(buf, format="PNG")
    return buf.getvalue()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()