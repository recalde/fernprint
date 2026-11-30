from __future__ import annotations

import segno


def qr_as_svg_group(
    payload: str, x: int, y: int, w: int, h: int, ec_level: str
) -> list[str]:
    qr = segno.make(payload, error=ec_level)
    # Integer modules with quiet zone via segno border default
    matrix = qr.matrix
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    if cols == 0:
        return []
    scale = min(w / cols, h / rows)
    scale = max(1, int(scale))
    out_w = cols * scale
    out_h = rows * scale
    ox = x + (w - out_w) // 2
    oy = y + (h - out_h) // 2
    parts = [f'<g transform="translate({ox},{oy})">']
    for r, row in enumerate(matrix):
        for c, dark in enumerate(row):
            if dark:
                px = c * scale
                py = r * scale
                parts.append(
                    f'<rect x="{px}" y="{py}" width="{scale}" height="{scale}" fill="black"/>'
                )
    parts.append("</g>")
    return parts