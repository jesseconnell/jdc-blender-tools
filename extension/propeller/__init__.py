"""Propeller tool registration."""
import bpy
from bpy.props import PointerProperty
from . import ui


def register():
    for cls in ui.CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.jdc_tools_propeller = PointerProperty(type=ui.PropellerSettings)


def unregister():
    del bpy.types.Scene.jdc_tools_propeller
    for cls in reversed(ui.CLASSES):
        bpy.utils.unregister_class(cls)
