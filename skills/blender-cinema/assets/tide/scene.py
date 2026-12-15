"""Build the original 'Tide Signal' scene in a fresh Blender process."""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

rng = random.Random(19)


def material(name, color, metal, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    for key, value in [("Base Color", (*color, 1)), ("Metallic", metal), ("Roughness", roughness)]:
        shader.inputs[key].default_value = value
    return mat


def relief(mat, scale, strength, distance):
    graph = mat.node_tree
    noise = graph.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4
    graph.links.new(graph.nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs["Vector"])
    bump = graph.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = distance
    bump.inputs["Strength"].default_value = strength
    graph.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    graph.links.new(bump.outputs[0], graph.nodes["Principled BSDF"].inputs["Normal"])


def sky(scene):
    scene.world = bpy.data.worlds.new("After sunset")
    scene.world.use_nodes = True
    g = scene.world.node_tree
    tex = g.nodes.new("ShaderNodeTexCoord")
    xyz = g.nodes.new("ShaderNodeSeparateXYZ")
    ramp = g.nodes.new("ShaderNodeValToRGB")
    g.links.new(tex.outputs["Normal"], xyz.inputs[0])
    height_node = g.nodes.new("ShaderNodeMath")
    height_node.operation = "ABSOLUTE"
    g.links.new(xyz.outputs["Z"], height_node.inputs[0])
    g.links.new(height_node.outputs[0], ramp.inputs[0])
    stops = ramp.color_ramp.elements
    stops[0].color = (0.26, 0.38, 0.52, 1)
    stops[1].color = (0.002, 0.006, 0.016, 1)
    for height, color in [
        (0.065, (0.06, 0.15, 0.31)),
        (0.23, (0.003, 0.017, 0.053)),
        (0.45, (0.004, 0.009, 0.032)),
    ]:
        stops.new(height).color = (*color, 1)
    g.links.new(ramp.outputs[0], g.nodes["Background"].inputs[0])


def water():
    mat = material("Tidal mirror", (0.018, 0.069, 0.104), 0.78, 0.17)
    relief(mat, 2.4, 0.39, 0.072)
    bpy.ops.mesh.primitive_plane_add(size=490, location=(0, 0, 0))
    sea = bpy.context.object
    sea.name = "Slow current"
    sea.data.materials.append(mat)
    sea.scale.x = 3.6
    for frame, y in [(1, 0), (100, -0.75)]:
        sea.location.y = y
        sea.keyframe_insert(data_path="location", frame=frame)


def headlands():
    for layer in range(3):
        y = 24 + 16 * layer
        verts, faces = [], []
        wave = 0
        for i in range(401):
            x = (i - 200) * 0.52
            wave = 0.87 * wave + rng.uniform(-0.42, 0.42)
            z = max(
                0.07,
                (1.7 + layer + wave + math.sin(x / 4 + layer) + math.sin(x / 8))
                * min(2.5, abs(x / 16) ** 1.3),
            )
            verts.extend([(x, y, -1), (x, y, z)])
            if i:
                faces.append((2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1))
        mesh = bpy.data.meshes.new("Ridge")
        mesh.from_pydata(verts, [], faces)
        obj = bpy.data.objects.new(f"Ridge {layer}", mesh)
        bpy.context.collection.objects.link(obj)
        haze = material("Aerial perspective", (0.017, 0.035, 0.065), 0, 0.96)
        bs = haze.node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = (0.12, 0.21, 0.33, 1)
        bs.inputs["Emission Strength"].default_value = 0.05 + 0.14 * layer
        mesh.materials.append(haze)


def basalt():
    mat = material("Basalt", (0.021, 0.037, 0.05), 0.42, 0.27)
    relief(mat, 8, 0.45, 0.07)
    for sign in [-1, 1]:
        for i in range(115):
            y = rng.uniform(-9, 17)
            x = sign * (rng.uniform(4.0, 10.5) + max(y, 0) * 0.13)
            size = rng.uniform(0.2, 1.0)
            height = max(0.18, (abs(x) - 4.0) * (0.7 + math.cos(y) * 0.23) + rng.uniform(-1, 1))
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=6, radius=size, depth=height + 0.6, location=(x, y, height / 2 - 0.3)
            )
            obj = bpy.context.object
            obj.rotation_euler = (rng.uniform(-0.2, 0.2), sign * rng.uniform(-0.3, 0.18), x)
            obj.data.materials.append(mat)
            mod = obj.modifiers.new("Edge glints", "BEVEL")
            mod.width = 0.025
            mod.segments = 2


