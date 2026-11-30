"""Thermal house logo.

The picture is the porch illustration from the 1fern login
(https://launch.1fern.com/house.png). Thermal paper only burns black, so the
color plate is flattened onto white and dithered to a 1-bit engraving. A hard
threshold turns the siding into a solid black mass and hides the windows.
"""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

_ASSET = Path(__file__).with_name("assets") / "house-thermal.png"


@lru_cache(maxsize=1)
def _house_png_b64() -> str:
    return base64.b64encode(_ASSET.read_bytes()).decode("ascii")


def house_mark_svg(x: int, y: int, w: int, h: int, stroke: int) -> str:
    del stroke
    return (
        f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
        f'preserveAspectRatio="xMidYMid meet" '
        f'href="data:image/png;base64,{_house_png_b64()}"/>'
    )
