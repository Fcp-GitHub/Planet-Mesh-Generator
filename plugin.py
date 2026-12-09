"""
plugin.py: Main script source file, to be split into different modules during development.
"""

import bpy
import gpu, blf
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from pathlib import Path
import importlib.util


""" Constants """

RAD_PERC = 20   #TODO: get the wireframe to adjust (RAD_PERC bigger than sphere)
_CALLBACK_STR = "_volume_boundaries_draw_handler"
_DRAW_CALLBACK = None
_UI_GRID_SHADER = gpu.shader.from_builtin("UNIFORM_COLOR")   # From Blender's builtin shaders

# Edge vertices' coordinates
_BOX_EDGES_INDICES = (
    (0, 1), (1, 2), (2, 3), (3, 0),
    (4, 5), (5, 6), (6, 7), (7, 4),
    (0, 4), (1, 5), (2, 6), (3, 7), 
)


""" Function definitions """

def _get_vol_corners(
    first_corner: Vector,
    last_corner : Vector,
):
    """
    Get volume corners based on provided "boundary" vertices.
    
    Parameters
    ----------
    - first_corner: first vertex.
    - last_corner : last vertex.
    """
    return [
        Vector((first_corner.x, first_corner.y, first_corner.z)),
        Vector((last_corner.x , first_corner.y, first_corner.z)),
        Vector((last_corner.x , last_corner.y , first_corner.z)),
        Vector((first_corner.x, last_corner.y , first_corner.z)),
        Vector((first_corner.x, first_corner.y, last_corner.z )),
        Vector((last_corner.x , first_corner.y, last_corner.z )),
        Vector((last_corner.x , last_corner.y , last_corner.z )),
        Vector((first_corner.x, last_corner.y , last_corner.z )),
    ]

#_get_vol_corners

def draw_volume_boundaries():
    """
    Draw UI volume boundaries using a separate shader. 
    """
    first_corner = Vector((-1.0, -1.0, -1.0))
    last_corner  = Vector((+1.0, +1.0, +1.0))
    
    coords = _get_vol_corners(
         first_corner = first_corner, 
         last_corner  = last_corner,
    )

    # Generate a GPUBatch object ("reusable container for drawable geometry")
    batch  = batch_for_shader(
        shader  = _UI_GRID_SHADER, 
        type    = "LINES",
        content = {
            "pos": coords,
        },
        indices = _BOX_EDGES_INDICES
    )

    # Set GPU states
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("LESS_EQUAL")

    # Bind shader and set `color` uniform
    _UI_GRID_SHADER.bind()
    _UI_GRID_SHADER.uniform_float("color", (1.0, 0.0, 0.0, 1.0))

    # Run the shader
    batch.draw(_UI_GRID_SHADER)

    # Reset GPU states
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("NONE")

#draw_volume_boundaries

def load_module(name):
    path = Path(__file__).parent / (name + ".py")

    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module

""" Main script """
def main():
    #Load terrain generation
    terrain_path = Path(bpy.data.filepath).parent / "terrain.py"
    
    terrain_spec = importlib.util.spec_from_file_location(
        "terrain", terrain_path
    )
    
    terrain = importlib.util.module_from_spec(terrain_spec)
    terrain_spec.loader.exec_module(terrain)

    particles = load_module("particles")
    
    settings = terrain.DEFAULT_SETTINGS.copy()
    terrain.validate_settings(settings)
    
    if bpy.context.mode != "OBJECT":
        raise RuntimeError("Switch to Object Mode before generating terrain")
    
    #Reuse the planet mesh
    planet = bpy.data.objects.get("Planet")
    
    if planet is None:
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=7,
            radius=settings["radius"],
            location=(0, 0, 0)
        )
    
        planet = bpy.context.active_object
        planet.name = "Planet"
    
    elif bpy.context.scene.objects.get("Planet") is None:
        raise ValueError("Planet belongs to another scene")
    
    terrain_data = terrain.regenerate_planet(
        planet,
        settings
    )
    
    bpy.app.driver_namespace["planet_terrain_data"] = terrain_data
    
    # Draw UI grid only once
    #TODO: can this section be improved?
    old_handler = bpy.app.driver_namespace.pop(_CALLBACK_STR, None)
    if old_handler is not None:
        bpy.types.SpaceView3D.draw_handler_remove(old_handler, "WINDOW")
    
    # Add UI grid drawer function callback, but only once
    if (not bpy.app.background) and (_DRAW_CALLBACK is None):
        DRAW_CALLBACK = bpy.types.SpaceView3D.draw_handler_add(
            draw_volume_boundaries, 
            (), 
            "WINDOW", 
            "POST_VIEW",
        )
    
        # This is for the driver script in the `.blend` file
        #TODO: This should be automatic, not manually called by the user
        bpy.app.driver_namespace[_CALLBACK_STR] = DRAW_CALLBACK
    
        # Run drawer script
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()

    particles.generate_particles()

if __name__ == "__main__":
    main()
