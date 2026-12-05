import pytest
from PySide6.QtCore import QAbstractAnimation, QRect, Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QLabel,
    QProxyStyle,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from pyside_widgets import CollapsibleWidget

Policy = QSizePolicy.Policy
Running = QAbstractAnimation.State.Running
Stopped = QAbstractAnimation.State.Stopped


class _Style(QProxyStyle):
    """The application's style with a chosen widget animation duration, recording how the header is drawn."""

    def __init__(self, duration: int) -> None:
        super().__init__(QApplication.style().name())
        self.duration = duration
        self.branches: list[tuple[QRect, bool]] = []
        """Rectangle and open state of every branch indicator drawn."""
        self.texts: list[tuple[QRect, int, str]] = []

    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint == QStyle.StyleHint.SH_Widget_Animation_Duration:
            return self.duration
        return super().styleHint(hint, option, widget, returnData)

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PrimitiveElement.PE_IndicatorBranch:
            self.branches.append((QRect(option.rect), bool(option.state & QStyle.StateFlag.State_Open)))
        super().drawPrimitive(element, option, painter, widget)

    def drawItemText(self, painter, rect, flags, palette, enabled, text, textRole=QPalette.ColorRole.NoRole):
        self.texts.append((QRect(rect), int(flags), text))
        super().drawItemText(painter, rect, flags, palette, enabled, text, textRole)


def _form() -> QWidget:
    form = QWidget()
    layout = QFormLayout(form)
    layout.addRow("Sampling rate", QSpinBox())
    layout.addRow("Gain", QSpinBox())
    return form


@pytest.fixture
def hosted(qtbot):
    """
    Returns a function that shows a section in a vertical layout above a stretch.

    ``duration`` fixes the animation time in ms. The fixture keeps the host widget and the style alive for the test:
    a widget without a parent and a widget style are owned by Python.
    """
    keep: list[object] = []

    def show(section: CollapsibleWidget, *, duration: int | None = None, stretch: bool = True) -> QWidget:
        host = QWidget()
        qtbot.addWidget(host)
        layout = QVBoxLayout(host)
        layout.addWidget(section)
        if stretch:
            layout.addStretch()
        if duration is not None:
            style = _Style(duration)
            section.setStyle(style)
            keep.append(style)
        host.resize(400, 600)
        host.show()
        qtbot.waitExposed(host)
        keep.append(host)
        return host

    return show


def _header_height(section: CollapsibleWidget) -> int:
    return section.btn_toggle.sizeHint().height()


def test_parent_is_the_only_positional_argument(qtbot):
    """pyside6-uic and Designer create every widget as ``Widget(parent)``."""
    host = QWidget()
    qtbot.addWidget(host)
    section = CollapsibleWidget(host)
    assert section.parent() is host
    assert section.get_title() == ""
    assert section.content_widget is None
    with pytest.raises(TypeError):
        CollapsibleWidget(host, "Title")  # ty: ignore[too-many-positional-arguments]


def test_collapsed_by_default(qtbot):
    content = _form()
    section = CollapsibleWidget(title="Advanced", content_widget=content)
    qtbot.addWidget(section)
    assert section.get_expanded() is False
    assert content.parent() is section
    assert not content.isVisibleTo(section)
    assert section.sizeHint().height() == _header_height(section)
    assert section.sizePolicy().verticalPolicy() == Policy.Fixed


def test_collapsed_widget_gets_exactly_the_header_height_in_a_layout(qtbot, hosted):
    section = CollapsibleWidget(title="Advanced", content_widget=_form())
    hosted(section, stretch=False)  # a widget that can grow would take the whole height
    assert section.height() == _header_height(section)


def test_expanding_without_animation_shows_the_content_and_emits_once(qtbot, hosted):
    content = _form()
    section = CollapsibleWidget(title="Advanced", content_widget=content, animated=False)
    hosted(section)
    states: list[bool] = []
    section.sig_expanded_changed.connect(states.append)

    section.set_expanded(True)
    assert section.get_expanded() is True
    assert content.isVisible()
    assert section._animation.state() == Stopped
    qtbot.waitUntil(lambda: section.height() == _header_height(section) + content.sizeHint().height())

    section.set_expanded(True)
    assert states == [True]
    section.collapse()
    assert states == [True, False]
    assert not content.isVisible()
    qtbot.waitUntil(lambda: section.height() == _header_height(section))


def test_expanded_from_the_start(qtbot):
    section = CollapsibleWidget(title="Advanced", expanded=True)
    qtbot.addWidget(section)
    content = _form()
    section.set_content_widget(content)  # a content set after expanding is shown as well
    assert section.get_expanded() is True
    assert content.isVisibleTo(section)
    assert section.sizeHint().height() == _header_height(section) + content.sizeHint().height()


