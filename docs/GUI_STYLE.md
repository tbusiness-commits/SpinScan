# GUI style guide

This guide describes the look and feel of Speaker Design Suite. It is written so that another Claude Code session can give another Windows desktop program for the same owner (Tyler, Simple Home Cinema) the same style. It gives every value needed (colors, fonts, sizes, layout, icons, plots, wording) and the reason behind each rule.

- **Source of truth:** `src/sds/theme.py`, `src/sds/icons.py`, `tools/make_icons.py`, `src/sds/ui/ribbon.py`, `src/sds/ui/panels.py`, `src/sds/ui/plots.py` and `src/sds/ui/main_window.py` in this repository. When one of them changes, change this guide too. `tests/test_gui_style_doc.py` checks that the color tables below match `theme.py` and the icon generator.
- **Pictures:** `docs/images/ui/` (main window in both themes, the View tab, the Axes pop-up, the icon sheet), `docs/images/phase3/library_dark.png` (a list and editor panel), `docs/images/listening_window/` (a busy window, the workflow pop-up). Copy them along with this guide when it goes to another project.

![The main window, dark](images/ui/main_dark.png)

![The main window, light](images/ui/main_light.png)

![A busy window: editor panel, plot with its controls, schematic, workflow strip](images/listening_window/2_directions_dark.png)

## 1. How to use this guide in another project

### Fastest route: copy the starter files (Python and PySide6)

Every file below was written for the owner's own use, so it can be copied between his projects. Copy them into the new program's package and rename the package (`sds` here).

