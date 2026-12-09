"""
driver.py: Driver script for the .blend file.
"""

import bpy
from pathlib import Path

if not bpy.data.filepath:
    raise RuntimeError("Save the Blender project first")

filename = Path(bpy.data.filepath).parent / "plugin.py"

exec(
    compile(
        filename.read_text(encoding="utf-8"),
        str(filename),
        "exec"
    ),
    {
        "__name__": "__main__",
        "__file__": str(filename)
    }
)
