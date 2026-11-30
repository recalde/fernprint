from __future__ import annotations

import os
from pathlib import Path

from PIL import ImageFont

_REPO_ROOT = Path(__file__).resolve().parents[3]
_FONTS_DIR = _REPO_ROOT / "assets" / "fonts"


def font_paths() -> dict[str, Path]:
    sans = _FONTS_DIR / "DejaVuSans.ttf"
    mono = _FONTS_DIR / "DejaVuSansMono.ttf"
    return {"sans": sans, "mono": mono}


def pil_font(name: str, size_px: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = font_paths()
    path = paths.get(name, paths["sans"])
    if path.is_file():
        return ImageFont.truetype(str(path), size=size_px)
    for fallback in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
    ):
        if os.path.isfile(fallback):
            return ImageFont.truetype(fallback, size=size_px)
    return ImageFont.load_default()