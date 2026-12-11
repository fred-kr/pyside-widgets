"""
The widgets that paint themselves take everything from the active style and palette, and follow a change at runtime.

Styles that only exist on Windows (``windowsvista``, ``windows11``) are covered when the tests run there; the other
platforms skip them.
"""

import importlib.util

import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QAction, QColor, QImage, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QLayout,
    QMessageBox,
    QProxyStyle,
    QSpinBox,
    QStyle,
    QStyleFactory,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from pyside_widgets import (
    AnimatedToggleSwitch,
    CollapsibleWidget,
    ColorPickerButton,
    CommandBar,
    DecimalSpinBox,
    GroupedComboBox,
    IndeterminateSpinner,
    LabeledSlider,
    OverlayWidget,
    ResizableMessageBox,
    SearchableDataTreeWidget,
    SettingCard,
    ToggleSwitch,
)
from pyside_widgets import toggle_switch as toggle_switch_module
from pyside_widgets._icons import get_icon
from pyside_widgets._style import style_name

Role = QPalette.ColorRole
Group = QPalette.ColorGroup
Metric = QStyle.PixelMetric

STYLES = ["Fusion", "Windows", "windowsvista", "windows11"]
MAGENTA = QColor(255, 0, 255)
GREEN = QColor(0, 160, 0)


def _require_style(name: str) -> None:
    if name.lower() not in [key.lower() for key in QStyleFactory.keys()]:
        pytest.skip(f"the {name} style does not exist on this platform")


def _dark_palette() -> QPalette:
    palette = QPalette(QColor(53, 53, 53), QColor(50, 50, 50))
    for role in (Role.Text, Role.WindowText, Role.ButtonText, Role.HighlightedText):
        palette.setColor(role, QColor(255, 255, 255))
    palette.setColor(Role.Base, QColor(36, 36, 36))
    palette.setColor(Role.Highlight, QColor(48, 140, 198))
    palette.setColor(Role.Accent, QColor(48, 140, 198))
    return palette


def _with_accent(color: QColor) -> QPalette:
    palette = QApplication.palette()
    palette.setColor(Role.Accent, color)
    return palette


def _layout(widget: QWidget) -> QLayout:
    layout = widget.layout()
    assert layout is not None
    return layout


def _image(widget: QWidget) -> QImage:
    return widget.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)


def _colors(image: QImage) -> set[int]:
    return {image.pixel(x, y) for x in range(image.width()) for y in range(image.height())}


class _MetricStyle(QProxyStyle):
    """The application's style with some pixel metrics and style hints replaced."""

    def __init__(self, metrics: dict[QStyle.PixelMetric, int], hints: dict[QStyle.StyleHint, int] | None = None):
        super().__init__(QApplication.style().name())
        self.metrics = metrics
        self.hints = hints or {}

    def pixelMetric(self, metric, option=None, widget=None):
        if metric in self.metrics:
            return self.metrics[metric]
        return super().pixelMetric(metric, option, widget)

    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint in self.hints:
            return self.hints[hint]
        return super().styleHint(hint, option, widget, returnData)


class _RecordingStyle(QProxyStyle):
    """The application's style, recording the primitives it is asked to draw."""

    def __init__(self) -> None:
        super().__init__(QApplication.style().name())
        self.primitives: list[QStyle.PrimitiveElement] = []

    def drawPrimitive(self, element, option, painter, widget=None):
        self.primitives.append(element)
        super().drawPrimitive(element, option, painter, widget)


@pytest.fixture
def appearance(qapp):
    """Restores the application style and palette after a test that changes them."""
    style = QApplication.style().name()
    palette = QApplication.palette()
    yield
    QApplication.setStyle(style)
    QApplication.setPalette(palette)


@pytest.fixture
def pill_style(monkeypatch):
    """Makes the switch draw as in the styles without rectangular controls (windows11, windowsvista, macOS)."""
    monkeypatch.setattr(toggle_switch_module, "style_name", lambda style: "windows11")


# Every widget, every style


