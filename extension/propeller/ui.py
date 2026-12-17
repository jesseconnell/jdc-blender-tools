"""Blender controls and object creation for the propeller tool."""
import json
import math
import os
import bpy
import bmesh
from bpy.props import BoolProperty, FloatProperty, IntProperty
from mathutils.geometry import tessellate_polygon
from dataclasses import fields
from .geometry import PropellerParameters, generate_parts, TESSELLATION_REGIONS

# Add region names here to leave those tessellated surfaces open for inspection.
# Choices: propeller_bottom, propeller_top, handle_shoulder, shaft_tip.
# Use TESSELLATION_REGIONS to skip every region.
SKIP_TESSELLATION = TESSELLATION_REGIONS
# = frozenset({"propeller_top", "handle_shoulder"})
SKIP_TESSELLATION = frozenset()



class PropellerSettings(bpy.types.PropertyGroup):
    bore_radius: FloatProperty(name="Shaft Radius", description="Shared scale for the bore, shaft, handle and pusher; 4 is the profile's original size", default=4, min=0.001)
    bore_pitch: FloatProperty(name="Shaft Pitch", description="Height per full 360-degree turn", default=50, min=0.001)
    make_handle: BoolProperty(name="Generate Handle and Shaft", default=False)
    make_pusher: BoolProperty(name="Generate Pusher", default=False)
    handle_height: FloatProperty(name="Handle Height", description="Length of the twisted shaft", default=100, min=0.001)
    height: FloatProperty(name="Height", default=8, min=0.001)
    vertical_steps: IntProperty(name="Vertical Steps", default=40, min=1, max=1000)
    rotation: FloatProperty(name="Vertical Rotation", subtype='ANGLE', default=math.radians(22))
    inside_radius: FloatProperty(name="Hub Radius", default=10, min=0.001)
    outside_radius: FloatProperty(name="Outer Radius", default=80, min=0.001)
    inside_fillet_radius: FloatProperty(name="Hub Fillet Radius", default=3, min=0.001)
    outside_fillet_radius: FloatProperty(name="Rim Fillet Radius", default=4, min=0.001)
    ring_width: FloatProperty(name="Rim Width", default=1.3, min=0.001)
    blade_width: FloatProperty(name="Blade Width", default=1.3, min=0.001)
    num_blades: IntProperty(name="Blades", default=5, min=2, max=100)
    outside_points: IntProperty(name="Outer Resolution", default=360, min=3, max=10000)
    inside_points: IntProperty(name="Hub Resolution", default=60, min=3, max=10000)
    fillet_points: IntProperty(name="Fillet Resolution", default=7, min=2, max=1000)
    spoke_segments: IntProperty(name="Blade Segments", default=80, min=1, max=1000)
    twist: FloatProperty(name="Profile Twist", subtype='ANGLE', default=0)
    use_twist_start: BoolProperty(name="Custom Twist Start", default=False)
    twist_start_radius: FloatProperty(name="Twist Start Radius", default=10, min=0)
    twist_spokes_only: BoolProperty(name="Twist Blades Only", default=False)


def defaults_path():
    """Keep saved defaults in Blender's user configuration, outside blend files."""
    return os.path.join(bpy.utils.user_resource('CONFIG', path="jdc_blender_tools", create=True),
                        "propeller_defaults.json")


class JDCTOOLS_OT_reset_propeller_defaults(bpy.types.Operator):
    bl_idname = "jdc_tools.reset_propeller_defaults"
    bl_label = "Reset to Defaults"
    bl_description = "Restore saved defaults, or factory defaults if none have been saved"
    bl_options = {'UNDO'}

    def execute(self, context):
        settings = context.scene.jdc_tools_propeller
        try:
            path = defaults_path()
            if os.path.exists(path):
                with open(path, encoding="utf-8") as file:
                    values = json.load(file)
                if not isinstance(values, dict):
                    raise ValueError("Expected an object of settings")
            else:
                values = {}
            # Validate before making any changes, including on a corrupt file.
            for field in fields(PropellerParameters):
                if field.name in values:
                    value = values[field.name]
                    if (type(value) is not field.type and
                            not (field.type is float and type(value) is int)):
                        raise ValueError(f"Invalid value for {field.name}")
                    if isinstance(value, float) and not math.isfinite(value):
                        raise ValueError(f"Invalid value for {field.name}")
            for field in fields(PropellerParameters):
                if field.name in values:
                    setattr(settings, field.name, values[field.name])
                else:
                    settings.property_unset(field.name)
        except (OSError, ValueError, TypeError) as exc:
            self.report({'ERROR'}, f"Cannot restore propeller defaults: {exc}")
            return {'CANCELLED'}
        return {'FINISHED'}


