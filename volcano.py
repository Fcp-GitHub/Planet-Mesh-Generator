"""
volcano.py: Procedural volcano generation.
"""

from math import exp
from random import Random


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

    rng = Random(81)

    for center in centers:
        total += volcano_height(
            direction,
            center,
            width + rng.uniform(-0.3, 0.3),
            height + rng.uniform(-0.3, 0.3),
            crater_depth + rng.uniform(0.0, 0.15),
            crater_width + rng.uniform(0.0, 0.05)
        )

    return total

# Get volcano field as a 3d array
def get_field(
    directions,
    centers,
    width = 0.38,
    height = 0.3,
    crater_depth = 0.25,
    crater_width = 0.2,
):
    field = []

    for direction in directions:
        field.append(
            volcano_field(direction, centers, width, height, crater_depth, crater_width)
        )

    return field
