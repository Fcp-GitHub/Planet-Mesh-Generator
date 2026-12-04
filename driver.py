"""
driver.py: Driver script for the `.blend` file.
"""

import bpy
import os

for mesh in bpy.data.meshes:
    bpy.data.meshes.remove(mesh)

# Extremely chip hack, we gotta find a better way
first_run = True

if first_run:
    first_run = False
else:
    bpy.types.SpaceView3D.draw_handler_remove(bpy.app.driver_namespace.pop("_volume_boundaries_draw_handler"), "WINDOW")

filename =  os.path.join(os.path.dirname(bpy.data.filepath), "plugin.py")
exec(compile(open(filename).read(), filename, "exec"))