def _gallery(qtbot) -> tuple[QWidget, dict[str, QWidget]]:
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)

    checked_switch = ToggleSwitch()
    checked_switch.setChecked(True)
    disabled_switch = ToggleSwitch()
    disabled_switch.setEnabled(False)
    combo = GroupedComboBox()
    combo.add_parent_item("Group")
    combo.add_child_item("Item")
    combo.add_separator()
    bar = CommandBar()
    bar.addAction(QAction(get_icon("Settings"), "Action", bar))
    slider = LabeledSlider(title="Slider", title_pos=LabeledSlider.TitleLabelPosition.LEFT)
    disabled_slider = LabeledSlider(title="Disabled")
    disabled_slider.setEnabled(False)
    covered = QWidget()
    covered.setMinimumHeight(120)
    overlay = OverlayWidget(covered)
    overlay.set_text("Busy")
    dialog = ResizableMessageBox(QMessageBox.Icon.Warning, "Title", "Text", detail_text="Detail")
    dialog.setWindowFlags(Qt.WindowType.Widget)

    widgets: dict[str, QWidget] = {
        "ToggleSwitch": checked_switch,
        "ToggleSwitch (disabled)": disabled_switch,
        "AnimatedToggleSwitch": AnimatedToggleSwitch(),
        "SettingCard": SettingCard(
            title="Title", description="Description", icon=get_icon("Settings"), editor_widget=QSpinBox()
        ),
        "CollapsibleWidget": CollapsibleWidget(title="Title", content_widget=QSpinBox(), expanded=True),
        "CollapsibleWidget (collapsed)": CollapsibleWidget(title="Title", content_widget=QSpinBox()),
        "ColorPickerButton": ColorPickerButton(),
        "ColorPickerButton (background)": ColorPickerButton(show_icon=False),
        "GroupedComboBox": combo,
        "CommandBar": bar,
        "LabeledSlider": slider,
        "LabeledSlider (disabled)": disabled_slider,
        "DecimalSpinBox": DecimalSpinBox(),
        "IndeterminateSpinner": IndeterminateSpinner(),
        "SearchableDataTreeWidget": SearchableDataTreeWidget(),
        "OverlayWidget": covered,
        "ResizableMessageBox": dialog,
    }
    for widget in widgets.values():
        layout.addWidget(widget)
    host.show()
    overlay.show_overlay()
    return host, widgets


@pytest.mark.parametrize("target", STYLES)
def test_every_widget_follows_a_runtime_style_and_palette_switch(qtbot, appearance, target):
    _require_style(target)
    start = "Windows" if target == "Fusion" else "Fusion"
    QApplication.setStyle(start)
    host, widgets = _gallery(qtbot)
    before = {name: _image(widget) for name, widget in widgets.items()}

    QApplication.setStyle(target)
    QApplication.setPalette(_dark_palette())
    QApplication.processEvents()

    for name, widget in widgets.items():
        assert style_name(widget.style()) == target.lower(), name
        assert _image(widget) != before[name], f"{name} looks the same after the switch"

    # And back again: nothing may be left over from the other style.
    QApplication.setStyle(start)
    QApplication.processEvents()
    for name, widget in widgets.items():
        assert style_name(widget.style()) == start.lower(), name
        widget.grab()


def test_style_name_sees_through_a_proxy_style_and_a_style_sheet(qtbot, appearance):
    QApplication.setStyle("Windows")
    widget = QWidget()
    qtbot.addWidget(widget)
    assert style_name(widget.style()) == "windows"

    proxy = _MetricStyle({})
    widget.setStyle(proxy)
    assert proxy.name() == ""
    assert style_name(widget.style()) == "windows"

    styled = QWidget()
    qtbot.addWidget(styled)
    styled.setStyleSheet("QWidget { margin: 1px; }")
    styled.ensurePolished()
    assert styled.style().name() == ""
    assert style_name(styled.style()) == "windows"
    assert style_name(None) == ""


# ToggleSwitch


def _track(switch: ToggleSwitch) -> QRect:
    return switch._track_rect()


