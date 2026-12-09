"""Blender 那一半：读 illus.py 写出来的 .json 和 .npz，出透明背景的底图。
用法：blender -b -P blender_render.py -- <场景目录> <输出目录> [场景名 ...] [--samples N] [--gpu]
默认用 CPU（Cycles）。一次启动可以连着出很多张。
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
rest = argv[2:]
samples = 24
use_gpu = "--gpu" in rest
if "--samples" in rest:
    samples = int(rest[rest.index("--samples") + 1])
    del rest[rest.index("--samples"):rest.index("--samples") + 2]
keys = [k for k in rest if not k.startswith("--")]
if not keys:
    keys = sorted(f[:-5] for f in os.listdir(src) if f.endswith(".json"))


def material(name, rgb, alpha):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.7
    try:
        b.inputs["Specular IOR Level"].default_value = 0.15
    except KeyError:
        pass
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


def render(key):
    spec = json.load(open(os.path.join(src, key + ".json")))
    data = np.load(os.path.join(src, key + ".npz"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    thick = bpy.data.collections.new("thick")          # 本步新装的：描边粗一点
    thin = bpy.data.collections.new("thin")
    scene.collection.children.link(thick)
    scene.collection.children.link(thin)
    for o in spec["objs"]:
        v, f = data["v%d" % o["key"]], data["f%d" % o["key"]]
        me = bpy.data.meshes.new(o["name"])
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.loops.add(len(f) * 3)
        me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set("loop_total", np.full(len(f), 3, dtype=np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool))
        me.update()
        me.validate()
        try:
            me.set_sharp_from_angle(angle=math.radians(28))
        except Exception:
            pass
        ob = bpy.data.objects.new(o["name"], me)
        me.materials.append(material(o["name"], o["rgb"], o["alpha"]))
        (thick if o["state"] == "new" else thin).objects.link(ob)
        if o["alpha"] < 1:
            ob.visible_shadow = False

    cam_s = spec["cam"]
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = cam_s["ortho"]
    cd.clip_start, cd.clip_end = 1.0, cam_s["dist"] * 3 + 2000
    cam = bpy.data.objects.new("cam", cd)
    d, c, up = Vector(cam_s["d"]), Vector(cam_s["center"]), Vector(cam_s["up"])
    cam.location = c + d * (cam_s["dist"] + 300)
    right = up.cross(d).normalized()
    from mathutils import Matrix
    rot = Matrix((right, up, d)).transposed()                       # 相机的 X、Y、Z 轴（相机朝 -Z 看）
    cam.rotation_euler = rot.to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam

    # 灯：一圈很亮的环境光打底，加一盏从相机左上方来的太阳，带一点软影子
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.72
    scene.world = world
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = 1.9
    sd.angle = math.radians(18)
    sun = bpy.data.objects.new("sun", sd)
    ldir = (d * 1.0 + up * 0.75 - right * 0.55).normalized()        # 从目标指向灯
    sun.rotation_euler = ldir.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)

    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.device = "CPU"
    if use_gpu:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL"
            prefs.get_devices()
            for dv in prefs.devices:
                dv.use = True
            scene.cycles.device = "GPU"
        except Exception as e:
            print("GPU not used:", e)
    scene.render.resolution_x, scene.render.resolution_y = spec["size"]
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # 描边
    scene.render.use_freestyle = True
    scene.render.line_thickness = 1.0
    vl = bpy.context.view_layer
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(142)
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    for name, coll, th, col in (("thin", thin, 1.5, (0.20, 0.22, 0.26)), ("thick", thick, 2.5, (0.08, 0.09, 0.11))):
        ls = fs.linesets.new(name)
        ls.select_silhouette = ls.select_border = ls.select_crease = True
        ls.select_external_contour = True
        ls.select_by_collection = True
        ls.collection = coll
        ls.linestyle.thickness = th
        ls.linestyle.color = col

    scene.render.filepath = os.path.join(dst, key + ".png")
    bpy.ops.render.render(write_still=True)
    print("saved", scene.render.filepath)


os.makedirs(dst, exist_ok=True)
for k in keys:
    render(k)
