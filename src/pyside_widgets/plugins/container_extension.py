"""
Qt Designer container extension for widgets that hold exactly one child widget in a named slot.

``SettingCard`` holds its editor that way, ``CollapsibleWidget`` its content. With the extension, Designer places a
widget in the slot, writes it to the ``.ui`` file as a child of the container, and ``pyside6-uic`` attaches it with
the slot's setter. Without it, the slot can only be filled in code.

What Designer does with the extension (read from the Qt sources, ``qttools`` branch ``dev``, on 2026-12-05):

- Loading a form or dropping a widget-box entry passes every child of the container to ``addWidget()``.
- Dropping a widget on the container itself, not on a widget inside it, also ends in ``addWidget()``. Designer then
  moves the widget back under the container if its parent is anything else, so the slot's widget must be a direct
  child of the container.
- Deleting the slot's widget calls ``remove()`` and nothing else. Undo sets the parent and calls ``addWidget()``.
- Saving writes ``widget(i)`` for every ``i`` below ``count()`` and no other child of the container.
- "Lay out" on the container is applied to ``widget(currentIndex())``.
"""

from typing import NamedTuple

from PySide6.QtCore import QObject
from PySide6.QtDesigner import QExtensionFactory, QExtensionManager, QPyDesignerContainerExtension
from PySide6.QtWidgets import QWidget

CONTAINER_IID = "org.qt-project.Qt.Designer.Container"
"""Interface id under which Designer looks a container extension up."""


class Slot(NamedTuple):
    """Where a container keeps its one child widget."""

    attribute: str
    """Attribute of the container that holds the widget, or None while the slot is empty: ``"editor_widget"``."""
    setter: str
    """
    Method of the container that takes the widget, or None to empty the slot: ``"set_editor_widget"``. It is
    written to the form as ``<addpagemethod>``, so ``pyside6-uic`` output calls it with the child.
    """
    initial_xml: str = ""
    """DOM XML of the widget a container dropped from the widget box starts with. Empty for an empty slot."""


class SlotContainerExtension(QPyDesignerContainerExtension):
    """
    Presents the slot of one container to Designer as a container with at most one page.

    The behavior follows Designer's own extension for ``QScrollArea`` and ``QDockWidget``.
    """

    def __init__(self, container: QWidget, slot: Slot, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._container = container
        self._slot = slot

    def _held(self) -> QWidget | None:
        return getattr(self._container, self._slot.attribute)

    def _hold(self, widget: QWidget | None) -> None:
        getattr(self._container, self._slot.setter)(widget)

    def count(self) -> int:
        return 0 if self._held() is None else 1

    # The PySide stubs declare a QWidget; Designer expects a null pointer for an empty slot.
    def widget(self, index: int) -> QWidget | None:  # ty: ignore[incompatible-method-override]
        return self._held()

    def currentIndex(self) -> int:
        return -1 if self._held() is None else 0

    def setCurrentIndex(self, index: int) -> None:
        pass

    def canAddWidget(self) -> bool:
        return False  # no "Insert Page" actions in the context menu

    def canRemove(self, index: int) -> bool:
        return False  # no "Delete Page" action; the Delete key still works and ends in remove()

    def addWidget(self, widget: QWidget) -> None:
        # A second widget is not taken: replacing would leave the first one, and everything laid out inside it,
        # without a parent and without a way back through undo. Designer keeps the second widget as a plain child
        # of the container, shows it, and does not save it.
        if self._held() is None:
            self._hold(widget)

    def insertWidget(self, index: int, widget: QWidget) -> None:
        self.addWidget(widget)

    def remove(self, index: int) -> None:
        self._hold(None)


class SlotExtensionFactory(QExtensionFactory):
    """Creates a ``SlotContainerExtension`` for every instance of one container class that Designer asks about."""

    def __init__(self, container_class: type[QWidget], slot: Slot, parent: QExtensionManager | None = None) -> None:
        super().__init__(parent)
        self._container_class = container_class
        self._slot = slot

    # None tells Designer that this factory has no extension for the object. The PySide stubs declare a QObject.
    def createExtension(  # ty: ignore[incompatible-method-override]
        self,
        object: QObject,  # noqa: A002  (the name of the Qt parameter)
        iid: str,
        parent: QObject,
    ) -> QObject | None:
        if iid != CONTAINER_IID or not isinstance(object, self._container_class):
            return None
        return SlotContainerExtension(object, self._slot, parent)