def _unchecked_side(switch: ToggleSwitch) -> QPoint:
    """A point of the track the handle never covers while the switch is checked."""
    track = _track(switch)
    return QPoint(track.left() + track.height() // 2, track.center().y())


@pytest.mark.parametrize("style", ["Fusion", "Windows"])
def test_checked_switch_is_filled_with_the_accent_color(qtbot, appearance, style):
    QApplication.setStyle(style)
    QApplication.setPalette(_with_accent(MAGENTA))
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())

    assert MAGENTA.rgb() not in _colors(_image(switch))
    switch.setChecked(True)
    assert _image(switch).pixelColor(_unchecked_side(switch)) == MAGENTA

    # No color is cached: the next paint uses the new palette.
    QApplication.setPalette(_with_accent(GREEN))
    QApplication.processEvents()
    assert _image(switch).pixelColor(_unchecked_side(switch)) == GREEN


def test_pill_switch_is_filled_with_the_accent_color(qtbot, appearance, pill_style):
    QApplication.setPalette(_with_accent(MAGENTA))
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())

    assert MAGENTA.rgb() not in _colors(_image(switch))
    switch.setChecked(True)
    assert _image(switch).pixelColor(_unchecked_side(switch)) == MAGENTA

    QApplication.setPalette(_with_accent(GREEN))
    QApplication.processEvents()
    assert _image(switch).pixelColor(_unchecked_side(switch)) == GREEN


def test_pill_and_block_switch_look_different(qtbot, appearance, monkeypatch):
    QApplication.setStyle("Fusion")
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())
    block = _image(switch)
    monkeypatch.setattr(toggle_switch_module, "style_name", lambda style: "windows11")
    assert _image(switch) != block


@pytest.mark.parametrize("pill", [False, True], ids=["block", "pill"])
def test_explicit_switch_colors_override_the_palette(qtbot, appearance, monkeypatch, pill):
    if pill:
        monkeypatch.setattr(toggle_switch_module, "style_name", lambda style: "windows11")
    QApplication.setPalette(_with_accent(MAGENTA))
    switch = ToggleSwitch(bar_color=QColor(1, 2, 3), checked_color=GREEN)
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())

    track = _track(switch)
    checked_side = QPoint(track.right() - track.height() // 2, track.center().y())
    assert _image(switch).pixelColor(checked_side) == QColor(1, 2, 3)
    switch.setChecked(True)
    image = _image(switch)
    assert image.pixelColor(_unchecked_side(switch)) == GREEN
    assert MAGENTA.rgb() not in _colors(image)


def test_switch_size_follows_the_check_box_indicator_of_the_style(qtbot, appearance):
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    small = switch.sizeHint()

    style = _MetricStyle({Metric.PM_IndicatorHeight: 40})
    switch.setStyle(style)
    large = switch.sizeHint()
    assert large.height() > small.height() and large.height() >= 44
    assert large.width() > small.width()
    assert switch.minimumSizeHint() == large
    switch.resize(large)
    assert switch.hitButton(switch.rect().center())
    switch.grab()


def test_switch_size_differs_between_styles_with_different_indicators(qtbot, appearance):
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    hints = {}
    for name in ("Fusion", "Windows"):
        QApplication.setStyle(name)
        indicator = switch.style().pixelMetric(Metric.PM_IndicatorHeight, None, switch)
        hints[name] = switch.sizeHint()
        assert switch._track_size() == QSize(2 * (indicator + 4), indicator + 4)
    assert hints["Fusion"] != hints["Windows"]


def test_disabled_switch_uses_the_disabled_colors_of_the_palette(qtbot, appearance, pill_style):
    palette = _with_accent(MAGENTA)
    palette.setColor(Group.Disabled, Role.Accent, GREEN)
    QApplication.setPalette(palette)
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())
    switch.setChecked(True)
    switch.setEnabled(False)
    assert _image(switch).pixelColor(_unchecked_side(switch)) == GREEN


def test_disabled_switch_fades_when_the_palette_has_no_disabled_accent(qtbot, appearance, pill_style):
    palette = _with_accent(MAGENTA)
    palette.setColor(Group.Disabled, Role.Accent, MAGENTA)
    QApplication.setPalette(palette)
    switch = ToggleSwitch()
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())
    switch.setChecked(True)
    switch.setEnabled(False)
    faded = _image(switch).pixelColor(_unchecked_side(switch))
    assert faded != MAGENTA
    assert faded.green() > 0  # moved towards the window color


