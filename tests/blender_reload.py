"""Verify Blender's Reload Scripts refreshes all extension modules."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

import addon_utils
import bpy

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(dir=root, prefix='.reload_test_') as temp:
    scripts = Path(temp)
    addons = scripts / 'addons'
    addons.mkdir()
    package = addons / 'jdc_reload_test'
    shutil.copytree(root / 'extension', package, ignore=shutil.ignore_patterns('__pycache__'))
    os.environ['BLENDER_USER_SCRIPTS'] = str(scripts)
    bpy.utils.refresh_script_paths()
    sys.path.insert(0, str(addons))
    module = addon_utils.enable('jdc_reload_test', default_set=True)
    assert module is not None
    for generation in (1, 2):
        for file in ('shaft_profile.py', 'geometry.py', 'ui.py'):
            path = package / 'propeller' / file
            with path.open('a') as stream:
                stream.write(f'\nRELOAD_TEST_GENERATION = {generation}\n')
            # Ensure Python invalidates the compiled module even within one second.
            stat = path.stat()
            os.utime(path, (stat.st_atime, stat.st_mtime + 3))
        bpy.utils.load_scripts(reload_scripts=True)
        from jdc_reload_test.propeller import shaft_profile, geometry, ui
        assert shaft_profile.RELOAD_TEST_GENERATION == generation
        assert geometry.RELOAD_TEST_GENERATION == generation
        assert ui.RELOAD_TEST_GENERATION == generation
        assert module.propeller.ui is ui
        assert module.draw_propeller is ui.draw_propeller
        assert bpy.types.Scene.jdc_tools_propeller is not None
        assert bpy.ops.jdc_tools.generate_propeller() == {'FINISHED'}
        bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    addon_utils.disable('jdc_reload_test', default_set=True)
    assert not hasattr(bpy.types.Scene, 'jdc_tools_propeller')
print('Extension reload checks passed')
