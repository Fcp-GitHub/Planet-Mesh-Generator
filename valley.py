"""
valley.py: Procedural valley and canyon generation.
"""

from math import sin, cos, pi
from random import Random
from mathutils.kdtree import KDTree


#Generate winding paths along the sphere
def generate_paths(
    centers,
    length=1.5,
    curvature=0.15,
    samples=96,
    seed=321
):
    rng = Random(seed)
    paths = []

    for center in centers:
        tangent = center.orthogonal().normalized()
        bitangent = center.cross(tangent).normalized()

        angle = rng.uniform(0, 2 * pi)

        forward = (
            tangent * cos(angle)
            + bitangent * sin(angle)
        )

        side = center.cross(forward).normalized()

        phase = rng.uniform(0, 2 * pi)

        path = []

        for i in range(samples):
            t = i / (samples - 1)

            a = (t - 0.5) * length

            bend = curvature * sin(2 * pi * t + phase)

            point = (
                center * cos(a)
                + forward * sin(a)
                + side * bend
            ).normalized()

            path.append(point)

        paths.append(path)

    return paths


#Store the path points for nearest point searches
def build_tree(paths):
    points = [point for path in paths for point in path]

    if not points:
        return None

    tree = KDTree(len(points))

    for i, point in enumerate(points):
        tree.insert(point, i)

    tree.balance()

    return tree


#Lower the terrain around the valley paths
def valley_field(direction, tree, width=0.09, depth=0.15):
    if tree is None:
        return 0.0

    _, _, distance = tree.find(direction)

    if distance >= width:
        return 0.0

    t = distance / width
    falloff = t * t * (3.0 - 2.0 * t)

    return -depth * (1.0 - falloff)


def get_field(
    directions,
    tree,
    width = 0.09,
    depth = 0.15,
):
    field = []

    for direction in directions:
        field.append(valley_field(
            direction,
            tree,
            width,
            depth,
        ))

    return field
