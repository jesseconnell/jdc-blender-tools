"""Blender controls and object creation for the propeller tool."""
import math
import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty
from mathutils.geometry import tessellate_polygon
from .geometry import Point, Radians, generate_profile, extrude_profile
from .shaft_profile import SHAFT_PROFILE


class PropellerSettings(bpy.types.PropertyGroup):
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
            outer, holes = generate_profile(
                inside_radius=p.inside_radius, outside_radius=p.outside_radius,
                inside_fillet_radius=p.inside_fillet_radius,
                outside_fillet_radius=p.outside_fillet_radius,
                ring_width=p.ring_width, blade_width=p.blade_width,
                num_blades=p.num_blades, outside_points=p.outside_points,
                inside_points=p.inside_points, fillet_points=p.fillet_points,
                spoke_segments=p.spoke_segments, twist=Radians(p.twist),
                twist_start_radius=p.twist_start_radius if p.use_twist_start else None,
                twist_spokes_only=p.twist_spokes_only)
            vertices, faces = extrude_profile(outer, holes, p.height, p.vertical_steps,
                                              p.rotation, tessellate_polygon,
                                              bore=[Point(x, y) for x, y in SHAFT_PROFILE])
        except (ValueError, ArithmeticError) as exc:
            self.report({'ERROR'}, f"Cannot generate propeller: {exc}")
            return {'CANCELLED'}
        mesh = bpy.data.meshes.new("Propeller")
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new("Propeller", mesh)
        context.collection.objects.link(obj)
        obj.location = context.scene.cursor.location
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        context.view_layer.objects.active = obj
        return {'FINISHED'}


def draw_propeller(layout, context):
    p = context.scene.jdc_tools_propeller
    for label, fields in (
        ("Dimensions", ("height", "inside_radius", "outside_radius", "ring_width", "blade_width", "num_blades")),
        ("Fillets", ("inside_fillet_radius", "outside_fillet_radius")),
        ("Twist", ("rotation", "twist", "twist_spokes_only", "use_twist_start")),
        ("Resolution", ("vertical_steps", "outside_points", "inside_points", "fillet_points", "spoke_segments")),
    ):
        box = layout.box()
        box.label(text=label)
        for field in fields:
            box.prop(p, field)
            if field == "use_twist_start" and p.use_twist_start:
                box.prop(p, "twist_start_radius")
    layout.operator("jdc_tools.generate_propeller", icon='MESH_CIRCLE')


CLASSES = (PropellerSettings, JDCTOOLS_OT_generate_propeller)