class JDCTOOLS_OT_save_propeller_defaults(bpy.types.Operator):
    bl_idname = "jdc_tools.save_propeller_defaults"
    bl_label = "Save Current as Defaults"
    bl_description = "Save current propeller settings for Reset to Defaults"

    def execute(self, context):
        settings = context.scene.jdc_tools_propeller
        values = {field.name: getattr(settings, field.name) for field in fields(PropellerParameters)}
        try:
            path = defaults_path()
            temporary = path + ".tmp"
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(values, file, indent=2, allow_nan=False)
            os.replace(temporary, path)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, f"Cannot save propeller defaults: {exc}")
            return {'CANCELLED'}
        self.report({'INFO'}, "Propeller defaults saved")
        return {'FINISHED'}


class JDCTOOLS_OT_generate_propeller(bpy.types.Operator):
    bl_idname = "jdc_tools.generate_propeller"
    bl_label = "Generate Propeller"
    bl_description = "Create a propeller mesh using the current settings"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        p = context.scene.jdc_tools_propeller
        try:
            params = PropellerParameters(**{field.name: getattr(p, field.name)
                                            for field in fields(PropellerParameters)})
            boundary_groups = {}
            objects = generate_parts(params, tessellate_polygon,
                                     skip_tessellation=SKIP_TESSELLATION,
                                     boundary_groups=boundary_groups)
        except (ValueError, ArithmeticError) as exc:
            self.report({'ERROR'}, f"Cannot generate propeller: {exc}")
            return {'CANCELLED'}
        bpy.ops.object.select_all(action='DESELECT')
        obj = None
        for name, vertices, faces, z_offset in objects:
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            created = bpy.data.objects.new(name, mesh)
            context.collection.objects.link(created)
            for group_name, indices in boundary_groups.get(name, {}).items():
                group = created.vertex_groups.new(name=group_name)
                group.add(indices, 1.0, 'REPLACE')
            created.location = context.scene.cursor.location
            created.location.z += z_offset
            created.select_set(True)
            if obj is None:
                obj = created
        context.view_layer.objects.active = obj
        return {'FINISHED'}


def draw_propeller(layout, context):
    p = context.scene.jdc_tools_propeller
    for label, fields in (
        ("Dimensions", ("height", "inside_radius", "outside_radius", "ring_width", "blade_width", "num_blades")),
        ("Shaft and Accessories", ("bore_radius", "bore_pitch", "make_handle", "make_pusher")),
        ("Fillets", ("inside_fillet_radius", "outside_fillet_radius")),
        ("Twist", ("rotation", "twist", "twist_spokes_only", "use_twist_start")),
        ("Resolution", ("vertical_steps", "outside_points", "inside_points", "fillet_points", "spoke_segments")),
    ):
        box = layout.box()
        box.label(text=label)
        for field in fields:
            box.prop(p, field)
            if field == "make_handle" and p.make_handle:
                box.prop(p, "handle_height")
            if field == "use_twist_start" and p.use_twist_start:
                box.prop(p, "twist_start_radius")
    row = layout.row(align=True)
    row.operator("jdc_tools.reset_propeller_defaults", icon='LOOP_BACK')
    row.operator("jdc_tools.save_propeller_defaults", icon='FILE_TICK')
    layout.operator("jdc_tools.generate_propeller", icon='MESH_CIRCLE')


CLASSES = (PropellerSettings, JDCTOOLS_OT_reset_propeller_defaults,
           JDCTOOLS_OT_save_propeller_defaults, JDCTOOLS_OT_generate_propeller)
