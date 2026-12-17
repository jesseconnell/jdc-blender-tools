"""Blender controls and object creation for the propeller tool."""
import math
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



class PropellerSettings(bpy.types.PropertyGroup):
    bore_radius: FloatProperty(name="Shaft Radius", description="Shared scale for the bore, shaft, handle and pusher; 4 is the profile's original size", default=4, min=0.001)
    bore_pitch: FloatProperty(name="Shaft Pitch", description="Height per full 360-degree turn", default=50, min=0.001)
    make_handle: BoolProperty(name="Generate Handle and Shaft", default=False)
    make_pusher: BoolProperty(name="Generate Pusher", default=False)
    handle_height: FloatProperty(name="Handle Height", default=40, min=0.001)
    axle_height: FloatProperty(name="Shaft Length", default=100, min=0.001)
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
            if field == "make_handle" and (p.make_handle or p.make_pusher):
                box.prop(p, "handle_height")
                if p.make_handle:
                    box.prop(p, "axle_height")
            if field == "use_twist_start" and p.use_twist_start:
                box.prop(p, "twist_start_radius")
    layout.operator("jdc_tools.generate_propeller", icon='MESH_CIRCLE')


CLASSES = (PropellerSettings, JDCTOOLS_OT_generate_propeller)
