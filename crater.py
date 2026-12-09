"""
crater.py: Procedural impact crater generation.
"""

from random import Random


# Give each crater a different size
def generate_craters(centers, min_radius, max_radius, seed):
    rng = Random(seed)
    craters = []

    for center in centers:
        radius = rng.uniform(min_radius, max_radius)
        craters.append((center, radius))

    return craters


def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)


# Calculate the crater profile
def crater_height(
    direction,
    center,
    radius,
    depth,
    rim_height,
    rim_width
):
    d = (direction - center).length / radius

    # Inner bowl
    if d <= 1.0:
        t = smoothstep(d)
        return -depth + (depth + rim_height) * t

    # Outer slope of the rim
    if d < 1.0 + rim_width:
        t = (d - 1.0) / rim_width
        return rim_height * (1.0 - smoothstep(t))

    return 0.0


# Combine all crater heights
def crater_field(
    direction,
    craters,
    depth=0.35,
    rim_height=0.12,
    rim_width=0.45
):
    total = 0.0

    for center, radius in craters:
        total += crater_height(
            direction,
            center,
            radius,
            depth * radius,
            rim_height * radius,
            rim_width
        )

    return total

def get_field(
    directions,
    craters,
    depth = 0.35,
    rim_height = 0.12,
    rim_width = 0.45,
):
    field = []

    for direction in directions:
        field.append(crater_field(
            direction,
            craters,
            depth,
            rim_height,
            rim_width,
        ))

    return field 
