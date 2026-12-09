"""Blender：托板摆好的样子。用 CPU（Cycles）。
用法：blender -b -P render_desk.py -- <网格目录> <输出png> [hero|top] [--samples N]
网格目录是 export.py meshes 导出的、按角色分的 STL。top 是俯视。
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out_png = argv[0], argv[1]
view = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else "hero"
samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 48

COL = {"dark": (0.035, 0.036, 0.04), "shell2": (0.10, 0.10, 0.11), "ph_batt": (0.95, 0.75, 0.1), "ph_board": (0.1, 0.65, 0.3),
       "ph_pi": (0.85, 0.12, 0.35), "accent": (0.95, 0.42, 0.06)}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.render.resolution_x, sc.render.resolution_y = 1600, 1100
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"

world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.92, 0.9, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
sc.world = world

lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
for f in sorted(os.listdir(src)):
    if not f.endswith(".stl"):
        continue
    role = f[:-4]
    bpy.ops.wm.stl_import(filepath=os.path.join(src, f))
    ob = bpy.context.selected_objects[0]
    ob.scale = (0.01, 0.01, 0.01)                       # 毫米 → 场景里 1 单位 = 10 cm
    bpy.context.view_layer.update()
    m = bpy.data.materials.new(role)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*COL.get(role, (0.5, 0.5, 0.5)), 1)
    b.inputs["Roughness"].default_value = 0.6
    ob.data.materials.append(m)
    for v in ob.bound_box:
        w = ob.matrix_world @ Vector(v)
        lo = Vector(map(min, lo, w))
        hi = Vector(map(max, hi, w))

# 桌面
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, lo.z - 0.0005))
desk = bpy.context.object
dm = bpy.data.materials.new("desk")
dm.use_nodes = True
dm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.74, 0.68, 1)
desk.data.materials.append(dm)

c = (lo + hi) / 2
size = (hi - lo).length
dirs = {"hero": Vector((0.55, -1.0, 0.95)), "top": Vector((0.0, -0.12, 1.0)), }
d = dirs[view].normalized()
cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 85
cam = bpy.data.objects.new("cam", cam_d)
cam.location = c + d * size * 2.25
cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(cam)
sc.camera = cam

for name, loc, e in (("key", (c.x + size, c.y - size, c.z + 2 * size), 900), ("fill", (c.x - 1.5 * size, c.y - 0.5 * size, c.z + size), 300)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = e
    ld.size = size
    lo_ = bpy.data.objects.new(name, ld)
    lo_.location = loc
    lo_.rotation_euler = (c - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(lo_)

sc.render.filepath = out_png
bpy.ops.render.render(write_still=True)
