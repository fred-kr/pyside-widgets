"""
Tabbed demo of every widget in the package. Run with ``uv run pw-demo``.

Each tab fits the default window size without scrolling; a tab scrolls only in a window smaller than it. A row of
native widgets above the tabs stays visible on every tab, to compare the custom widgets with. The toolbar switches the
application style and the color scheme at runtime, to check that every widget follows, the Jupyter console included.
Start with another style through Qt's own option: ``pw-demo -style windowsvista``.
"""

import enum
import sys
import types
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStyleFactory,
    QTabWidget,
    QTextEdit,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from pyside_widgets import (
    AnimatedToggleSwitch,
    CollapsibleWidget,
    ColorPickerButton,
    CommandBar,
    DataTreeWidget,
    DecimalSpinBox,
    EnumComboBox,
    GroupedComboBox,
    LabeledSlider,
    OverlayWidget,
    ResizableMessageBox,
    SearchableDataTreeWidget,
    SettingCard,
    ToggleSwitch,
)
from pyside_widgets._icons import get_icon


class EnumA(enum.Enum):
    A = 1
    B = 2
    C = 3


class SettingEnum(enum.Enum):
    DEFAULT = enum.auto()
    SETTING_A = enum.auto()
    SETTING_B = enum.auto()
    SETTING_C = enum.auto()


def _make_traceback() -> types.TracebackType | None:
    try:
        raise ValueError("Some error")
    except ValueError:
        return sys.exc_info()[2]


def _make_exception() -> ZeroDivisionError:
    try:
        raise ZeroDivisionError("division by zero")
    except ZeroDivisionError as exc:
        return exc


def _example_data() -> dict[str, Any]:
    data: dict[str, Any] = {
        "a list": [1, 2, 3, 4, 5, 6, {"nested1": "aaaaa", "nested2": "bbbbb"}, "seven"],
        "a dict": {"x": 1, "y": 2, "z": "three"},
        "a long string": "lorem ipsum " * 20,
        "a traceback": _make_traceback(),
        "a function": _make_traceback,
        "a class": DataTreeWidget,
    }
    try:
        import numpy as np
    except ImportError:
        return data
    rng = np.random.default_rng(0)
    data["a small array"] = rng.integers(10, size=(40, 10))
    data["a large array"] = rng.normal(size=100_000)
    return data


def _section(title: str, *widgets: QWidget, stretch_last: bool = False) -> QGroupBox:
    """Group box titled with the widget's class name, stacking the demo widgets vertically."""
    box = QGroupBox(title)
    layout = QVBoxLayout(box)
    for i, widget in enumerate(widgets):
        is_last = i == len(widgets) - 1
        layout.addWidget(widget, 1 if (stretch_last and is_last) else 0)
    if not stretch_last:
        layout.addStretch()
    return box


class _SectionGrid:
    """
    One tab page. Places sections left to right on a grid of `COLUMNS` columns and wraps to a new row when a section
    does not fit.

    Twelve columns let a row hold four compact sections (span 3), three (span 4), two (span 6) or one (span 12).
    """

    COLUMNS = 12

    def __init__(self) -> None:
        self.page = QWidget()
        self._layout = QGridLayout(self.page)
        for column in range(self.COLUMNS):
            self._layout.setColumnStretch(column, 1)
        self._row = 0
        self._column = 0

    def add(self, section: QWidget, span: int) -> None:
        if self._column + span > self.COLUMNS:
            self._row += 1
            self._column = 0
        self._layout.addWidget(section, self._row, self._column, 1, span)
        self._column += span

    def finish(self, *, fill_height: bool = False) -> QWidget:
        """
        Return the page. Spare height goes to the last row with `fill_height`, otherwise to an empty row below it, so
        the sections keep their natural height.
        """
        self._layout.setRowStretch(self._row if fill_height else self._row + 1, 1)
        return self.page


