"""Tests for the colored icons and the monochrome Windows symbols."""

import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QObject
from PySide6.QtGui import QAction

from spinscan import icons, theme

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_icons  # noqa: E402

COLOR_FILES = sorted(icons.COLOR_ICON_DIR.glob("*.svg"))


@pytest.mark.parametrize("name", sorted(icons.GLYPHS))
def test_every_symbol_draws(qapp, name):
    pm = icons.pixmap(name, 20, "#ffffff")
    assert not pm.isNull()
    assert not pm.toImage().isNull()


@pytest.mark.parametrize("path", COLOR_FILES, ids=lambda p: p.stem)
def test_every_color_icon_draws_with_color(qapp, path):
    image = icons.color_icon(path.stem).pixmap(32, 32).toImage()
    colors = {image.pixelColor(x, y).name() for x in range(0, image.width(), 2) for y in range(0, image.height(), 2)
              if image.pixelColor(x, y).alpha() > 200}
    assert len(colors) >= 2  # really drawn, and in more than one color


def test_icon_files_match_the_generator():
    # The SVG files are made by tools/make_icons.py; this catches edits to one without the other.
    assert {p.stem for p in COLOR_FILES} == set(make_icons.ICONS)
    for path in COLOR_FILES:
        assert path.read_text(encoding="utf-8") == make_icons.ICONS[path.stem], path.stem


def test_colored_icon_is_preferred_and_symbols_fill_gaps(qapp):
    assert icons.has_color_icon("save") and not icons.has_color_icon("close")
    assert icons.icon("save").cacheKey() == icons.color_icon("save").cacheKey()
    assert icons.icon("close").cacheKey() == icons.glyph("close").cacheKey()


def test_symbols_follow_theme_changes(qapp):
    root = QObject()
    action = QAction(root)
    icons.set_icon(action, "close")  # a monochrome symbol: drawn in the theme's text color
    assert action.property("iconName") == "close"
    try:
        theme.set_mode("light")
        icons.refresh(root)
        light_key = action.icon().cacheKey()
        theme.set_mode("dark")
        icons.refresh(root)
        assert action.icon().cacheKey() != light_key
    finally:
        theme.set_mode("system")


def test_glyph_file_for_style_sheets_has_high_resolution_copy(qapp):
    path = Path(icons.glyph_file("check", 12, "#123456"))
    assert path.exists()
    assert path.with_name(path.stem + "@2x.png").exists()
