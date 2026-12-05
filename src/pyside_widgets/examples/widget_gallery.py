"""
Tabbed demo of every widget in the package. Run with ``uv run pw-demo``.

The toolbar switches the application style and the color scheme at runtime, to check that every widget follows.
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
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QRadioButton,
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


def _vbox_tab(*widgets: QWidget, stretch_last: bool = False) -> QWidget:
    container = QWidget()
    layout = QVBoxLayout(container)
    for i, widget in enumerate(widgets):
        is_last = i == len(widgets) - 1
        layout.addWidget(widget, 1 if (stretch_last and is_last) else 0)
    if not stretch_last:
        layout.addStretch()
    return container


def _native_reference() -> QGroupBox:
    """Widgets drawn entirely by the style, to compare the custom widgets of a tab with."""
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


def build_gallery(app: QApplication) -> QMainWindow:
    """Build the gallery window without showing it."""
    window = QMainWindow()
    window.setWindowTitle("Widget Gallery")
    window.addToolBar(_style_toolbar(app))
    tabs = QTabWidget()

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
    tabs.addTab(_vbox_tab(grouped_combo_box), "GroupedComboBox")

    # JupyterConsoleWindow (optional dependency)
    try:
        from pyside_widgets import JupyterConsoleWindow
    except ImportError:
        tabs.addTab(_vbox_tab(QLabel("Install the 'jupyter' extra to see the console.")), "Jupyter")
    else:
        jupyter_console = JupyterConsoleWindow(style="lightbg", namespace={"app": app, "window": window})
        jupyter_console.console.execute("print('Hello from Jupyter Console!')", True)
        tabs.addTab(jupyter_console, "JupyterConsoleWindow")

    # OverlayWidget
    base_widget = QTextEdit("This is the base widget")
    overlay_widget = OverlayWidget(base_widget)
    overlay_widget.set_text("Running...")
    overlay_button = QPushButton("Toggle Overlay")
    overlay_button.clicked.connect(lambda: overlay_widget.setVisible(overlay_widget.isHidden()))
    tabs.addTab(_vbox_tab(overlay_button, base_widget, stretch_last=True), "OverlayWidget")

    # EnumComboBox
    enum_combo_box = EnumComboBox(enum_class=EnumA)
    enum_combo_box_2 = EnumComboBox(enum_class=SettingEnum, allow_none=True)
    enum_combo_box_2.sig_current_enum_changed.connect(lambda value: print(f"Selected enum: {value}"))
    btn_toggle_none = QPushButton("Toggle allowNone on second combo box")
    btn_toggle_none.clicked.connect(lambda: enum_combo_box_2.set_allow_none(not enum_combo_box_2.get_allow_none()))
    tabs.addTab(_vbox_tab(btn_toggle_none, enum_combo_box, enum_combo_box_2), "EnumComboBox")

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
    tabs.addTab(_vbox_tab(setting_card, plain_card, disabled_card, _native_reference()), "SettingCard")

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

    log_section = CollapsibleWidget(
        title="Log (expanded, content takes the spare height)",
        content_widget=QTextEdit("An expanding content widget makes the expanded section expanding as well."),
        expanded=True,
    )
    disabled_section = CollapsibleWidget(title="Disabled section", content_widget=QLabel("Not reachable"))
    disabled_section.setEnabled(False)
    tabs.addTab(
        _vbox_tab(
            animated_section, instant_section, disabled_section, _native_reference(), log_section, stretch_last=True
        ),
        "CollapsibleWidget",
    )

    # DataTreeWidget / SearchableDataTreeWidget
    tabs.addTab(_vbox_tab(DataTreeWidget(data=_example_data()), stretch_last=True), "DataTreeWidget")
    searchable_data_tree = SearchableDataTreeWidget(allow_edit=True)
    searchable_data_tree.set_data(_example_data())
    tabs.addTab(_vbox_tab(searchable_data_tree, stretch_last=True), "SearchableDataTreeWidget")

    # DecimalSpinBox
    decimal_spin_box = DecimalSpinBox()
    decimal_spin_box.setRange(0, 100)
    decimal_spin_box.setDecimals(2)
    decimal_spin_box.setValue(50.25)
    decimal_spin_box.setSuffix(" mm")
    decimal_spin_box.setKeyboardTracking(False)

    output = QTextEdit()
    output.setReadOnly(True)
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

    tabs.addTab(
        _vbox_tab(
            decimal_spin_box,
            output,
            min_input,
            max_input,
            step_input,
            decimals_input,
            kbdtracking_input,
            correction_method_input,
        ),
        "DecimalSpinBox",
    )

    # LabeledSlider
    labeled_slider_1 = LabeledSlider(title="Slider 1", title_pos=LabeledSlider.TitleLabelPosition.TOP_LEFT)
    labeled_slider_1.setRange(-1_000, 1_000)
    labeled_slider_2 = LabeledSlider(title="Slider 2", title_pos=LabeledSlider.TitleLabelPosition.BOTTOM_CENTER)
    labeled_slider_3 = LabeledSlider(title="Slider 3", title_pos=LabeledSlider.TitleLabelPosition.RIGHT)
    labeled_slider_3.setRange(0, 1000)
    labeled_slider_3.slider.setSingleStep(100)
    labeled_slider_3.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
    tabs.addTab(_vbox_tab(labeled_slider_1, labeled_slider_2, labeled_slider_3), "LabeledSlider")

    # ColorPickerButton
    color_picker = ColorPickerButton()
    color_picker.setFlat(True)
    color_picker.sig_color_changed.connect(lambda color: print(f"Color 1: {color.name()}"))

    color_picker2 = ColorPickerButton(show_alpha=True, show_icon=False)
    color_picker2.sig_color_changed.connect(lambda color: print(f"Color 2: {color.name(QColor.NameFormat.HexArgb)}"))

    btn_set_invalid_color = QPushButton("Set Invalid Color (ignored)")
    btn_set_invalid_color.clicked.connect(lambda: color_picker.set_color(QColor("invalid_color")))
    tabs.addTab(_vbox_tab(color_picker, color_picker2, btn_set_invalid_color, _native_reference()), "ColorPickerButton")

    # ToggleSwitch / AnimatedToggleSwitch. Without color arguments the switches take their colors from the palette.
    toggle = ToggleSwitch()
    animated_toggle = AnimatedToggleSwitch()
    custom_toggle = AnimatedToggleSwitch(checked_color="#1abc9c")
    disabled_toggle = ToggleSwitch()
    disabled_toggle.setChecked(True)
    disabled_toggle.setEnabled(False)
    tabs.addTab(
        _vbox_tab(
            QLabel("ToggleSwitch"),
            toggle,
            QLabel("AnimatedToggleSwitch"),
            animated_toggle,
            QLabel('AnimatedToggleSwitch(checked_color="#1abc9c")'),
            custom_toggle,
            QLabel("Disabled"),
            disabled_toggle,
            _native_reference(),
        ),
        "Toggle / AnimatedToggle",
    )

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
    btn_rename = QPushButton("Rename Action 1 (forces a toolbar layout pass)")
    btn_rename.clicked.connect(lambda: action1.setText(action1.text() + "!"))
    tabs.addTab(_vbox_tab(command_bar, fill_toggle, align_right, btn_rename), "CommandBar")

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
    tabs.addTab(_vbox_tab(btn_info, btn_question, btn_exception), "ResizableMessageBox")

    window.setCentralWidget(tabs)
    window.resize(1200, 800)
    return window


def main() -> None:
    # No style is forced: the gallery starts in the platform's default style. Qt reads "-style <name>" from argv.
    app = QApplication(sys.argv)
    window = build_gallery(app)
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