def signal():
    hot = material("Phosphor", (0.75, 0.27, 0.04), 0.24, 0.18)
    bs = hot.node_tree.nodes["Principled BSDF"]
    bs.inputs["Emission Color"].default_value = (1, 0.21, 0.025, 1)
    shell = material("Copper", (0.63, 0.18, 0.038), 0.94, 0.19)
    for radius, tube, y, mat in [
        (2.70, 0.075, 2, hot),
        (2.89, 0.036, 2.02, shell),
        (2.53, 0.022, 2.03, shell),
    ]:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius,
            minor_radius=tube,
            major_segments=192,
            location=(0, y, 3.01),
            rotation=(math.pi / 2, 0, 0),
        )
        obj = bpy.context.object
        obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.use_smooth = True
    bpy.ops.object.light_add(type="POINT", location=(0, 1.96, 0.55))
    light = bpy.context.object.data
    light.color, light.shadow_soft_size = (1, 0.185, 0.03), 0.45
    for frame, power in [
        (1, 2),
        (13, 6),
        (24, 3),
        (25, 14),
        (46, 2),
        (49, 38),
        (62, 11),
        (73, 20),
        (96, 6),
    ]:
        bs.inputs["Emission Strength"].default_value = power
        bs.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=frame)
        light.energy = power * 12
        light.keyframe_insert(data_path="energy", frame=frame)
    for _ in range(95):
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=1,
            radius=rng.uniform(0.005, 0.021),
            location=(rng.uniform(-5, 5), rng.uniform(-6, 6), rng.uniform(0, 6)),
        )
        mote = bpy.context.object
        mote.data.materials.append(hot)
        mote.keyframe_insert(data_path="location", frame=1)
        mote.location.z += rng.uniform(0.2, 1.25)
        mote.location.x += 0.5
        mote.keyframe_insert(data_path="location", frame=96)


def shot(scene, name, first, last, start, end, target, lens):
    bpy.ops.object.camera_add(location=start)
    cam = bpy.context.object
    cam.name = name
    cam.data.lens = lens
    for frame, pos in [(first, start), (last, end)]:
        cam.location = pos
        cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    scene.timeline_markers.new(name, frame=first).camera = cam
    if first == 1:
        scene.camera = cam


def build(dest):
    if dest.exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 96, 24
    scene.render.resolution_x, scene.render.resolution_y = 1536, 640
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    sky(scene)
    water()
    headlands()
    basalt()
    signal()
    shot(scene, "01 Approach", 1, 24, (-3.3, -17.4, 2.1), (-2, -15.5, 1.9), (0.25, 2, 2.8), 31)
    shot(scene, "02 Contact", 25, 48, (-3.45, -2, 1.48), (-2.2, -2.6, 1.02), (0, 2, 0.53), 47)
    shot(scene, "03 Bloom", 49, 96, (0, -10.85, 0.65), (0, -13.2, 1.5), (0, 2, 2.9), 26)
    scene.frame_set(1)
    scene.use_nodes = True
    graph = scene.node_tree
    glow = graph.nodes.new("CompositorNodeGlare")
    glow.glare_type = "FOG_GLOW"
    glow.quality = "HIGH"
    graph.links.new(graph.nodes["Render Layers"].outputs["Image"], glow.inputs[0])
    graph.links.new(glow.outputs[0], graph.nodes["Composite"].inputs[0])
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    build(Path(args[0]))
