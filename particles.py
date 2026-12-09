"""
particles.py: Procedural volcanic particle simulation.
"""

import bpy
from random import Random
from mathutils import Vector, noise, Matrix

#Simulation parameters
SEED = 42
DURATION = 5.0
EMISSION_RATE = 80
GRAVITY = 0.35
PARTICLE_SIZE = 0.012
CURL_STRENGTH = 0.30
NOISE_SCALE = 3.0
OBJECT_NAME = "Volcanic_Embers"
#Locate volcanic emitters
def get_emitters(planet, centers):
    radius = max(v.co.length for v in planet.data.vertices) + 1.0
    emitters = []

    for direction in centers:
        hit, location, normal, index = planet.ray_cast(
            direction * radius,
            -direction
        )

        if hit:
            emitters.append((location, direction))

    return emitters

#Create a particle
def spawn_particle(location, direction, rng):
    variation = Vector((
        rng.uniform(-0.1, 0.1),
        rng.uniform(-0.1, 0.1),
        rng.uniform(-0.1, 0.1)
    ))

    return {
        "position": location + direction * 0.01,
        "velocity": direction * rng.uniform(0.3, 0.7) + variation,
        "age": 0.0,
        "lifetime": rng.uniform(0.8, 2.0),
        "size": rng.uniform(0.7, 1.3)
    }

#Calculate curl using central differences
def curl_noise(position, epsilon=0.01):
    dx = Vector((epsilon, 0, 0))
    dy = Vector((0, epsilon, 0))
    dz = Vector((0, 0, epsilon))

    def potential(p):
        return noise.noise_vector(
            p,
            noise_basis="PERLIN_ORIGINAL"
        )

    derivative_x = (
        potential(position + dx) -
        potential(position - dx)
    ) / (2 * epsilon)

    derivative_y = (
        potential(position + dy) -
        potential(position - dy)
    ) / (2 * epsilon)

    derivative_z = (
        potential(position + dz) -
        potential(position - dz)
    ) / (2 * epsilon)

    return Vector((
        derivative_y.z - derivative_z.y,
        derivative_z.x - derivative_x.z,
        derivative_x.y - derivative_y.x
    ))

#Update particle motion
def advance_particle(particle, dt):
    position = particle["position"]

    acceleration = -position.normalized() * GRAVITY

    if CURL_STRENGTH > 0:
        turbulence = curl_noise(position * NOISE_SCALE)
        acceleration += turbulence * CURL_STRENGTH

    particle["velocity"] += acceleration * dt
    particle["position"] += particle["velocity"] * dt
    particle["age"] += dt

    return particle["age"] < particle["lifetime"]

#Simulate and cache each animation frame
def simulate_particles(emitters, fps):
    rng = Random(SEED)
    particles = []
    frames = []

    dt = 1.0 / fps
    frame_count = int(DURATION * fps)

    emission_budget = 0.0

    for frame in range(frame_count):
        particles = [
            p for p in particles
            if advance_particle(p, dt)
        ]

        emission_budget += EMISSION_RATE * dt
        spawn_count = int(emission_budget)
        emission_budget -= spawn_count

        for location, direction in emitters:
            for i in range(spawn_count):
                particles.append(
                    spawn_particle(location, direction, rng)
                )

        snapshot = []

        for particle in particles:
            remaining = 1.0 - (
                particle["age"] / particle["lifetime"]
            )

            size = (
                PARTICLE_SIZE *
                particle["size"] *
                max(0.15, remaining)
            )

            snapshot.append((
                particle["position"].copy(),
                size
            ))

        frames.append(snapshot)

    return frames

#Create the ember material
def create_material():
    material = bpy.data.materials.get("Planet_Ember_Material")

    if material is None:
        material = bpy.data.materials.new(
            name="Planet_Ember_Material"
        )

    material.diffuse_color = (1.0, 0.025, 0.005, 1.0)
    material.use_nodes = True

    nodes = material.node_tree.nodes
    links = material.node_tree.links

    nodes.clear()

    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (
        1.0, 0.18, 0.015, 1.0
    )
    emission.inputs["Strength"].default_value = 5.0

    output = nodes.new("ShaderNodeOutputMaterial")

    links.new(emission.outputs[0], output.inputs["Surface"])

    return material

#Octahedron geometry for each particle
OFFSETS = [
    Vector((1, 0, 0)),
    Vector((-1, 0, 0)),
    Vector((0, 1, 0)),
    Vector((0, -1, 0)),
    Vector((0, 0, 1)),
    Vector((0, 0, -1))
]

FACES = [
    (4, 0, 2),
    (4, 2, 1),
    (4, 1, 3),
    (4, 3, 0),
    (5, 2, 0),
    (5, 1, 2),
    (5, 3, 1),
    (5, 0, 3)
]

#Create one mesh containing all particles
def create_particle_mesh(planet, capacity):
    old = bpy.data.objects.get(OBJECT_NAME)

    if old is not None:
        if not old.get("generated_embers"):
            raise ValueError("Particle object name already in use")

        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)

        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    vertices = []
    faces = []

    for i in range(capacity):
        offset = i * 6

        for direction in OFFSETS:
            vertices.append(tuple(direction * PARTICLE_SIZE))

        for face in FACES:
            faces.append(tuple(offset + j for j in face))

    mesh = bpy.data.meshes.new("Ember_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    bpy.context.scene.collection.objects.link(obj)

    obj["generated_embers"] = True
    obj.parent = planet
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0, 0, 0)

    mesh.materials.append(create_material())
    obj.color = (1.0, 0.18, 0.015, 1.0)

    return obj

#Update particle geometry
def display_particles(mesh, particles, capacity):
    coordinates = []

    for position, size in particles:
        for direction in OFFSETS:
            coordinates.extend(position + direction * size)

    # Hide unused particle slots at the planet centre
    unused = capacity - len(particles)
    coordinates.extend([0.0] * (unused * 18))

    mesh.vertices.foreach_set("co", coordinates)
    mesh.update()

#Set up particle animation
def generate_particles():
    planet = bpy.data.objects.get("Planet")

    if planet is None:
        raise RuntimeError("Generate the planet first")

    data = bpy.app.driver_namespace.get("planet_terrain_data")

    if data is None:
        raise RuntimeError("Run driver.py first")

    emitters = get_emitters(
        planet,
        data["volcano_centers"]
    )

    if not emitters:
        raise RuntimeError("No volcanic emitters found")

    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base

    frames = simulate_particles(emitters, fps)
    capacity = max(len(frame) for frame in frames)
    
    #Remove the previous particle animation callback
    handlers = bpy.app.handlers.frame_change_post

    for handler in list(handlers):
        if getattr(handler, "planet_ember_handler", False):
            handlers.remove(handler)

    obj = create_particle_mesh(planet, capacity)
    mesh = obj.data

    start = scene.frame_start
    scene.frame_end = start + len(frames) - 1

    def update_frame(current_scene, depsgraph=None):
        if current_scene != scene:
            return

        current_object = bpy.data.objects.get(OBJECT_NAME)

        if current_object is None or current_object.data != mesh:
            return

        index = current_scene.frame_current - start

        if 0 <= index < len(frames):
            display_particles(
                mesh,
                frames[index],
                capacity
            )
        else:
            display_particles(mesh, [], capacity)

    update_frame.planet_ember_handler = True
    handlers.append(update_frame)

    scene.frame_set(start + min(int(fps), len(frames) - 1))

    print("Volcanic particle generation complete")
    print("Emitters:", len(emitters))
    print("Animation frames:", len(frames))
    print("Maximum active particles:", capacity)

if __name__ == "__main__":
    generate_particles()