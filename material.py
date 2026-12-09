"""
material.py: Parametric materials for the terrain elements.
"""

import bpy
import bmesh


# Material based on given height levels
def get_height_based_materials(
    mesh,
    active_object,
    boundaries,
    base_radius,
    levels = [0.3, 0.6],
):

    def get_closest_verts_dist(face):
        """
        Get face's closest vertex to the center of the icosphere.
        """
        dist = 0.0

        for v in face.verts:
            new_dist = v.co.length
            if new_dist > dist:
                dist = new_dist

        return dist

    levels.append(1.0)

    dist_boundaries = boundaries[1] - boundaries[0]

    # Get actual elevations' percentages
    actual_levels = [boundaries[0] * (1 - level) + boundaries[1] * level for level in levels]

    prev_level = boundaries[0] - 1.

    for i, level in enumerate(levels):

        # Create new material
        mat = bpy.data.materials.new(name = f"mat_height_upto_{level}")

        print(f"Created new material: {mat.name} (level={level})")

        # Append new material to the active object's materials list
        active_object.data.materials.append(mat)
        
        # Set active material
        active_object.active_material_index = i

        # Iterate through the faces of the mesh
        print(f"Analyzing {len(mesh.faces)} faces...")
        print(f"Interval of selection: [{prev_level}, {actual_levels[i]}]")
        for f in mesh.faces:

            # Get the face's closest vertex to the center of the icosphere
            dist = get_closest_verts_dist(f) - base_radius

            if dist >= prev_level and dist <= actual_levels[i]:
                # select the face and assign the active material
                f.select = True
                bpy.ops.object.material_slot_assign()
                f.select = False

        prev_level = actual_levels[i]

# Material based on feature
def get_feature_based_material(
    planet,
    feature_field,
): 

    # Toggle edit mode ON
    bpy.ops.object.editmode_toggle()

    mesh = bmesh.from_edit_mesh(planet.data)

    """
    for i, v in enumerate(mesh.verts):
        is_feature = feature_field[i] != 0.0
        v.select_set(is_feature)
    """

    # Material index
    # This ensures that the parameter is unique
    get_feature_based_material.mat_id = 0

    # Create new material
    #TODO: add a naming parameter/feature
    mat_feature = bpy.data.materials.new(name = f"mat_feature")

    print(f"Created new material: {mat_feature.name}")

    # Get active object
    active_object = bpy.context.active_object

    # Append new material to the active object's materials list
    active_object.data.materials.append(mat_feature)
    
    # Set active material
    active_object.active_material_index = get_feature_based_material.mat_id

    # Update material ID for next call
    get_feature_based_material.mat_id += 1

    # Get vertices in the field
    for i, v in enumerate(mesh.verts):
        v.select_set(feature_field[i] != 0.0)

    #feature_verts = [v for i, v in enumerate(mesh.verts) if feature_field[i] != 0.0]

    # Flush selection
    # In practice this will select only the faces with all vertices selected
    mesh.select_mode = {"VERT", "EDGE", "FACE"}
    mesh.select_flush_mode()
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)

    # Assign material to selected faces
    bpy.ops.object.material_slot_assign()

    # Inverse selection
    bpy.ops.mesh.select_all(action = "INVERT")

    # Assign material to the rest of the planet
    mat_base = bpy.data.materials.new(name = f"mat_base")

    print(f"Created new material: {mat_base.name}")

    # Append new material to the active object's materials list
    active_object.data.materials.append(mat_base)

    # Set active material
    active_object.active_material_index = get_feature_based_material.mat_id

    # Update material ID for next call
    get_feature_based_material.mat_id += 1

    # Assign material to selected faces
    bpy.ops.object.material_slot_assign()

    # Toggle edit mode OFF
    bpy.ops.object.editmode_toggle()
