"""Look and feel: light and dark themes, fonts and the Qt style sheet.

Design (SPEC Section 3, revised with the owner on 2026-10-22): a modern
Windows look with a dark theme in the slate blue-grey of Autodesk Fusion and a
light theme in soft greys. Text is near-white or near-black, which reads more
easily than colored text, with the Simple Home Cinema orange as the accent
color (selected tab, focus, ticked boxes, the File button). Text uses Segoe UI
Variable (part of Windows 11); ribbon icons are the app's own colored icons
(see icons.py). Light and dark either follow the Windows setting or are chosen
in the app.

Every text color is checked for contrast against its background in
tests/test_theme.py.

Custom themes: the user can change every color of the program itself (backgrounds, text,
accent, plots, status dots and plot curves) and save them under a name. A custom theme
starts from the dark or light theme and changes only what the user picks. Projects never
store a custom shade: a new curve stores its palette slot's standard color
(palette_color), and display_color draws it in the current theme's shade, custom or not.
"""

from __future__ import annotations

import json
import re
import sys

from dataclasses import dataclass, field, replace

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from spinscan import icons


@dataclass(frozen=True)
class Theme:
    name: str  # "light" or "dark"
    window: str  # behind the panels, ribbon tab row, status bar
    surface: str  # panels and the ribbon
    raised: str  # hover highlight, selected tabs
    sunken: str  # text boxes, lists
    border: str  # control outlines
    divider: str  # thin lines between areas
    text: str
    text_secondary: str
    text_disabled: str
    accent: str  # accent fills: File button, selected tab line, focus, ticked boxes
    accent_hover: str
    accent_text: str  # accent-colored text, dark or light enough to read on surfaces
    on_accent: str  # text and icons on an accent fill
    selection: str  # selected rows and switched-on toggle buttons (blue, as Fusion highlights selections)
    plot_bg: str
    plot_grid: str
    # Status colors. Always shown with a word or symbol too, never color alone.
    good: str
    warning: str
    critical: str
    # Curve colors in a fixed order, checked for color-blind separation between
    # neighbours (light and dark steps of the same eight hues).
    curve_colors: tuple[str, ...]
    overflow_color: str  # curves beyond the eighth, until the user picks a color


# Dark is a slate blue-grey after Autodesk Fusion (the owner's CAD program): its panels and
# ribbon are #3b4453 with #f5f5f5 text. Darker and lighter slates give depth; plots sit on a
# deeper slate so every curve color keeps at least 3:1 contrast.
DARK = Theme(
    name="dark",
    window="#2f3642",
    surface="#3b4453",
    raised="#485263",
    sunken="#323a47",
    border="#58637a",
    divider="#4a5363",
    text="#f5f5f5",
    text_secondary="#c5cbd3",
    text_disabled="#8790a0",
    accent="#ff8700",
    accent_hover="#ff9c33",
    accent_text="#ffa94d",
    on_accent="#2f3642",
    selection="#2a4f78",
    plot_bg="#20252d",
    plot_grid="#353d4a",
    good="#2ea043",
    warning="#f0b429",
    critical="#ff6b6b",
    curve_colors=("#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9", "#e66767"),
    overflow_color="#898781",
)

LIGHT = Theme(
    name="light",
    window="#f0f0f3",
    surface="#fbfbfc",
    raised="#e8e8ed",
    sunken="#ffffff",
    border="#d4d4da",
    divider="#e3e3e8",
    text="#1b1b1f",
    text_secondary="#5c5c66",
    text_disabled="#a3a3ab",
    accent="#e07000",
    accent_hover="#f07a00",
    accent_text="#a85200",
    on_accent="#ffffff",
    selection="#d6e8fa",
    plot_bg="#ffffff",
    plot_grid="#e3e3e8",
    good="#0ca30c",
    warning="#c98500",
    critical="#d03b3b",
    curve_colors=("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"),
    overflow_color="#898781",
)

THEMES = {"dark": DARK, "light": LIGHT}
MODES = ("system", "light", "dark")  # "system" follows the Windows (or macOS) setting
CUSTOM_PREFIX = "custom:"  # a saved custom theme's mode is "custom:" and its name

