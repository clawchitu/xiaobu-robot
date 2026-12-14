"""阶段 1 试装件：分盘导出 3MF（Bambu Studio 直接打开），另存每个零件的 STEP。
用法：python export.py            导出全部到 ../../models/stage1/
      python export.py 盘7 盘9    只重出这几盘（别的盘的文件不动）
      python export.py meshes DIR 另外导出一套装好的样子（给渲染用）
      python export.py arm DIR [大臂角 小臂角 手腕角 夹爪张开]   手臂装在桌面支架上的样子（给渲染用，桌面在 Z=0）
      python export.py armparts DIR                              手臂的零件按打印姿态摆开（给渲染用）
"""
import math
import os
import sys

from build123d import Box, Color, Cylinder, Mesher, Plane, Pos, Rot, Vector, export_step, export_stl, Compound

import arm as A
import coupons as C
import track as T

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "models", "stage1")
BED = 256.0
BLACK, GRAY, ORANGE = (0.08, 0.08, 0.09), (0.36, 0.37, 0.39), (0.95, 0.5, 0.12)


def arrange(items, margin=14.0, gap=5.0):
    """按行排到热床上。items: [(名字, 实体)]，实体的底面已经在 Z=0。返回 [(名字, 摆好的实体)]。"""
    out, x, y, row_h = [], margin, margin, 0.0
    for name, s in items:
        b = s.bounding_box()
        w, d = b.max.X - b.min.X, b.max.Y - b.min.Y
        if x + w > BED - margin:
            x, y, row_h = margin, y + row_h + gap, 0.0
        if y + d > BED - margin:
            raise ValueError("这一盘放不下：" + name)
        out.append((name, Pos(x - b.min.X, y - b.min.Y, -b.min.Z) * s))
        x, row_h = x + w + gap, max(row_h, d)
    return out


def write_3mf(path, placed, rgb):
    m = Mesher()
    for name, s in placed:
        s.label = name
        s.color = Color(*rgb)
        m.add_shape(s, linear_deflection=0.02, angular_deflection=0.15)
    m.write(path)


def coupon_set():
    items = [("公差试片-孔和槽", C.plate_holes()), ("舵机槽-大舵机", C.servo_frame("big")), ("舵机槽-小舵机", C.servo_frame("small")),
             ("卡扣座", C.snap_base())]
    items += [("卡钩-%d点" % (i + 1), C.snap_hook(c)) for i, c in enumerate((0.6, 0.9, 1.2))]
    return items


LINK_V2 = ((2.25, 2.15), (2.3, 2.2), (2.35, 2.25))     # 盘 1 第二轮：(松孔, 紧孔)，1 / 2 / 3 个坑


