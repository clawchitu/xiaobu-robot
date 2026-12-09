"""生成整机模型。

用法：
  python build.py export            导出整机 STEP / STL / 3MF（休息姿势，不拆件）到 ../models/v1-preview/
  python build.py meshes <目录>     每个姿势按颜色角色各导出一份 STL，给 Blender 渲染用
  python build.py check             算干涉和够不够得着，写 ../models/v1-preview/检查报告.md
"""
import itertools
import os
import sys

from build123d import Box, Color, Compound, Mesher, Pos, export_step, export_stl

from params import POSES, Params
import robot

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "models", "v1-preview")

ROLE_RGB = {
    "shell": (0.23, 0.24, 0.26), "shell2": (0.30, 0.31, 0.34), "accent": (0.94, 0.54, 0.14), "dark": (0.09, 0.09, 0.10),
    "glass": (0.02, 0.02, 0.03), "eye": (0.45, 0.9, 1.0), "eye_core": (1, 1, 1), "strip": (0.25, 0.8, 1.0),
    "text": (0.5, 0.9, 1.0), "red": (0.85, 0.2, 0.15), "lens": (0.05, 0.08, 0.15), "item": (1.0, 0.8, 0.1),
    "metal": (0.62, 0.63, 0.65), "label": (0.78, 0.77, 0.72),
}


def by_role(parts):
    groups = {}
    for name, role, solid in parts:
        groups.setdefault(role, []).append(solid)
    return groups


def cmd_export():
    os.makedirs(OUT, exist_ok=True)
    p = Params()
    parts = robot.build(p, POSES["rest"], with_placeholders=False)
    kids = []
    for name, role, solid in parts:
        solid.label = name
        solid.color = Color(*ROLE_RGB.get(role, (0.5, 0.5, 0.5)))
        kids.append(solid)
    asm = Compound(children=kids, label="robot_v1_preview")
    export_step(asm, os.path.join(OUT, "robot-v1-preview.step"))
    export_stl(asm, os.path.join(OUT, "robot-v1-preview.stl"), tolerance=0.08, angular_tolerance=0.25)
    m = Mesher()
    for role, solids in by_role(parts).items():
        c = Compound(children=solids)
        c.color = Color(*ROLE_RGB.get(role, (0.5, 0.5, 0.5)))
        c.label = role
        try:
            m.add_shape(c, linear_deflection=0.08, angular_deflection=0.25)
        except Exception:
            # 这一组里有零件按普通精度出的网格不合格（倒了圆角的车身）：逐个零件加，不行的那个用更细的精度
            for sld in solids:
                sld.color = c.color
                for ld, ad in ((0.08, 0.25), (0.03, 0.1)):
                    try:
                        m.add_shape(sld, linear_deflection=ld, angular_deflection=ad)
                        break
                    except Exception as e:
                        err = e
                else:
                    print("3MF 跳过一个网格不合格的零件：", role, err)
    m.write(os.path.join(OUT, "robot-v1-preview.3mf"))
    # 带内部占位块的一份 STEP，检查布局用
    parts = robot.build(p, POSES["rest"], with_placeholders=True)
    kids = []
    for name, role, solid in parts:
        solid.label = name
        kids.append(solid)
    export_step(Compound(children=kids, label="robot_v1_with_placeholders"), os.path.join(OUT, "robot-v1-with-placeholders.step"))
    print("exported to", os.path.abspath(OUT))


def cmd_meshes(dest):
    p = Params()
    for pose_name, pose in POSES.items():
        d = os.path.join(dest, pose_name)
        os.makedirs(d, exist_ok=True)
        parts = robot.build(p, pose, with_placeholders=True)
        for role, solids in by_role(parts).items():
            export_stl(Compound(children=solids), os.path.join(d, role + ".stl"), tolerance=0.05, angular_tolerance=0.2)
        print("meshes:", pose_name, len(parts), "parts")


def overlap(a, b):
    ba, bb = a.bounding_box(), b.bounding_box()
    if (ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
            or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z):
        return 0.0
    try:
        c = a & b
        if c is None:
            return 0.0
        if hasattr(c, "volume"):
            return float(c.volume)
        return float(sum(x.volume for x in c))
    except Exception:
        return -1.0


def group_of(name):
    if name.startswith("r_"):
        return "右臂"
    if name.startswith("l_"):
        return "左臂"
    if name.startswith(("head_", "neck_lower", "neck_upper", "neck_joint", "neck_ball", "neck_base_cover")):
        return "头和脖子"
    if name.startswith("door"):
        return "门"
    if name.startswith("track") or name.startswith(("wheel", "hub", "roadwheel")):
        return "履带"
    return "车身"


# 本来就该挨着的：肩盖插在车身里、脖子根在车身里、门嵌在门洞里
EXPECTED = [("shoulder_cap", "body"), ("shoulder_cap", "body_lines"), ("neck_lower", "body"), ("neck_lower", "neck_collar"),
            ("neck_base_cover", "body"), ("neck_base_cover", "neck_collar"), ("door", "body"), ]