# The colors a custom theme may change (every token), in groups for the editor, with plain
# names. Curve colors are the tokens "curve_1" to "curve_8".
CURVE_NAMES = ("Blue", "Orange", "Aqua", "Yellow", "Magenta", "Green", "Violet", "Red")
EDITABLE: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("Backgrounds", (
        ("window", "Window background"),
        ("surface", "Panels and ribbon"),
        ("raised", "Under the mouse"),
        ("sunken", "Text boxes and lists"),
        ("border", "Control outlines"),
        ("divider", "Dividing lines"),
    )),
    ("Text", (
        ("text", "Main text"),
        ("text_secondary", "Secondary text"),
        ("text_disabled", "Unavailable text"),
    )),
    ("Accent and selection", (
        ("accent", "Accent"),
        ("accent_hover", "Accent under the mouse"),
        ("accent_text", "Accent text"),
        ("on_accent", "Text on the accent"),
        ("selection", "Selected rows"),
    )),
    ("Plots", (
        ("plot_bg", "Plot background"),
        ("plot_grid", "Plot grid lines"),
    )),
    ("Status dots", (
        ("good", "Good"),
        ("warning", "Warning"),
        ("critical", "Problem"),
    )),
    ("Plot curves", tuple((f"curve_{i + 1}", f"Curve {i + 1} ({n.lower()})") for i, n in enumerate(CURVE_NAMES))
     + (("overflow_color", "Curves after the eighth"),)),
)
EDITABLE_TOKENS = tuple(token for _, rows in EDITABLE for token, _ in rows)
TOKEN_LABELS = {token: label for _, rows in EDITABLE for token, label in rows}
_HEX = re.compile(r"^#[0-9a-f]{6}$")


@dataclass
class CustomTheme:
    """A saved custom theme: the theme it starts from and the colors changed from it."""

    base: str = "dark"  # "dark" or "light"
    colors: dict[str, str] = field(default_factory=dict)

    def build(self) -> Theme:
        base = THEMES.get(self.base, DARK)
        changed = {k: v.lower() for k, v in self.colors.items()
                   if k in EDITABLE_TOKENS and _HEX.match(v.lower())}
        curves = list(base.curve_colors)
        for i in range(len(curves)):
            curves[i] = changed.pop(f"curve_{i + 1}", curves[i])
        return replace(base, curve_colors=tuple(curves), **changed)


def token_value(t: Theme, token: str) -> str:
    """A token's color, including the curve colors "curve_1" to "curve_8"."""
    if token.startswith("curve_"):
        return t.curve_colors[int(token.removeprefix("curve_")) - 1]
    return str(getattr(t, token))


def custom_from_theme(t: Theme, base: str) -> CustomTheme:
    """The colors of t that differ from its starting theme."""
    start = THEMES.get(base, DARK)
    colors = {k: token_value(t, k) for k in EDITABLE_TOKENS if token_value(t, k) != token_value(start, k)}
    return CustomTheme(base if base in THEMES else "dark", colors)


def themes_to_json(themes: dict[str, CustomTheme]) -> str:
    return json.dumps({name: {"base": c.base, "colors": c.colors} for name, c in themes.items()},
                      sort_keys=True)


def themes_from_json(text: object) -> dict[str, CustomTheme]:
    """Saved custom themes from the settings file. Anything unreadable is skipped, so a
    damaged settings file never stops the program from starting."""
    try:
        data = json.loads(str(text or "{}"))
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    themes = {}
    for name, entry in data.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(entry, dict):
            continue
        base = entry.get("base") if entry.get("base") in THEMES else "dark"
        raw = entry.get("colors") if isinstance(entry.get("colors"), dict) else {}
        colors = {k: str(v).lower() for k, v in raw.items()
                  if k in EDITABLE_TOKENS and isinstance(v, str) and _HEX.match(v.lower())}
        themes[name.strip()] = CustomTheme(base, colors)
    return themes