def plates():
    tp, rp = T.TrackParams(), T.RigParams()
    P = {}
    # 盘 1：三档链节各 4 节，三个薄的试装驱动轮
    items = []
    for g, d in enumerate((2.1, 2.2, 2.3), 1):
        tpg = T.TrackParams(hole_loose=d, hole_tight=2.0)   # 第一轮的紧孔是 2.0
        lk = T.link(tpg, g)
        items += [("链节-销孔%.1f-%d点-%d" % (d, g, k + 1), lk) for k in range(4)]
    items += [("试装驱动轮-间隙%.1f" % c, T.test_sprocket(tp, c)) for c in (0.2, 0.3, 0.4)]
    P["盘1-履带三档对比-PETG哑光黑-0.4喷头"] = (items, BLACK)
    # 盘 1 第二轮（12-09）：第一轮 HF 黑打的松孔 2.3 能转、紧孔 2.0 插不进。这一轮松孔、紧孔一起分三档，
    # 一档里松紧配好（1 个坑：松 2.25 紧 2.15；2 个坑：松 2.3 紧 2.2；3 个坑：松 2.35 紧 2.25），各 4 节
    items = []
    for g, (dl, dt) in enumerate(LINK_V2, 1):
        lk = T.link(T.TrackParams(hole_loose=dl, hole_tight=dt), g)
        items += [("链节-松%.2f紧%.2f-%d点-%d" % (dl, dt, g, k + 1), lk) for k in range(4)]
    items += [("试装驱动轮-间隙%.1f" % c, T.test_sprocket(tp, c)) for c in (0.2, 0.3, 0.4)]
    P["盘1v2-链节松紧孔三档-PETG哑光黑-0.4喷头"] = (items, BLACK)
    P["盘2-公差试片-PETG哑光黑-0.4喷头"] = (coupon_set(), BLACK)
    P["盘3-公差试片-哑光PLA深灰-0.4喷头"] = (coupon_set(), GRAY)
    P["盘4-履带试验架-PETG哑光黑-0.4喷头"] = ([("试验架", T.rig(tp, rp)), ("张紧滑块", T.slider(tp, rp)), ("轴承隔套", T.bearing_spacer(tp)),
                                      ("轴承隔套-备用", T.bearing_spacer(tp)), ("电钻代测轴套", T.drill_bushing())], BLACK)
    # 盘 5、盘 6：12-10 按盘 1v2 和试装驱动轮的结果定稿（紧孔 2.15、松孔 2.30、齿窝 0.3，都是 TrackParams 的默认值），各一个文件
    name = "链节-松%.2f紧%.2f" % (tp.hole_loose, tp.hole_tight)
    lk = T.link(tp)
    P["盘5-链节22节-松%.2f紧%.2f-PETG哑光黑-0.4喷头" % (tp.hole_loose, tp.hole_tight)] = ([("%s-%02d" % (name, k + 1), lk) for k in range(22)], BLACK)   # 盘 1v2 没有正好是这个组合的，20 节全用新的，加 2 节备用
    P["盘6-驱动轮和导向轮-齿窝%.1f-PETG哑光黑-0.4喷头" % tp.pocket_c] = (
        [("驱动轮-A半-靠电机", T.wheel_half(tp, "drive", "A")), ("驱动轮-B半-外侧", T.wheel_half(tp, "drive", "B")),
         ("导向轮-A半", T.wheel_half(tp, "idler", "A")), ("导向轮-B半", T.wheel_half(tp, "idler", "B"))], BLACK)
    P.update(arm_plates())
    return P


ARM_PLATES = (      # (盘名, 材料, 层高)。同材料同层高一盘；支架又大又久，单独一盘
    ("盘7-手臂大件-哑光PLA深灰-0.4喷头", "gray", 0.2, None),
    ("盘8-手掌和夹板-哑光PLA深灰-0.4喷头", "gray", 0.12, None),
    ("盘9-肩肘腕三个盖-哑光PLA橙-0.4喷头", "orange", 0.12, None),
    ("盘10-夹爪连杆和手掌底板-PETG哑光黑-0.4喷头", "black", 0.12, None),
    ("盘11-桌面支架-PETG哑光黑-0.4喷头", "black", 0.2, None),
)


ARM_SINGLES = {     # 12-13 安装友好审查后改的件：盘 8、10 已经打过，只补打这两个（层高、材料和原盘一样）
    "盘8c-手掌v3-舵盘不剪-哑光PLA深灰-0.4喷头": (["手掌"], "gray"),
    "盘10b-右内连杆v2和舵盘螺丝垫圈-PETG哑光黑-0.4喷头": (["内连杆-右-装舵盘"] + ["舵盘螺丝垫圈-%d" % (k + 1) for k in range(4)], "black"),
}


def arm_plates():
    """手臂、肩膀、桌面支架：盘 7 到盘 11。零件和打印姿态都在 arm.printable() 里。"""
    rgb = {"gray": GRAY, "orange": ORANGE, "black": BLACK}
    P = {}
    for pname, mat, layer, _ in ARM_PLATES:
        items = [(name, s) for name, s, m, lh, face in A.printable() if m == mat and abs(lh - layer) < 1e-6]
        P[pname] = (items, rgb[mat])
    for pname, (names, mat) in ARM_SINGLES.items():                  # 已经打过整盘的，改了的件单独一盘补打
        items = [(name, s) for name, s, m, lh, face in A.printable() if name in names]
        P[pname] = (items, rgb[mat])
    return P


ARM_ROLE = {"ph_servo": "servo", "ph_servo_s": "servo"}       # 舵机在渲染里画成黑色的真东西，不当占位块藏起来


