"""Run with: blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/blender_smoke.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy
import bmesh
import extension
import math
from extension.propeller.shaft_profile import SHAFT_PROFILE

extension.register()
wm = bpy.context.window_manager
assert wm.jdc_tools_active_tool == 'PROPELLER'
wm.jdc_tools_active_tool = 'ABOUT'
assert wm.jdc_tools_active_tool == 'ABOUT'
wm.jdc_tools_active_tool = 'PROPELLER'
p = bpy.context.scene.jdc_tools_propeller
for twist, rotation, blades in ((0, 0, 3), (0.2, 0.3, 5), (-0.1, -0.2, 4)):
    p.twist, p.rotation, p.num_blades = twist, rotation, blades
    p.vertical_steps = 3
    assert bpy.ops.jdc_tools.generate_propeller() == {'FINISHED'}
    obj = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_manifold for e in bm.edges), 'mesh has non-manifold edges'
    assert all(f.calc_area() > 1e-12 for f in bm.faces), 'degenerate face'
    assert bm.calc_volume(signed=True) > 0, 'incorrect winding or zero volume'
    # Locate a known shaft point at the bottom and confirm its top position.
    x, y = SHAFT_PROFILE[0]
    bottom = min(obj.data.vertices, key=lambda v: (v.co.x-x)**2 + (v.co.y-y)**2 + v.co.z**2)
    assert (bottom.co.x-x)**2 + (bottom.co.y-y)**2 + bottom.co.z**2 < 1e-8
    angle = math.tau * p.height / 50.0
    tx, ty = math.cos(angle)*x-math.sin(angle)*y, math.sin(angle)*x+math.cos(angle)*y
    top = min(obj.data.vertices, key=lambda v: (v.co.x-tx)**2 + (v.co.y-ty)**2 + (v.co.z-p.height)**2)
    assert (top.co.x-tx)**2 + (top.co.y-ty)**2 + (top.co.z-p.height)**2 < 1e-8
    bm.free()
    bpy.data.objects.remove(obj, do_unlink=True)
p.make_handle = True
p.make_pusher = True
p.bore_radius, p.bore_pitch = 5, 70
p.handle_height, p.axle_height = 50, 30
assert bpy.ops.jdc_tools.generate_propeller() == {'FINISHED'}
assert {obj.name for obj in bpy.context.selected_objects} == {"Propeller", "Handle and Shaft", "Pusher"}
for obj in bpy.context.selected_objects:
    if obj.name == "Handle and Shaft":
        # The taper starts 10 units below the tip and follows smoothstep.
        radii = []
        for z in (70, 72.5, 75, 77.5, 80):
            ring = [math.hypot(v.co.x, v.co.y) for v in obj.data.vertices
                    if abs(v.co.z - z) < 1e-4]
            assert ring, f"missing shaft layer at {z}"
            radii.append(max(ring))
        for actual, factor in zip(radii, (1, 0.9609375, 0.875, 0.7890625, 0.75)):
            assert math.isclose(actual / radii[0], factor, rel_tol=1e-5)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_manifold for e in bm.edges)
    assert all(f.calc_area() > 1e-12 for f in bm.faces)
    assert bm.calc_volume(signed=True) > 0
    bm.free()
    bpy.data.objects.remove(obj, do_unlink=True)
extension.unregister()
assert not hasattr(bpy.types.Scene, 'jdc_tools_propeller')
assert not hasattr(bpy.types.WindowManager, 'jdc_tools_active_tool')
print('Propeller smoke tests passed')

from extension.propeller.shaft_profile import AXLE_PROFILE

print("x = (")
for x,y in sorted(AXLE_PROFILE, key=lambda p: math.atan2(p[1],p[0])):
    print(f"    ({x:.6f},{y:.6f}),")
print(")")