def _native_reference() -> QGroupBox:
    """Widgets drawn entirely by the style, to compare the custom widgets with."""
    box = QGroupBox("Native widgets for comparison")
    layout = QHBoxLayout(box)
    check_box = QCheckBox("Check box")
    check_box.setChecked(True)
    radio_button = QRadioButton("Radio button")
    radio_button.setChecked(True)
    combo_box = QComboBox()
    combo_box.addItems(["Combo box", "Second item"])
    for widget in (check_box, radio_button, QPushButton("Push button"), combo_box, QSlider(Qt.Orientation.Horizontal)):
        layout.addWidget(widget)
    return box


def _style_toolbar(app: QApplication) -> QToolBar:
    """Toolbar that switches the application style and the color scheme while the gallery is open."""
    toolbar = QToolBar("Appearance")
    toolbar.setMovable(False)

    style_box = QComboBox()
    style_box.addItems(QStyleFactory.keys())
    style_box.setCurrentIndex(style_box.findText(app.style().name(), Qt.MatchFlag.MatchFixedString))
    style_box.textActivated.connect(lambda name: QApplication.setStyle(name))

    scheme_box = QComboBox()
    for label, scheme in (
        ("System", Qt.ColorScheme.Unknown),
        ("Light", Qt.ColorScheme.Light),
        ("Dark", Qt.ColorScheme.Dark),
    ):
        scheme_box.addItem(label, scheme)
    # Has an effect where the platform plugin supports explicit color schemes (Windows, macOS, most Linux desktops).
    scheme_box.activated.connect(lambda index: app.styleHints().setColorScheme(scheme_box.itemData(index)))

    toolbar.addWidget(QLabel(" Style: "))
    toolbar.addWidget(style_box)
    toolbar.addWidget(QLabel("  Color scheme: "))
    toolbar.addWidget(scheme_box)
    return toolbar


