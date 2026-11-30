"""Small line icons for thermal labels. Drawn in a 24-unit box."""

from __future__ import annotations


def icon_svg(name: str, x: int, y: int, w: int, h: int) -> str:
    body = _PATHS.get(name)
    if not body:
        return ""
    scale = min(w, h) / 24
    tx = x + (w - 24 * scale) / 2
    ty = y + (h - 24 * scale) / 2
    # Stroke is in the 24-unit box; the scale transform sizes it with the icon.
    stroke = 1.6
    return (
        f'<g transform="translate({tx:.2f},{ty:.2f}) scale({scale:.3f})" '
        f'fill="none" stroke="black" stroke-width="{stroke:.2f}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</g>'
    )


_PATHS = {
    "server": """
      <rect x="2" y="4" width="20" height="14" rx="2"/>
      <path d="M6 8h8M6 12h8M6 16h6"/>
      <circle cx="17.5" cy="8" r="1" fill="black" stroke="none"/>
      <circle cx="17.5" cy="12" r="1" fill="black" stroke="none"/>
      <circle cx="17.5" cy="16" r="1" fill="black" stroke="none"/>
    """,
    "chip": """
      <rect x="7" y="7" width="10" height="10"/>
      <rect x="10" y="10" width="4" height="4" fill="black" stroke="none"/>
      <path d="M9 7V3M12 7V3M15 7V3M9 21v-4M12 21v-4M15 21v-4M7 9H3M7 12H3M7 15H3M21 9h-4M21 12h-4M21 15h-4"/>
    """,
    "ram": """
      <rect x="3" y="4" width="18" height="6" rx="1"/>
      <rect x="6" y="6" width="3" height="2" fill="black" stroke="none"/>
      <rect x="3" y="14" width="18" height="6" rx="1"/>
      <rect x="6" y="16" width="3" height="2" fill="black" stroke="none"/>
    """,
    "pin": """
      <circle cx="12" cy="9" r="5"/>
      <circle cx="12" cy="9" r="1.6" fill="black" stroke="none"/>
      <path d="M12 14v7"/>
    """,
    "leaf": """
      <path d="M12 2l6 10-6 10-6-10z"/>
      <path d="M12 5v14"/>
    """,
}