def _luminance(hex_color: str) -> float:
    """Relative luminance as defined by WCAG 2."""
    channels = [int(hex_color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    """The WCAG 2 contrast ratio between two colors, from 1 to 21."""
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def readability_problems(t: Theme) -> list[str]:
    """Plain sentences for every color pair that may be hard to read (WCAG 2: 4.5:1 for
    text, 3:1 for large text and graphics). Empty when all is well."""
    problems = []
    checks = (("text", ("window", "surface", "sunken", "raised", "selection"), 4.5),
              ("text_secondary", ("window", "surface", "sunken"), 4.5),
              ("accent_text", ("surface",), 4.5),
              ("on_accent", ("accent",), 3.0))
    for fg, backgrounds, needed in checks:
        ratios = {bg: contrast(getattr(t, fg), getattr(t, bg)) for bg in backgrounds}
        low = [TOKEN_LABELS[bg].lower() for bg, r in ratios.items() if r < needed]
        if low:
            where = low[0] if len(low) == 1 else ", ".join(low[:-1]) + " and " + low[-1]
            problems.append(f"{TOKEN_LABELS[fg]} on {where} "
                            f"({min(ratios.values()):.1f} to 1, needs {needed:g} to 1)")
    dots = [TOKEN_LABELS[k].lower() for k in ("good", "warning", "critical") if contrast(getattr(t, k), t.surface) < 2]
    if dots:
        problems.append("The " + " and ".join(dots) + " status dots are hard to see on panels")
    faint = sum(contrast(c, t.plot_bg) < 2 for c in t.curve_colors)
    if faint:
        problems.append(f"{faint} of the {len(t.curve_colors)} plot curve colors are hard to see "
                        "on the plot background")
    return problems
IS_MAC = sys.platform == "darwin"
SYSTEM_NAME = "macOS" if IS_MAC else "Windows"  # for "Follow Windows" and similar labels

# Each role lists families in order; the first one installed is used. Segoe comes with
# Windows; MAC_SYSTEM is the San Francisco system font that macOS gives every app (it is
# not listed among the installed families, so first_available treats it as there on a Mac).
MAC_SYSTEM = ".AppleSystemUIFont"
UI_FAMILIES = ("Segoe UI Variable Text", "Segoe UI", MAC_SYSTEM, "Helvetica Neue", "Arial")
DISPLAY_FAMILIES = ("Segoe UI Variable Display", "Segoe UI", MAC_SYSTEM, "Helvetica Neue", "Arial")
MONO_FAMILIES = ("Cascadia Mono", "Consolas", "SF Mono", "Menlo", "Courier New")
UI_POINT_SIZE = 10

# Windows draws a point as 96/72 pixels, macOS as one pixel, so 10 pt text would be a
# quarter smaller on a Mac. Every size in this guide is a Windows size: scale it on a Mac
# (10 pt becomes 13.3 pt, the size of macOS's own interface text).
POINT_SCALE = 96 / 72 if IS_MAC else 1.0

# Smooth (antialiased) 1 pixel plot lines. Qt draws smooth lines wider than 1 pixel very
# slowly: 20 overlaid curves took over 5 s at 2 px against 30 ms at 1 px, and the
# spec asks for plot updates under 100 ms.
PLOT_LINE_WIDTH = 1


class _Notifier(QObject):
    changed = Signal()  # the theme changed: redraw anything painted with theme colors


notifier = _Notifier()
_current: Theme = DARK
_mode = "system"
_app: QApplication | None = None
_applied = False  # the style sheet for _mode is on the app
_custom: dict[str, Theme] = {}  # saved custom themes by name
_preview: Theme | None = None  # a theme being edited, shown until the editor closes


def current() -> Theme:
    return _current


def mode() -> str:
    return _mode


def first_available(families: tuple[str, ...], mac: bool = IS_MAC) -> str:
    available = set(QFontDatabase.families())
    if mac:
        available.add(MAC_SYSTEM)
    return next((f for f in families if f in available), families[-1])


def points(size: float) -> float:
    """A font size from GUI_STYLE.md (Windows points) in this system's points."""
    return size * POINT_SCALE


def pt(size: float) -> str:
    """A font size for a style sheet, for example pt(9) is "9pt" on Windows."""
    return f"{points(size):g}pt"


def ui_font(point_size: float = UI_POINT_SIZE) -> QFont:
    font = QFont(first_available(UI_FAMILIES))
    font.setPointSizeF(points(point_size))
    return font


def mono_font(point_size: float = 9.5) -> QFont:
    font = QFont(first_available(MONO_FAMILIES))
    font.setPointSizeF(points(point_size))
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def display_color(color: str) -> str:
    """The color to draw a curve with. Palette colors follow the theme (same hue, stepped
    for the background); colors the user picked are used as they are."""
    slot = curve_slot(color)
    return _current.curve_colors[slot] if slot is not None else color


def palette_color(slot: int) -> str:
    """The color a new curve stores for a palette slot: the built-in shade of the theme in
    use (a custom theme's starting theme), so projects never hold a custom theme's shades."""
    return THEMES.get(_current.name, DARK).curve_colors[slot]


def curve_slot(color: str) -> int | None:
    """Which palette slot a stored curve color belongs to, in either theme."""
    color = color.lower()
    for t in THEMES.values():
        for i, c in enumerate(t.curve_colors):
            if c.lower() == color:
                return i
    return None


def setup(app: QApplication, start_mode: str = "system") -> None:
    """Prepare the app's look once at startup."""
    global _app, _applied
    if _app is not app:
        _app = app
        app.setStyle("Fusion")
        app.styleHints().colorSchemeChanged.connect(_on_windows_scheme_changed)
    _applied = False
    set_mode(start_mode)


def valid_mode(new_mode: str) -> bool:
    return new_mode in MODES or new_mode.removeprefix(CUSTOM_PREFIX) in _custom


def custom_name(m: str) -> str | None:
    """The custom theme's name for a mode such as "custom:Cinema", else None."""
    return m.removeprefix(CUSTOM_PREFIX) if m.startswith(CUSTOM_PREFIX) else None


def set_custom_themes(themes: dict[str, CustomTheme]) -> None:
    """Make the saved custom themes known. If the one in use changed, it is shown again; if
    it was deleted, the program goes back to the theme it started from."""
    global _custom, _applied
    old = _custom
    _custom = {name: c.build() for name, c in themes.items()}
    name = custom_name(_mode)
    if name is not None and (name not in _custom or _custom[name] != old.get(name)):
        _applied = False
        set_mode(_mode if name in _custom else old[name].name if name in old else "system")


def custom_theme_names() -> list[str]:
    return sorted(_custom, key=str.casefold)


def set_mode(new_mode: str) -> None:
    """Switch between "system", "light", "dark" and saved custom themes ("custom:" and the name)."""
    global _mode
    if not valid_mode(new_mode):
        new_mode = "system"
    if new_mode == _mode and _applied:
        return  # restyling every widget is slow, so skip it when nothing changes
    _mode = new_mode
    _set_title_bar()
    _apply()


def preview(t: Theme | None) -> None:
    """Show t while it is being edited, without saving it; None goes back to the mode's theme."""
    global _preview
    if t == _preview:
        return
    _preview = t
    _set_title_bar()
    _apply()


def _set_title_bar() -> None:
    if _app is None:
        return
    # Also makes the window title bar light or dark to match.
    shown = _preview.name if _preview is not None else _custom[n].name if (n := custom_name(_mode)) else _mode
    scheme = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}.get(shown, Qt.ColorScheme.Unknown)
    _app.styleHints().setColorScheme(scheme)


def _windows_theme() -> Theme:
    """The theme matching the Windows or macOS setting (light when the system does not say)."""
    if _app is not None and _app.styleHints().colorScheme() == Qt.ColorScheme.Dark:
        return DARK
    return LIGHT


def _on_windows_scheme_changed(_scheme: Qt.ColorScheme) -> None:
    if _mode == "system" and _windows_theme() is not _current:
        _apply()


def _apply() -> None:
    global _current, _applied
    name = custom_name(_mode)
    if _preview is not None:
        _current = _preview
    elif name is not None and name in _custom:
        _current = _custom[name]
    else:
        _current = THEMES[_mode] if _mode in THEMES else _windows_theme()
    _applied = _app is not None
    if _app is not None:
        _app.setPalette(build_palette(_current))
        _app.setFont(ui_font())
        _app.setStyleSheet(build_stylesheet(_current))
    notifier.changed.emit()


def build_palette(t: Theme) -> QPalette:
    """Colors for anything the style sheet does not cover."""
    role = QPalette.ColorRole
    colors = {
        role.Window: t.window,
        role.WindowText: t.text,
        role.Base: t.sunken,
        role.AlternateBase: t.surface,
        role.Text: t.text,
        role.Button: t.surface,
        role.ButtonText: t.text,
        role.BrightText: t.critical,
        role.Highlight: t.accent,
        role.HighlightedText: t.on_accent,
        role.ToolTipBase: t.surface,
        role.ToolTipText: t.text,
        role.PlaceholderText: t.text_disabled,
        role.Link: t.accent_text,
        role.Light: t.raised,
        role.Midlight: t.raised,
        role.Mid: t.border,
        role.Dark: t.border,
        role.Shadow: "#000000",
    }
    palette = QPalette()
    for color_role, color in colors.items():
        palette.setColor(color_role, QColor(color))
    for color_role in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, color_role, QColor(t.text_disabled))
    return palette


