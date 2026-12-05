"""
Every widget offered in Qt Designer must survive what Designer and pyside6-uic do with it: construct it as
``Widget(parent)`` and set the properties named in its DOM XML by name. A widget that holds one child widget in a
slot must also hand that child to Designer through a container extension.
"""

import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtDesigner import QDesignerFormEditorInterface, QExtensionManager, QPyDesignerCustomWidgetCollection
from PySide6.QtWidgets import QSpinBox, QWidget

import pyside_widgets
from pyside_widgets import IndeterminateSpinner, OverlayWidget, ValueSlider, plugins
from pyside_widgets.examples import designer
from pyside_widgets.plugins.container_extension import CONTAINER_IID, SlotContainerExtension, SlotExtensionFactory
from pyside_widgets.plugins.designer_widgets import DESIGNER_WIDGETS, MODULE, ContainerPlugin, DesignerWidget

_IDS = [entry.widget.__name__ for entry in DESIGNER_WIDGETS]
_CONTAINERS = [entry for entry in DESIGNER_WIDGETS if entry.slot is not None]
_CONTAINER_IDS = [entry.widget.__name__ for entry in _CONTAINERS]


@pytest.mark.parametrize("entry", DESIGNER_WIDGETS, ids=_IDS)
def test_widget_is_constructible_with_only_a_parent(qtbot, entry: DesignerWidget):
    host = QWidget()
    qtbot.addWidget(host)
    widget = entry.widget(host)
    assert widget.parent() is host


@pytest.mark.parametrize("entry", DESIGNER_WIDGETS, ids=_IDS)
def test_xml_is_well_formed_and_names_existing_properties(qtbot, entry: DesignerWidget):
    root = ET.fromstring(entry.dom_xml())
    widget_node = root.find("widget")
    assert widget_node is not None
    assert widget_node.get("class") == entry.widget.__name__

    widget = entry.widget()
    qtbot.addWidget(widget)
    meta_object = widget.metaObject()
    for property_node in widget_node.findall("property"):
        name = property_node.get("name")
        assert name is not None
        assert meta_object.indexOfProperty(name) >= 0, f"{entry.widget.__name__} has no Qt property {name!r}"


@pytest.mark.parametrize("entry", DESIGNER_WIDGETS, ids=_IDS)
def test_widget_is_importable_from_the_header_module(entry: DesignerWidget):
    """uic writes ``from pyside_widgets import <class>`` for the ``<header>`` the registry announces."""
    assert MODULE == pyside_widgets.__name__
    assert getattr(pyside_widgets, entry.widget.__name__) is entry.widget


def _own_designable_properties(widget: QWidget) -> list[str]:
    meta_object = widget.metaObject()
    properties = [meta_object.property(i) for i in range(meta_object.propertyOffset(), meta_object.propertyCount())]
    return [str(prop.name()) for prop in properties if prop.isDesignable() and prop.isWritable()]


@pytest.mark.parametrize(
    "widget_class",
    [*(entry.widget for entry in DESIGNER_WIDGETS), OverlayWidget, IndeterminateSpinner, ValueSlider],
    ids=lambda cls: cls.__name__,
)
def test_every_designable_property_has_the_setter_uic_calls(qtbot, widget_class):
    """pyside6-uic writes ``widget.setFooBar(value)`` for a property ``fooBar``; it never uses ``setProperty``."""
    host = QWidget()
    qtbot.addWidget(host)
    widget = widget_class(host)
    for name in _own_designable_properties(widget):
        setter = "set" + name[0].upper() + name[1:]
        assert callable(getattr(widget, setter, None)), f"{widget_class.__name__}.{setter}() is missing"


def _form_xml() -> str:
    """
    A form holding every registered widget as Designer saves it after a drop from the widget box.

    A container whose slot starts empty gets a spin box in it, as after a drop on the container.
    """
    items = []
    custom_widgets = []
    for entry in DESIGNER_WIDGETS:
        widget_node = ET.fromstring(entry.dom_xml()).find("widget")
        assert widget_node is not None
        if entry.slot is not None and widget_node.find("widget") is None:
            ET.SubElement(widget_node, "widget", {"class": "QSpinBox", "name": f"{widget_node.get('name')}Child"})
        items.append(f"<item>{ET.tostring(widget_node, encoding='unicode')}</item>")
        custom_widgets.append(entry.custom_widget_xml())
    return (
        '<?xml version="1.0" encoding="UTF-8"?><ui version="4.0"><class>Form</class>'
        '<widget class="QWidget" name="Form"><layout class="QVBoxLayout" name="formLayout">'
        f"{''.join(items)}</layout></widget><customwidgets>{''.join(custom_widgets)}</customwidgets></ui>"
    )


