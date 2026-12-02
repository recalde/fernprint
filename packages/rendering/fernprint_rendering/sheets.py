"""Checklist rows and the two-column breaker directory."""

from __future__ import annotations

from typing import Any

from fernprint_rendering.media import mm_to_dots

_MAX_ROWS = 24


def clamp_rows(raw: Any, default: int = 10) -> int:
    try:
        count = int(float(raw))
    except (TypeError, ValueError):
        count = default
    return max(1, min(count, _MAX_ROWS))


def text_lines(raw: Any) -> list[str]:
    if raw is None:
        return []
    return [line.strip() for line in str(raw).split("\n")]


def checklist_lines(raw: Any, min_rows: int) -> list[str]:
    text = "" if raw is None else str(raw)
    if text.endswith("\n"):
        text = text[:-1]
    lines = [line.strip() for line in text.split("\n")] if text else []
    if lines == [""]:
        lines = []
    while len(lines) < max(1, min_rows):
        lines.append("")
    return lines[:_MAX_ROWS]


def checklist_svg(
    raw: Any,
    *,
    x_mm: float,
    y_mm: float,
    width_mm: float,
    row_mm: float,
    min_rows: int,
    size_mm: float,
    dpi: int,
) -> list[str]:
    from fernprint_rendering.layout import _shrink_to_width, _xml_escape

    lines = checklist_lines(raw, min_rows)
    box = mm_to_dots(min(3.6, row_mm * 0.55), dpi)
    gap = mm_to_dots(1.6, dpi)
    stroke = max(2, mm_to_dots(0.3, dpi))
    parts: list[str] = []
    for index, line in enumerate(lines):
        checked, label = _item(line)
        y = mm_to_dots(y_mm + index * row_mm, dpi)
        x = mm_to_dots(x_mm, dpi)
        parts.append(
            f'<rect x="{x}" y="{y}" width="{box}" height="{box}" fill="none" '
            f'stroke="black" stroke-width="{stroke}"/>'
        )
        if checked:
            inset = max(1, box // 5)
            parts.append(
                f'<path d="M{x + inset} {y + box // 2} l{box // 4} {box // 4} '
                f'l{box // 2} {-box // 2}" fill="none" stroke="black" '
                f'stroke-width="{stroke + 1}" stroke-linecap="round"/>'
            )
        text_x = x + box + gap
        text_w = mm_to_dots(width_mm, dpi) - box - gap
        if label:
            size_px = _shrink_to_width(label, "sans", "normal", mm_to_dots(size_mm, dpi), text_w)
            parts.append(
                f'<text x="{text_x}" y="{y + size_px - 1}" font-family="DejaVu Sans" '
                f'font-size="{size_px}" fill="black">{_xml_escape(label)}</text>'
            )
        else:
            rule_y = y + box - stroke
            parts.append(
                f'<rect x="{text_x}" y="{rule_y}" width="{max(1, text_w)}" height="{stroke}" fill="black"/>'
            )
    return parts


def breaker_svg(
    *,
    rows: int,
    left: list[str],
    right: list[str],
    numbering: str,
    x_mm: float,
    y_mm: float,
    width_mm: float,
    row_mm: float,
    dpi: int,
) -> list[str]:
    from fernprint_rendering.layout import _shrink_to_width, _xml_escape

    rows = clamp_rows(rows)
    gutter = 3.0
    col_w = (width_mm - gutter) / 2
    stroke = max(1, mm_to_dots(0.25, dpi))
    parts: list[str] = []
    mid = mm_to_dots(x_mm + col_w + gutter / 2, dpi)
    top = mm_to_dots(y_mm, dpi)
    bottom = mm_to_dots(y_mm + rows * row_mm - 1.2, dpi)
    parts.append(f'<rect x="{mid}" y="{top}" width="{stroke}" height="{max(1, bottom - top)}" fill="black"/>')
    for index in range(rows):
        left_no, right_no = _numbers(index, rows, numbering)
        left_text = left[index] if index < len(left) else ""
        right_text = right[index] if index < len(right) else ""
        y = y_mm + index * row_mm
        parts.extend(
            _breaker_cell(
                left_no, left_text, x_mm, y, col_w, row_mm, dpi, stroke, _shrink_to_width, _xml_escape
            )
        )
        parts.extend(
            _breaker_cell(
                right_no,
                right_text,
                x_mm + col_w + gutter,
                y,
                col_w,
                row_mm,
                dpi,
                stroke,
                _shrink_to_width,
                _xml_escape,
            )
        )
    return parts


def _breaker_cell(number, label, x_mm, y_mm, col_w, row_mm, dpi, stroke, shrink, escape) -> list[str]:
    num = str(number)
    num_w = 8.4 if number >= 10 else 5.6
    x = mm_to_dots(x_mm, dpi)
    y = mm_to_dots(y_mm, dpi)
    size = mm_to_dots(3.3, dpi)
    parts = [
        f'<text x="{x}" y="{y + size}" font-family="DejaVu Sans" font-size="{size}" '
        f'font-weight="bold" fill="black">{escape(num)}</text>'
    ]
    text_x_mm = x_mm + num_w
    text_w = mm_to_dots(col_w - num_w - 1.2, dpi)
    text_x = mm_to_dots(text_x_mm, dpi)
    if label:
        size_px = shrink(label, "sans", "normal", size, text_w)
        parts.append(
            f'<text x="{text_x}" y="{y + size_px}" font-family="DejaVu Sans" '
            f'font-size="{size_px}" fill="black">{escape(label)}</text>'
        )
    rule_y = y + mm_to_dots(row_mm - 0.8, dpi)
    parts.append(
        f'<rect x="{text_x}" y="{rule_y}" width="{max(1, text_w)}" height="{stroke}" fill="black"/>'
    )
    return parts


def _numbers(index: int, rows: int, numbering: str) -> tuple[int, int]:
    if str(numbering).lower() == "stacked":
        return index + 1, rows + index + 1
    return index * 2 + 1, index * 2 + 2


def _item(line: str) -> tuple[bool, str]:
    text = line.strip()
    if text.lower().startswith("[x]"):
        return True, text[3:].strip()
    return False, text
