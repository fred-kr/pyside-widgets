# pyside-widgets

Custom PySide6 widgets extracted from the [Signal Viewer](https://github.com/fred-kr/signal-viewer) app, plus Qt
Designer plugins for them. The package is for developers of PySide6 applications who need one of the widgets listed
below. The only runtime dependency is `pyside6`.

```python
from PySide6.QtWidgets import QApplication
from pyside_widgets import DecimalSpinBox

app = QApplication([])
spin_box = DecimalSpinBox()
spin_box.setRange(0, 10)
spin_box.setDecimals(3)
spin_box.setValue("0.125")
spin_box.valueChanged.connect(print)  # prints decimal.Decimal values
spin_box.show()
app.exec()
```

Requires Python 3.14 or later and PySide6 6.12 or later.

## Install

```sh
pip install pyside-widgets
pip install "pyside-widgets[jupyter]"   # adds qtconsole for JupyterConsoleWindow
```

`JupyterConsoleWindow` and `JupyterConsoleWidget` are imported lazily. `import pyside_widgets` never loads
`qtconsole`, and accessing either name without the extra raises `ImportError`.

## Widgets

Import every widget from the package root: `from pyside_widgets import SettingCard`.

| Widget | Base class | Purpose |
|---|---|---|
| `DecimalSpinBox` | `QAbstractSpinBox` | Spin box backed by `decimal.Decimal` with range clamping and configurable precision. |
| `EnumComboBox` | `QComboBox` | Combo box populated from a python `Enum`, with an optional "no selection" row. |
| `ToggleSwitch`, `AnimatedToggleSwitch` | `QCheckBox` | Check box drawn as a toggle switch in the look of the active style, optionally animated. |
| `ColorPickerButton` | `QPushButton` | Button that shows a color and opens `QColorDialog`. |
| `LabeledSlider`, `ValueSlider` | `QWidget`, `QSlider` | Slider with the current value drawn above the handle; `LabeledSlider` adds a title and min/max labels. |
| `GroupedComboBox` | `QComboBox` | Combo box with bold group headers and separators that cannot be selected. |
| `CommandBar` | `QToolBar` | Toolbar whose buttons fill the width or align to one side. |
| `SettingCard` | `QFrame` | Card with icon, title, description, editor widget and reset button, framed like a group box of the active style. |
| `CollapsibleWidget` | `QWidget` | Header with an expand indicator and a title that shows or hides one content widget, with a slide animation. |
| `DataTreeWidget`, `SearchableDataTreeWidget` | `QTreeWidget`, `QWidget` | Tree view of nested dicts, lists, arrays and tracebacks, with search and sort. |
| `OverlayWidget`, `IndeterminateSpinner` | `QWidget` | Translucent overlay in the palette's window color with spinner that covers and disables its parent; the spinner is usable on its own. |
| `ResizableMessageBox` | `QDialog` | Resizable `QMessageBox` replacement with selectable text and a collapsible detail section. |
| `JupyterConsoleWindow` | `QWidget` | In-process Jupyter console (needs the `jupyter` extra). |

Array support in `DataTreeWidget` is duck-typed on `shape`, `dtype` and `__array__`, so numpy arrays work without
numpy being a dependency of this package.

## Reset the editor of a SettingCard

A `SettingCard` does not know how to reset its editor. It emits `sig_reset_clicked`; you connect the reset.

```python
from PySide6.QtWidgets import QApplication, QSpinBox
from pyside_widgets import SettingCard

app = QApplication([])
spin_box = QSpinBox()
spin_box.setRange(1, 48_000)
spin_box.setValue(44_100)

card = SettingCard(title="Sampling rate", description="Samples per second", editor_widget=spin_box)
card.sig_reset_clicked.connect(lambda: spin_box.setValue(1_000))
card.btn_reset.click()
print(spin_box.value())
```

```text
1000
```

## Show and hide content with a CollapsibleWidget

A `CollapsibleWidget` holds one content widget below a clickable header. It starts collapsed. Put several widgets
into one container widget and pass that.

```python
from PySide6.QtWidgets import QApplication, QFormLayout, QSpinBox, QWidget
from pyside_widgets import CollapsibleWidget

app = QApplication([])
form = QWidget()
QFormLayout(form).addRow("Sampling rate", QSpinBox())

section = CollapsibleWidget(title="Advanced", content_widget=form)
section.sig_expanded_changed.connect(lambda expanded: print("expanded:", expanded))
print(section.get_expanded(), form.isVisibleTo(section))
section.expand()
print(section.get_expanded(), form.isVisibleTo(section))
```

```text
False False
expanded: True
True True
```

The user toggles the widget with a click on the header, or with Space while the header has keyboard focus. From
code, call `expand()`, `collapse()`, `toggle()` or `set_expanded(bool)`.

The content slides open over the animation duration of the active style. It switches at once in three cases: the
style turns widget animations off, `animated` is false, or the widget is not visible. The sliding content keeps its
full height and is uncovered from the top, so its own size limits are never changed.

The widget sets its own vertical size policy. The policy is `Fixed` while the widget is collapsed or animating: a
parent layout then gives it exactly the height of the header, without a stretch below it. Once expanded, the
policy is the vertical policy of the content widget, so a `QTextEdit` as content takes the spare height.

## Compare the answer of a ResizableMessageBox

The static helpers return a `QMessageBox.StandardButton`, like the `QMessageBox` helpers they replace.

```python
from PySide6.QtWidgets import QApplication, QMessageBox
from pyside_widgets import ResizableMessageBox

app = QApplication([])
answer = ResizableMessageBox.question(None, "Unsaved changes", "Save before closing?")
if answer == QMessageBox.StandardButton.Yes:
    print("saving")
```

Compare with members of `QMessageBox.StandardButton`. A member of `QDialogButtonBox.StandardButton` never compares
equal to it, although both enums have the same names and values. You can pass either enum as the `buttons` argument.

## Conventions every widget follows

These rules hold for every widget in the package. Follow them when you add one.

| Item | Rule | Reason |
|---|---|---|
| Constructor | `parent` is the first parameter. Every other parameter is keyword-only. | Designer and `pyside6-uic` create a widget as `Widget(parent)`. |
| Mirrored API | A method that mirrors the Qt class a widget replaces keeps the Qt name: `DecimalSpinBox.setValue`, `LabeledSlider.setRange`. | The widget is a drop-in replacement. |
| Added API | Methods are snake_case. Signals are named `sig_<name>`. | One style for everything the package adds. |
| Qt properties | A property is camelCase and has the accessors `get_x()` and `set_x()`, plus `setX` as a second name of the setter. | `pyside6-uic` writes a property `fooBar` as the call `setFooBar(value)`. For a property that the form marks with `stdset="0"`, as Designer does when it saves these widgets, it writes `setProperty("fooBar", value)`. Both calls must work. |
| Child widget slots | A widget that holds one child widget (`SettingCard.editor_widget`, `CollapsibleWidget.content_widget`) keeps it as its own direct child, takes it through one setter that also accepts `None`, and sets the attribute to `None` when the child is reparented or deleted. | Designer's container extension works on exactly that contract, see [Qt Designer](#qt-designer). |
| Value widgets | One property is the USER property and has a change signal: `ColorPickerButton.color`, `EnumComboBox.currentEnum`, `DecimalSpinBox.decimalValue`, `LabeledSlider.sliderValue`. | Item delegates and `QDataWidgetMapper` read and write an editor through its USER property. |
| Styling | No widget calls `setStyleSheet`. Colors come from the palette, fonts from the widget font, sizes from `QStyle.pixelMetric()`, frames and panels from `QStyle.drawPrimitive()`. All of it is read when the widget paints or lays out, never stored. | A style sheet on a widget cascades into its children and replaces the application's own style sheet for that widget. A stored color or size is wrong after the application changes its style or palette. |

Two consequences are worth knowing:

- A PySide `Property` occupies the class attribute of its name. `button.color` is therefore the color itself, not a
  method. Where a widget mirrors a Qt method of that name, the property has a different name: `DecimalSpinBox` keeps
  `value()` and names the property `decimalValue`.
- From Python, read and write a property by name with `widget.property("currentEnum")` and
  `widget.setProperty("currentEnum", member)`. `QMetaProperty.write()` converts an enum member to its plain value
  before the widget sees it.

## Application style and palette

Every widget follows `QApplication.setStyle()`, a palette change and a switch between the light and the dark color
scheme, also while it is shown. No widget needs to be created again.

| Widget | From the style | From the palette |
|---|---|---|
| `ToggleSwitch`, `AnimatedToggleSwitch` | Size from the check box indicator. In Fusion and Windows the track is the style's text-field frame and the handle its button panel. In the other styles (`windows11`, `windowsvista`, macOS) the switch is a pill. Focus frame. Animations stop when the style turns widget animations off. | Accent color for the checked track, base color for the unchecked track, disabled colors. |
| `SettingCard` | Group box frame, layout margins and spacing, small icon size. | Text colors; the description uses the placeholder text color. |
| `CollapsibleWidget` | Header: branch indicator of a tree view (arrow, chevron or plus box), hover, pressed and focus look of a tool button, small icon size, check box label spacing. Duration of the slide animation. | Button text color for the title. |
| `OverlayWidget`, `IndeterminateSpinner` | | Window color (translucent) for the layer, window text color for the message, accent color for the spinner. |
| `ColorPickerButton` | Button frame, focus frame, button icon size. | Outline of the color swatch. |
| `GroupedComboBox` | Separator line and height, indentation of child items. | Midlight color behind headers. |
| `CommandBar` | Small icon size, toolbar margins and item spacing. | |
| `ResizableMessageBox` | Icon and icon size, layout margins and spacing, button order. | |
| `LabeledSlider`, `ValueSlider` | Slider, handle position, text rendering of the value, gap next to the title. | Window text color for the value. |

A color or size that you set yourself wins and no longer follows the application: the color arguments of
`ToggleSwitch`, `OverlayWidget.set_bg_color()`, `OverlayWidget.set_bar_color()`, `SettingCard.set_icon_size()`,
`CommandBar.setIconSize()`. Pass `None` to the two overlay setters, or an empty `QSize` to `set_icon_size()` or
`setIconSize()`, to follow the application again.

`JupyterConsoleWindow` is the exception. qtconsole colors the console through a style sheet with fixed colors. With
`style="auto"` (the default) the console uses the dark scheme on a dark palette and the light scheme on a light one.

To check a style, start the gallery with `uv run pw-demo` and switch style and color scheme in its
toolbar. `uv run pw-demo -style windowsvista` starts in a given style. A row of native widgets above the tabs stays
visible on every tab, for comparison with the custom ones.

## Qt Designer

Start Designer with the plugins registered:

```sh
uv run pw-designer
```

The launcher appends the plugin directory to `PYSIDE_DESIGNER_PLUGINS` and the package location to `PYTHONPATH`. The
second part matters for a development checkout: Designer's embedded interpreter ignores the `.pth` file of an
editable install, so without it the plugins fail with `ModuleNotFoundError: No module named 'pyside_widgets'` and
Designer shows no custom widgets. If you start `pyside6-designer` yourself, set both variables.

The widget box lists `ColorPickerButton`, `DecimalSpinBox`, `EnumComboBox`, `GroupedComboBox`, `LabeledSlider`,
`ToggleSwitch`, `AnimatedToggleSwitch`, `DataTreeWidget`, `SearchableDataTreeWidget`, `SettingCard`,
`CollapsibleWidget` and `CommandBar`. `ResizableMessageBox` and `OverlayWidget` are not listed: a dialog is not a
child of a form, and an overlay positions itself outside any layout. Create both in code.

Forms reference the widgets with `<header>pyside_widgets</header>`, so `pyside6-uic` output imports them from the
package root. `DecimalSpinBox` exposes `decimalPlaces`, `minimumValue`, `maximumValue` and `stepSize` as Designer
properties; the Python accessors keep the Qt names (`decimals()`, `minimum()`, ...).

To list a new widget, add one row to `DESIGNER_WIDGETS` in
[designer_widgets.py](src/pyside_widgets/plugins/designer_widgets.py). `tests/test_designer_plugins.py` then checks
that the widget meets the constructor and setter rules above and that `pyside6-uic` output for it runs.

### Place the editor of a SettingCard and the content of a CollapsibleWidget

Both widgets are containers for one child widget in Designer. Designer saves the child inside the container, and
`pyside6-uic` attaches it with the setter you would call in code:

```python
self.settingCard = SettingCard(Form)
self.spinBox = QSpinBox(self.settingCard)
self.settingCard.set_editor_widget(self.spinBox)

self.collapsibleWidget = CollapsibleWidget(Form)
self.collapsibleWidget.setProperty("expanded", True)
self.content = QWidget(self.collapsibleWidget)
self.collapsibleWidget.set_content_widget(self.content)
```

`SettingCard`: drop a widget from the widget box on the card. That widget becomes the editor. To use several
widgets, drop a plain `QWidget` first and lay your widgets out inside it. To replace the editor, select it, press
Delete and drop another widget.

`CollapsibleWidget`: a new one comes with an empty page named `content`. Drop widgets on the page, then select
the `CollapsibleWidget` and choose a layout: Designer applies it to the page. A click on the header selects the
widget and does not toggle it. Collapse and expand it with the `expanded` property. Designer saves that property
as you leave it, so set it to the state the application starts in.

A container holds one widget. A widget you drop on a container that already holds one is not taken: Designer
shows it on top of the container and does not write it to the form. Delete it.

The container support is a `QDesignerContainerExtension`, written once for both widgets in
[container_extension.py](src/pyside_widgets/plugins/container_extension.py). To make another widget of the package a
container, give its row in `DESIGNER_WIDGETS` a `Slot` that names the attribute and the setter, and follow the
"Child widget slots" rule in the conventions table.

Checked with PySide6 6.12 on 2026-12-05 by running Designer without a display: loading and saving a form, the
generated code, deleting an editor with undo and redo, and the header click. Dropping with the mouse cannot be
run that way and was not checked by a test.

Do not define classes or functions in
[register_widgets.py](src/pyside_widgets/plugins/register_widgets.py), the script Designer executes. Designer runs it
with separate global and local namespaces, as `exec(source, globals_dict, locals_dict)` does. A class body or function
defined there cannot see the script's own names and fails with `NameError`. Designer does not report the error; the
widget box only lacks the custom widgets. Put such code in a module and import it from the script.

## Known limitations

- `ToggleSwitch` draws no label. `setText()` is accepted and ignored. Put a `QLabel` next to the switch.
- `DataTreeWidget(allow_edit=True)` changes the tree item only. The object passed to `set_data()` is not modified
  and no signal reports the edit.
- `CommandBar` positions its buttons on top of the `QToolBar` layout, because `QToolBar` gives every action button
  exactly its size hint. The overflow menu still decides from the size hints which actions fit.
- `GroupedComboBox` protects headers from popup clicks through an event filter on its view. A view set with
  `setView()` does not get that filter.
- `LabeledSlider` is horizontal only.
- `CollapsibleWidget` holds one content widget and owns its vertical size policy: a policy you set is replaced on
  the next state change. Its title and content are not indented relative to each other.
- A widget style set with `setStyle()` on a `CollapsibleWidget` or `SettingCard` does not reach the child widgets
  they are built from. That is how `QWidget.setStyle()` works. Set the style on the application.

## Development

```sh
uv sync --group dev --extra jupyter
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run ty check
uv run pw-demo        # widget gallery with a style and color scheme switcher
git config core.hooksPath .githooks   # once per clone, see below
```

Tests use `pytest-qt` and run offscreen (`QT_QPA_PLATFORM=offscreen` is set in `tests/conftest.py`).
`tests/test_style_switching.py` switches the application style and palette under every widget. The `windowsvista` and
`windows11` styles exist on Windows only, so those cases are skipped on other platforms: run the tests on Windows
after a change to a widget that paints itself. Changes between versions are listed in [CHANGELOG.md](CHANGELOG.md).

### Name commits after Conventional Commits and branches after Conventional Branch

Commit messages follow [Conventional Commits 1.0.0](https://www.conventionalcommits.org): `<type>(<optional scope>):
<description>`. The scope names the widget or area the change touches.

```text
feat(collapsible-widget): add an indent property
fix(toggle-switch): draw the focus frame in the windows11 style
docs(readme): document the gallery tabs
chore(release): 0.8.0
```

The types are `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` and `revert`. Mark
a breaking change with `!` before the colon, as in `feat(toggle-switch)!: remove the color arguments`, or with a
`BREAKING CHANGE:` footer.

Branch names follow [Conventional Branch](https://conventional-branch.github.io): `<type>/<description>`, lowercase,
words separated by hyphens. The types are `feature/`, `bugfix/`, `hotfix/`, `release/` and `chore/`, for example
`feature/tabbed-gallery`. Only a `release/` name may contain dots, for the version: `release/v0.8.0`.

Two hooks in [.githooks](.githooks) check both rules once you run `git config core.hooksPath .githooks`:

- `commit-msg` rejects a commit whose first line does not match and prints the expected form. The rejected message
  stays in `.git/COMMIT_EDITMSG`. Messages that git writes itself (`Merge ...`, `Revert "..."`, `fixup! ...`,
  `squash! ...`) pass.
- `pre-push` rejects pushing a branch with a non-conforming name. It checks the name on the remote, because that
  is the name others see: `git push origin wip:feature/new-name` passes. `main`, tags and deleting a remote branch
  are not checked. Rename a local branch with `git branch -m feature/new-name`.

Commits up to `05d9c63` and the branches created before it predate these rules.
