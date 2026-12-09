"""
terrain.py: Central terrain settings and geological generation.
"""

import importlib.util
from pathlib import Path

import bpy
import bmesh

from math import sin, cos, sqrt, pi, exp, isfinite
from random import Random
from mathutils import Vector


#Load the terrain modules
def load_module(name):
    path = Path(__file__).parent / (name + ".py")

    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


heightmap = load_module("heightmap")
volcano = load_module("volcano")
crater = load_module("crater")
valley = load_module("valley")
material = load_module("material")

DEFAULT_SETTINGS = {
    #Base terrain
    "radius": 1.0,
    "seed": 42,
    "amplitude": 0.08,
    "scale": 1.5,
    "octaves": 5,
    "persistence": 0.7,
    "lacunarity": 2.0,

    

    #Volcanoes
    "volcano_count": 4,
    "volcano_width": 0.45,
    "volcano_height": 0.60,
    "volcano_crater_depth": 0.55,
    "volcano_crater_width": 0.23,

    #Impact craters
    "crater_count": 5,
    "crater_min_radius": 0.08,
    "crater_max_radius": 0.30,
    "crater_depth": 0.45,
    "crater_rim_height": 0.18,
    "crater_rim_width": 0.35,

    #Valleys
    "valley_count": 3,
    "valley_length": 1.8,
    "valley_curvature": 0.23,
    "valley_samples": 192,
    "valley_width": 0.13,
    "valley_depth": 0.12,
}

#Validate terrain parameters
def validate_settings(s):
    if s.keys() != DEFAULT_SETTINGS.keys():
        raise ValueError("Missing or unknown terrain settings")

    if not all(
        isinstance(v, (int, float))
        and not isinstance(v, bool)
        and isfinite(v)
        for v in s.values()
    ):
        raise ValueError("Invalid terrain parameter")

    for name in (
        "seed", "octaves", "valley_samples",
        "volcano_count", "crater_count", "valley_count"
    ):
        if type(s[name]) is not int:
            raise ValueError(name + " must be an integer")

    for name in (
        "volcano_count", "crater_count", "valley_count",
        "amplitude", "volcano_height",
        "volcano_crater_depth", "crater_depth",
        "crater_rim_height", "valley_curvature",
        "valley_depth"
    ):
        if s[name] < 0:
            raise ValueError(name + " cannot be negative")

    for name in (
        "radius", "scale", "lacunarity",
        "volcano_width", "volcano_crater_width",
        "crater_min_radius", "crater_max_radius",
        "crater_rim_width", "valley_width",
        "valley_length"
    ):
        if s[name] <= 0:
            raise ValueError(name + " must be positive")

    if s["octaves"] < 1 or s["valley_samples"] < 2:
        raise ValueError("Invalid sampling resolution")

    if not 0 <= s["persistence"] <= 1:
        raise ValueError("Persistence must be between 0 and 1")

    if s["crater_min_radius"] > s["crater_max_radius"]:
        raise ValueError("Invalid crater radius range")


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


def regenerate_planet(planet, settings):
    s = settings.copy()
    validate_settings(s)

    if planet.type != "MESH" or planet.mode != "OBJECT":
        raise ValueError("Planet must be a mesh in Object Mode")

    if planet.data.users != 1:
        raise ValueError("Planet mesh must not be shared")

    if planet.data.shape_keys is not None:
        raise ValueError("Planet mesh must not have shape keys")

    seed = s["seed"]

    #Generate volcanoes
    volcano_centers = generate_centers(
        count=s["volcano_count"],
        seed=seed
    )

    #Generate centers' positions for the impact craters
    crater_centers = generate_centers(
        count=s["crater_count"],
        seed=seed + 81
    )

    # Generate impact craters from given centers' positions
    craters = crater.generate_craters(
        crater_centers,
        min_radius=s["crater_min_radius"],
        max_radius=s["crater_max_radius"],
        seed=seed + 81
    )

    #Generate centers' positions for the valley paths
    valley_centers = generate_centers(
        count=s["valley_count"],
        seed=seed + 279
    )

    # Generate valley paths from given centers' positions
    valley_paths = valley.generate_paths(
        valley_centers,
        length=s["valley_length"],
        curvature=s["valley_curvature"],
        samples=s["valley_samples"],
        seed=seed + 279
    )

    valley_tree = valley.build_tree(valley_paths)

    #Combine geological height fields
    def geological_height(direction):
        volcano_h = volcano.volcano_field(
            direction,
            volcano_centers,
            width=s["volcano_width"],
            height=s["volcano_height"],
            crater_depth=s["volcano_crater_depth"],
            crater_width=s["volcano_crater_width"]
        )

        crater_h = crater.crater_field(
            direction,
            craters,
            depth=s["crater_depth"],
            rim_height=s["crater_rim_height"],
            rim_width=s["crater_rim_width"]
        )

        valley_h = valley.valley_field(
            direction,
            valley_tree,
            width=s["valley_width"],
            depth=s["valley_depth"]
        )

        return volcano_h + crater_h #+ valley_h

    directions, elevations = heightmap.apply_heightmap(
        mesh=planet.data,
        radius=s["radius"],
        amplitude=s["amplitude"],
        scale=s["scale"],
        octaves=s["octaves"],
        persistence=s["persistence"],
        lacunarity=s["lacunarity"],
        seed=seed,
        feature_height=geological_height
    )

    # Add materials based on features
    #bpy.ops.object.editmode_toggle()
    #bm = bmesh.from_edit_mesh(planet.data)

    #material.get_height_based_materials(
    #    mesh = bm, 
    #    active_object = bpy.context.active_object, 
    #    boundaries = [min(elevations), max(elevations)],
    #    base_radius = s["radius"]
    #)

    volcano_field = volcano.get_field(directions, volcano_centers, s["volcano_width"], s["volcano_crater_depth"], s["volcano_crater_width"])
    #crater_field = crater.get_field(directions, craters, s["crater_depth"], s["crater_rim_height"], s["crater_rim_width"])
    #valley_field = valley.get_field(directions, valley_tree, s["valley_width"], s["valley_depth"])

    material.get_feature_based_material(
        planet = planet,
        feature_field = volcano_field,
    )

    #bpy.ops.object.editmode_toggle()


    return {
        "settings": s,
        "volcano_centers": volcano_centers,
        "craters": craters,
        "valley_paths": valley_paths,
    }