def build_stylesheet(t: Theme) -> str:
    check = icons.glyph_file("check", 12, t.on_accent)
    chevron = icons.glyph_file("chevron_down", 10, t.text_secondary)
    display = first_available(DISPLAY_FAMILIES)
    return f"""
QMainWindow {{ background: {t.window}; }}
QMainWindow::separator {{ background: {t.window}; width: 6px; height: 6px; }}
QMainWindow::separator:hover {{ background: {t.accent}; }}
QDialog, QMessageBox {{ background: {t.surface}; }}

/* ----- panels ----- */
QWidget[role="panel"] {{ background: {t.surface}; }}
QWidget#DockTitleBar {{ background: {t.surface}; border-bottom: 1px solid {t.divider}; }}
QLabel#DockTitle {{ font-weight: 600; color: {t.text}; }}
QToolButton#DockButton {{ background: transparent; border: none; border-radius: 4px; padding: 3px; }}
QToolButton#DockButton:hover {{ background: {t.raised}; }}
QLabel[role="heading"] {{ font-family: "{display}"; font-size: {pt(11)}; font-weight: 600; }}
QLabel[role="muted"] {{ color: {t.text_secondary}; }}
QLabel[role="subheading"] {{ color: {t.text_secondary}; font-weight: 600; padding-top: 6px; }}
QFrame#Popup {{ background: {t.surface}; border: 1px solid {t.border}; }}

/* Tabs of panels that share a space */
QTabBar::tab {{
    background: {t.window};
    color: {t.text_secondary};
    border: 1px solid {t.divider};
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 6px 14px;
    margin-right: 2px;
}}
QTabBar::tab:selected {{ background: {t.surface}; color: {t.text}; border-top: 2px solid {t.accent}; }}
QTabBar::tab:hover:!selected {{ background: {t.raised}; color: {t.text}; }}

/* ----- ribbon (one flat band, as in Fusion) ----- */
QWidget#Ribbon {{ background: {t.surface}; border-bottom: 1px solid {t.divider}; }}
QWidget#RibbonBody {{ background: transparent; border: none; }}
QTabBar#RibbonTabs::tab {{
    background: transparent;
    color: {t.text_secondary};
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    padding: 6px 12px 5px 12px;
    margin-right: 2px;
}}
QTabBar#RibbonTabs::tab:hover {{ color: {t.text}; }}
/* Not bold: Qt sizes tabs before applying the selected style, so bold text would be cut off. */
QTabBar#RibbonTabs::tab:selected {{ color: {t.text}; border-bottom: 2px solid {t.accent}; }}
QToolButton#FileButton {{
    background: {t.accent};
    color: {t.on_accent};
    font-weight: 600;
    border: none;
    border-radius: 4px;
    padding: 4px 16px;
    margin-right: 6px;
}}
QToolButton#FileButton:hover {{ background: {t.accent_hover}; }}
QToolButton#FileButton::menu-indicator {{ image: none; width: 0; }}
QLabel#RibbonGroupTitle {{ color: {t.text_secondary}; font-size: {pt(8.5)}; }}
QFrame#RibbonSeparator {{ background: {t.divider}; border: none; }}

/* ----- workflow guide (a strip under the ribbon) ----- */
QToolBar#WorkflowBar {{
    background: {t.surface};
    border: none;
    border-bottom: 1px solid {t.divider};
    padding: 3px 10px;
    spacing: 2px;
}}
QLabel#WorkflowTitle {{ color: {t.text_secondary}; font-weight: 600; padding-right: 8px; }}
QLabel#WorkflowArrow {{ color: {t.text_disabled}; padding: 0 2px; }}

/* ----- buttons ----- */
QToolButton {{
    background: transparent;
    color: {t.text};
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 3px 6px;
}}
QToolButton:hover {{ background: {t.raised}; }}
QToolButton:pressed {{ background: {t.border}; }}
QToolButton:checked {{ background: {t.selection}; }}
QToolButton:disabled {{ color: {t.text_disabled}; }}
QToolButton[ribbon="large"] {{ padding: 4px 6px; min-width: 54px; }}
QToolButton::menu-indicator {{
    image: url({chevron});
    subcontrol-origin: padding;
    subcontrol-position: right center;
    width: 8px;
    height: 8px;
    right: 4px;
}}
QToolButton[withMenu="true"] {{ padding-right: 18px; }}

QPushButton {{
    background: {t.sunken};
    color: {t.text};
    border: 1px solid {t.border};
    border-radius: 6px;
    padding: 6px 16px;
}}
QPushButton:hover {{ background: {t.raised}; }}
QPushButton:pressed {{ background: {t.border}; }}
QPushButton:disabled {{ color: {t.text_disabled}; }}
QPushButton:default {{ background: {t.accent}; color: {t.on_accent}; border-color: {t.accent}; font-weight: 600; }}
QPushButton:default:disabled {{ background: {t.raised}; color: {t.text_disabled}; border-color: {t.border}; }}

/* ----- text boxes and lists ----- */
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {t.sunken};
    color: {t.text};
    border: 1px solid {t.border};
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: {t.accent};
    selection-color: {t.on_accent};
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid {t.accent};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url({chevron}); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{
    background: {t.surface};
    border: 1px solid {t.border};
    padding: 4px;
    outline: 0;
    selection-background-color: {t.raised};
    selection-color: {t.text};
}}

QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator, QTreeView::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {t.text_disabled};
    border-radius: 4px;
    background: {t.sunken};
}}
QCheckBox::indicator:hover, QTreeView::indicator:hover {{ border-color: {t.text_secondary}; }}
QCheckBox::indicator:checked, QTreeView::indicator:checked {{
    background: {t.accent};
    border-color: {t.accent};
    image: url({check});
}}

QTreeView, QListView {{
    background: {t.sunken};
    border: 1px solid {t.border};
    border-radius: 6px;
    outline: 0;
}}
QTreeView::item {{ padding: 4px 2px; border: none; }}
QTreeView::item:hover {{ background: {t.raised}; }}
QTreeView::item:selected {{ background: {t.selection}; color: {t.text}; }}
QHeaderView::section {{
    background: {t.sunken};
    color: {t.text_secondary};
    border: none;
    border-bottom: 1px solid {t.divider};
    padding: 5px 8px;
    font-weight: 600;
}}

/* ----- menus, tooltips, status bar, scroll bars ----- */
QMenu {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.border}; padding: 4px; }}
QMenu::item {{ padding: 6px 28px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {t.raised}; }}
QMenu::item:disabled {{ color: {t.text_disabled}; }}
QMenu::separator {{ height: 1px; background: {t.divider}; margin: 4px 8px; }}
QToolTip {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.border}; padding: 6px 8px; }}
QStatusBar {{ background: {t.window}; }}
QStatusBar QLabel {{ color: {t.text_secondary}; padding: 0 8px; }}

QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle {{ background: {t.text_disabled}; border-radius: 4px; }}
QScrollBar::handle:vertical {{ min-height: 30px; margin: 0 2px; }}
QScrollBar::handle:horizontal {{ min-width: 30px; margin: 2px 0; }}
QScrollBar::handle:hover {{ background: {t.text_secondary}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
"""
