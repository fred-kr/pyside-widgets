# Changelog

This file lists what changed between releases of pyside-widgets, for developers who upgrade an application that uses
the package. Each release names the breaking changes first, with the replacement for every removed name.

## Unreleased

Every widget now takes its look from the active `QStyle` and the widget palette and follows a style, palette or color
scheme change at runtime. No name was removed and no signature lost a parameter. The default look of several widgets
changed; the table lists how to get the old look back where that is possible.

### Changed

| Before | After |
|---|---|
| `ToggleSwitch` and `AnimatedToggleSwitch` had fixed default colors (`gray`, `#00B0FF`, `white`) and a fixed size hint of 58 x 45 px | Colors come from the palette (accent, base, disabled group) and the size from the style's check box indicator, for example 42 x 24 px in Fusion. The color arguments default to `None`. Pass colors to fix them: `ToggleSwitch(bar_color="gray", checked_color="#00B0FF", handle_color="white")`. |
| The switch was one drawing for every style | In Fusion and Windows the track is the style's text-field frame and the handle the style's button panel. In every other style the switch is a pill with a round handle inside the track. |
| `AnimatedToggleSwitch` pulsed from 10 to 20 px in fixed translucent colors | The pulse grows from the handle to the edge of the widget, in the palette's colors. `pulse_checked_color` and `pulse_unchecked_color` still override them. The switch does not animate when `QStyle.SH_Widget_Animation_Duration` is 0. |
| `SettingCard` painted a rounded rectangle in fixed colors, with margins of 16/12 px, spacing of 16 px and a 16 px icon | The frame is the style's group box frame. Margins, spacing and icon size are the style's metrics. `set_icon_size()` still fixes the icon size. |
| `OverlayWidget` covered its parent with `rgba(0, 0, 0, 128)`, white 28 pt text and a `cornflowerblue` spinner | The layer is the palette's window color (63 % opaque), the text the window text color at three times the widget font size, the spinner the accent color. For the old look: `overlay.set_bg_color(QColor(0, 0, 0, 128))` and `overlay.set_bar_color("cornflowerblue")`. |
| `IndeterminateSpinner` without `set_bar_color()` drew a black arc | Draws the arc in the palette's accent color. |
| `ColorPickerButton` drew a fixed grey outline around its swatch and kept the swatch of the style it was created in | The outline is derived from the palette. The swatch is renewed on a style or palette change. |
| `GroupedComboBox` drew separators as a 5 px row with a line in the palette's dark color, and indented child items by 20 px | Separators are drawn and sized by the style, as `QComboBox` does for its own separators. The indentation is the style's small icon size plus the item margins. |
| `CommandBar` fixed its icon size at 16 px and laid its buttons out from edge to edge | The icon size is the style's small icon size until `setIconSize()` is called; `setIconSize(QSize())` follows the style again. Buttons stay inside the toolbar margins of the style and keep its item spacing. |
| `ResizableMessageBox` had margins of 16/16/16/12 px and kept the icon of the style it was created in | Margins and spacing are the style's layout metrics, as in `QMessageBox`. The icon is renewed on a style change. |
| `LabeledSlider` put 16 px next to a title on the left or right | The extra gap is one layout spacing of the style, in addition to the spacing the layout puts around it. The value above the handle is drawn by the style, which gives it the style's disabled look. |
| `JupyterConsoleWindow(style=...)` and `JupyterConsoleWidget(style=...)` defaulted to `"linux"` (dark) | Defaults to the new value `"auto"`: dark on a dark palette, light on a light one, switching with the palette. Pass `style="linux"` for the old default. |
| `pyside-widgets-demo` forced the Fusion style | Starts in the platform's default style and has a toolbar that switches style and color scheme. `-style <name>` selects the first style. |
| Commands `pyside-widgets-demo` and `pyside-widgets-designer` | `pw-demo` and `pw-designer`. Run `uv sync` once after upgrading so the new commands are installed. |
| `DESIGNER_WIDGETS`, `DesignerWidget` and `MODULE` in `pyside_widgets.plugins.register_widgets` | Moved to `pyside_widgets.plugins.designer_widgets`. `register_widgets.py` only imports that module and calls `register_designer_widgets()`. |

