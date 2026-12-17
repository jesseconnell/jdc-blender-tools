"""JDC Tools: independently registered tools in a shared sidebar."""
import bpy
from bpy.props import EnumProperty

# Blender reloads this package after unregistering the enabled extension, but
# Python otherwise retains the already imported submodules in sys.modules.
if "propeller" in locals():
    import importlib
    from .propeller import shaft_profile, geometry, ui
    importlib.reload(shaft_profile)
    importlib.reload(geometry)
    importlib.reload(ui)
    importlib.reload(propeller)

from . import propeller
from .propeller.ui import draw_propeller


class JDCTOOLS_PT_tools(bpy.types.Panel):
    bl_label = "JDC Tools"
    bl_idname = "JDCTOOLS_PT_tools"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "JDC Tools"

    def draw(self, context):
        layout = self.layout
        layout.prop(context.window_manager, "jdc_tools_active_tool", expand=True)
        if context.window_manager.jdc_tools_active_tool == 'PROPELLER':
            draw_propeller(layout, context)
        else:
            layout.label(text="JDC Tools", icon='INFO')
            layout.label(text="A collection of Blender tools.")


def register():
    propeller.register()
    bpy.types.WindowManager.jdc_tools_active_tool = EnumProperty(
        name="Tool",
        items=(('PROPELLER', "Propeller", "Generate a propeller"),
               ('ABOUT', "About", "About JDC Tools")),
        default='PROPELLER',
    )
    bpy.utils.register_class(JDCTOOLS_PT_tools)


def unregister():
    bpy.utils.unregister_class(JDCTOOLS_PT_tools)
    del bpy.types.WindowManager.jdc_tools_active_tool
    propeller.unregister()