def test_generated_ui_code_runs(qtbot, tmp_path):
    """End to end: Designer XML -> pyside6-uic -> the generated ``setupUi`` builds every widget and sets its values."""
    uic = shutil.which("pyside6-uic", path=str(Path(sys.executable).parent)) or shutil.which("pyside6-uic")
    if uic is None:
        pytest.skip("pyside6-uic not found")
    ui_file = tmp_path / "form.ui"
    ui_file.write_text(_form_xml(), encoding="utf-8")
    generated = subprocess.run([uic, str(ui_file)], capture_output=True, text=True, check=True).stdout
    assert f"from {MODULE} import" in generated

    namespace: dict[str, Any] = {}
    exec(compile(generated, "ui_form.py", "exec"), namespace)
    form = QWidget()
    qtbot.addWidget(form)
    ui = namespace["Ui_Form"]()
    ui.setupUi(form)

    for entry in DESIGNER_WIDGETS:
        name = entry.widget.__name__
        assert isinstance(getattr(ui, name[0].lower() + name[1:]), entry.widget)
    assert ui.settingCard.get_title() == "Setting Card"
    assert ui.settingCard.get_reset_shown() is True
    # The children of the two containers arrive through the setter named as <addpagemethod>.
    assert "self.settingCard.set_editor_widget(self.settingCardChild)" in generated
    assert "self.collapsibleWidget.set_content_widget(self.content)" in generated
    assert ui.settingCard.editor_widget is ui.settingCardChild
    assert ui.collapsibleWidget.content_widget is ui.content
    assert ui.collapsibleWidget.get_title() == "Collapsible"
    assert ui.collapsibleWidget.get_expanded() is True
    assert ui.content.isVisibleTo(ui.collapsibleWidget)
    assert ui.decimalSpinBox.maximum() == Decimal("100.0")
    assert ui.decimalSpinBox.singleStep() == Decimal("1.0")
    assert ui.colorPickerButton.get_show_text() is True
    assert ui.enumComboBox.get_allow_none() is False
    assert ui.labeledSlider.get_title() == "Title"
    assert ui.commandBar.get_fill() is True


# Containers: SettingCard holds its editor in a slot, CollapsibleWidget its content.


def test_containers_are_the_setting_card_and_the_collapsible_widget():
    assert _CONTAINER_IDS == ["SettingCard", "CollapsibleWidget"]


@pytest.mark.parametrize("entry", _CONTAINERS, ids=_CONTAINER_IDS)
def test_slot_names_an_attribute_and_a_setter_of_the_widget(qtbot, entry: DesignerWidget):
    assert entry.slot is not None
    widget = entry.widget()
    qtbot.addWidget(widget)
    assert getattr(widget, entry.slot.attribute) is None
    child = QSpinBox()
    getattr(widget, entry.slot.setter)(child)
    assert getattr(widget, entry.slot.attribute) is child


@pytest.mark.parametrize("entry", _CONTAINERS, ids=_CONTAINER_IDS)
def test_container_xml_names_the_setter_and_the_real_base_class(entry: DesignerWidget):
    assert entry.slot is not None
    root = ET.fromstring(entry.dom_xml())
    custom_widget = root.find("customwidgets/customwidget")
    assert custom_widget is not None
    assert custom_widget.findtext("class") == entry.widget.__name__
    assert custom_widget.findtext("addpagemethod") == entry.slot.setter
    assert custom_widget.findtext("header") == MODULE
    base = custom_widget.findtext("extends")
    assert base == entry.base_class()
    assert base in [cls.__name__ for cls in entry.widget.__mro__]

    # The widget a dropped container starts with is a child element, which Designer passes to the extension.
    assert (root.find("widget/widget") is not None) == bool(entry.slot.initial_xml)


def test_only_containers_get_a_customwidgets_section():
    for entry in DESIGNER_WIDGETS:
        assert (ET.fromstring(entry.dom_xml()).find("customwidgets") is not None) == (entry.slot is not None)


@pytest.mark.parametrize("entry", _CONTAINERS, ids=_CONTAINER_IDS)
def test_extension_presents_the_slot_as_a_container_with_at_most_one_page(qtbot, entry: DesignerWidget):
    assert entry.slot is not None
    container = entry.widget()
    qtbot.addWidget(container)
    extension = SlotContainerExtension(container, entry.slot, container)

    assert (extension.count(), extension.currentIndex(), extension.widget(0)) == (0, -1, None)
    assert extension.canAddWidget() is False  # no "Insert Page" action
    assert extension.canRemove(0) is False  # no "Delete Page" action

    # Designer creates a dropped widget as a child of the container and then calls addWidget().
    first = QSpinBox(container)
    extension.addWidget(first)
    assert (extension.count(), extension.currentIndex()) == (1, 0)
    assert extension.widget(0) is first
    assert getattr(container, entry.slot.attribute) is first
    # Still a direct child: Designer moves a widget back under the container if addWidget() put it elsewhere.
    assert first.parent() is container

    # A second widget is left alone. Designer shows it as a plain child and does not save it.
    second = QSpinBox(container)
    extension.insertWidget(0, second)
    assert extension.count() == 1
    assert extension.widget(0) is first
    assert second.parent() is container

    # Deleting the page in Designer ends in remove(); undo sets the parent again and calls addWidget().
    extension.remove(0)
    assert (extension.count(), extension.currentIndex(), extension.widget(0)) == (0, -1, None)
    assert first.parent() is None
    first.setParent(container)
    extension.addWidget(first)
    assert extension.widget(0) is first


