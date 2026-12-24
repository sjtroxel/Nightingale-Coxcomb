"""The lit window: one kitchen, built in code and lit for any moment from night (0.0) to morning (1.0).

Phase 6 Part C (its IMPLEMENTATION doc, sections 1, 4 and 6). `render.py` calls `build` and `render`;
nothing here runs by itself. Lengths are in meters. The table's middle is at x = 0, y = 0, and the window is
in the wall behind it, at larger y. No person is in the scene, and nothing in it suggests a child.

The borrowed objects are Poly Haven's (public domain), pinned in assets.toml. The room, the window, the
curtains, the papers and the outside of the house are made here.
"""

from __future__ import annotations

import itertools
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ASSETS = Path(__file__).parent / "cache" / "assets"

# The window's opening, the inner face of its wall, and the wall's thickness.
WALL, THICK = 0.46, 0.16
LEFT, RIGHT, SILL, HEAD = -0.78, 0.42, 1.0, 2.12
TABLE = 0.7995

# Where the camera stands, what it looks at, its lens (mm), what is sharp, and the aperture.
SHOTS = {
    ("wide", "house"): ((-2.3, 9.6, 1.45), (0.95, 0.6, 2.05), 40, (-0.2, 0.6, 1.5), 2.0),
    ("wide", "table"): ((0.26, -1.30, 1.27), (-0.08, 0.10, 1.075), 31, (0.02, -0.12, 0.80), 2.8),
    ("wide", "page"): ((0.10, -0.53, 1.13), (-0.012, -0.135, 0.80), 42, (-0.03, -0.15, 0.805), 5.6),
    ("tall", "house"): ((-2.3, 9.6, 1.45), (0.12, 0.6, 1.62), 44, (-0.2, 0.6, 1.5), 2.0),
    ("tall", "table"): ((0.16, -1.62, 1.33), (-0.05, 0.05, 1.16), 33, (0.02, -0.12, 0.80), 2.8),
    ("tall", "page"): ((0.03, -0.60, 1.25), (-0.028, -0.235, 0.80), 40, (-0.03, -0.15, 0.805), 5.6),
}


