"""Tests for the light and dark themes (SPEC Section 3, revised with the owner on 2026-10-22)."""

import pytest
from PySide6.QtGui import QFontDatabase, QPalette

from spinscan import theme

THEMES = [theme.DARK, theme.LIGHT]


def luminance(hex_color: str) -> float:
    """Relative luminance as defined by WCAG 2."""
    channels = [int(hex_color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.fixture
def restore_mode(qapp):
    yield
    theme.set_mode("system")


@pytest.mark.parametrize("t", THEMES, ids=lambda t: t.name)
def test_text_is_readable_on_every_background(t):
    # WCAG: 4.5:1 for normal text; main text is held to 7:1.
    for background in (t.window, t.surface, t.sunken, t.raised, t.selection):
        assert contrast(t.text, background) >= 7, background
        assert contrast(t.text_secondary, background) >= 4.5, background
    assert contrast(t.accent_text, t.surface) >= 4.5
    assert contrast(t.on_accent, t.accent) >= 3  # bold label on the File button (large text rule)


@pytest.mark.parametrize("t", THEMES, ids=lambda t: t.name)
def test_curve_colors_stand_out_from_the_plot(t):
    # 3:1 is the guideline for graphics. Three light-theme hues (aqua, yellow, magenta) are paler
    # by design; curves are always named in the legend line and readout, so color is never alone.
    minimum = 3 if t is theme.DARK else 2
    for color in t.curve_colors + (t.overflow_color,):
        assert contrast(color, t.plot_bg) >= minimum, color


def test_both_themes_have_the_same_eight_curve_hues():
    assert len(theme.DARK.curve_colors) == len(theme.LIGHT.curve_colors) == 8


def test_brand_orange_is_the_dark_accent():
    assert theme.DARK.accent == "#ff8700"


def test_curve_colors_follow_the_theme_by_slot(restore_mode):
    theme.set_mode("dark")
    assert theme.display_color(theme.LIGHT.curve_colors[2]) == theme.DARK.curve_colors[2]
    theme.set_mode("light")
    assert theme.display_color(theme.DARK.curve_colors[2]) == theme.LIGHT.curve_colors[2]
    assert theme.display_color("#123456") == "#123456"  # a color the user picked stays as it is
    assert theme.curve_slot(theme.DARK.curve_colors[5].upper()) == 5
    assert theme.curve_slot("#123456") is None


def test_switching_mode_restyles_the_app_and_tells_listeners(qapp, restore_mode):
    seen = []

    def listener():
        seen.append(theme.current().name)

    theme.notifier.changed.connect(listener)
    try:
        theme.set_mode("light")
        assert qapp.palette().color(QPalette.ColorRole.Window).name() == theme.LIGHT.window
        theme.set_mode("dark")
        assert qapp.palette().color(QPalette.ColorRole.Window).name() == theme.DARK.window
        theme.set_mode("dark")  # no change, so no restyling
        assert seen == ["light", "dark"]
        assert theme.mode() == "dark"
    finally:
        theme.notifier.changed.disconnect(listener)


def test_follow_windows_mode_tracks_the_windows_setting(qapp, restore_mode, monkeypatch):
    theme.set_mode("system")
    monkeypatch.setattr(theme, "_windows_theme", lambda: theme.DARK)
    theme._on_windows_scheme_changed(None)
    assert theme.current() is theme.DARK
    monkeypatch.setattr(theme, "_windows_theme", lambda: theme.LIGHT)
    theme._on_windows_scheme_changed(None)
    assert theme.current() is theme.LIGHT


def test_unknown_mode_falls_back_to_following_windows(restore_mode):
    theme.set_mode("purple")
    assert theme.mode() == "system"


@pytest.mark.parametrize("t", THEMES, ids=lambda t: t.name)
def test_stylesheet_uses_theme_colors(qapp, t):
    sheet = theme.build_stylesheet(t)
    assert t.accent in sheet and t.surface in sheet
    assert "QTabBar#RibbonTabs" in sheet


def test_fonts_fall_back_to_what_is_installed(monkeypatch):
    monkeypatch.setattr(QFontDatabase, "families", staticmethod(lambda *args: ["Segoe UI", "Consolas"]))
    assert theme.first_available(theme.UI_FAMILIES) == "Segoe UI"
    assert theme.first_available(theme.MONO_FAMILIES) == "Consolas"


def test_app_uses_the_ui_font(qapp):
    assert qapp.font().family() == theme.first_available(theme.UI_FAMILIES)