def _inputs_page() -> QWidget:
    """Value and selection widgets: combo boxes, buttons, switches, sliders, spin box and command bar."""
    grid = _SectionGrid()

    # GroupedComboBox
    grouped_combo_box = GroupedComboBox()
    grouped_combo_box.add_parent_item("Group 1")
    grouped_combo_box.add_child_item("Item 1", EnumA.A)
    grouped_combo_box.add_child_item("Item 2", EnumA.B)
    grouped_combo_box.add_child_item("Item 3", EnumA.C)
    grouped_combo_box.add_separator()
    grouped_combo_box.add_parent_item("Group 2")
    grouped_combo_box.add_child_item("Item 4", EnumA.A.value)
    grouped_combo_box.add_child_item("Item 5", EnumA.B.value)
    grouped_combo_box.add_child_item("Item 6", EnumA.C.value)
    grouped_combo_box.currentIndexChanged.connect(
        lambda: print(f"Selected item: {grouped_combo_box.currentText()}, item data: {grouped_combo_box.currentData()}")
    )
    grid.add(_section("GroupedComboBox", grouped_combo_box), span=3)

    # EnumComboBox
    enum_combo_box = EnumComboBox(enum_class=EnumA)
    enum_combo_box_2 = EnumComboBox(enum_class=SettingEnum, allow_none=True)
    enum_combo_box_2.sig_current_enum_changed.connect(lambda value: print(f"Selected enum: {value}"))
    btn_toggle_none = QPushButton("Toggle allowNone on second combo box")
    btn_toggle_none.clicked.connect(lambda: enum_combo_box_2.set_allow_none(not enum_combo_box_2.get_allow_none()))
    grid.add(_section("EnumComboBox", btn_toggle_none, enum_combo_box, enum_combo_box_2), span=3)

    # ColorPickerButton
    color_picker = ColorPickerButton()
    color_picker.setFlat(True)
    color_picker.sig_color_changed.connect(lambda color: print(f"Color 1: {color.name()}"))

    color_picker2 = ColorPickerButton(show_alpha=True, show_icon=False)
    color_picker2.sig_color_changed.connect(lambda color: print(f"Color 2: {color.name(QColor.NameFormat.HexArgb)}"))

    btn_set_invalid_color = QPushButton("Set Invalid Color (ignored)")
    btn_set_invalid_color.clicked.connect(lambda: color_picker.set_color(QColor("invalid_color")))
    grid.add(_section("ColorPickerButton", color_picker, color_picker2, btn_set_invalid_color), span=3)

    # ToggleSwitch / AnimatedToggleSwitch. Without color arguments the switches take their colors from the palette.
    toggle = ToggleSwitch()
    animated_toggle = AnimatedToggleSwitch()
    custom_toggle = AnimatedToggleSwitch(checked_color="#1abc9c")
    disabled_toggle = ToggleSwitch()
    disabled_toggle.setChecked(True)
    disabled_toggle.setEnabled(False)
    toggle_form = QWidget()
    toggle_layout = QFormLayout(toggle_form)
    toggle_layout.setContentsMargins(0, 0, 0, 0)
    toggle_layout.addRow("ToggleSwitch", toggle)
    toggle_layout.addRow("AnimatedToggleSwitch", animated_toggle)
    toggle_layout.addRow('checked_color="#1abc9c"', custom_toggle)
    toggle_layout.addRow("Disabled", disabled_toggle)
    grid.add(_section("ToggleSwitch / AnimatedToggleSwitch", toggle_form), span=3)

    # LabeledSlider
    labeled_slider_1 = LabeledSlider(title="Slider 1", title_pos=LabeledSlider.TitleLabelPosition.TOP_LEFT)
    labeled_slider_1.setRange(-1_000, 1_000)
    labeled_slider_2 = LabeledSlider(title="Slider 2", title_pos=LabeledSlider.TitleLabelPosition.BOTTOM_CENTER)
    labeled_slider_3 = LabeledSlider(title="Slider 3", title_pos=LabeledSlider.TitleLabelPosition.RIGHT)
    labeled_slider_3.setRange(0, 1000)
    labeled_slider_3.slider.setSingleStep(100)
    labeled_slider_3.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
    grid.add(_section("LabeledSlider", labeled_slider_1, labeled_slider_2, labeled_slider_3), span=3)

    # CommandBar
    command_bar = CommandBar()
    action1 = QAction(get_icon("MoreHorizontal"), "Action 1", command_bar)
    action2 = QAction(get_icon("Settings"), "Action 2", command_bar)
    action3 = QAction(get_icon("ArrowReset"), "Action 3", command_bar)
    for action in (action1, action2, action3):
        action.triggered.connect(lambda _=False, a=action: print(f"{a.text()} triggered"))
    command_bar.addActions([action1, action2])
    command_bar.addSeparator()
    command_bar.addAction(action3)

    fill_toggle = QCheckBox("Fill")
    fill_toggle.setChecked(True)
    fill_toggle.toggled.connect(command_bar.set_fill)
    align_right = QCheckBox("Align right (when not filling)")
    align_right.toggled.connect(
        lambda checked: command_bar.set_alignment(
            Qt.AlignmentFlag.AlignRight if checked else Qt.AlignmentFlag.AlignLeft
        )
    )
    btn_rename = QPushButton("Rename Action 1 (forces a layout pass)")
    btn_rename.clicked.connect(lambda: action1.setText(action1.text() + "!"))
    grid.add(_section("CommandBar", command_bar, fill_toggle, align_right, btn_rename), span=3)

    # DecimalSpinBox
    decimal_spin_box = DecimalSpinBox()
    decimal_spin_box.setRange(0, 100)
    decimal_spin_box.setDecimals(2)
    decimal_spin_box.setValue(50.25)
    decimal_spin_box.setSuffix(" mm")
    decimal_spin_box.setKeyboardTracking(False)

    output = QTextEdit()
    output.setReadOnly(True)
    output.setPlaceholderText("Emitted values")
    output.setMinimumHeight(80)
    decimal_spin_box.valueChanged.connect(lambda value: output.append(str(value)))

    min_input = LabeledSlider(title="Minimum", title_pos=LabeledSlider.TitleLabelPosition.TOP_LEFT)
    min_input.setRange(-1_000, 1_000)
    min_input.setValue(0)
    min_input.valueChanged.connect(decimal_spin_box.setMinimum)

    max_input = LabeledSlider(title="Maximum", title_pos=LabeledSlider.TitleLabelPosition.TOP_CENTER)
    max_input.setRange(-1_000, 1_000)
    max_input.setValue(100)
    max_input.valueChanged.connect(decimal_spin_box.setMaximum)

    step_input = LabeledSlider(title="Step Size", title_pos=LabeledSlider.TitleLabelPosition.LEFT)
    step_input.setRange(1, 1_000)
    step_input.setValue(10)
    step_input.valueChanged.connect(decimal_spin_box.setSingleStep)

    decimals_input = LabeledSlider(title="Decimals", title_pos=LabeledSlider.TitleLabelPosition.LEFT)
    decimals_input.setRange(0, 6)
    decimals_input.setValue(2)
    decimals_input.valueChanged.connect(decimal_spin_box.setDecimals)

    kbdtracking_input = QCheckBox("Keyboard Tracking")
    kbdtracking_input.toggled.connect(decimal_spin_box.setKeyboardTracking)

    correction_method_input = EnumComboBox(enum_class=QAbstractSpinBox.CorrectionMode)
    correction_method_input.sig_current_enum_changed.connect(decimal_spin_box.setCorrectionMode)

    # The spin box and its output on the left, the controls on the right: one column would set the page height.
    controls = QWidget()
    controls_layout = QVBoxLayout(controls)
    controls_layout.setContentsMargins(0, 0, 0, 0)
    for widget in (min_input, max_input, step_input, decimals_input, kbdtracking_input, correction_method_input):
        controls_layout.addWidget(widget)
    controls_layout.addStretch()
    playground = QWidget()
    playground_layout = QGridLayout(playground)
    playground_layout.setContentsMargins(0, 0, 0, 0)
    playground_layout.addWidget(decimal_spin_box, 0, 0)
    playground_layout.addWidget(output, 1, 0)
    playground_layout.addWidget(controls, 0, 1, 2, 1)
    playground_layout.setRowStretch(1, 1)
    grid.add(_section("DecimalSpinBox", playground, stretch_last=True), span=6)
    return grid.finish(fill_height=True)