def ease(a: float, b: float, x: float) -> float:
    """0 before a, 1 after b, and a smooth climb between."""
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def mix(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def ramp(stops, t):
    """A number, or a color, that moves through (time, value) stops, eased between each pair."""
    for (a, p), (b, q) in itertools.pairwise(stops):
        if t <= b:
            u = ease(a, b, t)
            if isinstance(p, tuple):
                return tuple(mix(c, d, u) for c, d in zip(p, q, strict=True))
            return mix(p, q, u)
    return stops[-1][1]


# --- materials ------------------------------------------------------------------------------------


def output(material):
    return next(n for n in material.node_tree.nodes if n.type == "OUTPUT_MATERIAL")


def paint(name, color, rough=0.6, metal=0.0, shine=0.5):
    material = bpy.data.materials.new(name)
    if material.node_tree.nodes.get("Principled BSDF") is None:
        material.use_nodes = True
    surface = material.node_tree.nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value = (*color, 1)
    surface.inputs["Roughness"].default_value = rough
    surface.inputs["Metallic"].default_value = metal
    surface.inputs["Specular IOR Level"].default_value = shine
    return material


def add_image(material, path, socket, repeat=None, tint=None):
    """Feed an image into a material's color or bumps. `repeat` lays it over the object, in tiles a meter."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(path), check_existing=True)
    result = texture.outputs[0]
    if repeat is not None:
        where = nodes.new("ShaderNodeTexCoord")
        scale = nodes.new("ShaderNodeMapping")
        scale.inputs["Scale"].default_value = (repeat, repeat, repeat)
        links.new(where.outputs["Object"], scale.inputs[0])
        links.new(scale.outputs[0], texture.inputs[0])
        texture.projection = "BOX"
        texture.projection_blend = 0.2
    if socket == "Normal":
        texture.image.colorspace_settings.name = "Non-Color"
        bumps = nodes.new("ShaderNodeNormalMap")
        bumps.inputs["Strength"].default_value = 0.6
        links.new(result, bumps.inputs["Color"])
        result = bumps.outputs[0]
    if tint is not None:
        shade = nodes.new("ShaderNodeMix")
        shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
        shade.inputs[0].default_value = 1
        shade.inputs[7].default_value = (*tint, 1)
        links.new(result, shade.inputs[6])
        result = shade.outputs[2]
    links.new(result, nodes["Principled BSDF"].inputs[socket])


def see_through(name, reflection=None):
    """Clear, with a little reflection: `None` for a window's own angle-dependent kind, or a fixed share."""
    material = bpy.data.materials.new(name)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    clear, mirror = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeBsdfGlossy")
    mirror.inputs["Roughness"].default_value = 0.01
    both = nodes.new("ShaderNodeMixShader")
    if reflection is None:
        angle = nodes.new("ShaderNodeFresnel")
        angle.inputs[0].default_value = 1.5
        links.new(angle.outputs[0], both.inputs[0])
    else:
        both.inputs[0].default_value = reflection
    links.new(clear.outputs[0], both.inputs[1])
    links.new(mirror.outputs[0], both.inputs[2])
    links.new(both.outputs[0], output(material).inputs[0])
    return material


def linen():
    material = paint("linen", (0.80, 0.74, 0.64), 0.95, shine=0.1)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    through, both = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
    through.inputs[0].default_value = (0.80, 0.72, 0.60, 1)
    both.inputs[0].default_value = 0.4
    links.new(nodes["Principled BSDF"].outputs[0], both.inputs[1])
    links.new(through.outputs[0], both.inputs[2])
    links.new(both.outputs[0], output(material).inputs[0])
    return material


# --- shapes ---------------------------------------------------------------------------------------


def link(name, data):
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def mesh(name, points, faces, material, uv=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    data.materials.append(material)
    if uv is not None:
        layer = data.uv_layers.new(name="UVMap")
        for loop in data.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    return link(name, data)


def box(x, y, z, material, bevel=0.004):
    points = [(a, b, c) for a in x for b in y for c in z]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    thing = mesh("box", points, faces, material)
    if bevel:
        edge = thing.modifiers.new("edge", "BEVEL")
        edge.width, edge.segments = bevel, 3
    return thing


def rod(radius, length, at, turn, material):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=at, rotation=turn)
    bpy.context.object.data.materials.append(material)


def grid(columns, rows):
    wide = columns + 1
    return [
        (k, k + 1, k + wide + 1, k + wide)
        for row in range(rows)
        for k in range(row * wide, row * wide + columns)
    ]


def borrow(name):
    """Bring in one Poly Haven object; everything in it hangs from one empty."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / name / f"{name}.gltf"))
    new = [thing for thing in bpy.data.objects if thing not in before]
    holder = link(name, None)
    for thing in new:
        if thing.parent is None:
            thing.parent = holder
    return holder, [thing for thing in new if thing.type == "MESH"]


def place(name, at, turn=0.0, scale=1.0):
    holder, parts = borrow(name)
    holder.matrix_world = (
        Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4)
    )
    return parts


def seat(name, part, at, turn=0.0, scale=1.0):
    """Stand one part of a borrowed object at a point, by its own bounding box."""
    _, parts = borrow(name)
    kept = next(thing for thing in parts if thing.name.split(".")[0] == part)
    for thing in parts:
        if thing is not kept:
            bpy.data.objects.remove(thing)
    points = np.array([vertex.co for vertex in kept.data.vertices])
    low, high = points.min(0), points.max(0)
    middle = (-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])
    kept.parent = None
    kept.matrix_world = (
        Matrix.Translation(at)
        @ Matrix.Rotation(turn, 4, "Z")
        @ Matrix.Scale(scale, 4)
        @ Matrix.Translation(middle)
    )
    return kept


# --- the kitchen ----------------------------------------------------------------------------------


def shell(trim):
    wall = paint("wall", (0.42, 0.47, 0.46), 0.9)
    add_image(wall, ASSETS / "painted_plaster_wall" / "nor_gl.jpg", "Normal", repeat=0.7)
    floor = paint("floor", (0.5, 0.4, 0.3))
    add_image(
        floor,
        ASSETS / "wood_floor_worn" / "Diffuse.jpg",
        "Base Color",
        repeat=0.6,
        tint=(0.60, 0.50, 0.42),
    )
    deep = (WALL, WALL + THICK)
    box((-2.4, LEFT), deep, (0, 2.6), wall, 0)
    box((RIGHT, 2.4), deep, (0, 2.6), wall, 0)
    box((LEFT, RIGHT), deep, (0, SILL), wall, 0)
    box((LEFT, RIGHT), deep, (HEAD, 2.6), wall, 0)
    box((-2.4, 2.4), (-3.4, WALL), (-0.1, 0), floor, 0)
    box((-2.4, 2.4), (-3.4, WALL), (2.6, 2.7), wall, 0)
    box((-2.4, 2.4), (-3.5, -3.4), (0, 2.6), wall, 0)
    for x in ((-2.5, -2.4), (2.4, 2.5)):
        box(x, (-3.4, WALL), (0, 2.6), wall, 0)

    face = (WALL - 0.018, WALL + 0.002)
    box((LEFT - 0.09, RIGHT + 0.09), face, (HEAD, HEAD + 0.09), trim)
    box((LEFT - 0.09, LEFT), face, (SILL - 0.02, HEAD), trim)
    box((RIGHT, RIGHT + 0.09), face, (SILL - 0.02, HEAD), trim)
    box((LEFT - 0.12, RIGHT + 0.12), (WALL - 0.07, WALL + 0.1), (SILL - 0.03, SILL), trim, 0.008)
    box((LEFT - 0.09, RIGHT + 0.09), face, (SILL - 0.11, SILL - 0.03), trim)

    sash, middle = (WALL + 0.07, WALL + 0.11), (SILL + HEAD) / 2
    box((LEFT, LEFT + 0.045), sash, (SILL, HEAD), trim)
    box((RIGHT - 0.045, RIGHT), sash, (SILL, HEAD), trim)
    box((LEFT, RIGHT), sash, (SILL, SILL + 0.06), trim)
    box((LEFT, RIGHT), sash, (HEAD - 0.045, HEAD), trim)
    box((LEFT, RIGHT), sash, (middle - 0.02, middle + 0.02), trim)
    for third in (1, 2):
        x = LEFT + (RIGHT - LEFT) * third / 3
        box((x - 0.011, x + 0.011), (sash[0] + 0.008, sash[1] - 0.008), (SILL, HEAD), trim, 0.003)
    pane = WALL + 0.09
    corners = [(LEFT, pane, SILL), (RIGHT, pane, SILL), (RIGHT, pane, HEAD), (LEFT, pane, HEAD)]
    mesh("pane", corners, [(0, 1, 2, 3)], see_through("window glass"))


def curtain(x0, x1, seed, cloth):
    columns, rows = 220, 70
    points = []
    for row in range(rows + 1):
        down = row / rows
        z = mix(2.27, 0.93, down)
        for column in range(columns + 1):
            u = column / columns
            x = mix(x0, x1, 0.5 + (u - 0.5) * (1 + 0.10 * down))
            sway = 1.1 * noise.noise((u * 3, down * 1.2, seed))
            fold = (0.020 + 0.014 * down) * math.sin(u * 14 * math.pi + seed + sway)
            y = WALL - 0.115 + fold + 0.016 * noise.noise((u * 5, down * 2, seed + 4))
            hem = 0.006 * math.sin(u * 40) if down > 0.98 else 0
            points.append((x + 0.012 * noise.noise((u * 4, down * 3, seed + 9)), y, z + hem))
    mesh("curtain", points, grid(columns, rows), cloth, smooth=True)


def lamp(t):
    """The desk lamp, its bulb and the light it gives. Returns nothing; it is off by full morning."""
    parts = place("desk_lamp_arm_01", (0.50, 0.20, TABLE), math.radians(118), 0.82)
    bpy.context.view_layer.update()
    body = parts[0]
    slot = next(i for i, m in enumerate(body.data.materials) if m.name.endswith("_light"))
    faces = [face for face in body.data.polygons if face.material_index == slot]
    points = [body.matrix_world @ body.data.vertices[v].co for face in faces for v in face.vertices]
    bulb = sum(points, Vector()) / len(points)
    power = 1 - ease(0.74, 0.90, t)

    tree = body.data.materials[slot].node_tree
    glow = tree.nodes["Principled BSDF"]
    for wire in [w for w in tree.links if w.to_node == glow and "Emission" in w.to_socket.name]:
        tree.links.remove(wire)
    glow.inputs["Emission Color"].default_value = (1, 0.62, 0.30, 1)
    glow.inputs["Emission Strength"].default_value = 14 * power
    light = bpy.data.lights.new("bulb", "POINT")
    light.energy, light.color, light.shadow_soft_size = 15 * power, (1, 0.60, 0.30), 0.03
    link("bulb", light).location = bulb + Vector((0, 0, -0.05))


def sheet(x, y, turn, z, curl, material, seed):
    """One sheet of US Letter paper. Its lower right corner lifts, as after being turned many times."""
    columns, rows, wide, high = 26, 34, 0.216, 0.279
    points, uv = [], []
    for row in range(rows + 1):
        for column in range(columns + 1):
            a, b = column / columns, row / rows
            corner = max(0, a - 0.55) / 0.45 * max(0, 0.5 - b) / 0.5
            lift = curl * 0.030 * corner**1.6 + 0.0025 * curl * (a - 0.5) ** 2
            wave = 0.0016 * (1 + noise.noise((a * 2.2, b * 2.2, seed)))
            p, q = (
                (a - 0.5) * wide - 0.004 * curl * corner,
                (b - 0.5) * high + 0.004 * curl * corner,
            )
            across = x + p * math.cos(turn) - q * math.sin(turn)
            along = y + p * math.sin(turn) + q * math.cos(turn)
            points.append((across, along, z + lift + wave))
            uv.append((a, b))
    mesh("sheet", points, grid(columns, rows), material, uv, smooth=True)


def tabletop(page):
    place("wooden_table_02", (0, 0, 0))
    printed = paint("printed page", (0.86, 0.85, 0.82), 0.85, shine=0.2)
    add_image(printed, page, "Base Color")
    blank = paint("blank page", (0.86, 0.85, 0.82), 0.85, shine=0.2)
    x, y, turn = -0.05, -0.155, math.radians(7)
    for k, (dx, dy, more) in enumerate(
        [(0.012, 0.006, -3), (-0.006, 0.004, 2), (0.004, -0.003, -1)]
    ):
        sheet(x + dx, y + dy, turn + math.radians(more), TABLE + 0.0006 + k * 0.0012, 0.3, blank, k)
    sheet(x, y, turn, TABLE + 0.005, 1, printed, 7)
    sheet(-0.335, -0.03, math.radians(24), TABLE + 0.0006, 0.5, printed, 11)
    sheet(-0.350, -0.02, math.radians(29), TABLE + 0.003, 0.8, printed, 12)

    glasses = seat(
        "round_spectacles",
        "round_spectacles",
        (0.135, -0.105, TABLE + 0.007),
        math.radians(207),
        0.95,
    )
    for k, material in enumerate(glasses.data.materials):
        if material.name.startswith("round_spectacles_glass"):
            glasses.data.materials[k] = see_through("lens", 0.05)
    pencil = (0.035, -0.225, TABLE + 0.0085)
    seat("stationery_supplies", "stationery_supplies_pencil_used", pencil, math.radians(58))
    cup = (0.27, 0.045)
    seat("tea_set_01", "tea_set_01_saucer_circular_04", (*cup, TABLE))
    seat("tea_set_01", "tea_set_01_cup_small_01", (*cup, TABLE + 0.006), math.radians(-50))
    level = (*cup, TABLE + 0.054)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.036, fill_type="NGON", location=level)
    bpy.context.object.data.materials.append(paint("tea", (0.10, 0.032, 0.008), 0.05))
    place("potted_plant_04", (-0.55, WALL + 0.005, SILL), 0.6, 0.72)


# --- outside --------------------------------------------------------------------------------------


def sky(t, outdoors):
    """One real winter sunrise, graded from night to morning, and the sun that comes with it."""
    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    back = next(n for n in nodes if n.type == "BACKGROUND")
    view = nodes.new("ShaderNodeTexEnvironment")
    view.image = bpy.data.images.load(
        str(ASSETS / "golf_course_sunrise" / "golf_course_sunrise.hdr")
    )
    pixels = np.empty(len(view.image.pixels), np.float32)
    view.image.pixels.foreach_get(pixels)
    level = float(np.percentile(pixels.reshape(-1, 4)[::7, :3].mean(1), 70))

    where, turn = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(-54))
    turn.inputs["Location"].default_value = (0, 0, 0.03)
    grade, tint = nodes.new("ShaderNodeHueSaturation"), nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs[0].default_value = 1
    links.new(where.outputs["Generated"], turn.inputs[0])
    links.new(turn.outputs[0], view.inputs[0])
    links.new(view.outputs[0], grade.inputs["Color"])
    links.new(grade.outputs[0], tint.inputs[6])
    links.new(tint.outputs[2], back.inputs[0])

    night, blue, rose = (0.16, 0.36, 1.0), (0.34, 0.50, 1.0), (1.0, 0.60, 0.66)
    gold, day = (1.0, 0.80, 0.62), (1.0, 0.95, 0.87)
    color = ramp([(0, night), (0.40, blue), (0.62, rose), (0.80, gold), (1, day)], t)
    vivid = ramp([(0, 0.25), (0.45, 0.6), (0.64, 1.2), (0.8, 1.15), (1, 1.05)], t)
    stops = [(0, 0.075), (0.40, 0.45), (0.64, 2.2), (0.82, 4.6), (1, 6.6)]
    bright = 0.28 / level * math.exp(ramp([(when, math.log(v)) for when, v in stops], t))
    if outdoors:
        color, vivid = (0.30, 0.46, 0.85), 0.1
    tint.inputs[7].default_value = (*color, 1)
    grade.inputs["Saturation"].default_value = vivid
    back.inputs[1].default_value = bright

    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = ramp([(0, 0.0), (0.62, 0.0), (0.80, 5.0), (1, 9.0)], t)
    sun.color = ramp([(0, (1, 0.42, 0.22)), (0.66, (1, 0.42, 0.22)), (1, (1, 0.74, 0.50))], t)
    sun.angle = math.radians(1.2)
    aim = Vector((0.62, -1, ramp([(0, -0.40), (0.62, -0.40), (1, -0.58)], t)))
    link("sun", sun).rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()


def house(trim):
    """The outside of the same wall, and enough garden that somebody lives here."""
    siding = paint("siding", (0.40, 0.41, 0.40), 0.7)
    dark = paint("roof", (0.05, 0.055, 0.065), 0.9)
    out, z, lap = WALL + THICK, 0.25, 0.115
    while z < 2.95:
        beside = z + lap > SILL - 0.1 and z < HEAD + 0.1
        for a, b in [(-4.5, LEFT - 0.1), (RIGHT + 0.1, 3.2)] if beside else [(-4.5, 3.2)]:
            points = [(a, out + 0.022, z), (b, out + 0.022, z), (b, out + 0.004, z + lap + 0.01)]
            points += [(a, out + 0.004, z + lap + 0.01), (a, out, z), (b, out, z)]
            mesh("board", points, [(1, 0, 3, 2), (0, 1, 5, 4)], siding)
        z += lap
    face = (out - 0.02, out + 0.035)
    box((LEFT - 0.11, LEFT), face, (SILL, HEAD), trim)
    box((RIGHT, RIGHT + 0.11), face, (SILL, HEAD), trim)
    box((LEFT - 0.13, RIGHT + 0.13), face, (HEAD, HEAD + 0.13), trim)
    box((LEFT - 0.15, RIGHT + 0.15), (out - 0.05, out + 0.07), (SILL - 0.05, SILL), trim)
    box((-4.5, 3.2), (out - 0.02, out + 0.03), (0, 0.26), dark)
    box((-4.8, 3.5), (out - 0.1, out + 0.55), (2.95, 3.12), trim)
    slope = [
        (-4.8, out + 0.6, 3.1),
        (3.5, out + 0.6, 3.1),
        (3.5, out - 3, 5.0),
        (-4.8, out - 3, 5.0),
    ]
    mesh("roof", slope, [(0, 1, 2, 3)], dark)
    rod(0.04, 2.85, (3.08, out + 0.07, 1.5), (0, 0, 0), trim)
    lawn = [(-30, out, 0), (30, out, 0), (30, 40, 0), (-30, 40, 0)]
    mesh("lawn", lawn, [(0, 1, 2, 3)], paint("lawn", (0.035, 0.045, 0.03), 1))

    # A second lamp somewhere in the room, so the window glows as a lived-in room's does.
    light = bpy.data.lights.new("room", "AREA")
    light.energy, light.size, light.color = 55, 1.2, (1, 0.60, 0.29)
    link("room", light).location = (-0.3, -1.6, 2.5)

    place("outdoor_table_chair_set_01", (-2.35, 1.75, 0), 0.35)
    place("planter_box_01", (1.55, 1.0, 0))
    for x, y, turn, scale in [(1.0, 1.0, 0.3, 1.3), (2.1, 0.95, 2.3, 1.5), (0.2, 0.98, 4.1, 1.2)]:
        place("shrub_04", (x, y, 0), turn, scale)
    bare = see_through("no leaves", 0.0)
    for part in place("tree_small_02", (4.9, 1.2, 0), 1.0, 1.15):
        for k, material in enumerate(part.data.materials):
            if "leaves" in material.name:  # it is winter: the branches stay and the leaves go
                part.data.materials[k] = bare


# --- the picture ----------------------------------------------------------------------------------


def camera(shape, shot):
    stand, look, lens, sharp, aperture = SHOTS[shape, shot]
    data = bpy.data.cameras.new("camera")
    eye = link("camera", data)
    turn = (Vector(look) - Vector(stand)).to_track_quat("-Z", "Y")
    eye.location, eye.rotation_euler = stand, turn.to_euler()
    data.lens = lens
    data.dof.use_dof = True
    data.dof.focus_distance = (Vector(sharp) - Vector(stand)).dot(turn @ Vector((0, 0, -1)))
    data.dof.aperture_fstop, data.dof.aperture_blades = aperture, 7
    bpy.context.scene.camera = eye


def build(shape, shot, t, page):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    trim = paint("trim", (0.78, 0.76, 0.71), 0.42)
    shell(trim)
    cloth = linen()
    curtain(LEFT - 0.20, LEFT + 0.17, 0, cloth)
    curtain(RIGHT - 0.13, RIGHT + 0.22, 2, cloth)
    pole = ((LEFT + RIGHT) / 2, WALL - 0.115, 2.275)
    rod(0.009, 1.9, pole, (0, math.pi / 2, 0), paint("pole", (0.06, 0.05, 0.045), 0.35, 1))
    tabletop(page)
    lamp(t)
    sky(t, shot == "house")
    if shot == "house":
        house(trim)
    camera(shape, shot)


def render(path, shot, t, size, samples):
    scene = bpy.context.scene
    picture = scene.render
    picture.engine = "CYCLES"
    picture.resolution_x, picture.resolution_y = size
    picture.filepath = str(path)
    picture.image_settings.file_format = "PNG"
    choices = bpy.context.preferences.addons["cycles"].preferences
    choices.compute_device_type = "CUDA"
    choices.get_devices()
    fast = [device for device in choices.devices if device.type == "CUDA"]
    for device in choices.devices:
        device.use = device in fast or not fast
    cycles = scene.cycles
    cycles.device = "GPU" if fast else "CPU"
    cycles.samples, cycles.max_bounces, cycles.sample_clamp_indirect = samples, 10, 6
    cycles.use_adaptive_sampling, cycles.adaptive_threshold = True, 0.02
    cycles.use_denoising, cycles.denoiser = True, "OPENIMAGEDENOISE"
    cycles.caustics_reflective = cycles.caustics_refractive = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    lift = {"house": 0.5, "table": 0.0, "page": -0.25 * ease(0.6, 1, t)}[shot]
    scene.view_settings.exposure = mix(0.9, 0.55, ease(0.2, 1, t)) + lift
    bpy.ops.render.render(write_still=True)
