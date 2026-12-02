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
    "heart": '<path d="M12 21L3.5 12.5C-2 6 6 0 12 6c6-6 14 0 8.5 6.5z"/>',
    "star": '<path d="M12 2l3 6.5 7 1-5 5 1.2 7-6.2-3.3-6.2 3.3 1.2-7-5-5 7-1z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 1v3M12 20v3M1 12h3M20 12h3M4 4l2 2M18 18l2 2M4 20l2-2M18 6l2-2"/>',
    "moon": '<path d="M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11z"/>',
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
    "rack": """
      <rect x="3" y="2" width="18" height="5.2" rx="1"/>
      <circle cx="6.2" cy="4.6" r="0.7" fill="black" stroke="none"/>
      <circle cx="8.4" cy="4.6" r="0.7" fill="black" stroke="none"/>
      <rect x="3" y="9.4" width="18" height="5.2" rx="1"/>
      <circle cx="6.2" cy="12" r="0.7" fill="black" stroke="none"/>
      <circle cx="8.4" cy="12" r="0.7" fill="black" stroke="none"/>
      <rect x="3" y="16.8" width="18" height="5.2" rx="1"/>
      <circle cx="6.2" cy="19.4" r="0.7" fill="black" stroke="none"/>
      <circle cx="8.4" cy="19.4" r="0.7" fill="black" stroke="none"/>
    """,
    "ethernet": """
      <path d="M7 2h7l3 3.2V20a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5.2z"/>
      <path d="M8 14h8M8 17.2h8M9.2 14v-2.2M12 14v-2.2M14.8 14v-2.2"/>
      <path d="M4 8H1.5"/>
    """,
    "bin": """
      <path d="M4 8h16l-1.4 13H5.4z"/>
      <path d="M3 8h18"/>
      <path d="M9 8V4.5h6V8"/>
      <path d="M9 12v5M12 12v5M15 12v5"/>
    """,
    "laptop": """
      <rect x="4" y="3.5" width="16" height="11" rx="1"/>
      <path d="M12 6.2l2.4 4-2.4 4-2.4-4z"/>
      <path d="M2 18.5h20l-1.5 2.5H3.5z"/>
    """,
    "clipboard": """
      <rect x="5" y="4.5" width="14" height="16.5" rx="1.4"/>
      <rect x="9" y="2" width="6" height="4" rx="0.8"/>
      <path d="M8 10h8M8 13.5h8M8 17h5"/>
    """,
    "browser": """
      <rect x="2" y="3.5" width="20" height="16" rx="1.6"/>
      <path d="M2 8.5h20"/>
      <circle cx="5" cy="6" r="0.7" fill="black" stroke="none"/>
      <path d="M7 16.2l2.2-3.2h2.4l2.2 2.4 2.6-4.2"/>
    """,
    "rocket": """
      <path d="M12 2c3 3.2 4 7 4 11l-4 3-4-3c0-4 1-7.8 4-11z"/>
      <circle cx="12" cy="9" r="1.5"/>
      <path d="M8 13l-3 4 4-1M16 13l3 4-4-1"/>
      <path d="M10.5 18.5l1.5 3 1.5-3"/>
    """,
    "usbc": """
      <rect x="2.5" y="7.5" width="19" height="9" rx="4.5"/>
      <rect x="8" y="10.6" width="8" height="2.8" rx="1.2" fill="black" stroke="none"/>
    """,
    "crate": """
      <path d="M4 9.5 L12 5 L20 9.5 V18 L12 22.5 L4 18 Z"/>
      <path d="M4 9.5 L12 14 L20 9.5"/>
      <path d="M12 14 V22.5"/>
    """,
}
