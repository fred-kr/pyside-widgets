from PySide6.QtCore import Property, QEvent, QRect, QSize, Qt, Slot
from PySide6.QtGui import QAction, QActionEvent, QResizeEvent, QShowEvent
from PySide6.QtWidgets import QStyle, QToolBar, QWidget


class CommandBar(QToolBar):
    """
    Non-movable toolbar with text under icons whose buttons either fill the width evenly or align to one side.

    ``QToolBar`` gives every action button exactly its size hint (an ``Expanding`` size policy on the button has no
    effect), so this class positions the buttons itself after each pass of the toolbar's own layout. The buttons stay
    inside the margins the style gives a toolbar and keep the style's spacing between them. Known limitation: the
    toolbar's overflow menu still decides from the size hints which actions fit.

    Icons have the small icon size of the active style instead of its larger toolbar icon size, and follow a style
    change until ``setIconSize()`` is called.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        fill: bool = True,
        alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft,
    ) -> None:
        super().__init__(parent)
        self.setMovable(False)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)

        self._fill = fill
        self._alignment = alignment
        self._explicit_icon_size = False
        self._apply_style_icon_size()

    def setIconSize(self, iconSize: QSize) -> None:
        """
        Fix the icon size, whatever the style. An invalid ``QSize()`` goes back to the small icon size of the style.

        ``QToolBar.setIconSize`` is not virtual, so only calls made from Python (which includes ``pyside6-uic``
        output) are seen here.
        """
        self._explicit_icon_size = iconSize.isValid()
        if self._explicit_icon_size:
            super().setIconSize(iconSize)
        else:
            self._apply_style_icon_size()

    def _apply_style_icon_size(self) -> None:
        """Use the style's small icon size, unless the application has set an icon size of its own."""
        if self._explicit_icon_size:
            return
        extent = self.style().pixelMetric(QStyle.PixelMetric.PM_SmallIconSize, None, self)
        super().setIconSize(QSize(extent, extent))

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        # changeEvent also runs while the base classes are being constructed.
        if event.type() == QEvent.Type.StyleChange and hasattr(self, "_explicit_icon_size"):
            self._apply_style_icon_size()

    @Slot(bool)
    def set_fill(self, fill: bool) -> None:
        """When True, buttons are stretched to fill the toolbar. When False, they keep their size hint."""
        if fill != self._fill:
            self._fill = fill
            self._relayout()

    def get_fill(self) -> bool:
        return self._fill

    def set_alignment(self, alignment: Qt.AlignmentFlag) -> None:
        """Side the buttons are packed to when ``fill`` is False. Only AlignLeft and AlignRight are distinguished."""
        if alignment != self._alignment:
            self._alignment = alignment
            self._relayout()

    def get_alignment(self) -> Qt.AlignmentFlag:
        return self._alignment

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest:
            # The toolbar layout has just put every button back at its size hint (after an action text, icon size or
            # style change). Qt runs the layout before it delivers this event, so re-applying here comes last.
            self._relayout()
        return handled

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._relayout()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._relayout()

    def actionEvent(self, event: QActionEvent) -> None:
        super().actionEvent(event)
        self._relayout()

    def _relayout(self) -> None:
        actions = self.actions()
        if not actions:
            return
        if self._fill:
            self._layout_fill(actions)
        else:
            self._layout_align(actions)

    def _button_area(self) -> tuple[QRect, int]:
        """Rectangle the style leaves for the buttons (inside the toolbar's frame and item margin) and their spacing."""
        layout = self.layout()
        if layout is None:
            return self.rect(), 0
        margins = layout.contentsMargins()
        return self.rect().marginsRemoved(margins), max(layout.spacing(), 0)

    def _layout_align(self, actions: list[QAction]) -> None:
        widgets = [(w, w.sizeHint().width()) for a in actions if (w := self.widgetForAction(a)) is not None]
        area, spacing = self._button_area()
        required = sum(width for _, width in widgets) + spacing * (len(widgets) - 1)

        x = area.left()
        if required <= area.width() and self._alignment == Qt.AlignmentFlag.AlignRight:
            x = area.left() + area.width() - required
        for widget, width in widgets:
            widget.setGeometry(x, area.top(), width, area.height())
            x += width + spacing

    def _layout_fill(self, actions: list[QAction]) -> None:
        widgets = [(a, w) for a in actions if (w := self.widgetForAction(a)) is not None]
        separator_width = sum(w.sizeHint().width() for a, w in widgets if a.isSeparator())
        n_buttons = sum(1 for a, _ in widgets if not a.isSeparator())
        area, spacing = self._button_area()

        remaining = area.width() - separator_width - spacing * (len(widgets) - 1)
        if remaining < 0:
            # Too narrow even for separators and spacing: give up the spacing first, then the buttons, so that
            # nothing is placed outside the area.
            spacing = 0
            remaining = max(area.width() - separator_width, 0)
        base_width, remainder = divmod(remaining, n_buttons) if n_buttons else (0, 0)

        x = area.left()
        for action, widget in widgets:
            if action.isSeparator():
                width = widget.sizeHint().width()
            else:
                width = base_width + (1 if remainder > 0 else 0)
                remainder -= 1
            widget.setGeometry(x, area.top(), width, area.height())
            x += width + spacing

    fill = Property(bool, get_fill, set_fill)
    alignment = Property(Qt.AlignmentFlag, get_alignment, set_alignment)

    # pyside6-uic writes a Designer property as a call to set<PropertyName>().
    setFill = set_fill
    setAlignment = set_alignment
