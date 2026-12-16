"""Draw the app's colored ribbon icons as SVG files in src/spinscan/resources/icons/.

All icons are built from a few shared parts (paper sheet, floppy disk,
folder, pencil, round badge, arrow, chart frame), with one palette, outline
weight and light-from-above shading, so they look like one family. Designed
on a 32 x 32 grid; they are drawn at 16 to 32 pixels.

Usage:
    python tools/make_icons.py                  write the SVG files
    python tools/make_icons.py --preview FILE   also save a preview sheet (PNG) on both themes
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "src" / "spinscan" / "resources" / "icons"

# (fill, light, outline) for each color.
BLUE = ("#3d8fe0", "#7ab8f5", "#1f5fae")
ORANGE = ("#ff8a1f", "#ffb766", "#c96200")
GREEN = ("#34b35a", "#7ad692", "#1f8240")
RED = ("#e5484d", "#f28a8d", "#a8262b")
PURPLE = ("#8e63e8", "#b99af2", "#5f3db8")
YELLOW = ("#f6b73c", "#ffd982", "#b97c0e")
SLATE = ("#6b7889", "#9aa6b5", "#3f4957")
WOOD = ("#c98b4f", "#e2b585", "#8a5524")
PAPER, PAPER_EDGE, PAPER_FOLD, PAPER_LINE = "#f7f9fb", "#6f7c8d", "#d9dfe7", "#b9c3cf"


def svg(*parts: str, defs: str = "") -> str:
    body = "".join(parts)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{defs}{body}</svg>\n'


def place(content: str, dx: float = 0, dy: float = 0, scale: float = 1) -> str:
    return f'<g transform="translate({dx} {dy}) scale({scale})">{content}</g>'


def document(x0: float = 7, x1: float = 25, y0: float = 3.5, y1: float = 28.5, lines: bool = False) -> str:
    """A sheet of paper with a folded top-right corner."""
    fold = 5.5
    sheet = (
        f'<path d="M{x0} {y0}H{x1 - fold}L{x1} {y0 + fold}V{y1}H{x0}Z" fill="{PAPER}" '
        f'stroke="{PAPER_EDGE}" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="M{x1 - fold} {y0}V{y0 + fold}H{x1}" fill="{PAPER_FOLD}" '
        f'stroke="{PAPER_EDGE}" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    if lines:
        for i, y in enumerate((y0 + 10, y0 + 14, y0 + 18)):
            end = x1 - 4 if i < 2 else x1 - 8
            sheet += f'<path d="M{x0 + 4} {y}H{end}" stroke="{PAPER_LINE}" stroke-width="1.6" stroke-linecap="round"/>'
    return sheet


def badge(color: tuple[str, str, str], symbol: str, cx: float = 23, cy: float = 23, r: float = 7) -> str:
    """A round colored badge with a white +, - or x."""
    fill, _light, edge = color
    s = r * 0.5
    marks = {
        "plus": f"M{cx} {cy - s}V{cy + s}M{cx - s} {cy}H{cx + s}",
        "minus": f"M{cx - s} {cy}H{cx + s}",
        "x": f"M{cx - s * 0.8} {cy - s * 0.8}L{cx + s * 0.8} {cy + s * 0.8}M{cx + s * 0.8} {cy - s * 0.8}L{cx - s * 0.8} {cy + s * 0.8}",
        "check": f"M{cx - s * 0.9:.2f} {cy + s * 0.05:.2f}L{cx - s * 0.25:.2f} {cy + s * 0.7:.2f}L{cx + s * 0.95:.2f} {cy - s * 0.65:.2f}",
    }
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{edge}" stroke-width="1.4"/>'
        f'<path d="{marks[symbol]}" stroke="#ffffff" stroke-width="2.3" stroke-linecap="round"/>'
    )


def floppy() -> str:
    fill, light, edge = BLUE
    return (
        f'<path d="M5 6.5A2 2 0 0 1 7 4.5H23L27.5 9V25.5A2 2 0 0 1 25.5 27.5H7A2 2 0 0 1 5 25.5Z" '
        f'fill="{fill}" stroke="{edge}" stroke-width="1.5" stroke-linejoin="round"/>'
        f'<path d="M6.5 6.5H22.5" stroke="{light}" stroke-width="1.2" stroke-linecap="round" opacity="0.8"/>'
        f'<rect x="10" y="4.5" width="11" height="7.5" rx="1" fill="#d3dbe5" stroke="{edge}" stroke-width="1.2"/>'
        f'<rect x="16.8" y="6" width="2.6" height="4.5" rx="0.6" fill="{SLATE[2]}"/>'
        f'<rect x="9" y="16" width="14.5" height="11.5" rx="1.2" fill="{PAPER}" stroke="{edge}" stroke-width="1.2"/>'
        f'<path d="M12 20H20.5M12 23.5H18" stroke="{PAPER_LINE}" stroke-width="1.5" stroke-linecap="round"/>'
    )


def folder_open(color: tuple[str, str, str] = YELLOW, paper: bool = True) -> str:
    fill, light, edge = color
    sheet = (
        f'<path d="M9 9.5H24V20H9Z" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.1"/>'
        f'<path d="M12 13H21M12 16H19" stroke="{PAPER_LINE}" stroke-width="1.3" stroke-linecap="round"/>'
        if paper else ""
    )
    return (
        f'<path d="M3 8A2 2 0 0 1 5 6H11.5L14 9H25A2 2 0 0 1 27 11V26H3Z" fill="{fill}" '
        f'stroke="{edge}" stroke-width="1.3" stroke-linejoin="round"/>'
        f"{sheet}"
        f'<path d="M3 26L6.8 14.5H30.5L26.8 26Z" fill="{light}" stroke="{edge}" stroke-width="1.3" stroke-linejoin="round"/>'
    )


def folder_closed(color: tuple[str, str, str]) -> str:
    fill, light, edge = color
    return (
        f'<path d="M3 8A2 2 0 0 1 5 6H11.5L14 9H27A2 2 0 0 1 29 11V25A2 2 0 0 1 27 27H5A2 2 0 0 1 3 25Z" '
        f'fill="{fill}" stroke="{edge}" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="M3 13.5H29V25A2 2 0 0 1 27 27H5A2 2 0 0 1 3 25Z" fill="{light}" '
        f'stroke="{edge}" stroke-width="1.4" stroke-linejoin="round"/>'
    )


def pencil(tip_x: float = 17, tip_y: float = 27, length: float = 15, width: float = 4.6) -> str:
    """An orange pencil pointing down-left, its tip at (tip_x, tip_y)."""
    fill, light, edge = ORANGE
    d = 0.7071  # unit vector along the pencil, from tip towards the top right: (d, -d)
    nx, ny = d * width / 2, d * width / 2  # half-width across the pencil
    cone = 4.0
    bx, by = tip_x + d * cone, tip_y - d * cone  # where the wood cone meets the body
    ex, ey = tip_x + d * length, tip_y - d * length  # top end
    body = f"M{bx - nx:.2f} {by - ny:.2f}L{ex - nx:.2f} {ey - ny:.2f}L{ex + nx:.2f} {ey + ny:.2f}L{bx + nx:.2f} {by + ny:.2f}Z"
    cone_path = f"M{bx - nx:.2f} {by - ny:.2f}L{tip_x} {tip_y}L{bx + nx:.2f} {by + ny:.2f}Z"
    lead = f"M{tip_x} {tip_y}L{tip_x + d * 1.6 - d * 0.9:.2f} {tip_y - d * 1.6 - d * 0.9:.2f}L{tip_x + d * 1.6 + d * 0.9:.2f} {tip_y - d * 1.6 + d * 0.9:.2f}Z"
    eraser_x, eraser_y = ex - d * 2.2, ey + d * 2.2
    eraser = (
        f"M{eraser_x - nx:.2f} {eraser_y - ny:.2f}L{ex - nx:.2f} {ey - ny:.2f}"
        f"L{ex + nx:.2f} {ey + ny:.2f}L{eraser_x + nx:.2f} {eraser_y + ny:.2f}Z"
    )
    return (
        f'<path d="{body}" fill="{fill}" stroke="{edge}" stroke-width="1.2" stroke-linejoin="round"/>'
        f'<path d="M{bx:.2f} {by:.2f}L{ex:.2f} {ey:.2f}" stroke="{light}" stroke-width="1" opacity="0.9"/>'
        f'<path d="{eraser}" fill="{RED[1]}" stroke="{edge}" stroke-width="1.2" stroke-linejoin="round"/>'
        f'<path d="{cone_path}" fill="#f1d3a1" stroke="{edge}" stroke-width="1.2" stroke-linejoin="round"/>'
        f'<path d="{lead}" fill="{SLATE[2]}"/>'
    )


def arrow(x0: float, x1: float, y: float, color: tuple[str, str, str], shaft: float = 5, head: float = 14) -> str:
    """A fat arrow pointing right from x0 to x1 at height y."""
    fill, _light, edge = color
    neck = x1 - head * 0.6
    return (
        f'<path d="M{x0} {y - shaft / 2}H{neck}V{y - head / 2}L{x1} {y}L{neck} {y + head / 2}V{y + shaft / 2}H{x0}Z" '
        f'fill="{fill}" stroke="{edge}" stroke-width="1.3" stroke-linejoin="round"/>'
    )


def curved_arrow(color: tuple[str, str, str]) -> str:
    """Undo: an arrow curving back to the left."""
    fill, _light, edge = color
    path = "M11 9.5H19A7.5 7.5 0 0 1 19 24.5H10"
    return (
        f'<path d="{path}" fill="none" stroke="{edge}" stroke-width="5.6" stroke-linecap="round"/>'
        f'<path d="{path}" fill="none" stroke="{fill}" stroke-width="3.2" stroke-linecap="round"/>'
        f'<path d="M3.5 9.5L12.5 3.5V15.5Z" fill="{fill}" stroke="{edge}" stroke-width="1.3" stroke-linejoin="round"/>'
    )


def circular_arrow(color: tuple[str, str, str], cx: float = 16, cy: float = 17, r: float = 9) -> str:
    """Reset: an arrow running most of the way round a circle, head on the end of the arc."""
    fill, _light, edge = color
    # Clockwise on screen from the upper right, through the bottom, to the upper left; the gap is at the top.
    start, end = math.radians(-40), math.radians(210)
    sx, sy = cx + r * math.cos(start), cy + r * math.sin(start)
    ex, ey = cx + r * math.cos(end), cy + r * math.sin(end)
    arc = f"M{sx:.2f} {sy:.2f}A{r} {r} 0 1 1 {ex:.2f} {ey:.2f}"
    dx, dy = -math.sin(end), math.cos(end)  # direction of travel at the end of the arc
    px, py = -dy, dx  # across the arrow
    # The head is longer than it is wide, with its base slightly behind the arc's end.
    tip = (ex + dx * 6, ey + dy * 6)
    base_x, base_y = ex - dx * 1, ey - dy * 1
    left = (base_x + px * 3.8, base_y + py * 3.8)
    right = (base_x - px * 3.8, base_y - py * 3.8)
    head = f"M{tip[0]:.2f} {tip[1]:.2f}L{left[0]:.2f} {left[1]:.2f}L{right[0]:.2f} {right[1]:.2f}Z"
    return (
        f'<path d="{arc}" fill="none" stroke="{edge}" stroke-width="5.4" stroke-linecap="round"/>'
        f'<path d="{arc}" fill="none" stroke="{fill}" stroke-width="3" stroke-linecap="round"/>'
        f'<path d="{head}" fill="{fill}" stroke="{edge}" stroke-width="1.3" stroke-linejoin="round"/>'
    )


def double_arrow(x0: float, y0: float, x1: float, y1: float, color: tuple[str, str, str], head: float = 3.6) -> str:
    """A straight arrow with a head at both ends, from (x0, y0) to (x1, y1)."""
    fill, _light, edge = color
    length = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length  # along the arrow
    px, py = -uy, ux  # across it

    def tip(x: float, y: float, sign: int) -> str:
        bx, by = x - sign * ux * head, y - sign * uy * head
        w = head * 0.8
        return f"M{x:.2f} {y:.2f}L{bx + px * w:.2f} {by + py * w:.2f}L{bx - px * w:.2f} {by - py * w:.2f}Z"

    shaft = f"M{x0 + ux * head:.2f} {y0 + uy * head:.2f}L{x1 - ux * head:.2f} {y1 - uy * head:.2f}"
    return (
        f'<path d="{shaft}" stroke="{edge}" stroke-width="3.8" stroke-linecap="round"/>'
        f'<path d="{shaft}" stroke="{fill}" stroke-width="2.2" stroke-linecap="round"/>'
        f'<path d="{tip(x1, y1, 1)}{tip(x0, y0, -1)}" fill="{fill}" stroke="{edge}" stroke-width="1.1" stroke-linejoin="round"/>'
    )


def chart_frame() -> str:
    return (
        f'<rect x="3" y="4" width="26" height="24" rx="2.5" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.4"/>'
        '<path d="M6.5 10.5H25.5M6.5 16H25.5M6.5 21.5H25.5" stroke="#dde3ea" stroke-width="1"/>'
        '<path d="M12.5 7V25M19 7V25" stroke="#dde3ea" stroke-width="1"/>'
    )


def curve(path: str, color: str, width: float = 2.4) -> str:
    return f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def cabinet(x0: float = 7, y0: float = 3, x1: float = 25, y1: float = 29) -> str:
    """A wooden speaker box with a woofer and a port."""
    fill, light, edge = WOOD
    cx, w = (x0 + x1) / 2, x1 - x0
    r, cy = w * 0.36, y0 + (y1 - y0) * 0.38
    return (
        f'<rect x="{x0}" y="{y0}" width="{w}" height="{y1 - y0}" rx="2.5" fill="{fill}" stroke="{edge}" stroke-width="1.4"/>'
        f'<path d="M{x0 + 2} {y0 + 1.8}H{x1 - 2}" stroke="{light}" stroke-width="1.1" stroke-linecap="round" opacity="0.9"/>'
        f'<circle cx="{cx}" cy="{cy:.2f}" r="{r:.2f}" fill="{SLATE[1]}" stroke="#2b3138" stroke-width="1.6"/>'
        f'<circle cx="{cx}" cy="{cy:.2f}" r="{r * 0.38:.2f}" fill="{SLATE[2]}"/>'
        f'<ellipse cx="{cx}" cy="{y1 - 4.5}" rx="{w * 0.22:.2f}" ry="1.8" fill="#4a3018" stroke="{edge}" stroke-width="1"/>'
    )


def driver_cone(cx: float = 16, cy: float = 16, r: float = 12.5) -> str:
    """A loudspeaker driver seen from the front: basket, surround, cone and dust cap."""
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{SLATE[0]}" stroke="#2b3138" stroke-width="1.4"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.78:.2f}" fill="#3a414b" stroke="#2b3138" stroke-width="1"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.62:.2f}" fill="{SLATE[1]}"/>'
        f'<path d="M{cx - r * 0.42:.2f} {cy - r * 0.2:.2f}A{r * 0.48:.2f} {r * 0.48:.2f} 0 0 1 {cx - r * 0.1:.2f} {cy - r * 0.46:.2f}" '
        f'fill="none" stroke="#d3dbe5" stroke-width="1.1" stroke-linecap="round"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.24:.2f}" fill="{SLATE[2]}"/>'
    )


def outlined(path: str, color: tuple[str, str, str], width: float = 2.4) -> str:
    """A line drawn in a color with its darker outline, like the other icons' shapes."""
    fill, _light, edge = color
    return (
        f'<path d="{path}" fill="none" stroke="{edge}" stroke-width="{width + 2:.1f}" stroke-linecap="round" '
        f'stroke-linejoin="round"/>'
        f'<path d="{path}" fill="none" stroke="{fill}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def speaker_symbol(x: float = 6, y: float = 16, size: float = 1.0) -> str:
    """A loudspeaker as drawn on a schematic: magnet and cone, seen from the side."""
    fill, light, edge = BLUE
    s = size
    magnet = f"M{x} {y - 4 * s}H{x + 4.5 * s}V{y + 4 * s}H{x}Z"
    cone = f"M{x + 4.5 * s} {y - 4 * s}L{x + 15 * s} {y - 11 * s}V{y + 11 * s}L{x + 4.5 * s} {y + 4 * s}Z"
    return (
        f'<path d="{cone}" fill="{light}" stroke="{edge}" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="{magnet}" fill="{SLATE[0]}" stroke="#2b3138" stroke-width="1.4" stroke-linejoin="round"/>'
    )


CROSSOVER_CURVES = (curve("M6.5 10.5H12C16.5 10.5 19 17 25.5 25", BLUE[0]),
                    curve("M6.5 25C13 17 15.5 10.5 20 10.5H25.5", ORANGE[0]))


def shelf_of_drivers() -> str:
    """Two drivers standing on a wooden shelf: the driver library."""
    fill, light, edge = WOOD
    return (
        driver_cone(9.5, 15, 7) + driver_cone(23, 15, 7)
        + f'<rect x="2" y="23.5" width="28" height="4.5" rx="1.2" fill="{fill}" stroke="{edge}" stroke-width="1.3"/>'
        + f'<path d="M4 25H28" stroke="{light}" stroke-width="1" stroke-linecap="round" opacity="0.9"/>'
    )


def light_bulb() -> str:
    fill, light, edge = YELLOW
    rays = "M4.5 6L7 7.8M27.5 6L25 7.8M3 13.5H6M29 13.5H26"
    return (
        f'<path d="{rays}" stroke="{fill}" stroke-width="1.9" stroke-linecap="round"/>'
        f'<path d="M16 3.5A8.5 8.5 0 0 0 11 18.9V21.5H21V18.9A8.5 8.5 0 0 0 16 3.5Z" fill="{fill}" '
        f'stroke="{edge}" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="M12.2 10.5A4.5 4.5 0 0 1 15.5 7.2" fill="none" stroke="{light}" stroke-width="1.6" stroke-linecap="round"/>'
        f'<rect x="11.5" y="22.5" width="9" height="2.6" rx="1" fill="{SLATE[1]}" stroke="{SLATE[2]}" stroke-width="1"/>'
        f'<rect x="12.5" y="25.6" width="7" height="2.6" rx="1" fill="{SLATE[1]}" stroke="{SLATE[2]}" stroke-width="1"/>'
    )


def tiles() -> str:
    def tile(x: float, y: float, color: tuple[str, str, str], light: bool = False) -> str:
        fill = color[1] if light else color[0]
        return f'<rect x="{x}" y="{y}" width="12" height="11" rx="2" fill="{fill}" stroke="{color[2]}" stroke-width="1.3"/>'

    return tile(3, 4, BLUE) + tile(17, 4, BLUE, light=True) + tile(3, 17, BLUE, light=True) + tile(17, 17, ORANGE)


def circle_icon(color: tuple[str, str, str], inner: str) -> str:
    fill, _light, edge = color
    return f'<circle cx="16" cy="16" r="12.5" fill="{fill}" stroke="{edge}" stroke-width="1.4"/>{inner}'


def sun() -> str:
    fill, light, edge = YELLOW
    rays = "".join(
        f'<path d="M{16 + 9.5 * c:.2f} {16 + 9.5 * s:.2f}L{16 + 13 * c:.2f} {16 + 13 * s:.2f}" '
        f'stroke="{fill}" stroke-width="2.6" stroke-linecap="round"/>'
        for c, s in ((1, 0), (0.7071, 0.7071), (0, 1), (-0.7071, 0.7071), (-1, 0), (-0.7071, -0.7071), (0, -1), (0.7071, -0.7071))
    )
    return rays + f'<circle cx="16" cy="16" r="6.5" fill="{fill}" stroke="{edge}" stroke-width="1.4"/>' + (
        f'<path d="M12.8 14.2A4 4 0 0 1 16.2 11.6" fill="none" stroke="{light}" stroke-width="1.4" stroke-linecap="round"/>'
    )


def moon() -> str:
    return (
        '<path d="M19 4A12 12 0 1 0 28 21A9.5 9.5 0 0 1 19 4Z" fill="#8ea2c9" stroke="#4e5f85" '
        'stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="M24.5 6L25.4 8.6L28 9.5L25.4 10.4L24.5 13L23.6 10.4L21 9.5L23.6 8.6Z" fill="{YELLOW[0]}"/>'
    )


def monitor() -> str:
    return (
        '<defs><clipPath id="screen"><rect x="5.5" y="7.5" width="21" height="12" rx="1"/></clipPath></defs>'
        f'<rect x="3" y="5" width="26" height="17" rx="2" fill="{SLATE[0]}" stroke="{SLATE[2]}" stroke-width="1.3"/>'
        '<g clip-path="url(#screen)"><rect x="5.5" y="7.5" width="21" height="12" fill="#eef2f6"/>'
        '<path d="M26.5 7.5V19.5H5.5Z" fill="#3b4453"/></g>'
        f'<path d="M13.5 22L12.5 26H19.5L18.5 22" fill="{SLATE[1]}"/>'
        f'<rect x="9" y="25.5" width="14" height="2.6" rx="1.3" fill="{SLATE[0]}" stroke="{SLATE[2]}" stroke-width="1"/>'
    )


def image() -> str:
    return (
        '<defs><clipPath id="pic"><rect x="3" y="5" width="26" height="22" rx="2.5"/></clipPath></defs>'
        '<g clip-path="url(#pic)"><rect x="3" y="5" width="26" height="22" fill="#cfe6fb"/>'
        f'<path d="M3 23L11 14L17 20L21 16L29 23V27H3Z" fill="{GREEN[0]}" stroke="{GREEN[2]}" stroke-width="1.2" stroke-linejoin="round"/></g>'
        f'<circle cx="22.5" cy="10.5" r="2.6" fill="{YELLOW[0]}" stroke="{YELLOW[2]}" stroke-width="1"/>'
        f'<rect x="3" y="5" width="26" height="22" rx="2.5" fill="none" stroke="{PAPER_EDGE}" stroke-width="1.4"/>'
    )


ICONS = {
    "new": svg(document(), badge(GREEN, "plus")),
    "open": svg(folder_open()),
    "save": svg(floppy()),
    "save_as": svg(place(floppy(), 0, 0, 0.82), pencil(18, 29.5, 15)),
    "undo": svg(curved_arrow(BLUE)),
    "redo": svg(f'<g transform="matrix(-1 0 0 1 32 0)">{curved_arrow(BLUE)}</g>'),
    "import": svg(document(12, 28, lines=True), arrow(2.5, 21, 18, GREEN)),
    "export": svg(document(4, 20, lines=True), arrow(12, 30, 18, BLUE)),
    "delete": svg(
        f'<path d="M8 10H24L22.4 26.8A2 2 0 0 1 20.4 28.6H11.6A2 2 0 0 1 9.6 26.8Z" fill="{SLATE[1]}" '
        f'stroke="{SLATE[2]}" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="M13 14V25M16 14V25M19 14V25" stroke="{SLATE[0]}" stroke-width="1.4" stroke-linecap="round"/>'
        f'<path d="M12.5 6.5V5A1.2 1.2 0 0 1 13.7 3.8H18.3A1.2 1.2 0 0 1 19.5 5V6.5" fill="none" stroke="{RED[2]}" stroke-width="1.4"/>'
        f'<rect x="5.5" y="6.5" width="21" height="4" rx="1.2" fill="{RED[0]}" stroke="{RED[2]}" stroke-width="1.3"/>'
    ),
    "rename": svg(
        f'<rect x="2.5" y="10" width="21" height="12" rx="2" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.4"/>'
        f'<path d="M6 16H13" stroke="{BLUE[0]}" stroke-width="2.4" stroke-linecap="round"/>'
        f'<path d="M16 12.8V19.2" stroke="{SLATE[2]}" stroke-width="1.4" stroke-linecap="round"/>',
        pencil(19, 25, 15),
    ),
    "color": svg(
        '<path d="M16 3.5C8.5 3.5 3 9 3 15.5S8 28 14 28C16.2 28 17 26.7 17 25.2C17 23.4 15.5 23 15.5 21.5'
        'C15.5 20.1 16.6 19 18 19H22C26 19 29 16.2 29 12.2C29 7.8 23.5 3.5 16 3.5Z" fill="#f3e3c3" '
        'stroke="#a8823f" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<circle cx="9" cy="15.5" r="2.5" fill="{RED[0]}"/><circle cx="11.5" cy="9.5" r="2.5" fill="{YELLOW[0]}"/>'
        f'<circle cx="18" cy="8" r="2.5" fill="{GREEN[0]}"/><circle cx="23.8" cy="11.8" r="2.5" fill="{BLUE[0]}"/>'
    ),
    "difference": svg(
        curve("M3 21C7 12 10 11 14 16S21 19 25 9", BLUE[0], 2.8),
        curve("M3 11C7 17 10 18 14 15S21 8 25 13", ORANGE[0], 2.8),
        badge(PURPLE, "minus", 24, 24, 6.5),
    ),
    "show_results": svg(
        f'<rect x="4" y="4" width="24" height="24" rx="3" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.4"/>',
        *(
            f'<rect x="8" y="{y - 2}" width="4.5" height="4" rx="1" fill="{c}"/>'
            f'<path d="M15.5 {y}H24" stroke="{PAPER_LINE}" stroke-width="2" stroke-linecap="round"/>'
            for y, c in ((10, BLUE[0]), (16, ORANGE[0]), (22, GREEN[0]))
        ),
    ),
    "workflow": svg(document(5, 21, lines=True), badge(GREEN, "check", 22.5, 22.5, 7)),
    "project": svg(folder_closed(BLUE), f'<rect x="9" y="17.5" width="14" height="5" rx="1.2" fill="{PAPER}"/>'),
    "chart": svg(
        chart_frame(),
        curve("M6.5 22C9 13 11 11 14 11H19C22 11 23.5 13 25.5 16", BLUE[0]),
        curve("M6.5 25C10 25 12.5 23 14.5 19S19.5 11 25.5 10", ORANGE[0]),
    ),
    "phase": svg(chart_frame(), curve("M6.5 23C9 23 10 22 11 18S12.5 8.5 13.5 8.5S15 14 16 18S19 23 21 23S24 22.5 25.5 17", GREEN[0])),
    "list": svg(
        '<rect x="3" y="5" width="26" height="22" rx="2.5" fill="#2f3642" stroke="#1d2129" stroke-width="1.4"/>'
        f'<path d="M3.7 10H28.3" stroke="{SLATE[0]}" stroke-width="1.2"/>'
        f'<circle cx="7" cy="7.6" r="1" fill="{RED[1]}"/><circle cx="10" cy="7.6" r="1" fill="{YELLOW[1]}"/>'
        f'<circle cx="13" cy="7.6" r="1" fill="{GREEN[1]}"/>'
        f'<path d="M7 14.5H10M13 14.5H24" stroke="{GREEN[1]}" stroke-width="1.8" stroke-linecap="round"/>'
        '<path d="M7 19H25M7 23.5H17" stroke="#c8cdd5" stroke-width="1.8" stroke-linecap="round"/>'
        f'<circle cx="21" cy="23.5" r="1.6" fill="{ORANGE[0]}"/>'
    ),
    "layout": svg(tiles()),
    "save_layout": svg(place(tiles(), 0, 0, 0.8), place(floppy(), 15, 15, 0.52)),
    "reset": svg(circular_arrow(ORANGE)),
    "system_theme": svg(monitor()),
    "light_theme": svg(sun()),
    "dark_theme": svg(moon()),
    "about": svg(circle_icon(BLUE, '<circle cx="16" cy="10" r="2" fill="#ffffff"/>'
                                   '<rect x="14.4" y="13.5" width="3.2" height="10" rx="1.4" fill="#ffffff"/>')),
    "help": svg(circle_icon(BLUE, '<path d="M12.2 12.5A3.9 3.9 0 1 1 17.6 16C16.5 16.6 16 17.3 16 18.6V19.5" fill="none" '
                                  'stroke="#ffffff" stroke-width="2.6" stroke-linecap="round"/>'
                                  '<circle cx="16" cy="23.5" r="1.7" fill="#ffffff"/>')),
    "exit": svg(circle_icon(RED, '<path d="M11.4 11.6A6.4 6.4 0 1 0 20.6 11.6" fill="none" stroke="#ffffff" '
                                 'stroke-width="2.5" stroke-linecap="round"/>'
                                 '<path d="M16 8.5V16" stroke="#ffffff" stroke-width="2.5" stroke-linecap="round"/>')),
    "fit": svg(
        f'<path d="M4 11V6A2 2 0 0 1 6 4H11M21 4H26A2 2 0 0 1 28 6V11M28 21V26A2 2 0 0 1 26 28H21M11 28H6A2 2 0 0 1 4 26V21" '
        f'fill="none" stroke="{BLUE[0]}" stroke-width="2.8" stroke-linecap="round"/>',
        curve("M9 20.5C11.5 14 13.5 12.5 16 14.5S20 16 23 10.5", ORANGE[0], 2.6),
    ),
    "image": svg(image()),
    "enclosure": svg(cabinet()),
    "new_design": svg(cabinet(4, 2, 21, 27), badge(GREEN, "plus", 23.5, 23.5, 6.5)),
    "duplicate": svg(cabinet(12, 2, 28, 24), cabinet(4, 8, 20, 30)),
    "suggest": svg(light_bulb()),
    "library": svg(shelf_of_drivers()),
    "library_add": svg(place(shelf_of_drivers(), 0, 0, 0.8), badge(GREEN, "plus", 24, 24, 6.5)),
    "driver_check": svg(chart_frame(), curve("M6.5 24C9 16 11 12.5 14 12.5H25.5", BLUE[0]),
                        curve("M6.5 22C9.5 15 12 13.5 15 14H25.5", ORANGE[0], 2), badge(GREEN, "check", 23.5, 23.5, 6.5)),
    "import_driver": svg(driver_cone(19.5, 16, 11), arrow(1.5, 17, 16, GREEN, shaft=4.5, head=12)),
    "to_curves": svg(cabinet(2, 4, 16, 28), arrow(14, 30.5, 16, BLUE, shaft=4.5, head=12)),
    "box_response": svg(chart_frame(), curve("M6.5 25C9 25 11 22.5 13 17S17 10.5 25.5 10.5", GREEN[0])),
    "crossover": svg(chart_frame(), *CROSSOVER_CURVES),
    "new_crossover": svg(chart_frame(), *CROSSOVER_CURVES, badge(GREEN, "plus", 23.5, 23.5, 6.5)),
    "schematic": svg(
        document(4, 28, 3.5, 28.5),
        outlined("M7 12H10L11.5 9L13.5 15L15.5 9L17.5 15L19 12H25", SLATE, 1.6),
        outlined("M9 22H14.5M17.5 22H23M14.5 18.5V25.5M17.5 18.5V25.5", PURPLE, 1.6),
    ),
    "select": svg('<path d="M9 3.5V25L14 20L18 28.5L21.8 26.8L17.8 18.8H24.5Z" fill="#ffffff" stroke="#2b3138" '
                  'stroke-width="1.6" stroke-linejoin="round"/>'),
    "wire": svg(outlined("M5 26H16V6H27", YELLOW, 2.2), f'<circle cx="5" cy="26" r="3" fill="{YELLOW[2]}"/>',
                f'<circle cx="27" cy="6" r="3" fill="{YELLOW[2]}"/>'),
    "resistor": svg(outlined("M2.5 16H7.5L10 10L13.5 22L17 10L20.5 22L23 16H29.5", ORANGE)),
    "inductor": svg(outlined("M2.5 19H6A2.5 2.5 0 0 1 11 19A2.5 2.5 0 0 1 16 19A2.5 2.5 0 0 1 21 19"
                             "A2.5 2.5 0 0 1 26 19H29.5", BLUE)),
    "capacitor": svg(outlined("M2.5 16H13M19 16H29.5", PURPLE, 2), outlined("M13 7V25M19 7V25", PURPLE, 3)),
    "speaker": svg(speaker_symbol(7, 16)),
    "ground": svg(outlined("M16 4V15M6 15H26M10 20.5H22M14 26H18", GREEN, 2.4)),
    "amplifier": svg(f'<circle cx="16" cy="16" r="11" fill="{RED[1]}" stroke="{RED[2]}" stroke-width="1.6"/>',
                     outlined("M9.5 16C11.5 10 14 10 16 16S20.5 22 22.5 16", RED, 2.2)),
    "rotate": svg(circular_arrow(BLUE)),
    "crossover_results": svg(chart_frame(), *CROSSOVER_CURVES, curve("M6.5 8H25.5", GREEN[0], 2)),
    "axes": svg(
        chart_frame(),
        curve("M13 18C15.5 12 17.5 11 20 13.5S24 15 26 10", BLUE[1], 2),
        double_arrow(8, 7, 8, 21, BLUE),
        double_arrow(11, 24.5, 27, 24.5, ORANGE),
    ),
}

def turntable(color: tuple[str, str, str] = SLATE) -> str:
    """A round platform seen from the side and a little above, with an arrow running round it."""
    fill, light, edge = color
    a_fill, _a_light, a_edge = ORANGE
    return (
        f'<path d="M4 20V23.5C4 26 9.4 28 16 28S28 26 28 23.5V20Z" fill="{fill}" stroke="{edge}" stroke-width="1.3"/>'
        f'<ellipse cx="16" cy="20" rx="12" ry="4.5" fill="{light}" stroke="{edge}" stroke-width="1.3"/>'
        f'<path d="M8.5 9.5A9 4.2 0 0 1 23.5 9.5" fill="none" stroke="{a_edge}" stroke-width="4" stroke-linecap="round"/>'
        f'<path d="M8.5 9.5A9 4.2 0 0 1 23.5 9.5" fill="none" stroke="{a_fill}" stroke-width="2.2" stroke-linecap="round"/>'
        f'<path d="M26.6 8.4L23.8 13.4L20.6 8.6Z" fill="{a_fill}" stroke="{a_edge}" stroke-width="1.1" stroke-linejoin="round"/>'
    )


def polar_grid() -> str:
    """Rings and spokes with a heart-shaped lobe: a directivity (polar) plot."""
    lobe = []
    for i in range(73):
        t = 2 * math.pi * i / 72
        r = 10.5 * ((1 + math.cos(t)) / 2) ** 1.6 + 1.6
        lobe.append(f"{16 + r * math.sin(t):.2f} {17 - r * math.cos(t):.2f}")
    return (
        f'<circle cx="16" cy="17" r="12.5" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.4"/>'
        '<circle cx="16" cy="17" r="8.5" fill="none" stroke="#dde3ea" stroke-width="1"/>'
        '<circle cx="16" cy="17" r="4.5" fill="none" stroke="#dde3ea" stroke-width="1"/>'
        '<path d="M16 4.5V29.5M3.5 17H28.5" stroke="#dde3ea" stroke-width="1"/>'
        f'<path d="M{" L".join(lobe)}Z" fill="{BLUE[1]}" fill-opacity="0.55" stroke="{BLUE[2]}" stroke-width="1.6" '
        'stroke-linejoin="round"/>'
    )


def plug() -> str:
    """A cable plug with two pins: connect."""
    fill, light, edge = SLATE
    return (
        f'<path d="M12 6V11M20 6V11" stroke="{edge}" stroke-width="2.6" stroke-linecap="round"/>'
        f'<path d="M8.5 11H23.5V16.5A7.5 7.5 0 0 1 8.5 16.5Z" fill="{light}" stroke="{edge}" stroke-width="1.4"/>'
        f'<path d="M16 24V29" stroke="{edge}" stroke-width="3.4" stroke-linecap="round"/>'
        f'<path d="M16 24V29" stroke="{fill}" stroke-width="1.6" stroke-linecap="round"/>'
    )


SPIN_ICONS = {
    "measure": svg(circle_icon(GREEN, '<path d="M13 10.5V21.5L22 16Z" fill="#ffffff" stroke="#ffffff" '
                                      'stroke-width="1.2" stroke-linejoin="round"/>')),
    "stop": svg(circle_icon(RED, '<rect x="11" y="11" width="10" height="10" rx="1.2" fill="#ffffff"/>')),
    "connect": svg(plug()),
    "turntable": svg(turntable()),
    "home": svg(place(turntable(), 0, 0, 0.82), badge(GREEN, "check", 23.5, 23.5, 6.5)),
    "polar": svg(polar_grid()),
    "spinorama": svg(
        chart_frame(),
        curve("M6.5 11H25.5", BLUE[0]),
        curve("M6.5 14.5C12 14.5 18 15.5 25.5 17", GREEN[0]),
        curve("M6.5 18C12 18.5 18 20.5 25.5 23", ORANGE[0]),
    ),
    "process": svg(chart_frame(), curve("M6.5 22C10 22 11 12 14 12S17 19 19.5 19S23 15 25.5 15", BLUE[0]),
                   badge(GREEN, "check", 23.5, 23.5, 6)),
}
ICONS.update(SPIN_ICONS)


def write_icons() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in ICONS.items():
        (OUT / f"{name}.svg").write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {len(ICONS)} icons to {OUT}")


def write_preview(path: Path) -> None:
    """All icons at 16, 24 and 32 pixels on the dark and light panel colors."""
    from PySide6.QtCore import QByteArray, QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    app = QGuiApplication.instance() or QGuiApplication([])  # noqa: F841 (needed for painting)
    names = list(ICONS)
    sizes = (16, 24, 32)
    cell_w, cell_h, label_h = 120, 56, 14
    columns = 8
    rows = (len(names) + columns - 1) // columns
    backgrounds = (("#3b4453", "#f5f5f5"), ("#fbfbfc", "#1b1b1f"))
    image = QImage(columns * cell_w, rows * cell_h * len(backgrounds), QImage.Format.Format_ARGB32)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    font = QFont("Segoe UI", 8)
    painter.setFont(font)
    for b, (bg, fg) in enumerate(backgrounds):
        painter.fillRect(0, b * rows * cell_h, image.width(), rows * cell_h, QColor(bg))
        for i, name in enumerate(names):
            x = (i % columns) * cell_w + 6
            y = b * rows * cell_h + (i // columns) * cell_h + 4
            renderer = QSvgRenderer(QByteArray(ICONS[name].encode("utf-8")))
            offset = 0
            for size in sizes:
                renderer.render(painter, QRectF(x + offset, y + (32 - size), size, size))
                offset += size + 6
            painter.setPen(QColor(fg))
            painter.drawText(QRectF(x, y + 34, cell_w - 8, label_h), Qt.AlignmentFlag.AlignLeft, name)
    painter.end()
    image.save(str(path))
    print("preview saved to", path)


if __name__ == "__main__":
    write_icons()
    if "--preview" in sys.argv:
        write_preview(Path(sys.argv[sys.argv.index("--preview") + 1]))
