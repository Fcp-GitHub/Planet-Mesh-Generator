"""
heightmap.py: Heightmap generation for the planet mesh.
"""

from random import Random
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
    # Offset the noise based on the seed
    rng = Random(seed)

    offset = Vector((
        rng.uniform(-100, 100),
        rng.uniform(-100, 100),
        rng.uniform(-100, 100)
    ))

    directions = []
    heights = []

    # Get the height at each vertex
    for vertex in mesh.vertices:
        direction = vertex.co.normalized()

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

    # Normalize heights between 0 and 1
    for i, vertex in enumerate(mesh.vertices):
        if height_range > 0.000001:
            h = (heights[i] - min_height) / height_range
        else:
            h = 0.5

        displacement = amplitude * (h - 0.5)

        #Add Geological featuers
        if feature_height is not None:
            displacement += feature_height(directions[i]) 

        # Displace along the radial direction
        vertex.co = directions[i] * (radius + displacement)

    mesh.update()