def test_animated_switch_does_not_animate_when_the_style_turns_animations_off(qtbot):
    switch = AnimatedToggleSwitch()
    qtbot.addWidget(switch)
    style = _MetricStyle({}, {QStyle.StyleHint.SH_Widget_Animation_Duration: 0})
    switch.setStyle(style)
    switch.show()

    switch.setChecked(True)
    assert switch.get_handle_position() == 1.0
    assert switch.animations_group.state() == switch.animations_group.State.Stopped


def test_running_switch_animation_ends_when_the_new_style_turns_animations_off(qtbot):
    switch = AnimatedToggleSwitch()
    qtbot.addWidget(switch)
    switch.show()
    switch.setChecked(True)
    assert switch.animations_group.state() == switch.animations_group.State.Running
    assert switch.get_handle_position() < 1.0

    style = _MetricStyle({}, {QStyle.StyleHint.SH_Widget_Animation_Duration: 0})
    switch.setStyle(style)
    assert switch.animations_group.state() == switch.animations_group.State.Stopped
    assert switch.get_handle_position() == 1.0


def test_animated_switch_pulse_stays_inside_the_widget(qtbot, appearance):
    switch = AnimatedToggleSwitch()
    qtbot.addWidget(switch)
    switch.resize(switch.sizeHint())
    assert switch.pulse_anim.endValue() <= switch.sizeHint().height() / 2

    style = _MetricStyle({Metric.PM_IndicatorHeight: 40})
    switch.setStyle(style)
    assert switch.pulse_anim.endValue() == pytest.approx(switch.sizeHint().height() / 2)


# SettingCard


def test_setting_card_frame_is_drawn_by_the_style(qtbot):
    card = SettingCard(title="Title")
    qtbot.addWidget(card)
    style = _RecordingStyle()
    card.setStyle(style)
    card.grab()
    assert QStyle.PrimitiveElement.PE_FrameGroupBox in style.primitives


def test_setting_card_metrics_follow_the_style(qtbot):
    card = SettingCard(title="Title", icon=get_icon("Settings"), editor_widget=QSpinBox())
    qtbot.addWidget(card)
    default_extent = card.style().pixelMetric(Metric.PM_SmallIconSize, None, card)
    assert card.get_icon_size() == QSize(default_extent, default_extent)

    style = _MetricStyle(
        {
            Metric.PM_SmallIconSize: 40,
            Metric.PM_LayoutLeftMargin: 31,
            Metric.PM_LayoutTopMargin: 17,
            Metric.PM_LayoutHorizontalSpacing: 23,
        }
    )
    card.setStyle(style)
    assert card.get_icon_size() == QSize(40, 40)
    assert _layout(card).contentsMargins().left() == 31
    assert _layout(card).contentsMargins().top() == 17
    assert _layout(card).spacing() == 23


def test_setting_card_keeps_an_explicit_icon_size_across_styles(qtbot):
    card = SettingCard(title="Title", icon=get_icon("Settings"))
    qtbot.addWidget(card)
    card.set_icon_size(QSize(24, 24))
    style = _MetricStyle({Metric.PM_SmallIconSize: 40})
    card.setStyle(style)
    assert card.get_icon_size() == QSize(24, 24)

    card.set_icon_size(QSize())  # back to the style
    assert card.get_icon_size() == QSize(40, 40)


# CollapsibleWidget


def test_collapsible_header_is_drawn_and_sized_by_the_style(qtbot):
    section = CollapsibleWidget(title="Title")
    qtbot.addWidget(section)
    header = section.btn_toggle
    small = header.sizeHint()

    style = _RecordingStyle()
    header.setStyle(style)
    header.grab()
    assert QStyle.PrimitiveElement.PE_IndicatorBranch in style.primitives

    metrics = _MetricStyle({Metric.PM_SmallIconSize: 40, Metric.PM_CheckBoxLabelSpacing: 30})
    header.setStyle(metrics)
    large = header.sizeHint()
    assert large.height() >= 40
    assert large.width() >= small.width() + 24  # the indicator grew by at least 24 px


