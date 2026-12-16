"""Line drawings of the monochrome symbols, for systems without the Windows icon font.

Windows 11 has Segoe Fluent Icons (Windows 10 has Segoe MDL2 Assets), and icons.py draws
the symbols from it. macOS and Linux have neither and the font may not be copied to them,
so there each symbol is drawn here instead: simple strokes on a 16 by 16 grid, in the
same thin outline style, scaled to the size asked for. Same names as icons.GLYPHS.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

# Commands, all in grid units (0 to 16):
#   ("p", x1, y1, x2, y2, ...)  open line through the points
#   ("z", x1, y1, x2, y2, ...)  closed outline through the points
#   ("r", x, y, w, h)           rectangle outline
#   ("e", cx, cy, r)            circle outline
#   ("d", cx, cy, r)            filled dot
#   ("a", x, y, w, h, start, span)  arc in the box, angles in degrees (counter-clockwise)
#   ("moon",)                   crescent outline
Shape = tuple

_TRAY = ("p", 2, 10, 2, 14, 14, 14, 14, 10)
_FLOPPY = (("z", 2, 2, 11.5, 2, 14, 4.5, 14, 14, 2, 14), ("r", 5, 2, 5.5, 3.5), ("r", 4.5, 9, 7, 5))
_LAYOUT = (("r", 2, 2, 12, 12), ("p", 2, 6, 14, 6))
_CHEVRON_DOWN = (("p", 3, 6, 8, 11, 13, 6),)

SHAPES: dict[str, tuple[Shape, ...]] = {
    "new": (("z", 3.5, 1.5, 9.5, 1.5, 12.5, 4.5, 12.5, 14.5, 3.5, 14.5), ("p", 9.5, 1.5, 9.5, 4.5, 12.5, 4.5)),
    "open": (("z", 1.5, 3.5, 6, 3.5, 7.5, 5.5, 14.5, 5.5, 14.5, 13.5, 1.5, 13.5),),
    "save": _FLOPPY,
    "save_as": (*_FLOPPY[:2], ("p", 4.5, 14, 4.5, 9, 9, 9), ("p", 9, 15, 9, 13, 14.5, 7.5, 16, 9, 10.5, 14.5, 9, 15)),
    "undo": (("p", 5.5, 2.5, 2.5, 5.5, 5.5, 8.5), ("p", 2.5, 5.5, 10, 5.5), ("a", 6, 5.5, 8, 8, 90, -180),
             ("p", 10, 13.5, 5, 13.5)),
    "redo": (("p", 10.5, 2.5, 13.5, 5.5, 10.5, 8.5), ("p", 13.5, 5.5, 6, 5.5), ("a", 2, 5.5, 8, 8, 90, 180),
             ("p", 6, 13.5, 11, 13.5)),
    "import": (("p", 8, 1.5, 8, 10.5), ("p", 4.5, 7, 8, 10.5, 11.5, 7), _TRAY),
    "export": (("p", 8, 10.5, 8, 1.5), ("p", 4.5, 5, 8, 1.5, 11.5, 5), _TRAY),
    "delete": (("p", 2, 4, 14, 4), ("p", 6, 4, 6, 2, 10, 2, 10, 4), ("p", 3.5, 4, 4.5, 14.5, 11.5, 14.5, 12.5, 4),
               ("p", 6.5, 7, 6.5, 12), ("p", 9.5, 7, 9.5, 12)),
    "rename": (("z", 2.5, 13.5, 2.5, 10.5, 10.5, 2.5, 13.5, 5.5, 5.5, 13.5), ("p", 9, 4, 12, 7)),
    "color": (("e", 8, 8, 6.5), ("d", 5.5, 6, 1), ("d", 9, 4.5, 1), ("d", 11.5, 7.5, 1), ("d", 6, 10.5, 1)),
    "difference": (("e", 6, 8, 4.5), ("e", 10, 8, 4.5)),
    "panels": (("r", 2, 2, 12, 12), ("p", 6, 2, 6, 14)),
    "layout": (*_LAYOUT, ("p", 8, 6, 8, 14)),
    "save_layout": (*_LAYOUT, ("p", 6, 6, 6, 14), ("p", 8.5, 11, 10, 12.5, 12.5, 9)),
    "reset": (("a", 2.5, 2.5, 11, 11, 60, 290), ("p", 11, 1.5, 11, 4.5, 14, 4.5)),
    "system_theme": (("r", 1.5, 2.5, 13, 9), ("p", 8, 11.5, 8, 13.5), ("p", 4.5, 13.5, 11.5, 13.5)),
    "light_theme": (("e", 8, 8, 3),
                    *(("p", 8 + 4.8 * math.cos(a), 8 + 4.8 * math.sin(a), 8 + 6.8 * math.cos(a), 8 + 6.8 * math.sin(a))
                      for a in (i * math.pi / 4 for i in range(8)))),
    "dark_theme": (("moon",),),
    "help": (("e", 8, 8, 6.5), ("a", 5.5, 3.8, 5, 5, 160, -250), ("p", 8, 8.8, 8, 9.8), ("d", 8, 11.8, 0.8)),
    "about": (("e", 8, 8, 6.5), ("p", 8, 7, 8, 11.5), ("d", 8, 4.8, 0.8)),
    "close": (("p", 3.5, 3.5, 12.5, 12.5), ("p", 12.5, 3.5, 3.5, 12.5)),
    "pop_out": (("p", 7, 4.5, 2, 4.5, 2, 14, 11.5, 14, 11.5, 9), ("p", 9, 2, 14, 2, 14, 7), ("p", 14, 2, 7.5, 8.5)),
    "fit": (("p", 2, 6, 2, 2, 6, 2), ("p", 10, 2, 14, 2, 14, 6), ("p", 14, 10, 14, 14, 10, 14),
            ("p", 6, 14, 2, 14, 2, 10)),
    "chart": (("p", 2, 2, 2, 14, 14, 14), ("p", 4.5, 11, 7, 7, 10, 9, 13.5, 4)),
    "phase": (("p", *[c for i in range(13) for c in (2 + i, 8 - 4.5 * math.sin(i / 12 * 2 * math.pi))]),),
    "show_results": (("r", 2, 2, 12, 12), ("p", 5, 8, 7, 10, 11, 6)),
    "list": (("d", 3, 4, 1), ("p", 6, 4, 14, 4), ("d", 3, 8, 1), ("p", 6, 8, 14, 8), ("d", 3, 12, 1),
             ("p", 6, 12, 14, 12)),
    "project": (("r", 1.5, 5, 13, 9), ("p", 6, 5, 6, 3, 10, 3, 10, 5), ("p", 1.5, 9, 14.5, 9)),
    "exit": (("p", 9, 2, 3, 2, 3, 14, 9, 14), ("p", 6.5, 8, 14, 8), ("p", 11, 5, 14, 8, 11, 11)),
    "collapse": (("p", 3, 10, 8, 5, 13, 10),),
    "expand": _CHEVRON_DOWN,
    "chevron_down": _CHEVRON_DOWN,
    "check": (("p", 2.5, 8.5, 6.5, 12.5, 13.5, 4),),
    "settings": (("e", 8, 8, 2.3), ("e", 8, 8, 5),
                 *(("p", 8 + 5 * math.cos(a), 8 + 5 * math.sin(a), 8 + 7 * math.cos(a), 8 + 7 * math.sin(a))
                   for a in (i * math.pi / 4 + math.pi / 8 for i in range(8)))),
}


def _points(values: tuple) -> list[QPointF]:
    return [QPointF(values[i], values[i + 1]) for i in range(0, len(values), 2)]


def draw(painter: QPainter, name: str, size: int, color: str) -> None:
    """Draw one symbol filling a size x size square at the painter's origin."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 16, size / 16)
    # Strokes about a fourteenth of the icon wide (a little over 1 pixel at 16 px), like the font's.
    pen = QPen(QColor(color), max(1.0, size / 14) * 16 / size)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for shape in SHAPES[name]:
        kind, values = shape[0], shape[1:]
        if kind == "p":
            painter.drawPolyline(_points(values))
        elif kind == "z":
            painter.drawPolygon(_points(values))
        elif kind == "r":
            painter.drawRect(QRectF(*values))
        elif kind == "e":
            cx, cy, r = values
            painter.drawEllipse(QPointF(cx, cy), r, r)
        elif kind == "d":
            cx, cy, r = values
            painter.save()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawEllipse(QPointF(cx, cy), r, r)
            painter.restore()
        elif kind == "a":
            x, y, w, h, start, span = values
            painter.drawArc(QRectF(x, y, w, h), round(start * 16), round(span * 16))
        elif kind == "moon":
            outer = QPainterPath()
            outer.addEllipse(QPointF(8, 8), 6, 6)
            bite = QPainterPath()
            bite.addEllipse(QPointF(11.5, 5), 5.5, 5.5)
            painter.drawPath(outer.subtracted(bite))
    painter.restore()
