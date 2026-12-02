"""Named dog sticker plates. Each pack is a folder of 1-bit PNGs."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).with_name("assets") / "dogs"


def plate_path(pack: str, label: str) -> Path:
    safe_pack = pack.replace("/", "")
    safe_label = label.replace("/", "").replace(" ", "-")
    return _ROOT / safe_pack / f"{safe_label}.png"