def _containers_page(window: QMainWindow) -> QWidget:
    """Widgets that hold other widgets or cover them: setting cards, collapsible sections, message box, overlay."""
    grid = _SectionGrid()

    # SettingCard
    setting_widget = EnumComboBox(enum_class=SettingEnum)
    setting_widget.set_current_enum(SettingEnum.SETTING_B)
    setting_card = SettingCard(
        title="Example Setting",
        editor_widget=setting_widget,
        description="This is a setting card with EnumComboBox as the editor widget",
        icon=get_icon("Settings"),
    )
    setting_card.sig_reset_clicked.connect(lambda: setting_widget.set_current_enum(SettingEnum.DEFAULT))
    plain_card = SettingCard(title="Card without description or icon", editor_widget=ToggleSwitch())
    disabled_card = SettingCard(title="Disabled card", description="Follows the palette's disabled colors")
    disabled_card.set_editor_widget(DecimalSpinBox())
    disabled_card.setEnabled(False)
    grid.add(_section("SettingCard", setting_card, plain_card, disabled_card), span=6)

    # CollapsibleWidget
    acquisition_form = QWidget()
    acquisition_layout = QFormLayout(acquisition_form)
    acquisition_layout.addRow("Sampling rate", QSpinBox())
    acquisition_layout.addRow("Channels", QSpinBox())
    acquisition_layout.addRow("Trigger", QCheckBox("Start on rising edge"))
    animated_section = CollapsibleWidget(title="Acquisition (animated)", content_widget=acquisition_form)
    animated_section.sig_expanded_changed.connect(lambda expanded: print(f"Acquisition expanded: {expanded}"))

    notes = QLabel("The content keeps its height while it slides open. " * 6)
    notes.setWordWrap(True)
    instant_section = CollapsibleWidget(title="Notes (animated=False)", content_widget=notes, animated=False)

    log_edit = QTextEdit("An expanding content widget makes the expanded section expanding as well.")
    log_edit.setMinimumHeight(100)
    log_section = CollapsibleWidget(
        title="Log (expanded, content takes the spare height)", content_widget=log_edit, expanded=True
    )
    disabled_section = CollapsibleWidget(title="Disabled section", content_widget=QLabel("Not reachable"))
    disabled_section.setEnabled(False)
    grid.add(
        _section(
            "CollapsibleWidget", animated_section, instant_section, disabled_section, log_section, stretch_last=True
        ),
        span=6,
    )

    # ResizableMessageBox
    btn_info = QPushButton("Information")
    btn_info.clicked.connect(lambda: ResizableMessageBox.information(window, "Information", "Everything is fine."))
    btn_question = QPushButton("Question")
    btn_question.clicked.connect(
        lambda: print("Answer:", ResizableMessageBox.question(window, "Question", "Continue?").name)
    )
    btn_exception = QPushButton("Exception with traceback")
    btn_exception.clicked.connect(
        lambda: ResizableMessageBox.from_exception(
            window, "Unhandled Exception", "An unexpected error occurred.", _make_exception()
        )
    )
    grid.add(_section("ResizableMessageBox", btn_info, btn_question, btn_exception), span=4)

    # OverlayWidget
    base_widget = QTextEdit("This is the base widget")
    base_widget.setMinimumHeight(150)
    overlay_widget = OverlayWidget(base_widget)
    overlay_widget.set_text("Running...")
    overlay_button = QPushButton("Toggle Overlay")
    overlay_button.clicked.connect(lambda: overlay_widget.setVisible(overlay_widget.isHidden()))
    grid.add(_section("OverlayWidget", overlay_button, base_widget, stretch_last=True), span=8)

    # The last row gives up height when a collapsible section opens, so the page keeps fitting the window.
    return grid.finish(fill_height=True)