def arm_meshes(d, pose):
    by = {}
    for name, role, s in A.assembly(pose):
        role = "pad" if name.startswith("pad_") else ARM_ROLE.get(role, role)
        by.setdefault(role, []).append(Pos(0, 0, A.ap.shoulder_z) * s)
    for role, ss in by.items():
        export_stl(Compound(children=ss), os.path.join(d, role + ".stl"), tolerance=0.03, angular_tolerance=0.2)


def arm_parts_meshes(d):
    role = {"gray": "shell", "orange": "accent", "black": "dark"}
    order = ["桌面支架", "肩模块", "大臂", "肘舵机舱", "小臂", "手掌", "手掌底板", "夹板-右", "夹板-左", "外连杆框-右", "外连杆框-左",
             "内连杆-右-装舵盘", "内连杆-左", "肩盖", "肘盖", "手腕盖"]
    pr = {name: (s, m) for name, s, m, lh, face in A.printable()}
    placed, x, y, row_h = [], 0.0, 0.0, 0.0                       # 不是排盘，只是摆开给人看，比热床宽
    for n in order:
        b = pr[n][0].bounding_box()
        w, dp = b.max.X - b.min.X, b.max.Y - b.min.Y
        if x + w > 290:
            x, y, row_h = 0.0, y + row_h + 12.0, 0.0
        placed.append((n, Pos(x - b.min.X, y - b.min.Y, 0) * pr[n][0]))
        x, row_h = x + w + 12.0, max(row_h, dp)
    by = {}
    for name, s in placed:
        by.setdefault(role[pr[name][1]], []).append(s)
    for r, ss in by.items():
        export_stl(Compound(children=ss), os.path.join(d, r + ".stl"), tolerance=0.03, angular_tolerance=0.2)


def loop_points(R, C, n, pitch):
    """沿“两个圆加两条切线”的跑道，每隔一个节距（直线距离）取一个销的位置。"""
    Lc = 2 * C + 2 * math.pi * R

    def at(s):
        s %= Lc
        if s < C:
            return (s, R)
        s -= C
        if s < math.pi * R:
            a = math.pi / 2 - s / R
            return (C + R * math.cos(a), R * math.sin(a))
        s -= math.pi * R
        if s < C:
            return (C - s, -R)
        s -= C
        a = -math.pi / 2 - s / R
        return (R * math.cos(a), R * math.sin(a))

    pts, s = [at(0.0)], 0.0
    for _ in range(n - 1):
        lo, hi = s + pitch * 0.9, s + pitch * 1.1
        for _ in range(40):
            mid = (lo + hi) / 2
            p = at(mid)
            if math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) < pitch:
                lo = mid
            else:
                hi = mid
        s = (lo + hi) / 2
        pts.append(at(s))
    return pts