@pytest.mark.parametrize("entry", _CONTAINERS, ids=_CONTAINER_IDS)
def test_extension_forgets_a_page_that_designer_moved_elsewhere(qtbot, entry: DesignerWidget):
    """Dragging the page into another container reparents it without a call to the extension."""
    assert entry.slot is not None
    container = entry.widget()
    other = QWidget()
    for widget in (container, other):
        qtbot.addWidget(widget)
    extension = SlotContainerExtension(container, entry.slot, container)
    page = QSpinBox(container)
    extension.addWidget(page)

    page.setParent(other)
    assert extension.count() == 0
    replacement = QSpinBox(container)
    extension.addWidget(replacement)
    assert extension.widget(0) is replacement


@pytest.mark.parametrize("entry", _CONTAINERS, ids=_CONTAINER_IDS)
def test_factory_creates_an_extension_for_its_class_and_the_container_interface_only(qtbot, entry: DesignerWidget):
    assert entry.slot is not None
    factory = SlotExtensionFactory(entry.widget, entry.slot)
    container = entry.widget()
    plain = QWidget()
    for widget in (container, plain):
        qtbot.addWidget(widget)

    assert isinstance(factory.createExtension(container, CONTAINER_IID, container), SlotContainerExtension)
    assert factory.createExtension(plain, CONTAINER_IID, plain) is None
    assert factory.createExtension(container, "org.qt-project.Qt.Designer.TaskMenu", container) is None


@pytest.mark.parametrize("entry", _CONTAINERS, ids=_CONTAINER_IDS)
def test_plugin_describes_the_entry_and_registers_the_extension_when_designer_initializes_it(
    qtbot, entry: DesignerWidget
):
    plugin = ContainerPlugin(entry)
    assert plugin.name() == entry.widget.__name__
    assert plugin.group() == entry.group
    assert plugin.toolTip() == entry.tool_tip
    assert plugin.includeFile() == MODULE
    assert plugin.domXml() == entry.dom_xml()
    assert plugin.isContainer() is True
    assert plugin.isInitialized() is False

    # Designer hands its form editor to initialize(); the extension manager is the part the plugin uses.
    core = QDesignerFormEditorInterface()
    manager = QExtensionManager()
    core.setExtensionManager(manager)
    plugin.initialize(core)
    plugin.initialize(core)  # Designer may call it again
    assert plugin.isInitialized() is True
    assert plugin.core() is core

    host = QWidget()
    qtbot.addWidget(host)
    container = plugin.createWidget(host)
    assert isinstance(container, entry.widget)
    assert container.parent() is host
    assert isinstance(manager.extension(container, CONTAINER_IID), SlotContainerExtension)
    assert manager.extension(host, CONTAINER_IID) is None


def test_plugin_refuses_an_entry_without_a_slot():
    entry = next(entry for entry in DESIGNER_WIDGETS if entry.slot is None)
    with pytest.raises(ValueError, match="has no slot"):
        ContainerPlugin(entry)


def test_dialogs_and_overlays_are_not_offered():
    names = set(_IDS)
    assert "ResizableMessageBox" not in names  # a dialog is not a child of a form
    assert "OverlayWidget" not in names  # hides itself and positions itself outside any layout


def test_launcher_appends_to_an_existing_plugin_path(monkeypatch):
    monkeypatch.setenv("PYSIDE_DESIGNER_PLUGINS", "some-other-plugins")
    paths = designer.designer_environment()["PYSIDE_DESIGNER_PLUGINS"].split(os.pathsep)
    assert paths[0] == "some-other-plugins"
    assert os.path.isfile(os.path.join(paths[1], "register_widgets.py"))

    monkeypatch.delenv("PYSIDE_DESIGNER_PLUGINS")
    assert os.pathsep not in designer.designer_environment()["PYSIDE_DESIGNER_PLUGINS"]


def test_launcher_makes_the_package_importable_for_designer(monkeypatch):
    """Designer's embedded interpreter ignores .pth files, so an editable install needs an explicit PYTHONPATH."""
    monkeypatch.setenv("PYTHONPATH", "already-there")
    paths = designer.designer_environment()["PYTHONPATH"].split(os.pathsep)
    assert paths[0] == "already-there"
    assert os.path.isfile(os.path.join(paths[1], "pyside_widgets", "__init__.py"))


def test_plugin_script_registers_every_widget_the_way_designer_executes_it():
    """
    Designer executes the text of register_widgets.py with separate global and local namespaces and without
    ``__file__``. A class body or function defined in the script cannot see the script's own names there, so the
    script fails with ``NameError`` and Designer shows no custom widgets.
    """
    script = Path(plugins.__file__).parent / "register_widgets.py"
    exec(compile(script.read_text(encoding="utf-8"), "pyscript", "exec"), {"__name__": "__main__"}, {})
    widgets = QPyDesignerCustomWidgetCollection.instance().customWidgets()
    assert {widget.name() for widget in widgets} >= set(_IDS)
    assert {widget.name() for widget in widgets if widget.isContainer()} == set(_CONTAINER_IDS)
