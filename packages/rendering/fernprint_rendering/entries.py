"""Measure and render a stack of user-selected inspiration or journal labels."""

from __future__ import annotations

from functools import lru_cache

from fernprint_templates.schema import BoxMM
from PIL import ImageFont

from fernprint_rendering.icons import icon_svg
from fernprint_rendering.media import mm_to_dots

# Measure at 300 dpi, then express the result in mm for any media profile.
_MEASURE_DPI = 300


@lru_cache(maxsize=4)
def _font(size_mm: float, bold: bool):
    suffix = "-Bold" if bold else ""
    return ImageFont.truetype(
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf",
        mm_to_dots(size_mm, _MEASURE_DPI),
    )


def _wrap(text: str, width_mm: float, size_mm: float, bold: bool = False) -> list[str]:
    """Wrap measured text, including a single long word, without losing characters."""
    face = _font(size_mm, bold)
    width = mm_to_dots(width_mm, _MEASURE_DPI)
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if face.getlength(candidate) <= width:
                line = candidate
                continue
            if line:
                lines.append(line)
                line = ""
            for char in word:
                if line and face.getlength(line + char) > width:
                    lines.append(line)
                    line = ""
                line += char
        lines.append(line)
    return lines


def _entry_layout(entry: dict, width_mm: float, writing_lines: bool):
    inset = 10 if entry.get("icon") else 3
    title = _wrap(entry["title"], width_mm - inset - 3, 3.8, True)
    body = _wrap(entry.get("body", ""), width_mm - 6, 3.0) if entry.get("body") else []
    title_height = max(7, len(title) * 5.2)
    height = 6 + title_height + len(body) * 4.5 + (12 if writing_lines else 0)
    return inset, title, body, title_height, height


def entries_height_mm(entries: list[dict], width_mm: float, writing_lines: bool) -> float:
    return sum(_entry_layout(entry, width_mm, writing_lines)[-1] + 2 for entry in entries)


def entries_svg(entries: list[dict], box: BoxMM, writing_lines: bool, dpi: int) -> list[str]:
    from fernprint_rendering.layout import _xml_escape

    parts = []
    y_mm = box.y
    stroke = max(1, mm_to_dots(0.3, dpi))
    for entry in entries:
        inset, title, body, title_height, height = _entry_layout(entry, box.width, writing_lines)
        x, y = mm_to_dots(box.x, dpi), mm_to_dots(y_mm, dpi)
        width, h = mm_to_dots(box.width, dpi), mm_to_dots(height, dpi)
        parts.append(
            f'<rect x="{x}" y="{y}" width="{width}" height="{h}" rx="{mm_to_dots(1.5, dpi)}" '
            f'fill="none" stroke="black" stroke-width="{stroke}"/>'
        )
        if entry.get("icon"):
            parts.append(
                icon_svg(
                    entry["icon"],
                    mm_to_dots(box.x + 2, dpi),
                    mm_to_dots(y_mm + 2, dpi),
                    mm_to_dots(6, dpi),
                    mm_to_dots(6, dpi),
                )
            )
        for index, line in enumerate(title):
            parts.append(
                _text(line, box.x + inset, y_mm + 2 + index * 5.2, 3.8, True, dpi, _xml_escape)
            )
        cursor = y_mm + 2 + title_height
        for line in body:
            parts.append(_text(line, box.x + 3, cursor, 3.0, False, dpi, _xml_escape))
            cursor += 4.5
        if writing_lines:
            for offset in (4, 10):
                parts.append(
                    f'<path d="M{mm_to_dots(box.x + 3, dpi)} {mm_to_dots(cursor + offset, dpi)} '
                    f'h{mm_to_dots(box.width - 6, dpi)}" stroke="black" '
                    f'stroke-width="{stroke}" stroke-dasharray="2 4"/>'
                )
        y_mm += height + 2
    return parts


def _text(text, x_mm, y_mm, size_mm, bold, dpi, escape):
    size = mm_to_dots(size_mm, dpi)
    weight = "bold" if bold else "normal"
    return (
        f'<text x="{mm_to_dots(x_mm, dpi)}" y="{mm_to_dots(y_mm, dpi) + size}" '
        f'font-family="DejaVu Sans" font-size="{size}" font-weight="{weight}" '
        f'fill="black">{escape(text)}</text>'
    )
