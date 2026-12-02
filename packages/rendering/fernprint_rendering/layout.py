from __future__ import annotations

from typing import Any

from fernprint_templates.schema import (
    BreakerGridElement,
    ChecklistElement,
    GraphicElement,
    GroupElement,
    IconElement,
    LayoutElement,
    QrElement,
    RectElement,
    RuleElement,
    StickerEntriesElement,
    TemplateDefinition,
    TextElement,
)
from fernprint_rendering.icons import icon_svg
from fernprint_rendering.marks import house_mark_svg
from fernprint_rendering.media import MediaProfile, mm_to_dots

_FONT_FILES = {
    ("sans", "normal"): "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ("sans", "bold"): "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ("mono", "normal"): "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ("mono", "bold"): "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
}


def resolve_layout_height_mm(template: TemplateDefinition, data: dict[str, Any] | None = None) -> float:
    data = data or {}
    grown: float | None = None
    for el in flatten_elements(template.layout, data):
        if isinstance(el, StickerEntriesElement):
            from fernprint_rendering.entries import entries_height_mm

            height = el.box.y + entries_height_mm(
                data.get(el.field, []), el.box.width, bool(data.get(el.writing_lines_field))
            ) + 3
            if height > template.media.max_height_mm:
                raise ValueError("Selected content is too long; shorten the text or choose fewer labels")
            grown = max(grown or 0, height)
        elif isinstance(el, ChecklistElement):
            from fernprint_rendering.sheets import checklist_lines

            count = len(checklist_lines(data.get(el.field), el.min_rows))
            grown = max(grown or 0, el.box.y + count * el.row_mm + 2.5)
        elif isinstance(el, BreakerGridElement):
            from fernprint_rendering.sheets import clamp_rows

            count = clamp_rows(data.get(el.rows_field, 10))
            grown = max(grown or 0, el.box.y + count * el.row_mm + 2.5)
    if grown is None:
        return template.media.default_height_mm
    return min(template.media.max_height_mm, max(template.media.min_height_mm, grown))


def flatten_elements(
    elements: list[LayoutElement],
    data: dict[str, Any],
) -> list[LayoutElement]:
    out: list[LayoutElement] = []
    for el in elements:
        if isinstance(el, GroupElement):
            if el.if_field is not None and not data.get(el.if_field):
                continue
            out.extend(flatten_elements(el.children, data))
        else:
            out.append(el)
    return out


