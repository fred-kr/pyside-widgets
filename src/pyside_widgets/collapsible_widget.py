from PySide6.QtCore import (
    Property,
    QAbstractAnimation,
    QChildEvent,
    QEasingCurve,
    QEvent,
    QRect,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
    Slot,
)
from PySide6.QtGui import QPainter, QPaintEvent, QPalette, QRegion
from PySide6.QtWidgets import (
    QAbstractButton,
    QLayout,
    QLayoutItem,
    QSizePolicy,
    QStyle,
    QStyleOption,
    QStyleOptionButton,
    QStyleOptionToolButton,
    QStyleOptionViewItem,
    QWidget,
)
from shiboken6 import isValid

_State = QStyle.StateFlag


class _HeaderButton(QAbstractButton):
    """
    The clickable header row: an expand indicator and the title, left-aligned over the full width.

    ``QToolButton`` is not used because the windows11 style centers its content when it is wider than its size hint.
    Everything is still drawn by the style: the hover and pressed look is that of an auto-raise tool button, the
    indicator is the branch indicator of a tree view (an arrow, a chevron or a plus box, depending on the style).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._expanded = False
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)  # repaint when the mouse enters or leaves
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # as QToolButton
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def set_expanded(self, expanded: bool) -> None:
        self._expanded = expanded
        self.update()

    def _panel_option(self) -> QStyleOptionToolButton:
        """An auto-raise tool button without content: the style draws its hover, pressed and focus looks."""
        option = QStyleOptionToolButton()
        option.initFrom(self)
        option.features = QStyleOptionToolButton.ToolButtonFeature.None_
        option.subControls = QStyle.SubControl.SC_ToolButton
        option.toolButtonStyle = Qt.ToolButtonStyle.ToolButtonIconOnly
        option.arrowType = Qt.ArrowType.NoArrow
        option.state |= _State.State_AutoRaise
        if self.isDown():
            option.state |= _State.State_Sunken
            option.activeSubControls = QStyle.SubControl.SC_ToolButton
        else:
            option.state |= _State.State_Raised
        return option

    def _indicator_extent(self) -> int:
        return self.style().pixelMetric(QStyle.PixelMetric.PM_SmallIconSize, None, self)

    def _spacing(self) -> int:
        """Gap between indicator and title: the one the style puts between a check box and its label."""
        return self.style().pixelMetric(QStyle.PixelMetric.PM_CheckBoxLabelSpacing, None, self)

    def _content_size(self, *, with_text: bool = True) -> QSize:
        extent = self._indicator_extent()
        text = self.fontMetrics().size(Qt.TextFlag.TextShowMnemonic, self.text())
        width = extent
        if with_text and self.text():
            width += self._spacing() + text.width()
        return QSize(width, max(extent, text.height()))

    def _styled_size(self, content: QSize) -> QSize:
        """``content`` plus the padding the style gives a tool button."""
        return self.style().sizeFromContents(QStyle.ContentsType.CT_PushButton, QStyleOptionButton(), content, self)

    def sizeHint(self) -> QSize:
        self.ensurePolished()
        return self._styled_size(self._content_size())

    def minimumSizeHint(self) -> QSize:
        # The title is elided when the header is narrower than its size hint.
        self.ensurePolished()
        return self._styled_size(self._content_size(with_text=False))

    def paintEvent(self, event: QPaintEvent) -> None:
        style = self.style()
        panel = self._panel_option()
        content = self._content_size()
        padding = max((self._styled_size(content).width() - content.width()) // 2, 0)
        inner = self.rect().adjusted(padding, 0, -padding, 0)
        extent = self._indicator_extent()
        indicator_rect = QRect(inner.left(), inner.top() + (inner.height() - extent) // 2, extent, extent)
        text_rect = inner.adjusted(extent + self._spacing(), 0, 0, 0)

        with QPainter(self) as painter:
            style.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, panel, painter, self)

            # A view item option, because that is what styles are handed for this primitive.
            branch = QStyleOptionViewItem()
            branch.initFrom(self)
            branch.rect = QStyle.visualRect(panel.direction, inner, indicator_rect)
            branch.state |= _State.State_Children
            if self._expanded:
                branch.state |= _State.State_Open
            style.drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorBranch, branch, painter, self)

            flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextShowMnemonic
            if not style.styleHint(QStyle.StyleHint.SH_UnderlineShortcut, panel, self):
                flags |= Qt.TextFlag.TextHideMnemonic
            text = self.fontMetrics().elidedText(
                self.text(), Qt.TextElideMode.ElideRight, text_rect.width(), Qt.TextFlag.TextShowMnemonic
            )
            style.drawItemText(
                painter,
                QStyle.visualRect(panel.direction, inner, text_rect),
                QStyle.visualAlignment(panel.direction, flags),
                panel.palette,
                self.isEnabled(),
                text,
                QPalette.ColorRole.ButtonText,
            )


class _CollapsibleLayout(QLayout):
    """
    Header on top, content below, with the content revealed by a factor between 0.0 and 1.0.

    The first item added is the header, the second the content. While the factor is below 1.0 the content keeps
    its full height and only its upper part is visible, so it is uncovered and not squeezed: its minimum size holds
    and its children do not move. At 1.0 the content gets all the height below the header.
    """

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        # Python references keep the items alive; Qt owns them and deletes what takeAt() hands back to it.
        self._items: list[QLayoutItem] = []
        self._reveal = 0.0
        self.setContentsMargins(0, 0, 0, 0)

    def reveal(self) -> float:
        return self._reveal

    def set_reveal(self, reveal: float) -> None:
        self._reveal = min(max(reveal, 0.0), 1.0)
        self.invalidate()

    # QLayout interface

    def addItem(self, item: QLayoutItem) -> None:
        self._items.append(item)
        self.invalidate()

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self) -> Qt.Orientation:
        content = self._content()
        if content is None or self._reveal < 1.0:
            return Qt.Orientation(0)
        return content.expandingDirections()

    def hasHeightForWidth(self) -> bool:
        content = self._content()
        return content is not None and content.hasHeightForWidth()

    def heightForWidth(self, width: int) -> int:
        return self._header_height() + round(self._reveal * self._content_height(width))

    def sizeHint(self) -> QSize:
        header = self._items[0].sizeHint() if self._items else QSize(0, 0)
        content = self._content()
        width = header.width() if content is None else max(header.width(), content.sizeHint().width())
        return QSize(width, header.height() + round(self._reveal * self._content_height(-1)))

    def minimumSize(self) -> QSize:
        header = self._items[0].minimumSize() if self._items else QSize(0, 0)
        content = self._content()
        if content is None:
            return header
        width = max(header.width(), content.minimumSize().width())
        if self._reveal < 1.0:
            # The height is not negotiable while the content is being revealed.
            return QSize(width, self.sizeHint().height())
        return QSize(width, self._header_height() + content.minimumSize().height())

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        if not self._items:
            return
        header_height = self._header_height()
        self._items[0].setGeometry(QRect(rect.x(), rect.y(), rect.width(), header_height))

        content = self._content()
        if content is None:
            return
        widget = content.widget()
        if self._reveal >= 1.0:
            height = max(rect.height() - header_height, 0)
            if widget is not None:
                widget.clearMask()
        else:
            height = self._content_height(rect.width())
            if widget is not None:
                # The mask hides the lower part where the parent does not clip it: in a window of its own, or in a
                # widget that is taller than its size hint. An empty region would remove the mask, hence one pixel.
                widget.setMask(QRegion(0, 0, max(rect.width(), 1), max(round(self._reveal * height), 1)))
        content.setGeometry(QRect(rect.x(), rect.y() + header_height, rect.width(), height))

    # Helpers

    def _content(self) -> QLayoutItem | None:
        """The content item, or None while there is none or its widget is hidden."""
        if len(self._items) < 2 or self._items[1].isEmpty():
            return None
        return self._items[1]

    def _header_height(self) -> int:
        return self._items[0].sizeHint().height() if self._items else 0

    def _content_height(self, width: int) -> int:
        """Height of the fully revealed content, for ``width`` or for its size hint if ``width`` is negative."""
        content = self._content()
        if content is None:
            return 0
        if width >= 0 and content.hasHeightForWidth():
            height = content.heightForWidth(width)
        else:
            height = content.sizeHint().height()
        return max(height, content.minimumSize().height())


class CollapsibleWidget(QWidget):
    """
    A header with an arrow and a title that shows or hides one content widget when clicked.

    The header is drawn by the active style: the indicator is the style's tree branch indicator, the hover, pressed
    and focus looks are those of a tool button, the text color comes from the palette. The widget sets no style
    sheet, so it follows the application's style and palette. The content slides open over the style's
    animation duration; it opens at once when the style turns widget animations off
    (``QStyle.SH_Widget_Animation_Duration`` is 0), when ``animated`` is false or while the widget is not visible.

    The widget is collapsed until told otherwise:

        form = QWidget()
        QFormLayout(form).addRow("Sampling rate", QSpinBox())
        section = CollapsibleWidget(title="Advanced", content_widget=form)
        section.sig_expanded_changed.connect(print)
        section.expand()  # prints True

    The vertical size policy belongs to the widget. It is ``Fixed`` while the widget is collapsed or animating, so a
    parent layout gives it exactly the height of the header, and it is the content widget's vertical policy once
    expanded.
    """

    sig_expanded_changed = Signal(bool)
    """Emitted with the new state when the widget starts to expand or collapse."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str = "",
        content_widget: QWidget | None = None,
        expanded: bool = False,
        animated: bool = True,
    ) -> None:
        """
        Args:
            parent: Parent widget.
            title: Text of the header.
            content_widget: Widget shown below the header while expanded. Can be set later with
                ``set_content_widget``.
            expanded: Whether the content is shown from the start.
            animated: Whether the content slides open and closed. False switches at once.
        """
        super().__init__(parent)

        self.content_widget: QWidget | None = None
        self._expanded = False
        self._animated = animated

        # The whole header row is the click target.
        self.btn_toggle = _HeaderButton(self)
        self.btn_toggle.clicked.connect(self.toggle)

        self._layout = _CollapsibleLayout(self)
        self._layout.addWidget(self.btn_toggle)

        self._animation = QVariantAnimation(self)
        self._animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._animation.valueChanged.connect(self._on_animation_value)
        self._animation.finished.connect(self._on_animation_finished)

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.set_title(title)
        if content_widget is not None:
            self.set_content_widget(content_widget)
        self.set_expanded(expanded)

    def set_content_widget(self, widget: QWidget | None) -> None:
        """
        Show ``widget`` below the header while the widget is expanded.

        A previous content widget is taken out and left without a parent, so it is deleted unless the caller still
        holds a reference to it.
        """
        previous = self.content_widget
        if previous is widget:
            return
        # Assigned first: taking the previous widget out sends a child event that clears a matching reference.
        self.content_widget = widget
        if previous is not None and isValid(previous):
            self._layout.removeWidget(previous)
            previous.clearMask()
            previous.setParent(None)
        if widget is not None:
            self._layout.addWidget(widget)
        self._set_reveal(self._layout.reveal())

    def get_title(self) -> str:
        return self.btn_toggle.text()

    @Slot(str)
    def set_title(self, title: str) -> None:
        self.btn_toggle.setText(title)

    def get_expanded(self) -> bool:
        """Whether the widget is expanded or expanding. True from the moment an expansion starts."""
        return self._expanded

    @Slot(bool)
    def set_expanded(self, expanded: bool) -> None:
        expanded = bool(expanded)
        if expanded == self._expanded:
            return
        self._expanded = expanded
        self.btn_toggle.set_expanded(expanded)

        self._animation.stop()
        end = 1.0 if expanded else 0.0
        duration = self._animation_duration()
        if duration > 0 and self.content_widget is not None:
            self._set_reveal(self._layout.reveal())  # shows the content before it starts to slide open
            self._animation.setDuration(duration)
            self._animation.setStartValue(self._layout.reveal())
            self._animation.setEndValue(end)
            self._animation.start()
        else:
            self._set_reveal(end)
        self.sig_expanded_changed.emit(expanded)

    @Slot()
    def expand(self) -> None:
        self.set_expanded(True)

    @Slot()
    def collapse(self) -> None:
        self.set_expanded(False)

    @Slot()
    def toggle(self) -> None:
        self.set_expanded(not self._expanded)

    def get_animated(self) -> bool:
        return self._animated

    @Slot(bool)
    def set_animated(self, animated: bool) -> None:
        self._animated = bool(animated)
        if not self._animated:
            self._finish_animation()

    def _animation_duration(self) -> int:
        """Milliseconds a transition takes right now; 0 for a transition without animation."""
        if not self._animated or not self.isVisible():
            return 0
        option = QStyleOption()
        option.initFrom(self)
        return self.style().styleHint(QStyle.StyleHint.SH_Widget_Animation_Duration, option, self)

    def _finish_animation(self) -> None:
        if self._animation.state() != QAbstractAnimation.State.Stopped:
            self._animation.stop()
            self._set_reveal(1.0 if self._expanded else 0.0)

    def _set_reveal(self, reveal: float) -> None:
        self._layout.set_reveal(reveal)
        content = self.content_widget
        if content is not None:
            # Hidden once fully collapsed, so that its children leave the focus chain.
            content.setVisible(self._expanded or self._layout.reveal() > 0.0)
        policy = self.sizePolicy()
        vertical = QSizePolicy.Policy.Fixed
        if content is not None and self._layout.reveal() >= 1.0:
            vertical = content.sizePolicy().verticalPolicy()
        if policy.verticalPolicy() != vertical:
            policy.setVerticalPolicy(vertical)
            self.setSizePolicy(policy)

    @Slot(object)
    def _on_animation_value(self, value: object) -> None:
        if isinstance(value, float):
            self._set_reveal(value)

    @Slot()
    def _on_animation_finished(self) -> None:
        self._set_reveal(1.0 if self._expanded else 0.0)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        # changeEvent also runs while the base classes are being constructed.
        if event.type() == QEvent.Type.StyleChange and hasattr(self, "_animation"):
            if self._animation_duration() == 0:
                # The new style does not animate widgets: finish the running transition at once.
                self._finish_animation()

    def childEvent(self, event: QChildEvent) -> None:
        super().childEvent(event)
        # Qt Designer and application code can move or delete the content without calling set_content_widget().
        content = getattr(self, "content_widget", None)
        if event.removed() and content is not None and (not isValid(content) or event.child() is content):
            self.content_widget = None
            if isValid(content):
                content.clearMask()
            self._set_reveal(self._layout.reveal())

    title = Property(str, get_title, set_title)
    expanded = Property(bool, get_expanded, set_expanded, notify=sig_expanded_changed)
    animated = Property(bool, get_animated, set_animated)

    # pyside6-uic writes a Designer property as a call to set<PropertyName>().
    setTitle = set_title
    setExpanded = set_expanded
    setAnimated = set_animated