def _data_trees_page() -> QWidget:
    grid = _SectionGrid()
    grid.add(_section("DataTreeWidget", DataTreeWidget(data=_example_data()), stretch_last=True), span=6)
    searchable_data_tree = SearchableDataTreeWidget(allow_edit=True)
    searchable_data_tree.set_data(_example_data())
    grid.add(_section("SearchableDataTreeWidget", searchable_data_tree, stretch_last=True), span=6)
    return grid.finish(fill_height=True)


def _jupyter_page(app: QApplication, window: QMainWindow) -> QWidget:
    """The console of the optional ``jupyter`` extra, or a hint how to install it."""
    grid = _SectionGrid()
    try:
        from pyside_widgets import JupyterConsoleWindow
    except ImportError:
        grid.add(_section("JupyterConsoleWindow", QLabel("Install the 'jupyter' extra to see the console.")), span=12)
        return grid.finish()
    jupyter_console = JupyterConsoleWindow(namespace={"app": app, "window": window})
    jupyter_console.console.execute("print('Hello from Jupyter Console!')", True)
    grid.add(_section("JupyterConsoleWindow", jupyter_console, stretch_last=True), span=12)
    return grid.finish(fill_height=True)


def _scrollable(page: QWidget) -> QScrollArea:
    """
    Frameless scroll area around a tab page. It shows scroll bars only when the window is smaller than the page, for
    example on a screen lower than the page's minimum height. Without it the controls at the bottom would be out of
    reach there.
    """
    scroll_area = QScrollArea()
    scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
    scroll_area.setWidgetResizable(True)
    # Let the tab pane of the style show through, as it does behind a page added without a scroll area.
    scroll_area.viewport().setAutoFillBackground(False)
    scroll_area.setWidget(page)
    return scroll_area


def build_gallery(app: QApplication) -> QMainWindow:
    """Build the gallery window without showing it."""
    window = QMainWindow()
    window.setWindowTitle("Widget Gallery")
    window.addToolBar(_style_toolbar(app))

    tabs = QTabWidget()
    tabs.addTab(_scrollable(_inputs_page()), "Inputs")
    tabs.addTab(_scrollable(_containers_page(window)), "Containers and dialogs")
    tabs.addTab(_scrollable(_data_trees_page()), "Data trees")
    tabs.addTab(_scrollable(_jupyter_page(app, window)), "Jupyter console")

    central = QWidget()
    layout = QVBoxLayout(central)
    layout.addWidget(_native_reference())
    layout.addWidget(tabs, 1)
    window.setCentralWidget(central)
    window.resize(1400, 900)
    return window


def main() -> None:
    # No style is forced: the gallery starts in the platform's default style. Qt reads "-style <name>" from argv.
    app = QApplication(sys.argv)
    window = build_gallery(app)
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