def test_header_click_and_space_key_toggle(qtbot, hosted):
    section = CollapsibleWidget(title="Advanced", content_widget=_form(), animated=False)
    hosted(section)
    with qtbot.waitSignal(section.sig_expanded_changed) as blocker:
        qtbot.mouseClick(section.btn_toggle, Qt.MouseButton.LeftButton)
    assert blocker.args == [True]
    qtbot.keyClick(section.btn_toggle, Qt.Key.Key_Space)
    assert section.get_expanded() is False


def test_expand_collapse_and_toggle_slots(qtbot):
    section = CollapsibleWidget(title="Advanced", content_widget=_form())
    qtbot.addWidget(section)
    section.expand()
    assert section.get_expanded() is True
    section.toggle()
    assert section.get_expanded() is False
    section.toggle()
    section.collapse()
    assert section.get_expanded() is False


def test_title(qtbot):
    section = CollapsibleWidget(title="Advanced")
    qtbot.addWidget(section)
    assert section.get_title() == "Advanced"
    short = section.sizeHint().width()
    section.setProperty("title", "Advanced acquisition settings")
    assert section.get_title() == "Advanced acquisition settings"
    assert section.sizeHint().width() > short
    # The title is elided below the size hint, so the header can become narrower than its text.
    assert section.btn_toggle.minimumSizeHint().width() < section.btn_toggle.sizeHint().width()


@pytest.mark.parametrize("direction", [Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.RightToLeft])
def test_header_is_drawn_by_the_style_at_the_leading_edge(qtbot, direction):
    """Indicator and title stay at the leading edge of a wide header; the windows11 style centers a tool button."""
    section = CollapsibleWidget(title="Advanced", content_widget=_form(), animated=False)
    qtbot.addWidget(section)
    style = _Style(0)
    section.btn_toggle.setStyle(style)  # a widget style does not reach child widgets
    section.setLayoutDirection(direction)
    section.resize(600, section.sizeHint().height())

    section.grab()
    rect, is_open = style.branches[-1]
    text_rect, flags, text = style.texts[-1]
    assert is_open is False
    assert text == "Advanced"
    if direction == Qt.LayoutDirection.LeftToRight:
        assert rect.right() < 60
        assert text_rect.left() < 60
        assert flags & Qt.AlignmentFlag.AlignLeft
    else:
        assert rect.left() > 540
        assert text_rect.right() > 540
        assert flags & Qt.AlignmentFlag.AlignRight

    section.expand()
    section.grab()
    assert style.branches[-1][1] is True


def test_animated_expand_and_collapse(qtbot, hosted):
    content = _form()
    section = CollapsibleWidget(title="Advanced", content_widget=content)
    hosted(section, duration=120)
    header = _header_height(section)
    full = header + content.sizeHint().height()

    section.expand()
    assert section._animation.state() == Running
    assert content.isVisible()  # visible from the first frame, uncovered step by step
    assert section.sizePolicy().verticalPolicy() == Policy.Fixed
    qtbot.waitUntil(lambda: header < section.height() < full)
    assert not content.mask().isEmpty()
    assert content.height() == content.sizeHint().height()  # revealed, not squeezed

    qtbot.waitUntil(lambda: section._animation.state() == Stopped)
    qtbot.waitUntil(lambda: section.height() == full)
    assert content.mask().isEmpty()
    assert content.geometry() == QRect(0, header, section.width(), full - header)

    section.collapse()
    assert section._animation.state() == Running
    assert content.isVisible()
    qtbot.waitUntil(lambda: section._animation.state() == Stopped)
    assert not content.isVisible()
    qtbot.waitUntil(lambda: section.height() == header)


def test_reversing_a_running_animation_ends_in_the_last_requested_state(qtbot, hosted):
    content = _form()
    section = CollapsibleWidget(title="Advanced", content_widget=content)
    hosted(section, duration=150)
    states: list[bool] = []
    section.sig_expanded_changed.connect(states.append)

    section.expand()
    qtbot.wait(40)
    section.collapse()
    assert section._animation.state() == Running
    assert 0.0 < section._layout.reveal() < 1.0  # continues from where it was
    section.expand()
    qtbot.waitUntil(lambda: section._animation.state() == Stopped)

    assert states == [True, False, True]
    assert section.get_expanded() is True
    assert content.isVisible()
    assert section._layout.reveal() == 1.0


def test_no_animation_when_the_style_turns_animations_off(qtbot, hosted):
    section = CollapsibleWidget(title="Advanced", content_widget=_form())
    hosted(section, duration=0)
    section.expand()
    assert section._animation.state() == Stopped
    assert section._layout.reveal() == 1.0


def test_no_animation_while_the_widget_is_not_visible(qtbot):
    section = CollapsibleWidget(title="Advanced", content_widget=_form())
    qtbot.addWidget(section)
    style = _Style(500)
    section.setStyle(style)
    section.expand()
    assert section._animation.state() == Stopped
    assert section._layout.reveal() == 1.0


def test_running_animation_ends_when_the_new_style_turns_animations_off(qtbot, hosted):
    section = CollapsibleWidget(title="Advanced", content_widget=_form())
    hosted(section, duration=2000)
    section.expand()
    assert section._animation.state() == Running

    style = _Style(0)
    section.setStyle(style)
    assert section._animation.state() == Stopped
    assert section._layout.reveal() == 1.0