def test_collapsible_animation_takes_the_duration_of_the_style(qtbot):
    section = CollapsibleWidget(title="Title", content_widget=QSpinBox())
    qtbot.addWidget(section)
    style = _MetricStyle({}, {QStyle.StyleHint.SH_Widget_Animation_Duration: 321})
    section.setStyle(style)
    section.show()
    section.expand()
    assert section._animation.duration() == 321
    assert section._animation.state() == section._animation.State.Running
    section.set_animated(False)


# ColorPickerButton


def test_color_swatch_follows_the_icon_size_of_the_style(qtbot):
    button = ColorPickerButton(color=QColor("#336699"))
    qtbot.addWidget(button)
    style = _MetricStyle({Metric.PM_ButtonIconSize: 37})
    button.setStyle(style)
    assert button.iconSize() == QSize(37, 37)
    assert button.icon().availableSizes() == [QSize(37, 37)]


def test_color_swatch_outline_follows_the_palette(qtbot, appearance):
    button = ColorPickerButton(color=QColor("#336699"))
    qtbot.addWidget(button)

    def outline() -> QColor:
        return button.icon().pixmap(button.iconSize()).toImage().pixelColor(0, 0)

    light = outline()
    QApplication.setPalette(_dark_palette())
    QApplication.processEvents()
    assert outline() != light
    palette = button.palette()
    assert outline().lightness() == pytest.approx(
        (palette.color(Role.Button).lightness() + palette.color(Role.ButtonText).lightness()) / 2, abs=2
    )


# OverlayWidget and IndeterminateSpinner


def test_overlay_colors_come_from_the_palette_until_set(qtbot, appearance):
    parent = QWidget()
    qtbot.addWidget(parent)
    parent.resize(300, 200)
    overlay = OverlayWidget(parent)

    def expected() -> QColor:
        color = QApplication.palette().color(Group.Active, Role.Window)
        color.setAlpha(overlay.get_bg_color().alpha())
        return color

    assert overlay.get_bg_color() == expected()
    assert 0 < overlay.get_bg_color().alpha() < 255
    assert overlay._text_color() == QApplication.palette().color(Group.Active, Role.WindowText)
    assert overlay.get_bar_color() == QApplication.palette().color(Group.Active, Role.Accent)

    QApplication.setPalette(_dark_palette())
    QApplication.processEvents()
    assert overlay.get_bg_color() == expected()
    assert overlay.get_bg_color().lightness() < 128
    assert overlay._text_color() == QColor(255, 255, 255)

    overlay.set_bg_color(QColor(255, 255, 0, 200))
    overlay.set_bar_color("red")
    QApplication.setPalette(_with_accent(MAGENTA))
    QApplication.processEvents()
    assert overlay.get_bg_color() == QColor(255, 255, 0, 200)
    assert overlay._text_color() == QColor(0, 0, 0)  # contrasts with the color that was set
    assert overlay.get_bar_color() == QColor("red")

    overlay.set_bg_color(None)
    overlay.set_bar_color(None)
    assert overlay.get_bg_color() == expected()
    assert overlay.get_bar_color() == MAGENTA


