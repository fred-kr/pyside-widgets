"""
The widgets offered in Qt Designer's widget box, and the function that registers them.

To add a widget, add a row to ``DESIGNER_WIDGETS``; nothing else is needed.

What Designer and ``pyside6-uic`` require of a listed class:

- It is created as ``Widget(parent)``, so the parent is its first argument and no other argument is required.
- A property ``fooBar`` set in Designer becomes the call ``widget.setFooBar(value)`` in generated code, so every
designable Qt property needs a method of that name.
- A row with a ``slot`` describes a container for one child widget, see ``container_extension.py``. The class keeps
that child as its own direct child, in the attribute the slot names, and takes it through the setter the slot names.

This is a regular module, imported by ``register_widgets.py``, the script that Designer executes. The table lives here
and not in that script because Designer runs a script with separate global and local namespaces, where a class body
or a function cannot see the names the script defines.
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import NamedTuple

from PySide6.QtDesigner import (
    QDesignerCustomWidgetInterface,
    QDesignerFormEditorInterface,
    QPyDesignerCustomWidgetCollection,
)
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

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
    SearchableDataTreeWidget,
    SettingCard,
    ToggleSwitch,
)
from pyside_widgets.plugins.container_extension import CONTAINER_IID, Slot, SlotExtensionFactory

MODULE = "pyside_widgets"
"""Written to the ``<header>`` of a form, so ``pyside6-uic`` imports every widget from the package root."""

_INPUTS = "pyside-widgets (Inputs)"
_DISPLAY = "pyside-widgets (Display)"
_COMPOSITE = "pyside-widgets (Composite)"
_TOOLBAR = "pyside-widgets (ToolBar)"

_NO_PROPERTIES: Mapping[str, str] = MappingProxyType({})


class DesignerWidget(NamedTuple):
    """One entry of Designer's widget box."""

    widget: type[QWidget]
    group: str
    tool_tip: str
    properties: Mapping[str, str] = _NO_PROPERTIES
    """Qt property name -> DOM XML of the value a newly dropped widget starts with."""
    slot: Slot | None = None
    """Set for a widget that holds one child widget which Designer places and saves. None for every other widget."""

    def base_class(self) -> str:
        """Name of the Qt class the widget derives from: ``"QFrame"`` for ``SettingCard``."""
        return next(base.__name__ for base in self.widget.__mro__ if base.__module__.startswith("PySide6."))

    def custom_widget_xml(self) -> str:
        """
        The ``<customwidget>`` element Designer writes to a form that uses the widget.

        For a widget with a slot it names the setter as ``<addpagemethod>``: ``pyside6-uic`` then writes
        ``container.set_editor_widget(child)`` for a child of the container.
        """
        container = f"<container>1</container><addpagemethod>{self.slot.setter}</addpagemethod>" if self.slot else ""
        return (
            f"<customwidget><class>{self.widget.__name__}</class><extends>{self.base_class()}</extends>"
            f"<header>{MODULE}</header>{container}</customwidget>"
        )

    def dom_xml(self) -> str:
        class_name = self.widget.__name__
        object_name = class_name[0].lower() + class_name[1:]
        properties = "".join(f"<property name='{name}'>{value}</property>" for name, value in self.properties.items())
        children = self.slot.initial_xml if self.slot else ""
        # Designer takes the setter of a container from the <customwidgets> part of this XML.
        custom_widgets = f"<customwidgets>{self.custom_widget_xml()}</customwidgets>" if self.slot else ""
        return (
            f"<ui language='c++'><widget class='{class_name}' name='{object_name}'>{properties}{children}</widget>"
            f"{custom_widgets}</ui>"
        )


