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

RADIUS = 1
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


""" Main script """

# Generate icosphere
bpy.ops.mesh.primitive_ico_sphere_add(
    subdivisions = 7, 
    radius       = RADIUS,
)

#Load heightmap module
heightmap_path = Path(bpy.data.filepath).parent / "heightmap.py"

spec = importlib.util.spec_from_file_location(
    "heightmap", heightmap_path
)

heightmap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(heightmap)

#Generate planetary terrain
planet = bpy.context.active_object

# Load volcano module
volcano_path = Path(bpy.data.filepath).parent / "volcano.py"

volcano_spec = importlib.util.spec_from_file_location(
    "volcano", volcano_path
)

volcano = importlib.util.module_from_spec(volcano_spec)
volcano_spec.loader.exec_module(volcano)

# Generate volcano positions
volcano_centers = volcano.generate_centers(
    count=3,
    seed=42
)

# Load crater module
crater_path = Path(bpy.data.filepath).parent / "crater.py"

crater_spec = importlib.util.spec_from_file_location(
    "crater", crater_path
)

crater = importlib.util.module_from_spec(crater_spec)
crater_spec.loader.exec_module(crater)

# Generate crater positions and sizes
crater_centers = volcano.generate_centers(
    count=12,
    seed=123
)

craters = crater.generate_craters(
    crater_centers,
    min_radius=0.08,
    max_radius=0.30,
    seed=123
)

#Load valley module
valley_path = Path(bpy.data.filepath).parent / "valley.py"

valley_spec = importlib.util.spec_from_file_location(
    "valley", valley_path
)

valley = importlib.util.module_from_spec(valley_spec)
valley_spec.loader.exec_module(valley)

#Generate valley paths
valley_centers = volcano.generate_centers(
    count=3,
    seed=321
)

valley_paths = valley.generate_paths(
    valley_centers,
    length=1.8,
    curvature=0.23,
    samples=192,
    seed=321
)

valley_tree = valley.build_tree(valley_paths)

#Combine geological height fields
def geological_height(direction):
    volcano_h = volcano.volcano_field(
        direction,
        volcano_centers,
        width=0.45,
        height=0.60,
        crater_depth=0.55,
        crater_width=0.23
    )

    crater_h = crater.crater_field(
        direction,
        craters,
        depth=0.45,
        rim_height=0.18,
        rim_width=0.35
    )

    valley_h = valley.valley_field(
        direction,
        valley_tree,
        width=0.13,
        depth=0.12
    )

    return volcano_h + crater_h + valley_h

heightmap.apply_heightmap(
    planet.data,
    radius=RADIUS,
    amplitude=0.12,
    scale=2.0,
    octaves=3,
    persistence=0.5,
    lacunarity=2.0,
    seed=42,
    feature_height=geological_height
)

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
