"""Icons: the app's own colored icons, plus monochrome symbols for window chrome.

Colored icons (ribbon, menus, panel toolbars) are SVG files in
resources/icons/, drawn by tools/make_icons.py in one consistent style. They
look the same in both themes.

Monochrome symbols (quick access buttons, panel title bar buttons, the
ribbon's collapse arrow, and any command without a colored icon) come from the
Segoe Fluent Icons font that is part of Windows 11 (Segoe MDL2 Assets on
Windows 10). They are drawn in the current theme's text color and redrawn
when the theme changes (see refresh). Where neither font is installed (macOS,
Linux), the same symbols are drawn as lines by glyph_shapes.py.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, QRect, QRectF, Qt
from PySide6.QtGui import QAction, QColor, QFont, QFontDatabase, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton

from spinscan import glyph_shapes

ICON_FAMILIES = ("Segoe Fluent Icons", "Segoe MDL2 Assets")
COLOR_ICON_DIR = Path(__file__).parent / "resources" / "icons"
ICON_SIZES = (16, 20, 24, 32, 48)

# Name used in the app -> character in the icon font.
GLYPHS = {
    "new": "",
    "open": "",
    "save": "",
    "save_as": "",
    "undo": "",
    "redo": "",
    "import": "",
    "export": "",
    "delete": "",
    "rename": "",
    "color": "",
    "difference": "",
    "panels": "",
    "layout": "",
    "save_layout": "",
    "reset": "",
    "system_theme": "",
    "light_theme": "",
    "dark_theme": "",
    "help": "",
    "about": "",
    "close": "",
    "pop_out": "",
    "fit": "",
    "chart": "",
    "phase": "",
    "show_results": "",
    "list": "",
    "project": "",
    "exit": "",
    "collapse": "",
    "expand": "",
    "chevron_down": "",
    "check": "",
    "settings": "",
}

_family: str | None = None
_cache: dict[tuple, QIcon] = {}


def family() -> str:
    """The icon font available on this computer, or "" when there is none (macOS, Linux)."""
    global _family
    if _family is None:
        available = set(QFontDatabase.families())
        _family = next((f for f in ICON_FAMILIES if f in available), "")
    return _family


def _device_ratio() -> float:
    screen = QGuiApplication.primaryScreen()
    return max(screen.devicePixelRatio() if screen else 1.0, 1.0)


def pixmap(name: str, size: int, color: str, ratio: float | None = None) -> QPixmap:
    """The icon drawn at size x size (device-independent pixels) in one color."""
    ratio = ratio or _device_ratio()
    pm = QPixmap(round(size * ratio), round(size * ratio))
    pm.setDevicePixelRatio(ratio)
    pm.fill(Qt.GlobalColor.transparent)
    if not family():
        painter = QPainter(pm)
        glyph_shapes.draw(painter, name, size, color)
        painter.end()
        return pm
    font = QFont(family())
    font.setPixelSize(size)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, GLYPHS[name])
    painter.end()
    return pm


def has_color_icon(name: str) -> bool:
    return (COLOR_ICON_DIR / f"{name}.svg").exists()


def color_icon(name: str) -> QIcon:
    """A colored icon from resources/icons. Qt greys it out by itself when the command is disabled."""
    key = ("color", name)
    if key not in _cache:
        renderer = QSvgRenderer(str(COLOR_ICON_DIR / f"{name}.svg"))
        ratio = _device_ratio()
        result = QIcon()
        for size in ICON_SIZES:
            pm = QPixmap(round(size * ratio), round(size * ratio))
            pm.setDevicePixelRatio(ratio)
            pm.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pm)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            renderer.render(painter, QRectF(0, 0, size, size))
            painter.end()
            result.addPixmap(pm)
        _cache[key] = result
    return _cache[key]


def glyph(name: str) -> QIcon:
    """The monochrome symbol in the current theme: text color, greyed when disabled, accent when checked."""
    from spinscan import theme  # here, not at the top: theme also uses this module

    t = theme.current()
    key = (name, t.text, t.text_disabled, t.accent_text)
    if key not in _cache:
        result = QIcon()
        for size in ICON_SIZES:
            result.addPixmap(pixmap(name, size, t.text), QIcon.Mode.Normal, QIcon.State.Off)
            result.addPixmap(pixmap(name, size, t.text_disabled), QIcon.Mode.Disabled, QIcon.State.Off)
            result.addPixmap(pixmap(name, size, t.accent_text), QIcon.Mode.Normal, QIcon.State.On)
        _cache[key] = result
    return _cache[key]


def icon(name: str) -> QIcon:
    """The colored icon if there is one, otherwise the monochrome symbol."""
    return color_icon(name) if has_color_icon(name) else glyph(name)


def set_icon(target: QAction | QAbstractButton, name: str) -> None:
    """Give an action or button an icon that follows theme changes."""
    target.setProperty("iconName", name)
    target.setIcon(icon(name))


def refresh(root: QObject) -> None:
    """Redraw every themed icon under root, after the theme changed."""
    for target in [*root.findChildren(QAction), *root.findChildren(QAbstractButton)]:
        name = target.property("iconName")
        if name:
            target.setIcon(icon(name))


def glyph_file(name: str, size: int, color: str) -> str:
    """The icon saved as a PNG (plus an @2x copy for high-resolution screens), for style sheets.

    Returns the path with forward slashes, as style sheets expect.
    """
    folder = Path(tempfile.gettempdir()) / "spinscan-icons"
    folder.mkdir(exist_ok=True)
    stem = f"{name}-{size}-{color.lstrip('#')}"
    path = folder / f"{stem}.png"
    if not path.exists():
        pixmap(name, size, color, ratio=1).save(str(path))
        pixmap(name, size, color, ratio=2).save(str(folder / f"{stem}@2x.png"))
    return path.as_posix()
