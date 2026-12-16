"""Blender controls and object creation for the propeller tool."""
import math
import bpy
import bmesh
from bpy.props import BoolProperty, FloatProperty, IntProperty
from mathutils.geometry import tessellate_polygon
from .geometry import Point, Radians, generate_profile, extrude_profile, revolve_profile, make_handle_and_axle
from .shaft_profile import SHAFT_PROFILE, AXLE_PROFILE, HANDLE_PROFILE, PUSHER_PROFILE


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
                                              bore=[Point(x*p.bore_radius/4, y*p.bore_radius/4) for x, y in SHAFT_PROFILE],
                                              bore_pitch=p.bore_pitch)
            objects = [("Propeller", vertices, faces, 0)]
            if p.make_handle:
                v, f = make_handle_and_axle(HANDLE_PROFILE, AXLE_PROFILE, p.bore_radius,
                                           p.handle_height, p.axle_height, p.bore_pitch, tessellate_polygon)
                objects.append(("Handle and Shaft", v, f, 0))
            if p.make_pusher:
                v, f = revolve_profile(PUSHER_PROFILE, p.bore_radius/4, p.handle_height/40)
                objects.append(("Pusher", v, f, p.handle_height - max(z for _, z in PUSHER_PROFILE) * p.handle_height/40))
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
