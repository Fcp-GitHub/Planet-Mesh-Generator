"""
tornado.py: Procedural planetary tornadoes.
"""

import bpy
import importlib.util

from pathlib import Path
from random import Random
from math import sin, cos, sqrt, pi
from mathutils import Vector, Matrix


#Tornado parameters
SEED = 82
TORNADO_COUNT = 2
PARTICLE_COUNT = 1500

HEIGHT = 0.75
BASE_WIDTH = 0.025
TOP_WIDTH = 0.23
PARTICLE_SIZE = 0.012

ROTATIONS = 4
RISE_CYCLES = 2
BEND = 0.10
WATER_LEVEL = 0.0

OBJECT_NAME = "Planet_Tornadoes"


#Loading the existing particle module
path = Path(bpy.data.filepath).parent / "particles.py"

spec = importlib.util.spec_from_file_location(
    "particles", path
)

particles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(particles)


#Generate tornado locations
def generate_directions(count, rng, volcano_centers):
    directions = []

    for i in range(500):
        z = rng.uniform(-1.0, 1.0)
        theta = rng.uniform(0.0, 2 * pi)

        r = sqrt(1.0 - z * z)

        direction = Vector((
            r * cos(theta),
            r * sin(theta),
            z
        ))

        if any(
            (direction - c).length < 0.5
            for c in volcano_centers + directions
        ):
            continue

        directions.append(direction)

        if len(directions) == count:
            break

    return directions[:count]


#Create tornado material
def create_material():
    material = bpy.data.materials.get(
        "Planet_Tornado_Material"
    )

    if material is None:
        material = bpy.data.materials.new(
            "Planet_Tornado_Material"
        )

    material.diffuse_color = (
        0.40, 0.48, 0.55, 1.0
    )

    material.use_nodes = True

    shader = material.node_tree.nodes.get(
        "Principled BSDF"
    )

    if shader is not None:
        shader.inputs["Base Color"].default_value = (
            0.40, 0.48, 0.55, 1.0
        )

        shader.inputs["Roughness"].default_value = 0.85

    return material


#Generate initial particle properties
def create_seeds(rng):
    seeds = []

    for i in range(PARTICLE_COUNT):
        seeds.append((
            rng.random(),
            rng.uniform(0, 2 * pi),
            rng.uniform(0.85, 1.15),
            rng.uniform(0.6, 1.4)
        ))

    return seeds


#Calculate particle positions
def tornado_particles(emitter, seeds, time):
    location, axis = emitter

    tangent = axis.orthogonal().normalized()
    bitangent = axis.cross(tangent).normalized()

    result = []

    for phase, angle, spread, size in seeds:

        #Normalized particle age
        u = (phase + time * RISE_CYCLES) % 1.0

        height = HEIGHT * u

        #Expand the funnel with height
        radius = (
            BASE_WIDTH +
            (TOP_WIDTH - BASE_WIDTH) * u ** 1.5
        ) * spread

        #Rotate around the tornado axis
        theta = angle + 2 * pi * ROTATIONS * u

        radial = (
            tangent * cos(theta) +
            bitangent * sin(theta)
        )

        #Bend the funnel
        bend = (
            tangent * sin(2 * pi * time + u * 4.0)
            + bitangent * cos(2 * pi * time + u * 4.0)
        ) * BEND * u * u

        position = (
            location
            + axis * height
            + radial * radius
            + bend
        )

        #Fade to black 
        fade = min(1.0, u * 10, (1.0 - u) * 10)

        particle_size = (
            PARTICLE_SIZE * size * fade
        )

        result.append((position, particle_size))

    return result


#Create a combined tornado mesh
def create_tornado_mesh(planet, capacity):
    old = bpy.data.objects.get(OBJECT_NAME)

    if old is not None:
        if not old.get("generated_tornadoes"):
            raise ValueError("Tornado object name already in use")

        old_mesh = old.data

        bpy.data.objects.remove(old, do_unlink=True)

        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    vertices = []
    faces = []

    for i in range(capacity):
        offset = i * 6

        for direction in particles.OFFSETS:
            vertices.append(
                tuple(direction * PARTICLE_SIZE)
            )

        for face in particles.FACES:
            faces.append(
                tuple(offset + j for j in face)
            )

    mesh = bpy.data.meshes.new("Tornado_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)

    bpy.context.scene.collection.objects.link(obj)

    obj["generated_tornadoes"] = True

    obj.parent = planet
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0, 0, 0)

    mesh.materials.append(create_material())

    obj.color = (0.40, 0.48, 0.55, 1.0)

    return obj


#Generate and animate tornadoes
def generate_tornadoes():
    planet = bpy.data.objects.get("Planet")

    if planet is None:
        raise RuntimeError("Generate the planet first")

    data = bpy.app.driver_namespace.get(
        "planet_terrain_data"
    )

    if data is None:
        raise RuntimeError("Run driver.py first")

    rng = Random(SEED)

    directions = generate_directions(
        TORNADO_COUNT,
        rng,
        data["volcano_centers"]
    )

    emitters = particles.get_emitters(
        planet,
        directions
    )

    if not emitters:
        raise RuntimeError("No tornado emitters found")

    #Raise emitters above water if necessary
    water_radius = (
        data["settings"]["radius"] + WATER_LEVEL
    )

    emitters = [
        (
            axis * (max(location.length, water_radius) + 0.01),
            axis
        )
        for location, axis in emitters
    ]

    seed_groups = [
        create_seeds(rng)
        for emitter in emitters
    ]

    capacity = len(emitters) * PARTICLE_COUNT

    #Remove previous tornado callback
    handlers = bpy.app.handlers.frame_change_post

    for handler in list(handlers):
        if getattr(handler, "planet_tornado_handler", False):
            handlers.remove(handler)

    obj = create_tornado_mesh(planet, capacity)
    mesh = obj.data

    scene = bpy.context.scene

    start = scene.frame_start
    length = max(1, scene.frame_end - start + 1)

    def update_frame(current_scene, depsgraph=None):
        if current_scene != scene:
            return

        current_object = bpy.data.objects.get(OBJECT_NAME)

        if current_object is None or current_object.data != mesh:
            return

        time = (
            (current_scene.frame_current - start) % length
        ) / length

        snapshot = []

        for emitter, seeds in zip(emitters, seed_groups):
            snapshot.extend(
                tornado_particles(emitter, seeds, time)
            )

        particles.display_particles(
            mesh,
            snapshot,
            capacity
        )

    update_frame.planet_tornado_handler = True

    handlers.append(update_frame)

    update_frame(scene)

    print("Tornado generation complete")
    print("Tornadoes:", len(emitters))
    print("Total particles:", capacity)


if __name__ == "__main__":
    generate_tornadoes()