def test_turning_animated_off_finishes_a_running_animation(qtbot, hosted):
    content = _form()
    section = CollapsibleWidget(title="Advanced", content_widget=content, expanded=True)
    hosted(section, duration=2000)
    section.collapse()
    assert section._animation.state() == Running

    section.setProperty("animated", False)
    assert section.get_animated() is False
    assert section._animation.state() == Stopped
    assert not content.isVisible()


def test_content_with_a_minimum_height_collapses_and_keeps_its_minimum(qtbot, hosted):
    content = _form()
    content.setMinimumHeight(200)
    section = CollapsibleWidget(title="Advanced", content_widget=content)
    hosted(section, duration=60)
    assert section.height() == _header_height(section)

    section.expand()
    qtbot.waitUntil(lambda: section._animation.state() == Stopped)
    qtbot.waitUntil(lambda: section.height() == _header_height(section) + 200)
    section.collapse()
    qtbot.waitUntil(lambda: section._animation.state() == Stopped)
    qtbot.waitUntil(lambda: section.height() == _header_height(section))
    assert content.minimumHeight() == 200
    assert content.maximumHeight() > 10_000  # no size constraint of the content was touched


def test_set_content_widget_replaces_the_content(qtbot):
    first = _form()
    section = CollapsibleWidget(title="Advanced", content_widget=first, expanded=True)
    qtbot.addWidget(section)
    replacement = QLabel("replacement")
    section.set_content_widget(replacement)
    assert section.content_widget is replacement
    assert replacement.parent() is section  # a direct child: Qt Designer requires that of a container's page
    assert replacement.isVisibleTo(section)
    assert first.parent() is None

    section.set_content_widget(None)
    assert section.content_widget is None
    assert replacement.parent() is None
    assert section.sizeHint().height() == _header_height(section)


def test_content_that_leaves_the_widget_is_forgotten(qtbot):
    section = CollapsibleWidget(title="Advanced", expanded=True)
    qtbot.addWidget(section)
    other = QWidget()
    qtbot.addWidget(other)

    moved = QLabel("moved")
    section.set_content_widget(moved)
    moved.setParent(other)
    assert section.content_widget is None
    assert section.sizeHint().height() == _header_height(section)

    deleted = QLabel("deleted")
    section.set_content_widget(deleted)
    deleted.deleteLater()
    qtbot.waitUntil(lambda: section.content_widget is None)
    section.set_content_widget(QLabel("next"))  # the stale reference does not get in the way


def test_vertical_size_policy_follows_the_state_and_the_content(qtbot):
    section = CollapsibleWidget(title="Advanced", content_widget=QTextEdit(), animated=False)
    qtbot.addWidget(section)
    assert section.sizePolicy().verticalPolicy() == Policy.Fixed
    section.expand()
    assert section.sizePolicy().verticalPolicy() == Policy.Expanding
    section.set_content_widget(QSpinBox())
    assert section.sizePolicy().verticalPolicy() == Policy.Fixed
    section.set_content_widget(_form())
    assert section.sizePolicy().verticalPolicy() == Policy.Preferred
    section.collapse()
    assert section.sizePolicy().verticalPolicy() == Policy.Fixed


def test_expanded_content_takes_spare_height_when_its_policy_allows(qtbot, hosted):
    editor = QTextEdit()
    section = CollapsibleWidget(title="Log", content_widget=editor, expanded=True)
    hosted(section, stretch=False)
    assert section.height() > 500
    assert editor.height() == section.height() - _header_height(section)


def test_word_wrapped_content_gets_height_for_width(qtbot):
    label = QLabel("word " * 80)
    label.setWordWrap(True)
    section = CollapsibleWidget(title="Notes", content_widget=label, expanded=True)
    qtbot.addWidget(section)
    assert section.hasHeightForWidth()
    assert section.heightForWidth(200) > section.heightForWidth(400) > _header_height(section)

    section.collapse()  # the hidden content no longer takes part
    assert not section.hasHeightForWidth()
    assert section.sizeHint().height() == _header_height(section)


def test_properties_round_trip(qtbot):
    section = CollapsibleWidget()
    qtbot.addWidget(section)
    section.setProperty("expanded", True)
    assert section.get_expanded() is True
    assert bool(section.property("expanded"))
    assert bool(section.property("animated"))
    section.setExpanded(False)  # the setter pyside6-uic output calls
    section.setAnimated(False)
    section.setTitle("Title")
    assert (section.get_expanded(), section.get_animated(), section.get_title()) == (False, False, "Title")


def test_widget_sets_no_style_sheet(qtbot):
    section = CollapsibleWidget(title="Advanced", content_widget=_form(), expanded=True)
    qtbot.addWidget(section)
    assert section.styleSheet() == ""
    assert section.btn_toggle.styleSheet() == ""
