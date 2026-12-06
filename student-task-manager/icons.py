"""Tiny inline SVG icon set (Feather-style) so the UI needs no icon font."""
from markupsafe import Markup

L = lambda *a: "".join(f'<line x1="{a[i]}" y1="{a[i+1]}" x2="{a[i+2]}" y2="{a[i+3]}"/>' for i in range(0, len(a), 4))
ICONS = {
    "home": '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    "tasks": '<polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
    "board": '<rect x="3" y="3" width="18" height="18" rx="2"/>' + L(9, 3, 9, 21, 15, 3, 15, 21),
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/>' + L(16, 2, 16, 6, 8, 2, 8, 6, 3, 10, 21, 10),
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/>',
    "chart": L(18, 20, 18, 10, 12, 20, 12, 4, 6, 20, 6, 14),
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "settings": L(4, 21, 4, 14, 4, 10, 4, 3, 12, 21, 12, 12, 12, 8, 12, 3, 20, 21, 20, 16, 20, 12, 20, 3, 1, 14, 7, 14, 9, 8, 15, 8, 17, 16, 23, 16),
    "plus": L(12, 5, 12, 19, 5, 12, 19, 12),
    "search": '<circle cx="11" cy="11" r="8"/>' + L(21, 21, 16.65, 16.65),
    "sun": '<circle cx="12" cy="12" r="5"/>' + L(12, 1, 12, 3, 12, 21, 12, 23, 1, 12, 3, 12, 21, 12, 23, 12, 4.2, 4.2, 5.6, 5.6, 18.4, 18.4, 19.8, 19.8, 4.2, 19.8, 5.6, 18.4, 18.4, 5.6, 19.8, 4.2),
    "moon": '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/>' + L(21, 12, 9, 12),
    "menu": L(3, 12, 21, 12, 3, 6, 21, 6, 3, 18, 21, 18),
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>' + L(10, 11, 10, 17, 14, 11, 14, 17),
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "alert": '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>' + L(12, 9, 12, 13, 12, 17, 12.01, 17),
    "left": '<polyline points="15 18 9 12 15 6"/>',
    "right": '<polyline points="9 18 15 12 9 6"/>',
    "x": L(18, 6, 6, 18, 6, 6, 18, 18),
    "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
}


def icon(name, size=18):
    return Markup(f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
                  f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
                  f'aria-hidden="true">{ICONS.get(name, "")}</svg>')