| File | What it gives | Before using it |
|---|---|---|
| `src/sds/theme.py` | The color tokens of both themes, fonts, the Qt palette, the whole style sheet, switching between light, dark and Follow Windows, and `notifier.changed` | Nothing to change. It imports `icons`. |
| `src/sds/icons.py` and `src/sds/glyph_shapes.py` | Colored SVG icons and monochrome Windows symbols (drawn as lines where the Windows symbol font is missing), `set_icon`, `refresh`, `glyph_file` (symbols as PNG for the style sheet) | Rename the temporary folder `speaker-design-suite-icons` in `glyph_file` after the new program. |
| `tools/make_icons.py` and `src/sds/resources/icons/` | The icon generator: shared parts, palette, preview sheet | Keep the parts, the palette and the generic icons (new, open, save, undo, delete, help...). Replace this program's own icons with the new program's. |
| `src/sds/ui/ribbon.py` | `Ribbon`, `RibbonPage`, `RibbonGroup`, `RibbonButton`, the full and the compact ribbon | Nothing to change. |
| `src/sds/ui/theme_editor.py` | The Customize Colors window for custom themes | Change the sentence under its heading to say what the program keeps safe from a custom theme. |
| `src/sds/ui/panels.py` | `Panel`, `PANEL_MARGINS`, `heading`, `muted_label`, `DockTitleBar`, `LogPanel` | Delete `ProjectPanel` (it uses this program's project file) and `PlaceholderPanel` if unused. |
| `src/sds/ui/plots.py` | `FrequencyPlot`: log frequency axis, phase plot, legend and readout line, Fit, Axes, themed right-click menu, PNG and SVG export | Only for programs that plot against frequency. Keep `FrequencyPlot`, `FrequencyAxis`, `Series`, `ReferenceLine` and their helpers; delete `CurvePlot` (it uses this program's curves, smoothing and document). Needs `axis_limits.py` and four functions from `units.py`: `format_frequency`, `parse_frequency`, `format_level`, `parse_level`. |
| `src/sds/ui/axis_limits.py` | The Axes pop-up for typing a plot's range | Needs the same four `units` functions. |
| `src/sds/ui/editing.py` | Only its generic parts: `NumberSpec`, `read_spec_value`, `spec_text`, `format_number`, `parse_number`, `tool_button`, `with_unit`, `status_line`, `rich`, `unique_name`, `NUMBER_WIDTH` | Delete `DriverParamsEditor`, `fitted_vs_typed`, `undo_name` and the imports of `sds.driver` and `sds.measured`. Length fields also need `units.parse_length`. |
| `src/sds/app.py` | Startup: program and company names, the settings file, the crash handler, theme setup, a clean shutdown | Change the names. |
| `src/sds/ui/main_window.py` | Patterns to copy, not the file: `_command`, `_make_dock`, `update_dock_titles`, `_build_ribbon`, `reset_layout`, saving and loading layouts, `_on_theme_changed` | Write the new program's own window with these patterns. |
| `tests/conftest.py`, `tests/test_theme.py`, `tests/test_icons.py`, `tests/test_no_em_dashes.py` | Off-screen Qt for tests, and the checks that keep the look right (contrast, icons, no em dashes) | Keep them. |

### Other toolkits

Use the values in Sections 3 to 14 as they are. Everything there is a number, a color or a rule, not Qt code.

### The rules that matter most

1. Colors come only from the theme tokens (Section 3). No hex value is ever typed into a widget. Anything painted by hand redraws when the theme changes.
2. Light and dark themes both exist; the program follows the Windows setting unless the user fixes one.
3. Orange is the accent: things to act on, focus and ticked boxes. Blue is the selection. Text is near-white or near-black, never colored.
4. A ribbon instead of a menu bar. Every command is one `QAction`, used wherever the command appears.
5. All work lives in dockable panels; the user can rearrange them and save layouts.
6. Color never carries meaning alone: a status has a dot and a word, a mark has a shape, a curve has a name.
7. Plain language, and never an em dash.
8. Plot lines are 1 pixel wide.

## 2. The look in one paragraph

A modern Windows 11 program. The dark theme is the slate blue-grey of Autodesk Fusion (the owner's CAD program), the light theme soft greys. Surfaces are flat, separated by thin dividers, with corners rounded 4 to 6 px; no gradients, no shadows. Text is near-white or near-black. Simple Home Cinema orange marks what you act on: the File button, the selected tab's line, focus outlines, ticked boxes, the default button. Selections are blue, as in Fusion. Commands live in a ribbon at the top; the work lives in dockable panels with tabs on top; plots sit on a deeper background so that every curve stands out. Icons are small colorful objects drawn by the program's own generator; window chrome uses plain Windows symbols.

## 3. Colors

### Theme tokens

| Token | Used for | Dark | Light |
|---|---|---|---|
| `window` | Behind the panels: dock separators, inactive tabs, the status bar, the main window | `#2f3642` | `#f0f0f3` |
| `surface` | Panels, the ribbon, menus, pop-ups, dialogs, tooltips | `#3b4453` | `#fbfbfc` |
| `raised` | Hover highlight, hovered menu items | `#485263` | `#e8e8ed` |
| `sunken` | Text boxes, lists, push buttons, check box squares | `#323a47` | `#ffffff` |
| `border` | Outlines of controls, pop-ups and menus; a pressed button | `#58637a` | `#d4d4da` |
| `divider` | Thin lines between areas: under the ribbon, under dock title bars, between ribbon groups, under list headers | `#4a5363` | `#e3e3e8` |
| `text` | Main text | `#f5f5f5` | `#1b1b1f` |
| `text_secondary` | Muted notes, list headers, ribbon group titles, inactive tabs, axis numbers | `#c5cbd3` | `#5c5c66` |
| `text_disabled` | Disabled text, placeholders, scroll bar handles, check box outlines | `#8790a0` | `#a3a3ab` |
| `accent` | Accent fills: the File button, the selected tab's line, focus outlines, ticked boxes, the default button, a hovered dock separator | `#ff8700` | `#e07000` |
| `accent_hover` | The File button and other accent fills under the mouse | `#ff9c33` | `#f07a00` |
| `accent_text` | Orange text and links, the symbol of a switched-on monochrome button | `#ffa94d` | `#a85200` |
| `on_accent` | Text and the tick on an accent fill | `#2f3642` | `#ffffff` |
| `selection` | Selected list rows, switched-on tool buttons | `#2a4f78` | `#d6e8fa` |
| `plot_bg` | The plot area | `#20252d` | `#ffffff` |
| `plot_grid` | Plot grid and axis lines | `#353d4a` | `#e3e3e8` |
| `good` | Status: done, no problem | `#2ea043` | `#0ca30c` |
| `warning` | Status: check this, partly done | `#f0b429` | `#c98500` |
| `critical` | Status: an error, a refused value | `#ff6b6b` | `#d03b3b` |
| `overflow_color` | Curves beyond the eighth, until the user picks a color | `#898781` | `#898781` |

The dark accent `#ff8700` is the Simple Home Cinema brand orange. In the light theme a deeper orange is used for fills and a darker one for orange text, so both read on white.

### Curve colors

Eight hues in a fixed order, each with a dark-theme and a light-theme shade:

| Slot | Hue | Dark | Light |
|---|---|---|---|
| 1 | Blue | `#3987e5` | `#2a78d6` |
| 2 | Orange | `#d95926` | `#eb6834` |
| 3 | Aqua | `#199e70` | `#1baf7a` |
| 4 | Yellow | `#c98500` | `#eda100` |
| 5 | Magenta | `#d55181` | `#e87ba4` |
| 6 | Green | `#008300` | `#008300` |
| 7 | Violet | `#9085e9` | `#6250d6` |
| 8 | Red | `#e66767` | `#e34948` |

- New curves take the next slot in this order; the order is never shuffled. Neighbors in the list were checked for color-blind separation.
- A curve stores its palette color and is drawn with the current theme's shade of the same slot (`theme.display_color`), so it keeps its hue when the theme changes. A color the user picked is drawn as it is.
- A ninth curve gets `overflow_color` until the user picks a color.

### Contrast (checked by `tests/test_theme.py`)

- `text` at least 7:1 against `window`, `surface`, `sunken`, `raised` and `selection`; `text_secondary` at least 4.5:1 against the same five.
- `accent_text` at least 4.5:1 against `surface`; `on_accent` at least 3:1 against `accent` (it is used bold, the large-text rule).
- Curve colors at least 3:1 against `plot_bg` in the dark theme, at least 2:1 in the light theme (three light hues are paler by design; curves are always named, so color is never alone).
- A new token or a new pairing gets a contrast test before it is used.

## 4. Fonts

All fonts come with Windows 11 or macOS; none are bundled. Each role lists families in order; the first one installed is used (`theme.first_available`). On a Mac the Segoe fonts are missing, so the San Francisco system font (`.AppleSystemUIFont`, which Qt can use although it is not listed as installed) is used, then Helvetica Neue.

| Role | Families | Size | Weight and color |
|---|---|---|---|
| All UI text | Segoe UI Variable Text, Segoe UI, .AppleSystemUIFont, Helvetica Neue, Arial | 10 pt | Normal, `text` |
| Headings inside panels (`role="heading"`) | Segoe UI Variable Display, Segoe UI, .AppleSystemUIFont, Helvetica Neue, Arial | 11 pt | 600 |
| Sub-headings (`role="subheading"`) | UI font | 10 pt | 600, `text_secondary`, 6 px above |
| Muted notes (`role="muted"`) | UI font | 10 pt | Normal, `text_secondary`, wrapped |
| Dock titles, list headers, the File button, the default button | UI font | 10 pt | 600 |
| Ribbon group titles | UI font | 8.5 pt | Normal, `text_secondary` |
| Plot tick numbers and axis titles | UI font | 9 pt | Normal, `text_secondary` |
| The Log and any code or raw text | Cascadia Mono, Consolas, SF Mono, Menlo, Courier New | 9.5 pt | Normal |

Sizes are Windows points. macOS draws a point as one pixel where Windows draws 96/72 pixels, so on a Mac every size is multiplied by 96/72 (10 pt becomes 13.3 pt, the size of macOS's own interface text). Code never writes a size in points directly: fonts come from `theme.ui_font(size)` and style sheets use `theme.pt(size)`.

The selected ribbon tab is not bold: Qt sizes tabs before it applies the selected style, so bold text would be cut off.

## 5. The main window

From top to bottom: the ribbon (Section 6), an optional guide strip, the dock areas, the status bar.

- **No central widget.** It is created and hidden; every view is a `QDockWidget`. Dock options: `AnimatedDocks | AllowNestedDocks | AllowTabbedDocks`. Tabs of docks that share a space sit on top (`setTabPosition(AllDockWidgetAreas, North)`).
- **Default layout** (what Reset Layout gives):
  - left: one column, 420 px wide, with the lists and editors as tabs (here Curves, Project, Enclosure, Driver Library, Crossover);
  - right: the plots as tabs (Frequency Response, Impedance, Enclosure Results, Driver Check, Crossover Results), split vertically with a second view below (Crossover Schematic), half and half;
  - bottom: the Log, full width, 130 px tall.
  - Split first, then tabify: `splitDockWidget` on a dock that is already in a tab group puts the new dock into that group.
- **Size and memory:** 1400 x 860 the first time. Position, size and dock layout are saved on close and restored on start (`saveState(LAYOUT_VERSION)`). View > Layouts has Save Layout As, Load Layout, Delete Layout and Reset Layout. Bump `LAYOUT_VERSION` whenever a dock or toolbar is added, removed or renamed, so an old saved layout is ignored instead of restored wrongly.
- **Dock separators:** 6 px, in `window`, `accent` under the mouse.
- **Status bar:** `window` background, `text_secondary` text with 8 px side padding; it shows the open file's path, or "Not saved yet".
- **Window title:** "Project name[*] - Program name". Qt shows `[*]` as the unsaved-changes mark.
- **Guide strip** (optional, for a program with a step-by-step workflow): a `QToolBar` under the ribbon, not movable or floatable, `surface` with a 1 px `divider` line below, padding 3 x 10. A "Workflow" title (600, `text_secondary`), then one text-beside-icon button per step with a 16 px status mark (Section 13), steps separated by a "›" in `text_disabled`. Clicking a step opens a pop-up (Section 10). It can be hidden from View > Panels.

### Dock title bar (`DockTitleBar`)

- The panel's name on the left (600 weight), and two 12 px monochrome buttons on the right: pop out (float as its own window, or put back) and close. Tooltips: "Float as its own window, or put back", "Close (reopen from View > Panels)".
- Margins 10, 3, 4, 3 (left, top, right, bottom); `surface` with a 1 px `divider` line below. The buttons are transparent, 3 px padding, 4 px rounded, `raised` under the mouse.
- Dragging the bar moves the panel; double-clicking it floats or docks the panel.
- In a tab group the name is hidden (the tab already shows it) and only the buttons stay. Qt finishes regrouping after its signals, so the check runs a moment later (`QTimer.singleShot(0, ...)`).
- A closed panel comes back from View > Panels, where every dock's `toggleViewAction()` is listed with an icon.

### Tabs of docks

- Inactive: `window` background, `text_secondary` text, 1 px `divider` outline without a bottom edge, top corners rounded 6 px, padding 6 x 14 px, 2 px apart.
- Selected: `surface` background, `text` color, a 2 px `accent` line along the top.
- Hover on an inactive tab: `raised`, `text` color.

## 6. The ribbon

![The View tab of the ribbon](images/ui/ribbon_view_dark.png)

- **Top row**, left to right:
  - the **File button**: `accent` fill, `on_accent` text, weight 600, no border, 4 px rounded, padding 4 x 16 px, 6 px right margin, `accent_hover` under the mouse; it opens the File menu;
  - the **tabs**: transparent, `text_secondary`, padding 6, 12, 5, 12 px, 2 px apart; under the mouse `text`; the selected tab `text` with a 2 px `accent` line below; tab names are never shortened;
  - a stretch, then the **quick access buttons** (Save, Undo, Redo): icon only, 16 px monochrome symbols;
  - 8 px, then the **collapse chevron**.
- **Compact ribbon** (`Ribbon(compact=True)`, the choice in both of the owner's programs since 2026-12-11): every button sits in one row with a 20 px colored icon and its label beside it; two-line labels join into one line; group titles are hidden and become the group's tooltip. It is about half the height of the full ribbon. Long sets of commands go into one button with a menu (View > Panels, View > Theme, Crossover > Insert), and tools known by their pictures (the schematic parts) use `add_tool`: icon only, the name as the tooltip. The full ribbon below is kept for programs that want it.
- **Body:** one page per tab. A page holds groups from left to right, with a 1 px `divider` line between groups. Each group's title is centered under its buttons.
- **Margins:** ribbon 8, 6, 8, 4 with 4 px between the top row and the body; page 4, 4, 4, 4 with 4 px spacing; group 6, 2, 6, 0 with 2 px spacing. The ribbon is `surface` with a 1 px `divider` line below.
- **Large button:** 32 px colored icon with the label under it, padding 4 x 6 px, at least 54 px wide. A label of two words may break into two lines ("New\nDesign", "Copy to\nCurves").
- **Small button:** 16 px colored icon with the label beside it, stacked three to a column and aligned to the top. The label starts with a space, because Qt leaves almost no gap between a small icon and its text.
- **A button with a menu:** opens at once on click, shows a 10 px chevron (`text_secondary`) at its right, with 18 px right padding.
- **Collapsing:** double-click a tab, click the chevron, or press Ctrl+F1. Clicking a tab of a collapsed ribbon opens it. It slides open or shut in 150 ms (OutCubic).
- **Tabs in order:** Home (project, edit, the program's main data), one tab per module of the program, View (Panels, Layouts, Theme), Help (About).
- **File menu:** New, Open, separator, Save, Save As, separator, the import and export commands, separator, Exit.

## 7. Commands and the keyboard

- Each command is one `QAction`, kept in `self.commands[key]` and added to the main window, so its shortcut works even when its button is out of sight. The ribbon, the File menu, panel toolbars and right-click menus all use that same action, so the icon, the enabled state and the checked state agree everywhere.
- Commands that cannot act now are disabled, rather than showing an error when clicked.
- **Tooltips:** the command's name and its shortcut, "Save (Ctrl+S)", or a sentence on what it does when the name alone is not enough.
- **Shortcuts:** the Windows standard keys for New, Open, Save, Save As, Undo and Redo (`QKeySequence.StandardKey`), Ctrl+Q for Exit, Ctrl+F1 for the ribbon. A program's own commands get a shortcut when they are used often.
- **Names:** Title Case. A name ends with "..." when the command opens a dialog that asks for more ("Import Curves...", "Save As..."). Ribbon labels can be shorter than the command's name ("Import").
- **Undo and redo** cover every edit of the user's data (`QUndoStack`); each step has a name, so the Undo command reads "Undo Change volume".

## 8. Panels

![A list and editor panel](images/phase3/library_dark.png)

- Every dock's content is a `Panel`: property `role="panel"`, a styled `surface` background, margins 12, 10, 12, 12 (`PANEL_MARGINS`), 6 to 8 px between rows.
- **The list and editor panel**, the standard way to edit a set of things:
  1. a row of tool buttons (16 px icon, label beside it, 2 px apart): New, Duplicate, Remove, and the panel's own commands;
  2. a list (`QTreeWidget`): no root decoration, uniform row heights, one selection at a time, the first column stretches and the others fit their contents; rows have 4 x 2 px padding, `raised` under the mouse, `selection` when selected; headers in `text_secondary`, weight 600, with a 1 px `divider` line below; rename with F2 or a double-click; a right-click menu; a check box per row to show or hide it, and a color square for things drawn in a color;
  3. a muted hint when the list is empty, saying what to do ("No designs yet. Click New to start one.");
  4. a vertical splitter (list 170 px, editor 600 px, neither can collapse) with the editor of the selected item below, inside a frameless scroll area with the horizontal scroll bar off and 4 px right margin for the vertical bar.
- **Editor sections:** a heading per section, 6 px extra space before each. Fields in a `QFormLayout`: 10 px between label and field, 4 px between rows, fields keep their natural size. All forms in one panel share one label width, so their boxes line up. Long forms get sub-headings; explanations go in muted notes.
- **Number fields:** a `QLineEdit`, 80 px wide (`NUMBER_WIDTH`), with its unit as a label 6 px after it, then a stretch.
  - Values are shown with up to 4 significant figures and never as an exponent.
  - A comma works as the decimal mark. Length fields also take ft, in, m, cm and mm ("13 ft"); frequency fields take "20", "1.5k" or "20 kHz".
  - An empty optional field shows a grey placeholder, for example a value worked out from the others.
  - A typed value is stored on `editingFinished`, and only when `isModified()` is true; boxes are refilled with signals blocked. Otherwise moving the focus through a box would store its rounded display value as an edit.
- **Choice fields:** a `QComboBox` with a minimum contents length, so a long name cannot widen the panel.
- **A refused value:** a message line at the top of the editor, a `critical` dot and one sentence saying what is needed ("Volume must be a number greater than zero."). Nothing is stored and no dialog opens.
- **Checks and results:** a rich-text label, one line per item, each with a status dot (Section 13), selectable with the mouse. When nothing is wrong, one `good` line says so ("No problems found.").
- **Keep rows narrow:** a row wider than the panel is cut off on the right, because the horizontal scroll bar is off. Stack controls as form rows instead of one long line.

## 9. Plots

Plots use pyqtgraph with antialiasing on. Each plot is a `Panel` holding, from top to bottom:

1. a **toolbar row**: the plot's own controls first (for example a "Show" choice, Smoothing, a Phase check box), then the Fit and Axes tool buttons, then a stretch;
2. a **legend line** (rich text, wrapped, at least 20 px tall);
3. the **plot**, with an optional phase plot under it.

- **Colors:** the area around the plot in `surface`, the plot area in `plot_bg`, a grid on both axes in `plot_grid` (alpha 0.8), axis lines in `plot_grid`, tick numbers and axis titles in `text_secondary` at 9 pt.
- **Axis titles** with the unit in brackets: "SPL (dB)", "Impedance (ohm)", "Frequency (Hz)", "Phase (deg)". "Frequency (Hz)" appears only under the bottom plot.
- **Log frequency axis:** ticks at 1, 2 and 5 of each decade are labelled (10, 20, 50, 100, 200, 500, 1k, 2k, 5k, 10k, 20k); the other ticks are drawn but not labelled, unless zoomed in so far that fewer than three labels remain. The default range is 10 Hz to 40 kHz.
- **Lines:** 1 px, antialiased (Qt draws wider smooth lines extremely slowly: 20 curves took 5 s at 2 px against 30 ms at 1 px), clipped to the view and thinned to the screen with peak downsampling. A second line of the same color (a rear port, the other side of a pair) is dashed, and its name ends with "(dashed)", because the legend shows colors only.
- **Legend line,** above the plot so it can never cover a line: each line as "■ Name", the square in the line's color and the name in `text`, three spaces apart. A single line gets no legend (the axis title says what it is). With nothing to draw, the line shows a short muted hint saying what to do.
- **Readout:** while the mouse is over the plot, a dashed vertical cursor in `text_secondary` follows it, and the legend line shows the values there: the frequency in bold, then each line's square, name, value and unit (and phase when shown), for up to 8 lines.
- **Phase plot:** optional, under the main plot at 3 to 2 height, always -180 to +180 degrees with ticks every 90, no vertical line where the phase wraps.
- **Reference lines:** horizontal, dashed, with a label at the left end (for example a driver's Xmax).
- **Fit:** zooms to every line shown. For dB at most 60 dB below the highest point, with 3 dB below and 5 dB above; quantities that start at zero (impedance) from zero to 10 % above the top.
- **Axes pop-up** (Section 10): Frequency from and to, the value from and to, each with its unit; buttons "20 Hz to 20 kHz", "Fit to Curves" and "Apply" (the default). Typed limits stay when lines are added, until Fit is used. A range that cannot be used is explained in the pop-up and nothing changes.
- **Right-click menu,** themed (pyqtgraph's own menus are turned off with `enableMenu=False`): Fit to Curves, Axis Limits..., Show Phase (a check), separator, Save Image... (PNG at least 1600 px wide, or SVG).
- **Remembered between runs:** each plot's typed limits and its own settings (`view_state`).
- Plots redraw on every theme change.

## 10. Pop-ups, dialogs and messages

![The workflow step pop-up](images/listening_window/4_step4.png)

![The Axes pop-up](images/ui/axis_limits_dark.png)

- **Pop-up panels** (a `QFrame` with `Qt.WindowType.Popup` and object name `Popup`: `surface` with a 1 px `border`): margins 14, 12, 14, 12 and 6 px spacing. A heading, wrapped text, sub-headings such as "What to do", and a row of buttons at the bottom, 8 px apart. Enter applies, Esc closes. A fixed width (440 px for the workflow pop-up), with each wrapped label given its real height (`heightForWidth`), so long text is never cut off.
- **Dialogs:** a `QDialog` on `surface` with a standard OK and Cancel button box; the OK button is renamed to its action ("Insert", "Use"). The default button is filled orange (`accent`, `on_accent` text, weight 600). Dialogs are sized to their content (380 px wide for a short form).
- **Tool windows for long work** (the Automatic Crossover): a non-modal `QDialog`, about 1250 x 820. The work runs in a `QThread` with a Stop button and a status line; results go into the user's data as undo steps.
- **Confirmation:** `QMessageBox.question` only before deleting or replacing something, naming it: 'Delete the saved layout "Mixing"?'.
- **Errors:** a file that cannot be read or written gets a `QMessageBox.critical` with a plain explanation, and the same message goes to the Log. An unexpected error is caught by the crash handler, shown in a message box and added to `crash.log` next to the settings file (the program runs without a console, so it would otherwise vanish).
- **The Log** (bottom dock): read-only, monospace, each entry "HH:MM:SS", then a dot (`good` for success, `warning`, `critical`) and the message, with "Warning: " or "Error: " in front of those; it keeps 5000 entries and redraws them in the new colors when the theme changes. It can be dragged as short as three lines (`LogPanel.MIN_LINES`).

## 11. Icons

![The icon sheet on both themes](images/ui/icon_preview.png)

### Colored icons

For the ribbon, menus and panel toolbars.

- SVG files in `resources/icons/`, one per name, written by `tools/make_icons.py`. Edit the generator and run it again; never edit the files (a test checks that they match the generator). `python tools/make_icons.py --preview FILE` saves the sheet above.
- Drawn on a 32 x 32 grid; shown at 16 to 32 px; the same in both themes (they read on slate and on white).
- Rendered at 16, 20, 24, 32 and 48 px at the screen's pixel ratio. Qt greys them out by itself for disabled commands.
- **Style:** small multi-colored objects with a dark outline of the same hue (1.2 to 1.5 px), a lighter highlight on top as if lit from above, round line caps and joins. Built from shared parts so they look like one family: a sheet of paper with a folded corner, a floppy disk, open and closed folders, a pencil, a round badge with a white plus, minus, x or check, a fat arrow, curved and circular arrows, a chart frame with curves, a speaker cabinet, a driver cone, outlined schematic symbols, a light bulb, tiles, a sun, a moon, a monitor, a picture.
- **Meaning by color:** a green badge with a plus for new and add, a green check for done and check, red for delete and exit, blue for save, information and help, orange for reset and actions, a pencil for rename.
- **Palette** (fill, light highlight, outline):

| Color | Fill | Light | Outline |
|---|---|---|---|
| Blue | `#3d8fe0` | `#7ab8f5` | `#1f5fae` |
| Orange | `#ff8a1f` | `#ffb766` | `#c96200` |
| Green | `#34b35a` | `#7ad692` | `#1f8240` |
| Red | `#e5484d` | `#f28a8d` | `#a8262b` |
| Purple | `#8e63e8` | `#b99af2` | `#5f3db8` |
| Yellow | `#f6b73c` | `#ffd982` | `#b97c0e` |
| Slate | `#6b7889` | `#9aa6b5` | `#3f4957` |
| Wood | `#c98b4f` | `#e2b585` | `#8a5524` |

Paper: fill `#f7f9fb`, edge `#6f7c8d`, fold `#d9dfe7`, lines `#b9c3cf`.

- Never copy icons from another program (Fusion's are Autodesk's). Draw new ones from the shared parts.

### Monochrome symbols

For window chrome: the quick access buttons, the dock title bar buttons, the ribbon's chevron, and the tick and arrow inside the style sheet.

- From the Segoe Fluent Icons font of Windows 11 (Segoe MDL2 Assets on Windows 10), drawn in `text`, in `text_disabled` when disabled and in `accent_text` when switched on, and drawn again on every theme change.
- Code points used: new U+E7C3, open U+E838, save U+E74E, save_as U+E792, undo U+E7A7, redo U+E7A6, import U+E8B5, export U+EDE1, delete U+E74D, rename U+E8AC, color U+E790, difference U+E949, panels U+E8A9, layout U+ECA5, save_layout U+E78C, reset U+E777, system_theme U+E7F4, light_theme U+E706, dark_theme U+E708, help U+E897, about U+E946, close U+E711, pop_out U+E8A7, fit U+E9A6, chart U+E9D2, phase U+E9D9, show_results U+E8BC, list U+EA37, project U+E8A5, exit U+E7E8, collapse U+E70E, expand U+E70D, chevron_down U+E70D, check U+E73E, settings U+E713.
- On macOS and Linux, which have neither font (and it may not be copied to them), the same names are drawn as thin line drawings on a 16 by 16 grid by `glyph_shapes.py`, with strokes about a fourteenth of the icon wide and round ends. A new symbol needs both a code point and a line drawing (`tests/test_icons.py` checks).
- The style sheet needs the tick (12 px, `on_accent`) and the chevron (10 px, `text_secondary`) as image files: `icons.glyph_file` writes them as PNG with an @2x copy.

### Using them

`icons.set_icon(action_or_button, name)` gives the colored icon when one exists and the symbol otherwise, and stores the name, so `icons.refresh(window)` can redraw every icon after a theme change.

## 12. Light, dark and switching

- **Modes:** "system" (the default: follows the Windows setting, also when it changes while the program runs), "light" and "dark". View > Theme has three checkable commands: Follow Windows, Light, Dark. The choice is saved in the settings file (`appearance/theme`) and applied before the main window is made.
- **In Qt:** the Fusion style; a `QPalette` built from the tokens (Window, Base, Text, Button, Highlight = `accent`, HighlightedText = `on_accent`, ToolTip, PlaceholderText = `text_disabled`, Link = `accent_text`, disabled text in `text_disabled`); the UI font as the program's font; and one style sheet for the whole program built from the tokens (`theme.build_stylesheet`). It covers the main window and separators, panels and dock title bars, headings, pop-ups, dock tabs, the ribbon and File button, the guide strip, tool buttons and push buttons, text boxes, spin boxes and combo boxes, check boxes, lists and headers, menus, tooltips, the status bar and scroll bars.
- `styleHints().setColorScheme(...)` is set too, so the Windows title bar turns light or dark with the program.
- Restyling costs about 0.1 s per open window, so `theme.set_mode` does nothing when the mode has not changed.
- Everything painted by hand (plots, status dots, marks, the Log, color squares, icons) listens to `theme.notifier.changed` and redraws.
- **Custom themes:** View > Theme > Customize Colors... lets the user change every token (`theme.EDITABLE`: backgrounds, text, accent and selection, plots, status dots, the eight curve colors as `curve_1` to `curve_8`, and the extra curve color), starting from Dark or Light, with a live preview and a dot-and-words readability check (WCAG 4.5:1 for text). Saved by name in `appearance/custom_themes` (JSON) and listed under the built-in themes in View > Theme; the mode is saved as `custom:` and the name. The check also warns when a status dot or curve gets hard to see. A project never stores a custom shade: a new curve stores its slot's built-in color (`theme.palette_color`) and is drawn in the current theme's shade. (Display Cal: test patterns, reports and chart reference colors never use a custom theme.)

### Sizes in the style sheet

| Control | Look |
|---|---|
| Tool buttons | Transparent, 1 px transparent border, 4 px rounded, padding 3 x 6 px; `raised` under the mouse, `border` when pressed, `selection` when switched on |
| Push buttons | `sunken` with a 1 px `border`, 6 px rounded, padding 6 x 16 px; `raised` under the mouse; the default button filled `accent` |
| Text boxes, spin boxes, combo boxes | `sunken`, 1 px `border`, 6 px rounded, padding 5 x 8 px; a 1 px `accent` border with focus; selected text `accent` with `on_accent`; the combo arrow area 24 px |
| Combo box lists | `surface`, 1 px `border`, 4 px padding, the chosen row `raised` |
| Check boxes | A 16 px square, 4 px rounded, 1 px `text_disabled` outline on `sunken`; ticked: filled `accent` with a white or dark tick; 8 px to the label |
| Lists | `sunken`, 1 px `border`, 6 px rounded, no focus outline |
| Menus | `surface`, 1 px `border`, 4 px padding; items padding 6, 28, 6, 12 px, 4 px rounded, `raised` under the mouse; separators 1 px `divider` with 4 x 8 px margins |
| Tooltips | `surface`, `text`, 1 px `border`, padding 6 x 8 px |
| Scroll bars | 12 px, transparent track, handle `text_disabled` (hover `text_secondary`), 4 px rounded, at least 30 px long, no arrow buttons |

## 13. Status, marks and color never alone

- **Status lines:** a "●" in `good`, `warning` or `critical`, then the words (`editing.status_line`). The words carry the meaning; the dot only helps the eye.
- **Progress marks** (16 px, 1.6 px line), different in shape as well as color:

| Status | Mark | Color |
|---|---|---|
| Done | Filled circle with a white check | `good` |
| Partly done | Ring with the left half filled | `warning` |
| Not started | Empty ring | `text_secondary` |
| Comes later | Dotted ring | `text_disabled` |

- **Curves** always have a name in the legend line and the readout; a dashed line says "(dashed)" in its name.

## 14. Writing the text in the program

- **Plain language** for an engineer who is not a programmer: say what a thing does and why, not how the code works.
- **Never an em dash,** anywhere: UI text, tooltips, messages, docs. Use a colon, a comma or a new sentence. `tests/test_no_em_dashes.py` scans the repository.
- **Capitals:** Title Case for commands, ribbon tabs, ribbon buttons, panel titles and dialog titles ("Frequency Response", "Save Layout As..."). Sentence case for headings inside panels, form labels, check boxes, choices in combo boxes and all messages ("Number of drivers", "Use the measured files").
- **Units** after the number with a space: 20 Hz, 1.5 kHz, 89 dB, 4.0 ohm, 21 L, 198.6 mm, 30°. Part values use symbols: 4.7 Ω, 1.8 mH, 22 µF. Frequencies above 1000 Hz in kHz.
- **Messages** say what is wrong and what is needed, in one sentence: "Volume must be a number greater than zero." A warning says the consequence and the way out: "The impedance falls to 4.0 ohm at 19753 Hz, below 80 % of the 8 ohm rating (6.4 ohm). Some amplifiers run hot or shut down on a load that low; raise it or rate the speaker lower."
- **Tooltips:** a short sentence on every control whose label alone could be unclear, and on every form label (the same text on the label and its field).
- **Empty states** say what to do next: "No designs yet. Click New to start one."
- **Numbers in boxes:** up to 4 significant figures, never an exponent.

## 15. Qt lessons (do not relearn these)

- `resizeDocks` only works once the window is shown, and panels move on a later layout pass. Tests wait for the result, not a fixed delay.
- Connect signals to bound methods, not lambdas, when the sender may outlive the receiver or emit while closing (`QUndoStack` emits `cleanChanged` from its destructor). Tie delayed calls to an object: `QTimer.singleShot(ms, obj, fn)`.
- Antialiased lines wider than 1 px are extremely slow in Qt's raster engine: keep plot lines at 1 px.
- In pyqtgraph, add a `PlotDataItem` to its plot before calling `setClipToView`.
- pyqtgraph builds an options menu and form with no parent for every plot, so they leak: create plots with `enableMenu=False`, give `ctrlMenu` and the control form a parent (`FrequencyPlot._adopt_pyqtgraph_widgets`), and delete plots that are not in a view.
- pyqtgraph's SVG exporter cannot read the SVG this Qt writes: save SVG with `QSvgGenerator` and `render()`.
- Delete plot widgets explicitly (`deleteLater`, then `sendPostedEvents(None, DeferredDelete)`) before Python exits; the main window is deleted this way after `app.exec()` returns. Never bulk-delete all top-level widgets at the end of a test session: that crashed the process.
- A dock behind another tab still reports `isVisible()` True. To test which tab is in front, use `not dock.visibleRegion().isEmpty()`.
- `splitDockWidget` on a dock already in a tab group puts the new dock into that group: split first, then tabify.
- A row in a scroll area wider than the panel is cut off on the right (the horizontal scroll bar is off): stack controls as form rows.
- With Alt held, Windows sends the mouse wheel as a horizontal wheel: read `angleDelta().y() or angleDelta().x()`.
- Qt copies an action's text onto its button whenever the action changes (Undo's text changes after every edit), so a button with its own short label puts it back each time (`RibbonButton.actionEvent`).
- macOS: Qt calls the Command key Control and the Control key Meta, so `Ctrl+S` shortcuts become Command+S by themselves. F11 shows the desktop on most Mac keyboards, so anything bound to F11 also needs Control+Command+F. Mac windows follow the system's light or dark mode for their title bar through `styleHints().setColorScheme`, as on Windows, and "Follow Windows" reads "Follow macOS" (`theme.SYSTEM_NAME`).
- Qt's off-screen mode does not see the Windows fonts unless `QT_QPA_FONTDIR` points at `C:\Windows\Fonts`; without it text widths are wrong, layout tests fail and the symbols are missing.

## 16. Checking the look

- `tests/test_theme.py`: contrast of every text color, curve colors against the plot, mode switching, the style sheet uses the tokens, fonts fall back to what is installed.
- `tests/test_icons.py`: every symbol and colored icon draws, and the SVG files equal what the generator writes.
- `tests/test_no_em_dashes.py`: no em dash in any text file of the repository.
- `tests/test_gui_style_doc.py`: the color tables of this guide match `theme.py` and the icon generator.
- Qt tests run off-screen: `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen` and `QT_QPA_FONTDIR` before Qt starts. A test never opens a modal dialog; monkeypatch it.
- Every new window or panel is shown to the owner in a demo note with pictures in both themes, taken off-screen with `window.grab().save(...)`.

## 17. Starting a new program in this style

1. Copy the starter files (Section 1), rename the package, set the program's name; the company name stays "Simple Home Cinema".
2. At startup: set the organization and program names, make the settings file (INI under `%APPDATA%`), install the crash handler, call `theme.setup(app, saved_mode)`, then make the main window.
3. The main window: a hidden central widget; every view a dock made like `_make_dock` (object name `dock_<key>` for saved layouts, a `DockTitleBar`); tabs on top; the ribbon set with `setMenuWidget`; one `QAction` per command in `self.commands`; a status bar; `LAYOUT_VERSION`.
4. The ribbon: Home, one tab per module, View (Panels with every dock's toggle, Layouts, Theme), Help (About). Save, Undo and Redo as quick access buttons.
5. Icons: add the new program's icons to `tools/make_icons.py` from the shared parts and the palette, run it, and look at the preview sheet on both themes.
6. Panels: `Panel` with `PANEL_MARGINS`; the list and editor pattern; `heading`, form rows, `NUMBER_WIDTH` boxes with units, a message line, status lines.
7. Plots against frequency: subclass `FrequencyPlot` and provide `series()`, optionally `reference_lines()` and `empty_text()`, and call `apply_theme()` at the end of `__init__`.
8. Run the tests and take dark and light pictures of every window for the owner.