def cmd_check():
    p = Params()
    lines = ["# v1 预览模型：检查报告", "", "由 cad/build.py check 生成。体积单位是立方毫米，小于 5 的不算。", ""]
    # 1. 外形尺寸
    parts = robot.build(p, POSES["rest"], with_placeholders=False)
    bb = Compound(children=[s for _, _, s in parts]).bounding_box()
    lines += ["## 外形尺寸（休息姿势）", "",
              "- 宽 %.0f mm，长 %.0f mm，高 %.0f mm（含天线）" % (bb.size.X, bb.size.Y, bb.size.Z)]
    no_ant = Compound(children=[s for n, _, s in parts if not n.startswith("head_antenna")]).bounding_box()
    lines += ["- 不含天线高 %.0f mm" % no_ant.max.Z, ""]

    # 2. 各姿势的运动件干涉
    lines += ["## 运动件干涉", ""]
    for pose_name, pose in POSES.items():
        # 手里的东西、屏上的字、贴在表面的线和字不参加干涉计算
        skip = ("body_lines", "head_lines", "pack_lines", "info_", "door_plate_text", "door_arrow", "btn_mark")
        parts = [x for x in robot.build(p, pose, with_placeholders=False) if x[1] not in ("item",) and not x[0].startswith(skip)]
        groups = {}
        for name, role, solid in parts:
            groups.setdefault(group_of(name), []).append((name, solid))
        found = []
        for ga, gb in itertools.combinations(groups, 2):
            if {ga, gb} == {"车身", "履带"}:
                continue
            for (na, sa), (nb, sb) in itertools.product(groups[ga], groups[gb]):
                if any((x in na and y == nb) or (x in nb and y == na) for x, y in EXPECTED):
                    continue
                v = overlap(sa, sb)
                if v > 5 or v < 0:
                    found.append((v, na, nb))
        w = Compound(children=[s for _, _, s in parts]).bounding_box()
        lines.append("### 姿势 %s（整机宽 %.0f mm）" % (pose_name, w.size.X))
        for side, key in ((1, "r_arm"), (-1, "l_arm")):
            hx, hy, hz = robot.hand_world(p, pose[key], side)
            lines.append("- %s夹爪中心：x=%.0f，y=%.0f（车身前脸 y=%.0f），z=%.0f" % ("右手" if side > 0 else "左手", hx, hy, p.front_y, hz))
        if not found:
            lines.append("- 没有干涉")
        for v, na, nb in sorted(found, reverse=True):
            lines.append("- 干涉：%s 和 %s，重叠 %.0f" % (na, nb, v))
        lines.append("")

    # 3. 够不够得着
    lines += ["## 手臂够不够得着（右手，逆解，手腕摆正、夹爪张开 30 mm）", ""]
    c, s = robot.math.cos(p.cant * robot.D2R), robot.math.sin(p.cant * robot.D2R)
    l2 = p.fore_len + robot.grasp_d(p, 30)
    hu = p.hub_len + p.fore_t / 2 + p.hand_off
    targets = [("地面，夹持中心离地 20 mm，履带前端往前 25 mm", p.wheelbase / 2 + p.track_outer_r + 25, 20),
               ("斗的上方（门开 55°）", p.front_y + 34, p.hinge_z + 70),
               ("脸前面", p.front_y + 40, 245)]
    for label, ty, tz in targets:
        fwd = (ty - p.shoulder_y - s * hu) / c
        dz = tz - p.shoulder_z
        dist = robot.math.hypot(fwd, dz)
        ok = dist <= p.upper_len + l2 - 2
        hx = p.shoulder_x + c * hu - s * fwd
        lines.append("- %s：需要伸 %.0f mm（肩到夹持中心最长 %.0f），%s；手腕摆正时手在 x=%.0f，斗口半宽 %.0f" % (
            label, dist, p.upper_len + l2, "够得着" if ok else "够不着", hx, p.box_front_w / 2))
    d = robot.grasp_d(p, 30)
    lines.append("- 手腕往里摆 30° 时，夹持中心横向往中间挪 %.0f mm；往里摆 %.0f°（极限）挪 %.0f mm" % (
        c * d * 0.5, p.wrist_in_max, c * d * robot.math.sin(p.wrist_in_max * robot.D2R)))
    gap = 2 * (p.shoulder_x + c * (hu - d * 0.7071) - s * 150)
    lines.append("- 两只手都往前伸 150 mm、手腕各往里摆 45° 时，" + (
        "两个夹持中心已经越过中线 %.0f mm，也就是两只手能合到一起" % (-gap / 2) if gap < 0 else "两个夹持中心相距 %.0f mm" % gap))
    lines.append("")

    # 3b. 头的活动范围：头（外壳、耳朵、天线）离脖子、车身、雷达帽最近多少
    lines += ["## 头的活动范围", "", "脖子两节按休息姿势摆（v1 第二节固定）。数字是最小间隙，单位 mm；0 就是碰上了。", ""]
    body_parts = robot.build_body(p, 0)
    near = {"车身和按钮": [s for n, _, s in body_parts if n in ("body", "neck_collar") or n.startswith("btn")],
            "雷达帽和总闸": [s for n, _, s in body_parts if n.startswith(("radar_cap", "radar_post", "radar_drum", "kill"))]}
    hl = [s for n, _, s in robot.build_head_local(p) if n == "head_shell" or n.startswith(("head_ear_1", "head_ear_-1", "head_antenna"))]
    rest = POSES["rest"]
    cases = [("休息", {}), ("抬头 55°", dict(nod=-55)), ("低头 40°", dict(nod=40)), ("歪头 25°", dict(roll=25)), ("歪头 -25°", dict(roll=-25)),
             ("转头 90°", dict(yaw=90)), ("抬头 55° + 转头 45°", dict(nod=-55, yaw=45)), ("抬头 55° + 转头 90°", dict(nod=-55, yaw=90)),
             ("抬头 55° + 歪头 25°", dict(nod=-55, roll=25)), ("低头 40° + 歪头 25°", dict(nod=40, roll=25)),
             ("抬头看人的姿势", POSES["lookup"])]
    for label, kw in cases:
        pose = dict(rest, **kw)
        place = robot.head_place(p, pose)
        head = [place * s for s in hl]
        neck = [s for n, _, s in robot.build_neck(p, pose) if n not in ("neck_ball",)]
        d_neck = min(a.distance(b) for a in head for b in neck)
        d = {k: min(a.distance(b) for a in head for b in v) for k, v in near.items()}
        lines.append("- %s：离脖子 %.1f，离车身和按钮 %.1f，离雷达帽和总闸 %.1f" % (label, d_neck, d["车身和按钮"], d["雷达帽和总闸"]))
    lines.append("")

    # 4. 内部占位块
    lines += ["## 内部元件占位块", ""]
    parts = robot.build(p, POSES["rest"], with_placeholders=True)
    ph = [(n, s) for n, r, s in parts if r.startswith("ph_")]
    found = []
    for (na, sa), (nb, sb) in itertools.combinations(ph, 2):
        if na.startswith("ph_box") and nb.startswith("ph_box"):
            continue
        v = overlap(sa, sb)
        if v > 5 or v < 0:
            found.append((v, na, nb))
    body_inner = robot.body_solid(p, p.wall)
    tub_inner = Pos(0, 0, (p.tub_z0 + p.tub_z1) / 2) * Box(p.tub_w - 4, p.tub_l - 4, p.tub_z1 - p.tub_z0 - 2)
    body_names = ("ph_servo_shoulder", "ph_servo_neck", "ph_servo_door", "ph_info_screen", "ph_buttons", "ph_body_board", "ph_ubec", "ph_buck", "ph_pi5", "ph_hailo_v2")
    tub_names = ("ph_battery", "ph_motor", "ph_charger", "ph_fuse", "ph_motor_drv", "ph_tof_multizone")
    poke = []
    for n, sld in ph:
        inner = body_inner if n.startswith(body_names) else tub_inner if n.startswith(tub_names) else None
        if inner is None:
            continue
        try:
            out = sld - inner
            v = float(out.volume) if hasattr(out, "volume") else float(sum(x.volume for x in out))
        except Exception:
            v = -1
        if v > 5 or v < 0:
            poke.append((v, n, float(sld.volume)))
    # 头里的占位块（在头自己的坐标里算）
    head_ph = [(n, sld) for n, r, sld in robot.build_head_local(p) if r.startswith("ph_")]
    head_inner = robot.head_shell(p, -2.5)
    for (na, sa), (nb, sb) in itertools.combinations(head_ph, 2):
        v = overlap(sa, sb)
        if v > 5 or v < 0:
            found.append((v, na, nb))
    for n, sld in head_ph:
        try:
            out = sld - head_inner
            v = float(out.volume) if hasattr(out, "volume") else float(sum(x.volume for x in out))
        except Exception:
            v = -1
        if v > 5 or v < 0:
            poke.append((v, n, float(sld.volume)))
    if not found and not poke:
        lines.append("- 占位块之间没有重叠，也都在壳里")
    for v, na, nb in sorted(found, reverse=True):
        lines.append("- 重叠：%s 和 %s，%.0f" % (na, nb, v))
    for v, n, tot in sorted(poke, reverse=True):
        lines.append("- 伸出壳外：%s，伸出 %.0f（它自己 %.0f）" % (n, v, tot))
    vol_body = float(body_inner.volume) / 1e6
    vol_ph = sum(float(s.volume) for n, s in ph if n.startswith(body_names)) / 1e6
    lines += ["", "- 车身内部容积 %.2f 升，占位块（不含百宝箱）合计 %.2f 升" % (vol_body, vol_ph), ""]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "检查报告.md")
    open(path, "w").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "export":
        cmd_export()
    elif cmd == "meshes":
        cmd_meshes(sys.argv[2])
    else:
        cmd_check()
