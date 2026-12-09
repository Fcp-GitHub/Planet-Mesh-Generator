"""
heightmap.py: Heightmap generation for the planet mesh.
"""

from random import Random
from math import isfinite
from mathutils import Vector, noise


# Combine noise at different frequencies
def fractal_noise(position, octaves, persistence, lacunarity):
    total = 0.0
    weight_sum = 0.0

    amplitude = 1.0
    frequency = 1.0

    for i in range(octaves):
        total += amplitude * noise.noise(
            position * frequency,
            noise_basis="PERLIN_ORIGINAL"
        )

        weight_sum += amplitude

        frequency *= lacunarity
        amplitude *= persistence

    return total / weight_sum


def apply_heightmap(
    mesh,
    radius,
    amplitude=0.2,
    scale=2.0,
    octaves=5,
    persistence=0.5,
    lacunarity=2.0,
    seed=42,
    feature_height=None
):

    if len(mesh.vertices) == 0:
        raise ValueError("Planet mesh has no vertices")

    #Check existing terrain attributes
    base = mesh.attributes.get("terrain_direction")

    if base is not None and (
        base.data_type != "FLOAT_VECTOR"
        or base.domain != "POINT"
    ):
        raise ValueError("Invalid terrain direction attribute")

    elevation = mesh.attributes.get("terrain_elevation")

    if elevation is not None and (
        elevation.data_type != "FLOAT"
        or elevation.domain != "POINT"
    ):
        raise ValueError("Invalid terrain elevation attribute")

    # Offset the noise based on the seed
    rng = Random(seed)

    offset = Vector((
        rng.uniform(-100, 100),
        rng.uniform(-100, 100),
        rng.uniform(-100, 100)
    ))

    directions = []
    heights = []

    #Get the height at each vertex
    for i, vertex in enumerate(mesh.vertices):
        if base is None:
            direction = vertex.co.normalized()
        else:
            direction = Vector(base.data[i].vector)

        if not all(isfinite(x) for x in direction) or direction.length == 0:
            raise ValueError("Invalid radial direction")

        position = direction * scale + offset

        height = fractal_noise(
            position,
            octaves,
            persistence,
            lacunarity
        )

        directions.append(direction)
        heights.append(height)

    min_height = min(heights)
    max_height = max(heights)

    height_range = max_height - min_height

    #Calculate elevations before updating the mesh
    elevations = []
    coordinates = []

    for i, direction in enumerate(directions):
        if height_range > 0.000001:
            h = (heights[i] - min_height) / height_range
        else:
            h = 0.5
        displacement = amplitude * (h - 0.5)
        if feature_height is not None:
            displacement += feature_height(direction)
        new_radius = radius + displacement
        if not isfinite(new_radius) or new_radius <= 0 or new_radius > 1e30:
            raise ValueError("Invalid terrain displacement")
        elevations.append(displacement)
        coordinates.extend(direction * new_radius)

    #Store the original radial directions
    if base is None:
        mesh.attributes.new(
            name="terrain_direction",
            type="FLOAT_VECTOR",
            domain="POINT"
        )
        mesh.attributes["terrain_direction"].data.foreach_set(
            "vector",
            [
                component
                for direction in directions
                for component in direction
            ]
        )

    #Store elevation data
    if mesh.attributes.get("terrain_elevation") is None:
        mesh.attributes.new(
            name="terrain_elevation",
            type="FLOAT",
            domain="POINT"
        )

    #Update the mesh
    mesh.vertices.foreach_set("co", coordinates)
    mesh.attributes["terrain_elevation"].data.foreach_set(
        "value",
        elevations
    )
    mesh.update()

    return directions, elevations
