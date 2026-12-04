"""
Helpers for the widgets that paint themselves.

Whatever such a widget draws comes from the active ``QStyle`` (primitives, metrics, hints) and from the widget palette,
read at paint time. Nothing is cached across a ``StyleChange`` or ``PaletteChange``.
"""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle

_ColorRole = QPalette.ColorRole
_ColorGroup = QPalette.ColorGroup

_DISABLED_FADE = 0.6
"""How far a color moves towards the window color when the palette has no disabled variant of it."""


def style_name(style: QStyle | None) -> str:
    """
    Key of the style that does the drawing, in lower case: ``"fusion"``, ``"windows"``, ``"windows11"``, ...

    A ``QProxyStyle`` and the wrapper Qt installs for a style sheet have no name of their own, so the style they
    wrap is asked instead. Returns ``""`` when no name can be found.
    """
    seen: set[int] = set()
    while style is not None and id(style) not in seen:
        seen.add(id(style))
        if name := style.name():
            return name.lower()
        if isinstance(style, QProxyStyle):
            style = style.baseStyle()
        else:
            # An application style sheet wraps the real style and becomes its parent. A style sheet on a single widget
            # wraps the application style without owning it.
            wrapped = next((child for child in style.children() if isinstance(child, QStyle)), None)
            style = wrapped or QApplication.style()
    return ""


def blend(first: QColor, second: QColor, amount: float) -> QColor:
    """Mix of two colors: ``first`` for ``amount`` 0.0, ``second`` for 1.0. Alpha is mixed as well."""
    amount = min(max(amount, 0.0), 1.0)
    keep = 1.0 - amount
    return QColor.fromRgbF(
        first.redF() * keep + second.redF() * amount,
        first.greenF() * keep + second.greenF() * amount,
        first.blueF() * keep + second.blueF() * amount,
        first.alphaF() * keep + second.alphaF() * amount,
    )


def role_color(palette: QPalette, role: QPalette.ColorRole) -> QColor:
    """
    Color of ``role`` in the current color group of ``palette``.

    A palette that defines no separate disabled color for the role would make a disabled widget look enabled; the
    color is then faded towards the window color.
    """
    color = palette.color(role)
    if palette.currentColorGroup() != _ColorGroup.Disabled:
        return color
    if color != palette.color(_ColorGroup.Active, role):
        return color
    return faded(color, palette)


def faded(color: QColor, palette: QPalette) -> QColor:
    """``color`` moved towards the window color, for colors that do not come from the palette's disabled group."""
    return blend(color, palette.color(_ColorRole.Window), _DISABLED_FADE)


def accent_color(palette: QPalette) -> QColor:
    """The palette's accent color: the system accent on Windows 11, the highlight color in styles that have none."""
    return role_color(palette, _ColorRole.Accent)


def text_on(background: QColor, palette: QPalette) -> QColor:
    """Color for content on ``background``: the palette's highlighted text if it contrasts, else black or white."""
    candidate = palette.color(_ColorGroup.Active, _ColorRole.HighlightedText)
    if abs(_luminance(candidate) - _luminance(background)) >= 0.4:
        return candidate
    return QColor(0, 0, 0) if _luminance(background) >= 0.5 else QColor(255, 255, 255)


def _luminance(color: QColor) -> float:
    return 0.299 * color.redF() + 0.587 * color.greenF() + 0.114 * color.blueF()
