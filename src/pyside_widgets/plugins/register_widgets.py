"""
Script executed by Qt Designer (``PYSIDE_DESIGNER_PLUGINS`` points at this directory). It registers the widgets
listed in ``pyside_widgets.plugins.designer_widgets``; to add a widget, edit the table there.

Keep this file to imports and calls. Designer does not import it as a module. It executes the text with separate
global and local namespaces, as ``exec(source, globals_dict, locals_dict)`` does, so:

- A name defined here lands in the local namespace. A class body or a function defined here looks names up in the
  global namespace and fails with ``NameError``. Designer then shows no custom widgets and reports nothing.
- The file path is not available (do not use the module's file attribute).

``pyside_widgets`` must be importable: the ``pw-designer`` launcher sets ``PYTHONPATH`` for that, because Designer's
interpreter ignores the ``.pth`` file of an editable install.
"""

from pyside_widgets.plugins.designer_widgets import register_designer_widgets

register_designer_widgets()
