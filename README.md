# JDC Tools

A modular Blender extension for creating configurable meshes. The first tool generates a propeller with a twisted shaft bore through the hub, blades, an outer rim, and openings between the blades.

Much of this extension was developed with assistance from OpenAI Codex, under my direction and review.

## Install and use

Requires Blender 4.2 or newer (currently tested in Blender 5.3). Build the ZIP as described below, then in Blender open **Edit → Preferences → Get Extensions**, use the upper-right menu and choose **Install from Disk**, and select the ZIP. Enable the extension if needed.

In the 3D Viewport, open the sidebar with **N**, select **JDC Tools**, choose **Propeller**, adjust its settings and click **Generate Propeller**. The new object is created at the 3D cursor. Each press creates a new object; changing settings does not modify existing objects. Use Blender's STL exporter when needed.

Dimensions are in Blender units, interpreted as millimeters for the shaft bore: the shared shaft radius defaults to 4 units, and Shaft Pitch defaults to one full turn per 50 units of height, counterclockwise looking down the positive Z axis. Shaft Pitch and Shaft Radius also control the optional matching handle and shaft. Enable Generate Handle and Shaft and/or Generate Pusher to create the accessories at the 3D cursor. Handle Height scales the handle and pusher vertically, and Shaft Length controls the exposed twisted shaft, which tapers smoothly to 75% width over its top 10 units (or over its full length if shorter). The bore twist is independent of Vertical Rotation. For a millimeter-scale design, either treat one unit as one millimeter consistently when exporting, or configure scene and export units appropriately. Angles are displayed using Blender's angle controls. **Vertical Rotation** twists the cross-section through the height; **Profile Twist** curves the blades across their radius. Custom Twist Start controls where profile twist begins; Twist Blades Only instead uses the blade ends as its range. Resolution controls affect detail and mesh size. Some combinations cannot form a valid profile and report an error.

During development, Blender's **Blender menu → System → Reload Scripts** reloads this extension's profile, geometry, and UI modules. Blender reloads the files from the installed extension directory; changes in a separate source checkout must first be copied or installed there. Existing objects are not regenerated.

## Build and share

Run the rebuild script from any directory:

```sh
/path/to/jdc-blender-tools/rebuild.sh
```

From the project directory, use `./rebuild.sh`. It validates the manifest, runs the Blender smoke tests, and builds `build/jdc-tools-<version>.zip` only if those checks pass. It uses `blender` from your PATH; set `BLENDER=/path/to/blender` to select another executable. The version comes from `extension/blender_manifest.toml`.

Install the resulting ZIP in a clean Blender profile and exercise the tool before distributing it. Blender's extension builder excludes development artifacts. The extension uses Blender's built-in Python API and has no external Python dependencies. The manifest targets Blender 4.2+, but test each Blender version and operating system you plan to support before claiming compatibility.

## Attribution and license

The propeller design is adapted from [Flying Copter Toy](https://www.thingiverse.com/thing:6950389) by [Dnnyboy_11 (Daniel Moore)](https://www.thingiverse.com/Dnnyboy_11/designs), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The handle base and pusher profile points were copied; the shaft shape was modified and incorporated into a parametric generator. See [design attribution and licensing](extension/ATTRIBUTION.md) for details and sharing guidance.

The adapted design and generated models are offered under CC BY-SA 4.0. The extension code is licensed under [GPL version 3 only](extension/LICENSE).

## Versioning

The `version` field in `extension/blender_manifest.toml` is the source of truth. Use numeric `MAJOR.MINOR.PATCH` versions: increment the patch for fixes, the minor version for new capabilities, and the major version for incompatible changes. While the extension is in `0.x`, expect features and behavior to evolve; note breaking changes in release notes. Before sharing a release, update the manifest, run `./rebuild.sh`, test the resulting ZIP in Blender, and tag the corresponding Git commit (for example, `v0.2.0`). Avoid distributing different builds under the same version.

## Development

```text
extension/
  blender_manifest.toml     Extension metadata
  __init__.py               Shared sidebar, tool selector, and registration
  propeller/
    geometry.py             Profile construction and mesh extrusion
    shaft_profile.py        Normalized shaft outline, in millimeters
    ui.py                   Blender properties, operator, and panel
    __init__.py             Propeller registration
tests/
  blender_smoke.py          Blender integration and mesh checks
```

Add future capabilities as sibling packages under `extension/`, with their own registration and UI, then add them to the shared tool selector in `extension/__init__.py`. Geometry code is independent of `bpy`; the Blender operator supplies Blender's triangulator. The current generation parameters are intentionally local to the propeller tool and can evolve, including for a future axle.

The shared generator is `extension/propeller/geometry.py`. Outside Blender, add `extension/propeller` to Python's module search path and import `PropellerParameters` and `generate_parts` from `geometry`. Pass a parameter instance and a `triangulate` callback to `generate_parts`; it returns `(name, vertices, faces, z_offset)` tuples. Coordinates are in Blender units and angles are radians. The callback must accept loops of 2D points and return triangle indices into the concatenated loops, as Blender's `mathutils.geometry.tessellate_polygon` does. The propeller and handle require this tessellation; a browser runtime will need a compatible implementation. Blender also recalculates face normals when creating each object, so an outside-Blender consumer must account for that step to reproduce the final Blender mesh winding.

For tessellation inspection, edit `SKIP_TESSELLATION` in `extension/propeller/ui.py`. It is empty by default; for example, `frozenset({"propeller_top", "handle_shoulder"})` leaves those surfaces open. The independent region names are `propeller_bottom`, `propeller_top`, `handle_shoulder`, and `shaft_tip`. To skip all regions, set `SKIP_TESSELLATION = TESSELLATION_REGIONS`; to skip all except the shaft tip, use `TESSELLATION_REGIONS - {"shaft_tip"}`. In Blender, each generated propeller and handle has named vertex groups for the boundary loops; in Edit Mode, select a group in Object Data Properties → Vertex Groups and use Select to highlight its vertices. The pusher has no tessellated regions. Skipped surfaces produce open, non-manifold meshes intended for inspection, not printing. Programmatic consumers can pass the same names via `generate_parts(..., skip_tessellation=...)` and supply a dictionary as `boundary_groups` to receive the loop indices.

Run the integration smoke tests using Blender:

```sh
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/blender_smoke.py
```

The test checks registration, a few parameter combinations, closed manifold edges, nondegenerate faces, and outward volume. It does not establish printability for every parameter combination; inspect designs in Blender and your slicer before use.

![Screenshot of propeller tool](extension/propeller/prop_ss.png)
