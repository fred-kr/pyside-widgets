from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSequentialAnimationGroup,
    QSize,
    Qt,
    Slot,
)
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPalette
from PySide6.QtWidgets import (
    QCheckBox,
    QSizePolicy,
    QStyle,
    QStyleOptionButton,
    QStyleOptionFocusRect,
    QStyleOptionFrame,
    QWidget,
)

from pyside_widgets._style import accent_color, blend, faded, role_color, style_name, text_on
from pyside_widgets._utils import ColorLike

_ColorRole = QPalette.ColorRole
_State = QStyle.StateFlag

_BLOCK_STYLES = frozenset({"fusion", "windows"})
"""
Styles whose controls are rectangular. In these the switch is a text-field well with a push-button handle, both drawn
by the style. Every other style gets a pill with a round handle.
"""
_PULSE_ALPHA = 0x44


def _optional_color(color: ColorLike | None) -> QColor | None:
    return None if color is None else QColor(color)


class ToggleSwitch(QCheckBox):
    """
    QCheckBox drawn as a sliding toggle switch.

    No style has a switch of its own, so the widget paints one from what the active style and palette provide. The
    size follows the style's check box indicator. In styles with rectangular controls (Fusion, Windows) the track is
    the style's text-field frame and the handle the style's button panel. In the other styles (windows11,
    windowsvista, macOS) the switch is a pill filled with the palette's accent color while checked. The switch
    follows a style or palette change at runtime.

    The color arguments override the palette. Leave them out to follow the application's colors.

    Known limitation: the switch draws no label. ``setText()`` is accepted and ignored; put a ``QLabel`` next to it.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        bar_color: ColorLike | None = None,
        checked_color: ColorLike | None = None,
        handle_color: ColorLike | None = None,
    ) -> None:
        """
        Args:
            parent: Parent widget.
            bar_color: Fill of the unchecked track. None uses the palette's base color, darkened where the handle
                is a button.
            checked_color: Fill of the checked track. None uses the palette's accent color.
            handle_color: Color of the handle. None uses the style's button look or a color that contrasts with the
                track.
        """
        super().__init__(parent)

        self._bar_color = _optional_color(bar_color)
        self._checked_color = _optional_color(checked_color)
        self._handle_color = _optional_color(handle_color)

        self._handle_position = 0.0
        self._pulse_radius = 0.0

        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.toggled.connect(self._on_toggled)

    # Geometry. All of it derives from the style's check box indicator, so it is never stored.

    def _track_size(self) -> QSize:
        option = QStyleOptionButton()
        option.initFrom(self)
        height = self.style().pixelMetric(QStyle.PixelMetric.PM_IndicatorHeight, option, self) + 4
        return QSize(2 * height, height)

    def _padding(self) -> int:
        """Space around the track, for the focus frame and the pulse of the animated switch."""
        return max(2, self._track_size().height() // 5)

    def _track_rect(self) -> QRect:
        track = QRect(QPoint(0, 0), self._track_size())
        track.moveCenter(self.rect().center())
        return track

    def sizeHint(self) -> QSize:
        self.ensurePolished()
        padding = 2 * self._padding()
        return self._track_size() + QSize(padding, padding)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def hitButton(self, pos: QPoint) -> bool:
        padding = self._padding()
        return self._track_rect().adjusted(-padding, -padding, padding, padding).contains(pos)

    # Painting

    def paintEvent(self, event: QPaintEvent) -> None:
        option = QStyleOptionButton()
        self.initStyleOption(option)
        track = self._track_rect()
        height = track.height()
        position = min(max(self._handle_position, 0.0), 1.0)
        if option.direction == Qt.LayoutDirection.RightToLeft:
            position = 1.0 - position
        handle_center = QPointF(
            track.left() + height / 2 + (track.width() - height) * position,
            track.top() + height / 2,
        )

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            self._paint_pulse(painter, handle_center)

            if style_name(self.style()) in _BLOCK_STYLES:
                self._paint_block(painter, option, track, handle_center)
            else:
                self._paint_pill(painter, option, track, handle_center)

            if option.state & _State.State_HasFocus:
                # The style decides whether to draw it; most show the frame for keyboard focus only.
                focus = QStyleOptionFocusRect()
                focus.initFrom(self)
                padding = self._padding()
                focus.rect = track.adjusted(-padding, -padding, padding, padding).intersected(self.rect())
                focus.backgroundColor = option.palette.color(_ColorRole.Window)
                self.style().drawPrimitive(QStyle.PrimitiveElement.PE_FrameFocusRect, focus, painter, self)

    def _track_fill(self, palette: QPalette, *, groove: bool = False) -> QColor:
        """
        Fill of the track for the current handle position, blended between the unchecked and the checked color.

        ``groove`` is for a track that holds a button-colored handle: on a light palette the base color is lighter
        than a button, so the track is darkened like the groove of a slider to keep the handle visible.
        """
        enabled = palette.currentColorGroup() != QPalette.ColorGroup.Disabled
        if self._bar_color is None:
            unchecked = role_color(palette, _ColorRole.Base)
            darkened = palette.color(_ColorRole.Button).darker(115)
            if groove and darkened.lightness() < unchecked.lightness():
                unchecked = darkened
        else:
            unchecked = self._bar_color if enabled else faded(self._bar_color, palette)
        return blend(unchecked, self._checked_fill(palette), self._handle_position)

    def _checked_fill(self, palette: QPalette) -> QColor:
        if self._checked_color is None:
            return accent_color(palette)
        if palette.currentColorGroup() == QPalette.ColorGroup.Disabled:
            return faded(self._checked_color, palette)
        return self._checked_color

    def _paint_pill(self, painter: QPainter, option: QStyleOptionButton, track: QRect, center: QPointF) -> None:
        palette: QPalette = option.palette
        enabled = bool(option.state & _State.State_Enabled)
        window = palette.color(_ColorRole.Window)
        window_text = role_color(palette, _ColorRole.WindowText)

        # The outline fades into the fill as the track fills with the accent color.
        fill = self._track_fill(palette)
        outline = blend(blend(window, window_text, 0.55), fill, self._handle_position)
        rect = QRectF(track).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(outline)
        painter.setBrush(fill)
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)

        if self._handle_color is None:
            unchecked = blend(window, window_text, 0.65)
            # Chosen against the enabled fill, so that disabling the switch does not flip the handle to the other color.
            accent = self._checked_color or palette.color(QPalette.ColorGroup.Active, _ColorRole.Accent)
            checked = text_on(accent, palette)
            if not enabled:
                checked = blend(checked, self._checked_fill(palette), 0.3)
            handle = blend(unchecked, checked, self._handle_position)
        else:
            handle = self._handle_color if enabled else faded(self._handle_color, palette)
        grown = enabled and bool(option.state & (_State.State_MouseOver | _State.State_Sunken))
        radius = track.height() * (0.35 if grown else 0.3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(handle)
        painter.drawEllipse(center, radius, radius)

    def _paint_block(self, painter: QPainter, option: QStyleOptionButton, track: QRect, center: QPointF) -> None:
        style = self.style()
        interaction = _State.State_HasFocus | _State.State_On | _State.State_Off | _State.State_NoChange
        # Styles draw their bevels on whole pixels and turn antialiasing on themselves where they want it.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # The track is the well of a text field. Its base color turns into the accent color while checked.
        well = QStyleOptionFrame()
        well.initFrom(self)
        well.rect = track
        well.state = (well.state & ~(interaction | _State.State_MouseOver)) | _State.State_Sunken
        well.lineWidth = style.pixelMetric(QStyle.PixelMetric.PM_DefaultFrameWidth, well, self)
        well_palette = QPalette(option.palette)
        well_palette.setColor(_ColorRole.Base, self._track_fill(option.palette, groove=True))
        well.palette = well_palette
        style.drawPrimitive(QStyle.PrimitiveElement.PE_PanelLineEdit, well, painter, self)

        # The handle is a push button without a label, so it gets the style's hover and pressed looks.
        handle = QStyleOptionButton(option)
        handle.state = option.state & ~interaction
        if not handle.state & _State.State_Sunken:
            handle.state |= _State.State_Raised  # what QPushButton reports while it is not pressed
        side = track.height()
        handle.rect = QRect(round(center.x() - side / 2), track.top(), side, side)
        if self._handle_color is not None:
            handle_palette = QPalette(option.palette)
            handle_palette.setColor(_ColorRole.Button, self._handle_color)
            handle.palette = handle_palette
        style.drawPrimitive(QStyle.PrimitiveElement.PE_PanelButtonCommand, handle, painter, self)

    def _paint_pulse(self, painter: QPainter, center: QPointF) -> None:
        """Hook for subclasses to draw behind the handle. The plain switch draws nothing."""

    @Slot(bool)
    def _on_toggled(self, checked: bool) -> None:
        self._handle_position = 1.0 if checked else 0.0
        self.update()

    def get_handle_position(self) -> float:
        """Position of the handle along the bar, from 0.0 (unchecked side) to 1.0 (checked side)."""
        return self._handle_position

    def set_handle_position(self, pos: float) -> None:
        self._handle_position = pos
        self.update()

    def get_pulse_radius(self) -> float:
        return self._pulse_radius

    def set_pulse_radius(self, radius: float) -> None:
        self._pulse_radius = radius
        self.update()

    # Animation targets, not settings.
    handlePosition = Property(float, get_handle_position, set_handle_position, designable=False)
    pulseRadius = Property(float, get_pulse_radius, set_pulse_radius, designable=False)


class AnimatedToggleSwitch(ToggleSwitch):
    """
    ``ToggleSwitch`` whose handle slides and pulses when toggled.

    The switch jumps to its end position without animation when the style reports that widgets are not animated
    (``QStyle.SH_Widget_Animation_Duration`` is 0).
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        bar_color: ColorLike | None = None,
        checked_color: ColorLike | None = None,
        handle_color: ColorLike | None = None,
        pulse_unchecked_color: ColorLike | None = None,
        pulse_checked_color: ColorLike | None = None,
    ) -> None:
        """
        Args:
            parent: Parent widget.
            bar_color: See ``ToggleSwitch``.
            checked_color: See ``ToggleSwitch``.
            handle_color: See ``ToggleSwitch``.
            pulse_unchecked_color: Pulse after unchecking. None uses the palette's text color, translucent.
            pulse_checked_color: Pulse after checking. None uses the color of the checked track, translucent.
        """
        super().__init__(parent, bar_color=bar_color, checked_color=checked_color, handle_color=handle_color)

        self._pulse_unchecked_color = _optional_color(pulse_unchecked_color)
        self._pulse_checked_color = _optional_color(pulse_checked_color)

        self.animation = QPropertyAnimation(self, b"handlePosition", self)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.setDuration(200)

        self.pulse_anim = QPropertyAnimation(self, b"pulseRadius", self)
        self.pulse_anim.setDuration(350)

        self.animations_group = QSequentialAnimationGroup(self)
        self.animations_group.addAnimation(self.animation)
        self.animations_group.addAnimation(self.pulse_anim)

        self._update_pulse_range()

    def _update_pulse_range(self) -> None:
        """The pulse grows from the handle to the edge of the widget; both depend on the style's metrics."""
        height = self._track_size().height()
        self.pulse_anim.setStartValue(0.3 * height)
        self.pulse_anim.setEndValue(height / 2 + self._padding())

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        # changeEvent also runs while the base classes are being constructed.
        if event.type() == QEvent.Type.StyleChange and hasattr(self, "pulse_anim"):
            self._update_pulse_range()
            if not self._animations_enabled() and self.animations_group.state() != QPropertyAnimation.State.Stopped:
                # The new style does not animate widgets: finish the running transition at once.
                self.animations_group.stop()
                self.set_handle_position(1.0 if self.isChecked() else 0.0)

    def _animations_enabled(self) -> bool:
        option = QStyleOptionButton()
        option.initFrom(self)
        return self.style().styleHint(QStyle.StyleHint.SH_Widget_Animation_Duration, option, self) > 0

    def _paint_pulse(self, painter: QPainter, center: QPointF) -> None:
        if self.pulse_anim.state() != QPropertyAnimation.State.Running:
            return
        palette = self.palette()
        if self.isChecked():
            color = self._pulse_checked_color or self._translucent(self._checked_fill(palette))
        else:
            color = self._pulse_unchecked_color or self._translucent(palette.color(_ColorRole.WindowText))
        painter.setBrush(color)
        painter.drawEllipse(center, self._pulse_radius, self._pulse_radius)

    @staticmethod
    def _translucent(color: QColor) -> QColor:
        translucent = QColor(color)
        translucent.setAlpha(_PULSE_ALPHA)
        return translucent

    @Slot(bool)
    def _on_toggled(self, checked: bool) -> None:
        self.animations_group.stop()
        end = 1.0 if checked else 0.0
        if not self._animations_enabled():
            self.set_handle_position(end)
            return
        self.animation.setEndValue(end)
        self.animations_group.start()