DESIGNER_WIDGETS: tuple[DesignerWidget, ...] = (
    DesignerWidget(
        ColorPickerButton,
        _INPUTS,
        "Button that shows a color and opens a color dialog when clicked",
        {
            "showAlphaChannel": "<bool>false</bool>",
            "showAsIcon": "<bool>true</bool>",
            "showText": "<bool>true</bool>",
        },
    ),
    DesignerWidget(
        DecimalSpinBox,
        _INPUTS,
        "Spin box backed by decimal.Decimal",
        {
            "decimalPlaces": "<number>2</number>",
            "minimumValue": "<double>0.0</double>",
            "maximumValue": "<double>100.0</double>",
            "stepSize": "<double>1.0</double>",
        },
    ),
    DesignerWidget(
        EnumComboBox,
        _INPUTS,
        "Combo box populated from a python Enum class. Empty until set_enum_class() is called in code.",
        {"allowNone": "<bool>false</bool>"},
    ),
    DesignerWidget(GroupedComboBox, _INPUTS, "Combo box with group headers. Filled in code."),
    DesignerWidget(
        LabeledSlider,
        _INPUTS,
        "Slider with a title, minimum/maximum labels and the value above the handle",
        {"title": "<string>Title</string>"},
    ),
    DesignerWidget(ToggleSwitch, _INPUTS, "Check box drawn as a toggle switch"),
    DesignerWidget(AnimatedToggleSwitch, _INPUTS, "Check box drawn as an animated toggle switch"),
    DesignerWidget(DataTreeWidget, _DISPLAY, "Tree view of nested python data. Filled in code with set_data()."),
    DesignerWidget(
        SearchableDataTreeWidget, _DISPLAY, "Data tree with a search box and a sort button. Filled in code."
    ),
    DesignerWidget(
        SettingCard,
        _COMPOSITE,
        "Card with icon, title, description and reset button. Drop a widget on the card to make it the editor.",
        {
            "title": "<string>Setting Card</string>",
            "description": "<string></string>",
            "resetShown": "<bool>true</bool>",
        },
        Slot("editor_widget", "set_editor_widget"),
    ),
    DesignerWidget(
        CollapsibleWidget,
        _COMPOSITE,
        "Header that shows or hides a page of widgets when clicked. Drop widgets on the page below the header.",
        {
            # A size, as Designer's own containers have one: the empty page would otherwise have no height.
            "geometry": "<rect><x>0</x><y>0</y><width>240</width><height>160</height></rect>",
            "title": "<string>Collapsible</string>",
            # Expanded, so that the page can be reached. Designer does not pass clicks on the header to the widget:
            # collapse and expand it with this property.
            "expanded": "<bool>true</bool>",
        },
        Slot("content_widget", "set_content_widget", "<widget class='QWidget' name='content'/>"),
    ),
    DesignerWidget(
        CommandBar,
        _TOOLBAR,
        "Toolbar whose buttons fill the width or align to one side",
        {"fill": "<bool>true</bool>"},
    ),
)


class ContainerPlugin(QDesignerCustomWidgetInterface):
    """
    Designer plugin for an entry with a slot.

    ``QPyDesignerCustomWidgetCollection.registerCustomWidget()`` cannot be used for these entries: a container
    extension is registered with the extension manager, and Designer hands that out only in ``initialize()``.
    """

    def __init__(self, entry: DesignerWidget) -> None:
        super().__init__()
        if entry.slot is None:
            raise ValueError(f"{entry.widget.__name__} has no slot")
        self._entry = entry
        self._slot = entry.slot
        self._core: QDesignerFormEditorInterface | None = None
        self._factory: SlotExtensionFactory | None = None

    def core(self) -> QDesignerFormEditorInterface | None:
        """Designer's form editor, or None before Designer initialized the plugin."""
        return self._core

    def initialize(self, core: QDesignerFormEditorInterface) -> None:
        if self._core is not None:
            return
        self._core = core
        manager = core.extensionManager()
        self._factory = SlotExtensionFactory(self._entry.widget, self._slot, manager)
        manager.registerExtensions(self._factory, CONTAINER_IID)

    def isInitialized(self) -> bool:
        return self._core is not None

    def createWidget(self, parent: QWidget) -> QWidget:
        return self._entry.widget(parent)

    def name(self) -> str:
        return self._entry.widget.__name__

    def group(self) -> str:
        return self._entry.group

    def toolTip(self) -> str:
        return self._entry.tool_tip

    def whatsThis(self) -> str:
        return self._entry.tool_tip

    def icon(self) -> QIcon:
        return QIcon()

    def includeFile(self) -> str:
        return MODULE

    def isContainer(self) -> bool:
        return True

    def domXml(self) -> str:
        return self._entry.dom_xml()


_container_plugins: list[ContainerPlugin] = []
"""Python references to the registered plugins; Designer holds only the C++ side of them."""


def register_designer_widgets() -> None:
    """Add every entry of ``DESIGNER_WIDGETS`` to Designer's widget box. Called once, by ``register_widgets.py``."""
    for entry in DESIGNER_WIDGETS:
        if entry.slot is not None:
            plugin = ContainerPlugin(entry)
            _container_plugins.append(plugin)
            QPyDesignerCustomWidgetCollection.addCustomWidget(plugin)
            continue
        QPyDesignerCustomWidgetCollection.registerCustomWidget(
            entry.widget,
            module=MODULE,
            group=entry.group,
            tool_tip=entry.tool_tip,
            xml=entry.dom_xml(),
        )
