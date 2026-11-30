"""Cut guide between labels.

Every label ends with the same band: blank, a light dotted line, then the
same amount of blank again. Scissors on the dots leave equal paper on both
sides. Stacking labels puts that one line in the middle of the gap.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw

from fernprint_rendering.media import mm_to_dots

# Short, even gap around the cut. Enough to get scissors in, not a blank tail.
CUT_MARGIN_MM = 3.5
_DASH_MM = 1.2
_GAP_MM = 1.8
_INSET_MM = 6.0


def append_cut_guide(png: bytes, *, dpi: int) -> bytes:
    img = Image.open(BytesIO(png)).convert("1")
    margin = mm_to_dots(CUT_MARGIN_MM, dpi)
    line_h = 1
    out = Image.new("1", (img.width, img.height + margin + line_h + margin), 1)
    out.paste(img, (0, 0))
    draw = ImageDraw.Draw(out)
    y = img.height + margin
    dash = max(2, mm_to_dots(_DASH_MM, dpi))
    gap = max(2, mm_to_dots(_GAP_MM, dpi))
    x = mm_to_dots(_INSET_MM, dpi)
    end = img.width - x
    while x < end:
        draw.rectangle([x, y, min(end, x + dash) - 1, y + line_h - 1], fill=0)
        x += dash + gap
    buf = BytesIO()
    out.save(buf, format="PNG")
    return buf.getvalue()


def stitch_rasters(pngs: list[bytes]) -> bytes:
    if not pngs:
        raise ValueError("no rasters to stitch")
    if len(pngs) == 1:
        return pngs[0]
    images = [Image.open(BytesIO(png)).convert("1") for png in pngs]
    width = max(img.width for img in images)
    height = sum(img.height for img in images)
    canvas = Image.new("1", (width, height), 1)
    y = 0
    for img in images:
        canvas.paste(img, (0, y))
        y += img.height
    buf = BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()
