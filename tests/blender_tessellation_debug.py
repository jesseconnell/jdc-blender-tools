"""Run with Blender's Python to verify independently skipped tessellations."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collections import Counter
from mathutils.geometry import tessellate_polygon
from extension.propeller.geometry import PropellerParameters, generate_parts

params = PropellerParameters(make_handle=True, make_pusher=True)
regions = ("propeller_bottom", "propeller_top", "handle_shoulder", "shaft_tip")

def generate(skip, callback=tessellate_polygon):
    groups = {}
    parts = generate_parts(params, callback, skip_tessellation=set(skip), boundary_groups=groups)
    return {name: (vertices, faces) for name, vertices, faces, _ in parts}, groups

def boundary_edges(faces):
    counts = Counter(tuple(sorted((face[i], face[(i+1) % len(face)])))
                     for face in faces for i in range(len(face)))
    return {edge for edge, count in counts.items() if count == 1}

def group_edges(indices):
    return {tuple(sorted((indices[i], indices[(i+1) % len(indices)])))
            for i in range(len(indices))}

baseline, baseline_groups = generate(())
for region in regions:
    parts, groups = generate((region,))
    name = "Propeller" if region.startswith("propeller_") else "Handle and Shaft"
    assert groups == baseline_groups
    for part in parts:
        assert parts[part][0] == baseline[part][0]
        if part != name:
            assert parts[part][1] == baseline[part][1]
    selected_groups = [indices for label, indices in groups[name].items()
                       if label == region or label.startswith(region + "_")]
    expected = set().union(*(group_edges(indices) for indices in selected_groups))
    assert expected and boundary_edges(parts[name][1]) == expected, region

def no_callback(_):
    raise AssertionError("A skipped region called the tessellator")

parts, groups = generate(regions, no_callback)
for name in ("Propeller", "Handle and Shaft"):
    expected = set().union(*(group_edges(indices) for indices in groups[name].values()))
    assert boundary_edges(parts[name][1]) == expected
# The Blender operator exposes the same loop indices as selectable vertex groups.
import bpy
import extension
from extension.propeller import ui
extension.register()
bpy.context.scene.jdc_tools_propeller.make_handle = True
ui.SKIP_TESSELLATION = frozenset(regions)
assert bpy.ops.jdc_tools.generate_propeller() == {'FINISHED'}
for obj in bpy.context.selected_objects:
    expected_groups = groups[obj.name]
    assert set(obj.vertex_groups.keys()) == set(expected_groups)
    for name, indices in expected_groups.items():
        group = obj.vertex_groups[name]
        actual = {v.index for v in obj.data.vertices
                  if any(g.group == group.index for g in v.groups)}
        assert actual == set(indices)
extension.unregister()
print("Tessellation debugging checks passed")