def assembly():
    """装好的样子：试验架、电机、驱动轮、导向轮、滑块、20 节履带。返回 [(名字, 角色, 实体)]。"""
    tp, rp = T.TrackParams(), T.RigParams()
    zc, yc = rp.axis_z + rp.base_t, rp.standoff + tp.wheel_w / 2
    parts = [("rig", "shell2", T.rig(tp, rp))]
    motor = Pos(-rp.motor_off, -rp.wall_t - 28.5, zc) * Rot(90, 0, 0) * Cylinder(18.5, 57)
    motor += Pos(-rp.motor_off, -rp.wall_t - 57 - 7, zc) * Rot(90, 0, 0) * Cylinder(16.5, 14)
    parts.append(("motor", "metal", motor))
    parts.append(("shaft", "metal", Pos(0, rp.standoff / 2 - 1, zc) * Rot(90, 0, 0) * Cylinder(3.0, rp.standoff + 6)))
    parts.append(("coupling", "metal", Pos(0, 1.5 + 5, zc) * Rot(90, 0, 0) * Cylinder(6.0, 10) + Pos(0, rp.standoff - 1.25, zc) * Rot(90, 0, 0) * Cylinder(11.0, 2.5)))

    pts = loop_points(tp.pitch_r, rp.center, 20, tp.pitch)

    def wheel(kind, x, phi=0.0):
        """phi：把一个齿窝转到这个角度（度，在 XZ 平面里从 +X 往 +Z 量）。"""
        A = Pos(x, rp.standoff, zc) * Rot(-90, 0, 0) * Rot(0, 0, -phi) * T.wheel_half(tp, kind, "A")
        B = Pos(x, rp.standoff + tp.wheel_w, zc) * Rot(90, 0, 0) * Rot(0, 0, phi) * T.wheel_half(tp, kind, "B")
        return A + B

    wrapped = [p for p in pts if p[0] < -5]                       # 绕在驱动轮上的销，取一个对齿
    phi = math.degrees(math.atan2(wrapped[0][1], wrapped[0][0]))
    parts.append(("drive", "accent", wheel("drive", 0, phi)))
    parts.append(("idler", "shell", wheel("idler", rp.center)))
    sl = Rot(90, 0, 0) * Pos(0, 0, -(rp.standoff - 1.3)) * T.slider(tp, rp)
    parts.append(("slider", "accent", Pos(rp.center, 0, zc) * sl))
    parts.append(("axle", "metal", Pos(rp.center, 18, zc) * Rot(90, 0, 0) * Cylinder(2.0, 60)))
    parts.append(("tension_screw", "metal", Pos(82, 3.5, zc) * Rot(0, 90, 0) * Cylinder(1.5, 20) + Pos(93.5, 3.5, zc) * Rot(0, 90, 0) * Cylinder(2.75, 3)))
    lk = T.link(tp)
    cx, cz = rp.center / 2, 0.0
    links = None
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        d = Vector(q[0] - p[0], 0, q[1] - p[1]).normalized()
        n = Vector(-d.Z, 0, d.X)
        if n.dot(Vector(cx - (p[0] + q[0]) / 2, 0, cz - (p[1] + q[1]) / 2)) < 0:
            n = n * -1
        pl = Plane(origin=(p[0], yc, zc + p[1]), x_dir=(d.X, d.Y, d.Z), z_dir=(n.X, n.Y, n.Z))
        s = pl.location * Pos(0, 0, -tp.pin_z) * lk
        links = s if links is None else links + s
        parts.append(("pin_%d" % i, "metal", Pos(p[0], yc, zc + p[1]) * Rot(90, 0, 0) * Cylinder(1.0, tp.pin_len)))
    parts.append(("links", "dark", links))
    return parts


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "meshes":
        d = sys.argv[2]
        os.makedirs(d, exist_ok=True)
        by = {}
        for name, role, s in assembly():
            by.setdefault(role, []).append(s)
        for role, ss in by.items():
            export_stl(Compound(children=ss), os.path.join(d, role + ".stl"), tolerance=0.03, angular_tolerance=0.2)
        print("meshes ->", d)
    elif len(sys.argv) > 2 and sys.argv[1] in ("arm", "armparts"):
        d = sys.argv[2]
        os.makedirs(d, exist_ok=True)
        if sys.argv[1] == "arm":
            arm_meshes(d, tuple(float(v) for v in sys.argv[3:7]) if len(sys.argv) > 6 else A.STOW)
        else:
            arm_parts_meshes(d)
        print("meshes ->", d)
    else:
        os.makedirs(os.path.join(OUT, "step"), exist_ok=True)
        seen = set()
        only = sys.argv[1:]                                           # 比如 盘7：只重出名字以它开头的盘
        for pname, (items, rgb) in plates().items():
            if only and pname.split("-")[0] not in only:
                continue
            placed = arrange(items)
            write_3mf(os.path.join(OUT, pname + ".3mf"), placed, rgb)
            vol = sum(s.volume for _, s in items) / 1000.0
            print("%-40s %2d 件  实体体积 %.0f cm3" % (pname, len(items), vol))
            for name, s in items:
                key = name.rsplit("-", 1)[0] if name[-1].isdigit() and ("链节" in name or "垫圈" in name) else name
                key = pname.split("-")[0] + "-" + key
                if key not in seen:
                    seen.add(key)
                    export_step(s, os.path.join(OUT, "step", key + ".step"))
