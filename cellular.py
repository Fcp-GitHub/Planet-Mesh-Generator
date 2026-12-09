"""
cellular.py: Cellular automata on planetary terrain.
"""

import bpy
from random import Random


SEED = 42
ITERATIONS = 30
IGNITION_RADIUS = 0.06
SPREAD_PROBABILITY = 0.45

NORMAL = 0
BURNING = 1
BURNT = 2

COLORS = {
    NORMAL: (0.18, 0.25, 0.13, 1.0),
    BURNING: (1.0, 0.08, 0.005, 1.0),
    BURNT: (0.045, 0.025, 0.018, 1.0)
}


#Construct a graph from mesh edges
def build_adjacency(mesh):
    neighbors = [
        [] for vertex in mesh.vertices
    ]

    for edge in mesh.edges:
        a, b = edge.vertices

        neighbors[a].append(b)
        neighbors[b].append(a)

    return neighbors


#Initialize burning cells near volcanoes
def initialize_states(mesh, volcano_centers):
    states = []

    for vertex in mesh.vertices:
        direction = vertex.co.normalized()

        burning = any(
            (direction - center).length < IGNITION_RADIUS
            for center in volcano_centers
        )

        states.append(BURNING if burning else NORMAL)

    return states


#Update all cells simultaneously
def update_states(states, neighbors, rng):
    next_states = states.copy()

    for i, state in enumerate(states):

        if state == BURNING:
            next_states[i] = BURNT

        elif state == NORMAL:
            burning_neighbors = sum(
                states[j] == BURNING
                for j in neighbors[i]
            )

            if burning_neighbors > 0:
                probability = (
                    1.0 -
                    (1.0 - SPREAD_PROBABILITY)
                    ** burning_neighbors
                )

                if rng.random() < probability:
                    next_states[i] = BURNING

    return next_states


#Store and visualize the simulation results
def display_states(mesh, states):
    color = mesh.color_attributes.get("volcanic_scorch")

    if color is None:
        color = mesh.color_attributes.new(
            name="volcanic_scorch",
            type="FLOAT_COLOR",
            domain="POINT"
        )

    colors = []

    for state in states:
        colors.extend(COLORS[state])

    color.data.foreach_set("color", colors)

    #Store a separate mask for procedural materials
    mask = mesh.attributes.get("scorch_mask")

    if mask is None:
        mask = mesh.attributes.new(
            name="scorch_mask",
            type="FLOAT",
            domain="POINT"
        )

    values = [
        0.0 if state == NORMAL else 1.0
        for state in states
    ]

    mask.data.foreach_set("value", values)

    mesh.color_attributes.active_color_index = (
        list(mesh.color_attributes.keys())
        .index("volcanic_scorch")
    )

    mesh.update()


#Run the cellular automaton
def generate_scorching():
    planet = bpy.data.objects.get("Planet")

    if planet is None:
        raise RuntimeError("Generate the planet first")

    data = bpy.app.driver_namespace.get(
        "planet_terrain_data"
    )

    if data is None:
        raise RuntimeError("Run driver.py first")

    if planet.mode != "OBJECT":
        raise RuntimeError("Switch to Object Mode")

    mesh = planet.data
    rng = Random(SEED)

    neighbors = build_adjacency(mesh)

    states = initialize_states(
        mesh,
        data["volcano_centers"]
    )

    print("Initial burning cells:", states.count(BURNING))

    for step in range(ITERATIONS):
        states = update_states(
            states,
            neighbors,
            rng
        )

        if BURNING not in states:
            break

    display_states(mesh, states)

    print("Cellular automata complete")
    print("Total cells:", len(states))
    print("Normal:", states.count(NORMAL))
    print("Burning:", states.count(BURNING))
    print("Burnt:", states.count(BURNT))


if __name__ == "__main__":
    generate_scorching()