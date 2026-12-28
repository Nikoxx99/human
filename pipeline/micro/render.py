"""Cycles inspection sheets. python render.py <resolution> <samples> [names ...]"""

import sys
from math import cos, radians, sin

import bpy
import numpy as np
from build import NAMES, OUT
from mathutils import Vector

size, spp = map(int, sys.argv[1:3])
# Focus part, detail scale, azimuth, elevation
detail = {
    "musculo": (10, 0.55, 20, 12),
    "nervio": (8, 0.96, 14, 16),
    "arteria": (6, 1.2, 20, 37),
    "hueso": (2, 1.0, 16, 52),
    "piel": (6, 1.15, -7, 6),
    "alveolo": (5, 0.94, 12, 10),
}


def sheet(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = spp
    sc.cycles.max_bounces = 2
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("Set")
    sc.world = world
    world.use_nodes = True
    tree = world.node_tree
    bg = tree.nodes["Background"]
    bg.inputs[0].default_value = (0.29, 0.32, 0.35, 1)
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (0.135, 0.154, 0.166, 1)
    mix.inputs[2].default_value = (0.029, 0.056, 0.052, 1)
    tree.links.new(tree.nodes.new("ShaderNodeLightPath").outputs[0], mix.inputs[0])
    tree.links.new(mix.outputs[0], bg.inputs[0])
    cam = bpy.data.cameras.new("Lens")
    cam.type = "ORTHO"
    camera = bpy.data.objects.new("Camera", cam)
    sc.collection.objects.link(camera)
    sc.camera = camera
    lamps = []
    for x, y, z, r, e, col in [
        (-2, -2.5, 3, 2, 190, (1, 0.91, 0.8)),
        (1.8, 1.6, 2, 1.7, 175, (0.84, 0.96, 1)),
        (1, -2, -1.8, 2.2, 48, (0.99, 0.76, 0.69)),
    ]:
        l = bpy.data.lights.new("Light", "AREA")
        l.size = r
        l.energy = e
        l.color = col
        ob = bpy.data.objects.new("Light", l)
        sc.collection.objects.link(ob)
        lamps.append((x, y, z, ob))
    with np.load(OUT / (name + ".npz")) as data:
        v, f, part, col = [data[j] for j in ("v", "f", "part", "col")]
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", v.ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set("vertex_index", f.ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    attribute = mesh.color_attributes.new(
        name="albedo", type="FLOAT_COLOR", domain="POINT"
    )
    rgba = np.column_stack(((col / 255) ** 2.2, np.ones(len(col)))).astype("f4")
    attribute.data.foreach_set("color", rgba.ravel())
    mat = bpy.data.materials.new("Tissue")
    mat.use_nodes = True
    tree = mat.node_tree
    b = tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.43
    texture = tree.nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = 156
    texture.inputs["Detail"].default_value = 3
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.0027
    tree.links.new(texture.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["IOR"].default_value = 1.38
    attr = tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "albedo"
    tree.links.new(attr.outputs[0], b.inputs["Base Color"])
    mesh.materials.append(mat)
    sc.collection.objects.link(bpy.data.objects.new(name, mesh))
    j, width, az, el = detail[name]
    focus = v[f[part == j]].mean((0, 1))
    pixels = np.empty((size * 2, size * 2, 4), dtype="f4")
    for i, (a, h) in enumerate([(0, 8), (42, 32), (-118, 24), (az, el)]):
        a, h = radians(a), radians(h)
        for x, y, z, lamp in lamps:
            lamp.location = (x * cos(a) - y * sin(a), y * cos(a) + x * sin(a), z)
            lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()
        delta = Vector((sin(a) * cos(h), -cos(a) * cos(h), sin(h)))
        camera.rotation_euler = (-delta).to_track_quat("-Z", "Y").to_euler()
        projected = v @ np.asarray(camera.rotation_euler.to_matrix())
        center = Vector((projected.min(0) + projected.max(0)) / 2)
        target = camera.rotation_euler.to_matrix() @ center
        camera.location = 4 * delta + (Vector(focus) if i == 3 else target)
        cam.ortho_scale = width if i == 3 else max(np.ptp(projected, axis=0)[:2]) * 1.11
        temp = OUT / (name + "-view" + str(i) + ".png")
        sc.render.filepath = str(temp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(temp))
        y, x = (1 - i // 2) * size, (i % 2) * size
        pixels[y : y + size, x : x + size] = np.asarray(
            im.pixels[:], dtype="f4"
        ).reshape(size, size, 4)
        bpy.data.images.remove(im)
        temp.unlink()
    result = bpy.data.images.new(name, size * 2, size * 2)
    result.pixels.foreach_set(pixels.ravel())
    result.filepath_raw = str(OUT / (name + ".png"))
    result.file_format = "PNG"
    result.save()


for name in sys.argv[3:] or NAMES:
    sheet(name)