def test_overlay_message_scales_with_the_widget_font(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    overlay = OverlayWidget(parent)
    base = overlay.font().pointSizeF()
    assert overlay._text_font().pointSizeF() == pytest.approx(3 * base)

    font = overlay.font()
    font.setPointSizeF(2 * base)
    overlay.setFont(font)
    assert overlay._text_font().pointSizeF() == pytest.approx(6 * base)


def test_spinner_is_drawn_in_the_accent_color(qtbot, appearance):
    QApplication.setPalette(_with_accent(MAGENTA))
    spinner = IndeterminateSpinner(start=False)
    qtbot.addWidget(spinner)
    spinner.set_span_angle(180)
    assert MAGENTA.rgb() in _colors(_image(spinner))

    spinner.setEnabled(False)  # as on an overlay, which is disabled together with its parent
    assert MAGENTA.rgb() in _colors(_image(spinner))


# GroupedComboBox


def test_combo_separator_is_drawn_and_sized_by_the_style_of_the_view(qtbot):
    combo = GroupedComboBox()
    qtbot.addWidget(combo)
    combo.add_parent_item("Group")
    combo.add_child_item("Item")
    combo.add_separator()

    view = combo.view()
    style = _RecordingStyle()
    view.setStyle(style)
    delegate = combo.itemDelegate()
    option = QStyleOptionViewItem()
    option.initFrom(view)
    option.widget = view
    option.rect = QRect(0, 0, 100, 20)

    frame_width = style.pixelMetric(Metric.PM_DefaultFrameWidth, None, view)
    assert delegate.sizeHint(option, combo.model().index(2, 0)).height() == frame_width + 4

    image = QImage(100, 20, QImage.Format.Format_ARGB32_Premultiplied)
    with QPainter(image) as painter:
        delegate.paint(painter, option, combo.model().index(2, 0))
    assert style.primitives == [QStyle.PrimitiveElement.PE_IndicatorToolBarSeparator]


def test_combo_child_indent_follows_the_icon_size_of_the_style(qtbot):
    combo = GroupedComboBox()
    qtbot.addWidget(combo)
    combo.add_child_item("Item")
    view = combo.view()
    delegate = combo.itemDelegate()
    option = QStyleOptionViewItem()
    option.initFrom(view)
    option.widget = view
    index = combo.model().index(0, 0)
    narrow = delegate.sizeHint(option, index).width()

    style = _MetricStyle({Metric.PM_SmallIconSize: 16 + 30})
    view.setStyle(style)
    assert delegate.sizeHint(option, index).width() == narrow + 30


# CommandBar


def test_command_bar_icon_size_follows_the_style_until_set(qtbot):
    bar = CommandBar()
    qtbot.addWidget(bar)
    extent = bar.style().pixelMetric(Metric.PM_SmallIconSize, None, bar)
    assert bar.iconSize() == QSize(extent, extent)

    first = _MetricStyle({Metric.PM_SmallIconSize: 40})
    bar.setStyle(first)
    assert bar.iconSize() == QSize(40, 40)

    bar.setIconSize(QSize(24, 24))
    second = _MetricStyle({Metric.PM_SmallIconSize: 50})
    bar.setStyle(second)
    assert bar.iconSize() == QSize(24, 24)

    bar.setIconSize(QSize())  # back to the style
    assert bar.iconSize() == QSize(50, 50)


def test_command_bar_keeps_an_explicit_icon_size_that_equals_the_style_size(qtbot):
    bar = CommandBar()
    qtbot.addWidget(bar)
    extent = bar.style().pixelMetric(Metric.PM_SmallIconSize, None, bar)
    bar.setIconSize(QSize(extent, extent))
    style = _MetricStyle({Metric.PM_SmallIconSize: extent + 20})
    bar.setStyle(style)
    assert bar.iconSize() == QSize(extent, extent)


def test_command_bar_too_narrow_for_its_spacing_stays_inside_the_area_of_the_style(qtbot):
    bar = CommandBar()
    qtbot.addWidget(bar)
    bar.addAction(QAction("First", bar))
    separator = bar.widgetForAction(bar.addSeparator())
    bar.addAction(QAction("Second", bar))
    style = _MetricStyle(
        {Metric.PM_ToolBarItemMargin: 3, Metric.PM_ToolBarFrameWidth: 1, Metric.PM_ToolBarItemSpacing: 6}
    )
    bar.setStyle(style)
    margins = _layout(bar).contentsMargins()
    # Room for the separator and 5 px more: less than the two spacings of 6 px.
    bar.resize(margins.left() + separator.sizeHint().width() + 5 + margins.right(), 40)
    bar._relayout()

    widgets = [bar.widgetForAction(action) for action in bar.actions()]
    assert widgets[0].x() == margins.left()
    assert widgets[-1].geometry().right() + 1 == bar.width() - margins.right()
    assert sum(widget.width() for widget in widgets) == separator.sizeHint().width() + 5


def test_command_bar_buttons_stay_inside_the_margins_of_the_style(qtbot):
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(600, 200)
    layout = QVBoxLayout(host)
    layout.setContentsMargins(0, 0, 0, 0)
    bar = CommandBar()
    layout.addWidget(bar)
    actions = [QAction(f"Action {i}", bar) for i in range(3)]
    bar.addActions(actions)
    style = _MetricStyle(
        {Metric.PM_ToolBarItemMargin: 5, Metric.PM_ToolBarFrameWidth: 2, Metric.PM_ToolBarItemSpacing: 3}
    )
    bar.setStyle(style)
    host.show()
    qtbot.waitUntil(lambda: bar.width() == 600)
    qtbot.wait(50)  # lets the posted LayoutRequest run

    buttons = [bar.widgetForAction(action) for action in actions]
    assert buttons[0].x() == 7
    assert buttons[0].y() == 7
    assert buttons[-1].geometry().right() + 1 == 600 - 7
    assert buttons[0].geometry().bottom() + 1 == bar.height() - 7
    assert buttons[1].x() - (buttons[0].geometry().right() + 1) == 3


# ResizableMessageBox


def test_message_box_icon_is_renewed_on_a_style_change(qtbot):
    dialog = ResizableMessageBox(QMessageBox.Icon.Warning, "Title", "Text")
    qtbot.addWidget(dialog)
    extent = dialog.style().pixelMetric(Metric.PM_MessageBoxIconSize, None, dialog)
    assert dialog._icon_label.pixmap().deviceIndependentSize().toSize() == QSize(extent, extent)

    style = _MetricStyle({Metric.PM_MessageBoxIconSize: extent + 20})
    dialog.setStyle(style)
    assert dialog._icon_label.pixmap().deviceIndependentSize().toSize() == QSize(extent + 20, extent + 20)
    assert dialog.get_icon() == QMessageBox.Icon.Warning


def test_message_box_margins_come_from_the_style(qtbot):
    dialog = ResizableMessageBox(QMessageBox.Icon.Warning, "Title", "Text")
    qtbot.addWidget(dialog)
    style = _MetricStyle({Metric.PM_LayoutLeftMargin: 29, Metric.PM_LayoutBottomMargin: 27})
    dialog.setStyle(style)
    margins = _layout(dialog).contentsMargins()
    assert (margins.left(), margins.bottom()) == (29, 27)


# LabeledSlider


def test_slider_title_gap_follows_the_spacing_of_the_style(qtbot):
    slider = LabeledSlider(title="Title", title_pos=LabeledSlider.TitleLabelPosition.LEFT)
    qtbot.addWidget(slider)
    assert slider._title_gap is not None
    assert slider._title_gap.sizeHint().width() == _layout(slider).spacing()

    style = _MetricStyle({Metric.PM_LayoutHorizontalSpacing: 21})
    slider.setStyle(style)
    assert slider._title_gap.sizeHint().width() == 21


# JupyterConsoleWidget


@pytest.mark.skipif(importlib.util.find_spec("qtconsole") is None, reason="qtconsole not installed")
def test_console_color_scheme_follows_the_palette(qtbot, appearance):
    from pyside_widgets import JupyterConsoleWidget

    console = JupyterConsoleWidget()
    qtbot.addWidget(console)
    try:
        assert console._applied_scheme == "lightbg"
        QApplication.setPalette(_dark_palette())
        QApplication.processEvents()
        assert console._applied_scheme == "linux"

        console._console_style = "lightbg"  # a fixed scheme does not follow
        console._apply_console_style()
        QApplication.setPalette(_with_accent(MAGENTA))
        QApplication.processEvents()
        assert console._applied_scheme == "lightbg"
    finally:
        console.shutdown_kernel()


@pytest.mark.skipif(importlib.util.find_spec("qtconsole") is None, reason="qtconsole not installed")
def test_embedded_console_color_scheme_follows_the_palette(qtbot, appearance):
    """
    qtconsole's style sheet pins the console's palette, so a palette change of its parent never reaches it as a
    PaletteChange, and Qt sends ApplicationPaletteChange to top-level widgets only.
    """
    from pyside_widgets import JupyterConsoleWidget

    window = QWidget()
    qtbot.addWidget(window)
    console = JupyterConsoleWidget(window)
    QVBoxLayout(window).addWidget(console)
    window.show()
    try:
        assert console._applied_scheme == "lightbg"
        QApplication.setPalette(_dark_palette())
        QApplication.processEvents()
        assert console._applied_scheme == "linux"
    finally:
        console.shutdown_kernel()
