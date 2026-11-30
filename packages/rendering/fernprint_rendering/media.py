from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MediaProfile:
    id: str
    printable_width_dots: int
    dpi: int
    margin_dots: int = 0
    feed_dots: int = 0
    verified: bool = False

    @property
    def printable_width_mm(self) -> float:
        return self.printable_width_dots * 25.4 / self.dpi


def mm_to_dots(mm: float, dpi: int) -> int:
    return int(round(mm * dpi / 25.4))


def dots_to_mm(dots: int, dpi: int) -> float:
    return dots * 25.4 / dpi


def default_media_profile() -> MediaProfile:
    return MediaProfile(
        id="80mm_continuous_adhesive",
        printable_width_dots=864,
        dpi=300,
        margin_dots=0,
        feed_dots=24,
        verified=False,
    )