### Fixed

- **Qt Designer lists the custom widgets again.** Since 0.5.0 the widget box showed none of them. Designer executes
  `register_widgets.py` with separate global and local namespaces, and the `DesignerWidget` class defined in that
  script failed with `NameError: name '_NO_PROPERTIES' is not defined`. Designer does not report the error. The table
  now lives in an importable module.

### Added

- `CollapsibleWidget`: a header with an expand indicator and a title that shows or hides one content widget, with a
  slide animation that follows the style's animation duration. Listed in Designer's widget box.
- **`SettingCard` and `CollapsibleWidget` are containers in Qt Designer.** Drop a widget on a `SettingCard` to make it
  the editor; drop widgets on the page of a `CollapsibleWidget`. Designer saves the child in the form and
  `pyside6-uic` output calls `set_editor_widget()` or `set_content_widget()` with it. Before, the editor could only
  be set in code. The new module `pyside_widgets.plugins.container_extension` holds the extension;
  `DesignerWidget` has a new optional field `slot`.
- `SettingCard.editor_widget` becomes `None` when the editor is reparented or deleted without a call to
  `set_editor_widget()`. Before, the attribute kept pointing at the widget that had left the card.
- `OverlayWidget.set_bg_color(None)`, `OverlayWidget.set_bar_color(None)` and `IndeterminateSpinner.set_bar_color(None)`
  go back to the palette color. `IndeterminateSpinner.get_bar_color()`.
- `SettingCard.set_icon_size(QSize())` goes back to the icon size of the style.
- `tests/test_style_switching.py` switches the application style and palette under every widget.

## 0.5.0 (2026-11-24)

Verified with PySide6 6.12.0 on Python 3.14.

### Breaking changes

| Before | After |
|---|---|
| `SettingCard("Title", widget, ...)` with positional arguments | `SettingCard(parent, title="Title", editor_widget=widget)`. Only `parent` is positional. |
| `SettingCard(default_value=..., set_value_name=...)` | Removed. Connect `sig_reset_clicked` and reset the editor yourself. |
| `ColorPickerButton.color()` | `get_color()`, or the property `button.color` (no call). |
| `EnumComboBox.current_enum()` | `get_current_enum()`. The old name still works and emits `DeprecationWarning`. It is removed in 0.6. |
| `EnumComboBox.set_current_enum(member)` ignored a member that is not in the box | Raises `ValueError`. |
| `ResizableMessageBox.question()`, `information()`, `warning()`, `critical()`, `from_exception()` returned `int` | Return `QMessageBox.StandardButton`. `clicked_button()` returns the same type. |
| `ResizableMessageBox.Icon` was an `IntEnum` of the package; `set_icon()` accepted `int` | `ResizableMessageBox.Icon` is `QMessageBox.Icon`. `set_icon()` takes a member of it. |
| Qt properties `icon`, `text`, `detail_text` on `ResizableMessageBox` | Removed. Use `get_icon()`/`set_icon()` and the matching methods. |
| Qt properties `reset_shown`, `icon_size` (`SettingCard`), `bg_color`, `bar_color` (`OverlayWidget`), `stroke_width` (`IndeterminateSpinner`), `handle_position`, `pulse_radius` (`ToggleSwitch`) | `resetShown`, `iconSize`, `bgColor`, `barColor`, `strokeWidth`, `handlePosition`, `pulseRadius`. Update `.ui` files and `setProperty()` calls. The `get_x()`/`set_x()` methods are unchanged. |
| `GroupedComboBox.currentData(role)` ignored `role` and returned `None` for rows added with `addItem()` | Behaves as `QComboBox.currentData(role)`. |
| `LabeledSlider.orientation()`, `setOrientation()` | Removed. The slider is horizontal only. |
| `IndeterminateSpinner` derived from `QProgressBar` and spun while hidden | Derives from `QWidget` and spins only while visible. |
| Options such as `ColorPickerButton(parent, color)` passed positionally | Every constructor parameter after `parent` is keyword-only. `ResizableMessageBox` keeps the positional order of `QMessageBox`. |
| Commands `demo` and `designer` | `pyside-widgets-demo` and `pyside-widgets-designer`. |
| Designer entries for `ResizableMessageBox` and `OverlayWidget` | Removed. Create both in code. |
| Modules `plugins.plugin_base`, `plugins.input_plugin`, `plugins.composite_plugin`, `plugins.container_plugin`, `plugins.toolbar_plugin`, `_style_sheets` | Removed. `plugins.register_widgets` holds one table, `DESIGNER_WIDGETS`. |

