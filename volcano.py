"""
volcano.py: Procedural volcano generation.
"""

from math import sin, cos, sqrt, pi, exp
from random import Random
from mathutils import Vector


# Generate random positions on the planet
def generate_centers(count, seed):
    rng = Random(seed)
    centers = []

    for i in range(count):
        z = rng.uniform(-1.0, 1.0)
        theta = rng.uniform(0.0, 2.0 * pi)

        r = sqrt(1.0 - z * z)

        center = Vector((
            r * cos(theta),
            r * sin(theta),
            z
        ))

        centers.append(center)

    return centers


# Calculate the height contribution of a volcano
def volcano_height(
    direction,
    center,
    width,
    height,
    crater_depth,
    crater_width
):
    d = (direction - center).length / width

    if d >= 1.0:
        return 0.0

    # Mountain and central depression
    mountain = height * exp(-4.0 * d * d)

    crater = crater_depth * exp(
        -(d / crater_width) ** 2
    )

    # Blend the edges into the base terrain
    falloff = (1.0 - d * d) ** 2

    return (mountain - crater) * falloff


# Combine the contribution from all volcanoes
def volcano_field(
    direction,
    centers,
    width=0.38,
    height=0.3,
    crater_depth=0.25,
    crater_width=0.2
):
    total = 0.0

    for center in centers:
        total += volcano_height(
            direction,
            center,
            width,
            height,
            crater_depth,
            crater_width
        )

    return total