"""Blender 渲染脚本。
用法：blender -b -P render.py -- <网格目录> <输出png> <视角> [--colorway graphite|cream] [--xray] [--samples N] [--pct N]
视角：front side back hero hero_left high rear34 up（站着的人往下看），以及特写 hand（伸展姿势的右手）、face（脸）、top（头顶和胸口按钮）、headback（头后面）、radar（背包和雷达帽）、neck（脖子和球节）
网格目录里是 build.py meshes 导出的、按颜色角色分的 STL。
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
mesh_dir, out_png, view = argv[0], argv[1], argv[2]
colorway = argv[argv.index("--colorway") + 1] if "--colorway" in argv else "graphite"
xray = "--xray" in argv
samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 64
pct = int(argv[argv.index("--pct") + 1]) if "--pct" in argv else 100

COLORWAYS = {
    "graphite": dict(shell=(0.115, 0.122, 0.135), shell2=(0.17, 0.18, 0.2), accent=(0.95, 0.42, 0.06), dark=(0.035, 0.036, 0.04)),
    "cream": dict(shell=(0.86, 0.82, 0.72), shell2=(0.78, 0.74, 0.64), accent=(0.36, 0.78, 0.66), dark=(0.10, 0.105, 0.115)),
}
cw = COLORWAYS[colorway]
MATS = {
    "shell": dict(color=cw["shell"], rough=0.6),
    "shell2": dict(color=cw["shell2"], rough=0.6),
    "accent": dict(color=cw["accent"], rough=0.5),
    "dark": dict(color=cw["dark"], rough=0.65),
    "glass": dict(color=(0.004, 0.005, 0.008), rough=0.06, coat=1.0),
    "lens": dict(color=(0.01, 0.02, 0.05), rough=0.05, coat=1.0),
    "eye": dict(color=(0.2, 0.8, 1.0), emit=(0.2, 0.8, 1.0), strength=3.0),
    "eye_core": dict(color=(1, 1, 1), emit=(1, 1, 1), strength=6.0),
    "strip": dict(color=(0.2, 0.75, 1.0), emit=(0.2, 0.75, 1.0), strength=2.5),
    "text": dict(color=(0.5, 0.9, 1.0), emit=(0.45, 0.9, 1.0), strength=1.6),
    "red": dict(color=(0.8, 0.07, 0.05), rough=0.4),
    "item": dict(color=(1.0, 0.72, 0.05), rough=0.35),
    "metal": dict(color=(0.55, 0.56, 0.58), rough=0.32, metal=0.9),
    "label": dict(color=(0.74, 0.73, 0.69), rough=0.38, metal=0.55),
    "ph_batt": dict(color=(0.95, 0.75, 0.1), rough=0.5),
    "ph_servo": dict(color=(0.15, 0.4, 0.95), rough=0.5),
    "ph_servo_s": dict(color=(0.3, 0.65, 1.0), rough=0.5),
    "ph_board": dict(color=(0.1, 0.65, 0.3), rough=0.5),
    "ph_motor": dict(color=(0.6, 0.62, 0.66), rough=0.35, metal=0.8),
    "ph_speaker": dict(color=(0.75, 0.3, 0.75), rough=0.5),
    "ph_screen": dict(color=(0.1, 0.8, 0.85), rough=0.4),
    "ph_pi": dict(color=(0.85, 0.12, 0.35), rough=0.5),
    "ph_lidar": dict(color=(0.95, 0.45, 0.1), rough=0.5),
    "ph_fan": dict(color=(0.2, 0.75, 0.7), rough=0.5),
    "ph_box": dict(color=(0.95, 0.9, 0.75), rough=0.6, alpha=0.35),
    "servo": dict(color=(0.02, 0.02, 0.024), rough=0.35),          # 阶段 1 手臂：舵机画成真的黑壳
    "pad": dict(color=(0.82, 0.82, 0.80), rough=0.85),             # 硅胶垫
}
XRAY_ROLES = {"shell": 0.16, "shell2": 0.16, "glass": 0.25, "dark": 0.28, "accent": 0.45}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def make_mat(role, spec):
    m = bpy.data.materials.new(role)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*spec["color"], 1)
    b.inputs["Roughness"].default_value = spec.get("rough", 0.5)
    b.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    if "coat" in spec:
        b.inputs["Coat Weight"].default_value = spec["coat"]
        b.inputs["Coat Roughness"].default_value = 0.03
    if "emit" in spec:
        b.inputs["Emission Color"].default_value = (*spec["emit"], 1)
        b.inputs["Emission Strength"].default_value = spec["strength"]
    alpha = spec.get("alpha", 1.0)
    if xray and role in XRAY_ROLES:
        alpha = XRAY_ROLES[role]
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


for fn in sorted(os.listdir(mesh_dir)):
    if not fn.endswith(".stl"):
        continue
    role = fn[:-4]
    if role.startswith("ph_") and not xray:
        continue
    bpy.ops.wm.stl_import(filepath=os.path.join(mesh_dir, fn), global_scale=0.001)
    ob = bpy.context.selected_objects[0]
    ob.name = role
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(ob.data)
    bm.free()
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    except Exception:
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
        except Exception:
            pass
    ob.data.materials.append(make_mat(role, MATS.get(role, dict(color=(0.5, 0.5, 0.5)))))
    ob.select_set(False)

# 地面和背景
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
floor = bpy.context.active_object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
bg = (0.80, 0.79, 0.76) if colorway == "graphite" else (0.60, 0.66, 0.68)
fb.inputs["Base Color"].default_value = (*bg, 1)
fb.inputs["Roughness"].default_value = 0.75
floor.data.materials.append(fm)
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (*bg, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
scene.world = world


def area(name, loc, size, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = size
    d.color = color
    o = bpy.data.objects.new(name, d)
    o.location = loc
    scene.collection.objects.link(o)
    direction = Vector((0, 0, 0.14)) - Vector(loc)
    o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return o


VIEWS = {
    "front": ((0.0, 1.3, 0.2), (0, 0, 0.155)),
    "side": ((1.3, 0.0, 0.2), (0, 0, 0.155)),
    "back": ((0.0, -1.3, 0.2), (0, 0, 0.155)),
    "hero": ((0.86, 1.12, 0.52), (0, 0.005, 0.145)),
    "hero_left": ((-0.86, 1.12, 0.52), (0, 0.005, 0.145)),
    "high": ((0.75, 0.95, 0.85), (0, 0.02, 0.13)),
    "rear34": ((-0.9, -1.1, 0.55), (0, 0, 0.145)),
    # 特写：（相机位置, 看向哪, 焦距）
    "hand": ((0.34, 0.56, 0.33), (0.02, 0.165, 0.118), 120),
    "face": ((0.22, 0.75, 0.33), (0, 0.03, 0.235), 120),
    "top": ((0.30, 0.62, 0.62), (0, 0.02, 0.215), 105),
    "headback": ((-0.42, -0.62, 0.40), (0, -0.03, 0.235), 120),
    "radar": ((-0.48, -0.66, 0.42), (0, -0.07, 0.15), 105),
    "up": ((0.30, 0.86, 0.98), (0, 0.0, 0.165), 105),          # 站着的人往下看
    "neck": ((-0.62, -0.30, 0.36), (0, -0.01, 0.215), 120),    # 脖子、球节、合页罩
    # 阶段 1 的履带试验架（不是整机）
    "rig": ((0.30, 0.52, 0.26), (0.03, 0.02, 0.040), 120),
    "rig_side": ((0.03, 0.70, 0.06), (0.03, 0.0, 0.045), 120),
    "plate": ((0.128, -0.10, 0.62), (0.128, 0.115, 0.0), 80),   # 俯视一整盘
    # 阶段 1 的手臂（装在桌面支架上，桌面在 Z=0，肩轴在原点正上方 124 mm）
    "arm": ((0.46, 0.40, 0.27), (0.03, 0.065, 0.072), 105),
    "arm_back": ((-0.42, -0.34, 0.27), (0.0, 0.03, 0.058), 85),
    "grip": ((0.17, 0.40, 0.31), (0.02, 0.175, 0.122), 120),
    "arm_side": ((0.78, 0.34, 0.24), (0.03, 0.115, 0.075), 105),
    "arm_parts": ((0.145, -0.10, 0.86), (0.145, 0.105, 0.0), 80),
}
cam_pos, target = VIEWS[view][:2]
cam_d = bpy.data.cameras.new("cam")
cam_d.lens = VIEWS[view][2] if len(VIEWS[view]) > 2 else 105
cam = bpy.data.objects.new("cam", cam_d)
cam.location = cam_pos
scene.collection.objects.link(cam)
cam.rotation_euler = (Vector(target) - Vector(cam_pos)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# 灯跟着相机摆：主光在相机右上方，辅光在左，轮廓光在后
c = Vector(cam_pos)
flat = Vector((c.x, c.y, 0)).normalized()
right = Vector((flat.y, -flat.x, 0))
area("key", tuple(flat * 0.9 + right * 0.7 + Vector((0, 0, 1.0))), 0.9, 13)
area("fill", tuple(flat * 0.9 - right * 0.9 + Vector((0, 0, 0.45))), 1.2, 4)
area("rim", tuple(-flat * 0.9 + right * 0.3 + Vector((0, 0, 0.9))), 0.8, 9)

scene.render.engine = "CYCLES"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for dv in prefs.devices:
        dv.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("GPU not used:", e)
scene.render.resolution_x = 1600
scene.render.resolution_y = 1600 if view in ("front", "side", "back") else 1500
scene.render.resolution_percentage = pct
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = out_png
bpy.ops.render.render(write_still=True)
print("saved", out_png)