### Fixed

- **Designer properties work in `pyside6-uic` output.** uic writes a property `fooBar` as `setFooBar(value)`. Only
  `EnumComboBox.setAllowNone` existed, so a form that set, for example, `fill` on a `CommandBar` raised
  `AttributeError: 'CommandBar' object has no attribute 'setFill'` when the generated code ran. Every designable
  property now has that setter.
- **`SettingCard` and `ResizableMessageBox` crashed when created as `Widget(parent)`**, which is how Designer and uic
  create widgets. `SettingCard` now takes `parent` first.
- **`pyside-widgets-designer` loads the plugins from an editable install.** Designer's interpreter ignores `.pth`
  files and failed with `ModuleNotFoundError: No module named 'pyside_widgets'`. The launcher now sets `PYTHONPATH`,
  keeps an existing `PYSIDE_DESIGNER_PLUGINS`, and starts the `pyside6-designer` of the running environment.
- `DecimalSpinBox` reported a size hint wide enough for the arrow buttons only (36 px where `QDoubleSpinBox` with the
  same range reports 228 px). It now measures its minimum and maximum text.
- `DecimalSpinBox` kept out-of-range text on screen after Return or focus loss (`150` displayed, value `100.00`). The
  text is now normalized. `setSingleStep()` raises `ValueError` for a step that is not greater than zero.
- `DataTreeWidget.filter_tree()` hid a matching item whose parent did not match. Ancestors and the subtree of a match
  now stay visible. The context menu opened offset by the header height.
- `GroupedComboBox`: the first header became the current item, arrow keys and the wheel stopped on headers, and a
  click on a separator selected the last hovered item. Headers and separators can no longer become current.
- `EnumComboBox.sig_current_enum_changed` fired up to three times, twice with `None`, when the rows were rebuilt. It
  now fires once, and only when the member changed.
- `CommandBar` lost its fill or alignment geometry after any toolbar layout pass, for example a changed action text,
  until the next resize.
- `SettingCard` restyled every `QLabel` inside its editor widget (`Segoe UI`, 14 px) through a style sheet. The card
  no longer sets one. Its fonts scale with the application font, and its height follows its content instead of being
  fixed at 50 or 70 px.
- `OverlayWidget.hide_overlay()` enabled a parent that was disabled before the overlay was shown, and `show()` did
  not cover or disable the parent. `show()`, `setVisible()` and `show_overlay()` are now equivalent and the previous
  enabled state is restored.
- `ColorPickerButton(color=QColor())` had no color, icon or text. An invalid color now selects the accent color.
- `ToggleSwitch` looked the same disabled and enabled, and showed no keyboard focus.

### Added

- USER properties with change signals: `ColorPickerButton.color`, `EnumComboBox.currentEnum`,
  `DecimalSpinBox.decimalValue`, `LabeledSlider.sliderValue`. Item delegates and `QDataWidgetMapper` can now edit
  through these widgets.
- `SettingCard.set_editor_widget()`, `LabeledSlider.title`, `EnumComboBox.set_current_enum()` accepts the plain value
  of a member.
- `IndeterminateSpinner` and `ValueSlider` are exported from the package root.
- Designer entries for `AnimatedToggleSwitch`, `LabeledSlider`, `GroupedComboBox`, `DataTreeWidget` and
  `SearchableDataTreeWidget`.
- User-visible strings go through `tr()`.