def element_to_svg_fragments(
    el: LayoutElement,
    data: dict[str, Any],
    profile: MediaProfile,
) -> list[str]:
    dpi = profile.dpi

    def box_attrs(box) -> tuple[int, int, int, int]:
        x = mm_to_dots(box.x, dpi)
        y = mm_to_dots(box.y, dpi)
        w = mm_to_dots(box.width, dpi)
        h = mm_to_dots(box.height, dpi)
        return x, y, w, h

    if isinstance(el, TextElement):
        text = str(data.get(el.field, "") or "").strip()
        if not text:
            return []
        x, y, w, h = box_attrs(el.box)
        size_px = max(6, mm_to_dots(el.size_mm, dpi))
        anchor = {"left": "start", "center": "middle", "right": "end"}[el.align]
        tx = x if el.align == "left" else x + w // 2 if el.align == "center" else x + w
        weight = "bold" if el.weight == "bold" else "normal"
        family = "DejaVu Sans Mono" if el.font == "mono" else "DejaVu Sans"
        if el.overflow == "shrink":
            size_px = _shrink_to_width(text, el.font, weight, size_px, w)
        return [
            f'<text x="{tx}" y="{y + size_px}" font-family="{family}" '
            f'font-size="{size_px}" font-weight="{weight}" text-anchor="{anchor}" '
            f'fill="{el.fill}">{_xml_escape(text)}</text>'
        ]

    if isinstance(el, RuleElement):
        x, y, w, h = box_attrs(el.box)
        th = max(1, mm_to_dots(el.thickness_mm, dpi))
        if el.dotted and el.orientation == "horizontal":
            return _dotted_rule(x, y, w, th)
        if el.orientation == "horizontal":
            return [f'<rect x="{x}" y="{y}" width="{w}" height="{th}" fill="black"/>']
        return [f'<rect x="{x}" y="{y}" width="{th}" height="{h}" fill="black"/>']

    if isinstance(el, RectElement):
        x, y, w, h = box_attrs(el.box)
        radius = mm_to_dots(el.radius_mm, dpi) if el.type == "round_rect" else 0
        sw = max(2, mm_to_dots(0.35, dpi))
        fill = el.ink if el.fill else "none"
        stroke = el.ink if el.stroke else "none"
        return [
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" ry="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        ]

    if isinstance(el, IconElement):
        x, y, w, h = box_attrs(el.box)
        return [icon_svg(el.name, x, y, w, h)]

    if isinstance(el, ChecklistElement):
        from fernprint_rendering.sheets import checklist_svg

        return checklist_svg(
            data.get(el.field),
            x_mm=el.box.x,
            y_mm=el.box.y,
            width_mm=el.box.width,
            row_mm=el.row_mm,
            min_rows=el.min_rows,
            size_mm=el.size_mm,
            dpi=dpi,
        )

    if isinstance(el, StickerEntriesElement):
        from fernprint_rendering.entries import entries_svg

        return entries_svg(
            data.get(el.field, []), el.box, bool(data.get(el.writing_lines_field)), dpi
        )

    if isinstance(el, BreakerGridElement):
        from fernprint_rendering.sheets import breaker_svg, clamp_rows, text_lines

        return breaker_svg(
            rows=clamp_rows(data.get(el.rows_field, 10)),
            left=text_lines(data.get(el.left_field)),
            right=text_lines(data.get(el.right_field)),
            numbering=str(data.get(el.numbering_field) or "paired"),
            x_mm=el.box.x,
            y_mm=el.box.y,
            width_mm=el.box.width,
            row_mm=el.row_mm,
            dpi=dpi,
        )

    if isinstance(el, GraphicElement):
        if el.name != "house-mark":
            return []
        x, y, w, h = box_attrs(el.box)
        stroke = max(2, mm_to_dots(0.45, dpi))
        return [house_mark_svg(x, y, w, h, stroke)]

    if isinstance(el, QrElement):
        from fernprint_rendering.qr_svg import qr_as_svg_group

        payload = str(data.get(el.field, ""))
        if not payload:
            return []
        x, y, w, h = box_attrs(el.box)
        return qr_as_svg_group(payload, x, y, w, h, el.ec_level)

    return []


def _dotted_rule(x: int, y: int, width: int, thickness: int) -> list[str]:
    dash = max(2, thickness * 2)
    gap = dash * 2
    parts: list[str] = []
    cursor = x
    end = x + width
    while cursor < end:
        parts.append(
            f'<rect x="{cursor}" y="{y}" width="{min(dash, end - cursor)}" '
            f'height="{thickness}" fill="black"/>'
        )
        cursor += dash + gap
    return parts


def _shrink_to_width(text: str, font: str, weight: str, size_px: int, max_width: int) -> int:
    """Reduce the font until the string fits the box. The right edge stays put."""
    if max_width <= 0:
        return size_px
    path = _FONT_FILES.get((font, weight), _FONT_FILES[("sans", "normal")])
    try:
        from PIL import ImageFont

        face = ImageFont.truetype(path, size_px)
    except OSError:
        return size_px
    size = size_px
    while size > 8 and face.getlength(text) > max_width:
        size -= 1
        face = ImageFont.truetype(path, size)
    return size


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_svg(
    template: TemplateDefinition,
    data: dict[str, Any],
    profile: MediaProfile,
    height_mm: float | None = None,
) -> str:
    width_dots = profile.printable_width_dots
    if height_mm is None:
        height_mm = resolve_layout_height_mm(template, data)
    height_dots = mm_to_dots(height_mm, profile.dpi)
    width_mm = profile.printable_width_mm
    height_mm_svg = height_mm

    frags: list[str] = []
    for el in flatten_elements(template.layout, data):
        frags.extend(element_to_svg_fragments(el, data, profile))

    body = "\n    ".join(frags)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="{width_mm}mm" height="{height_mm_svg}mm"
     viewBox="0 0 {width_dots} {height_dots}">
  <rect width="100%" height="100%" fill="white"/>
    {body}
</svg>
"""