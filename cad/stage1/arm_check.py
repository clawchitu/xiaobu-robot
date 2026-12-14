"""手臂的自查：python arm_check.py [parts|fit|plugs|poses|sweep|reach|torque|wire|scwire|all]
parts  每个零件：打印姿态的外包尺寸、是不是一个实体、悬空面有多少
fit    装好以后有没有两件叠在一起
poses  几个姿态下各节之间的最小间隙
sweep  肩、肘、手腕、夹爪各自能转多大
reach  桌面高度上夹得到多远
torque 手里 100 克举平，肩和肘要出多大力
wire   肘舵机到肩舵机那根线，各个肩角度下要多长
plugs  大舵机背面插头（实测高度）和舵机舱、支架叠不叠
grip   夹爪舵盘（不剪）、右内连杆、三颗 M2×5 在夹爪全程离各件多远
scwire 两个小舵机（手腕、夹爪）的尾线：出线口对不对得上、插头过不过得去、线槽碰不碰支点孔、手腕和夹爪全行程刮不刮线
"""
import itertools
import math
import sys

from build123d import Box, Compound, Cylinder, Plane, Pos, Rot, Sphere

import arm
from arm import ap, lay, sc, sts

TABLE_Z = -ap.shoulder_z
RHO = {"gray": 1.24, "orange": 1.24, "black": 1.27}       # g/cm3
FILL = 0.75                                                # 4 层壁 + 填充，小件接近实心；估重量用


def overhang(s, z_min=0.25):
    """打印姿态下，朝下而且比 45 度还平的面有多少（mm2），不算贴热床的那一面。桥和悬臂都算在里面，要人看。"""
    verts, tris = s.tessellate(0.05, 0.3)
    area, zs = 0.0, {}
    for a, b, c in tris:
        p, q, r = verts[a], verts[b], verts[c]
        n = (q - p).cross(r - p)
        A = n.length / 2
        if A < 1e-9:
            continue
        nz = n.Z / (2 * A)
        zc = (p.Z + q.Z + r.Z) / 3
        if nz < -0.72 and zc > z_min:
            area += A
            k = round(zc, 1)
            zs[k] = zs.get(k, 0.0) + A
    return area, zs


def check_parts():
    print("== 零件（打印姿态） ==")
    tot = {}
    for name, s, mat, layer, face in arm.printable():
        b = s.bounding_box()
        ov, zs = overhang(s)
        big = sorted(zs.items(), key=lambda kv: -kv[1])[:3]
        m = s.volume / 1000 * RHO[mat] * FILL
        tot[(mat, layer)] = tot.get((mat, layer), 0.0) + m
        ok = arm.valid(s) and len(s.solids()) == 1 and max(b.size.X, b.size.Y, b.size.Z) < 256 and abs(b.min.Z) < 1e-6
        print("%-10s %s %5.1f×%5.1f×%5.1f  %5.1f cm3 约%3.0f g  %s %.2f  悬空面 %4.0f mm2 %s" % (
            name, "好" if ok else "有问题", b.size.X, b.size.Y, b.size.Z, s.volume / 1000, m, mat, layer, ov,
            " ".join("z%.1f:%.0f" % kv for kv in big)))
    for k, v in tot.items():
        print("   合计 %s %.2f: 约 %.0f g" % (k[0], k[1], v))


def overlaps(parts, tol=0.02):
    out = []
    for (n1, r1, s1), (n2, r2, s2) in itertools.combinations(parts, 2):
        b1, b2 = s1.bounding_box(), s2.bounding_box()
        if (b1.min.X > b2.max.X or b2.min.X > b1.max.X or b1.min.Y > b2.max.Y or b2.min.Y > b1.max.Y
                or b1.min.Z > b2.max.Z or b2.min.Z > b1.max.Z):
            continue
        c = s1 & s2
        v = c.volume if c is not None else 0.0
        if v > tol:
            out.append((n1, n2, v))
    return out


def table():
    return Pos(60, 60, TABLE_Z - 5) * Box(400, 500, 10)


def comp(g, skip=()):
    return Compound(children=[s for n, r, s in g if n not in skip])


def clearances(pose, with_bracket=True):
    """不相邻的几节之间的最小距离，和到桌面的距离。相邻两节（中间是关节）只查有没有叠。"""
    g = arm.groups(pose, with_bracket)
    A, U, F, H = (comp(g[k]) for k in "AUFH")
    T = table()
    d = {"A-F": A.distance_to(F), "A-H": A.distance_to(H), "U-H": U.distance_to(H),
         "桌-U": T.distance_to(U), "桌-F": T.distance_to(F), "桌-H": T.distance_to(H)}
    # 相邻两节：大臂（不算肩毂和舵盘）对小臂以外的东西没有意义，这里只看叠不叠
    ov = overlaps(g["A"] + g["U"] + g["F"] + g["H"])
    return d, ov


POSES = {
    "收起": arm.STOW,
    "预览的收纳姿态（做不到，留着对比）": (60.0, 270.0, 15.0, 3.0),
    "向前伸直": (90.0, 90.0, 0.0, 30.0),
    "举平夹着东西": (90.0, 90.0, 0.0, 20.0),
    "桌面抓取-近 80": (106.0, 2.0, 0.0, 30.0),
    "桌面抓取-远 150": (93.0, 32.0, 0.0, 30.0),
    "举高": (150.0, 170.0, 0.0, 30.0),
}


def check_fit():
    print("== 装好以后叠不叠（向前伸直，夹爪 0 / 30 / 62）==")
    for grip in (0.0, 30.0, 62.0):
        ov = overlaps(arm.assembly((90.0, 90.0, 0.0, grip)))
        print("  夹爪 %2.0f：" % grip, "没有叠" if not ov else ov)


def check_plugs():
    """两个大舵机背面的插头（连线弯）和别的零件叠不叠，离舵机舱底还剩多少。"""
    from build123d import Rot
    L = arm.lay
    d = (sts.t_body - sts.t_shaft_end) / 2
    print("== 大舵机插头（实测高 %.1f）==" % sts.plug_h)
    plug = arm.sts_plugs()
    el = Pos(L.plate_u + L.plate_t + d, 0, -ap.upper_len) * Rot(180, 0, 0) * Rot(0, -90, 0) * plug
    pod = arm.part("pod")
    top = el.bounding_box().max.X
    print("  肘：插头最高处 u=%.2f，舱底内表面 u=%.2f，还剩 %.2f；和舵机舱叠 %.2f mm3" % (
        top, arm.pod_floor_in(), arm.pod_floor_in() - top, (el & pod).volume if (el & pod) is not None else 0.0))
    sh = Pos(-L.panel_web - d, 0, 0) * Rot(180, 0, 0) * Rot(0, 90, 0) * plug
    for name, pose in POSES.items():
        g = arm.groups(pose)
        U = arm.frames(*pose[:3])[0]
        plugs = [("插头-肩", sh), ("插头-肘", U * el)]
        others = [(n, r, s) for k in "AUFH" for n, r, s in g[k] if not n.startswith("ph_servo")]
        bad = []
        for pn, ps in plugs:
            for n, r, s in others:
                c = ps & s
                v = c.volume if c is not None else 0.0
                if v > 0.02:
                    bad.append((pn, n, round(v, 1)))
        print("  %-14s %s" % (name, "插头不碰别的零件" if not bad else bad))


def check_poses():
    print("== 各姿态的最小间隙（mm；0 = 碰上了）==")
    for name, pose in POSES.items():
        d, ov = clearances(pose)
        print("  %-10s %s  " % (name, pose), "  ".join("%s %.1f" % kv for kv in d.items()), "" if not ov else "  叠：%s" % ov)


def _pts(solids):
    import numpy as np
    out = []
    for s in solids:
        v, _ = s.tessellate(0.1, 0.4)
        out += [(q.X, q.Y, q.Z) for q in v]
    return np.array(out)


def _rx(deg):
    import numpy as np
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _ry(deg):
    import numpy as np
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


class Cloud:
    """各节的顶点云，用来快速算“最低点在哪”。精确的间隙另外用实体算。"""

    def __init__(self, grip=30.0):
        import numpy as np
        self.np = np
        self.grip = grip
        self.U = _pts([arm.part("upper_arm"), arm.part("pod"), arm.part("elbow_cap")])
        self.F = _pts([arm.part("forearm")])
        self.H = _pts([s for n, r, s in arm.hand_parts(grip, True)])
        a = arm.grip_angle(grip) * arm.D2R
        ah = lay.hs + ap.link_len * math.cos(a)
        g = grip / 2
        self.pad = np.array([(sx * g, ah + h, y) for sx in (-1, 1) for h in (arm.PAD_H0, arm.PAD_H1) for y in (-9.0, 9.0)])
        self.tip = np.array([(0.0, ah + arm.PAD_H1 - 6.0, 0.0)])       # 糖在哪：垫子前端往回 6 mm

    def place(self, th1, th2, wrist=0.0):
        np = self.np
        e = np.array([0.0, ap.upper_len * math.sin(math.radians(th1)), -ap.upper_len * math.cos(math.radians(th1))])
        RU, RF = _rx(th1), _rx(th2)
        RH = RF @ _ry(wrist) @ _rx(-90)
        oH = e + RF @ np.array([lay.uf, 0, -ap.fore_len]) + RF @ _ry(wrist) @ np.array([lay.hand_off, 0, 0])
        f = lambda P, R, o: P @ R.T + o                                   # noqa: E731
        return f(self.U, RU, 0), f(self.F, RF, e), f(self.H, RH, oH), f(self.pad, RH, oH), f(self.tip, RH, oH)[0]


def reach_set(grip=30.0, wrist=0.0, lo=1.0, pad_max=5.0, step=1.0):
    """桌面抓取的姿态：所有会动的件都比桌面高 lo 以上，垫子最低处离桌面不超过 pad_max。返回 [(糖的前后位置Y, th1, th2, 最低点)]。"""
    c = Cloud(grip)
    out = []
    th1 = -70.0
    while th1 <= 120.0:
        th2 = th1 - arm.ELBOW_MAX
        while th2 <= th1 + arm.ELBOW_MAX:
            U, F, H, pad, tip = c.place(th1, th2, wrist)
            zmin = min(U[:, 2].min(), F[:, 2].min(), H[:, 2].min()) - TABLE_Z
            if zmin >= lo and pad[:, 2].min() - TABLE_Z <= pad_max and H[:, 1].min() > 36.0:
                out.append((tip[1], th1, th2, zmin, tip[0]))
            th2 += step
        th1 += step
    return out


def check_reach():
    print("== 桌面高度上夹得到多远（夹爪张开 30，手腕不偏；Y 是糖离肩轴往前多少）==")
    rs = reach_set()
    if not rs:
        print("  够不到桌面")
        return
    ys = sorted(r[0] for r in rs)
    print("  能夹的范围：往前 %.0f 到 %.0f mm（共 %d 个姿态）" % (ys[0], ys[-1], len(rs)))
    for target in (80, 100, 115, 130, 150):
        cand = [r for r in rs if abs(r[0] - target) < 1.5]
        if not cand:
            print("  往前 %3d：够不到" % target)
            continue
        # 同一个位置挑手最竖的（小臂最接近朝下），抓得稳
        best = min(cand, key=lambda r: abs(((r[2] + 180) % 360) - 180))
        d, ov = clearances((best[1], best[2], 0.0, 30.0))
        print("  往前 %3d：大臂 %4.0f 度、小臂 %4.0f 度（肘折 %4.0f），最低点离桌面 %.1f，离支架 %.1f，横向 u=%.0f%s" % (
            target, best[1], best[2], best[2] - best[1], best[3], min(d["A-F"], d["A-H"]), best[4], "  叠：%s" % ov if ov else ""))


MASS = {"ph_servo_shoulder": sts.mass, "ph_servo_elbow": sts.mass, "ph_servo_wrist": sc.mass, "ph_servo_grip": sc.mass,
        "shoulder_horn": 3.0, "elbow_horn": 3.0, "wrist_horn": 0.4, "grip_horn": 0.4, "pad_r": 0.8, "pad_l": 0.8}
MAT = {"shell": "gray", "shell2": "gray", "accent": "orange", "dark": "black"}


def masses(pose):
    """每一节里每样东西的 (名字, 克, 重心)。打印件按体积 × 密度 × FILL 估；螺丝和线按一小团算。"""
    g = arm.groups(pose, False)
    out = {}
    for k in "UFH":
        rows = []
        for n, role, s in g[k]:
            c = s.center()
            if n in MASS:
                m = MASS[n]
            elif role == "metal":
                m = s.volume / 1000 * 7.9
            else:
                m = s.volume / 1000 * RHO[MAT.get(role, "gray")] * FILL
            rows.append((n, m, (c.X, c.Y, c.Z)))
        out[k] = rows
    U, F, H = arm.frames(*pose[:3])
    e = (U * Pos(lay.plate_u, 0, -ap.upper_len)).position
    w = (F * Pos(lay.uf, 0, -ap.fore_len)).position
    out["U"].append(("肩毂的 4 颗 M3×30", 7.6, (10.0, 0.0, 0.0)))
    out["U"].append(("肘那一圈的螺丝、铜螺母、线", 14.0, (e.X + 15, e.Y, e.Z)))
    out["F"].append(("肘毂的 4 颗 M3×20", 5.6, (lay.uf, e.Y, e.Z)))
    out["F"].append(("小臂里的线和螺丝", 4.0, ((e.X + w.X) / 2, (e.Y + w.Y) / 2, (e.Z + w.Z) / 2)))
    out["H"].append(("手上的螺丝和线", 3.0, (w.X, w.Y, w.Z)))
    return out, (e.X, e.Y, e.Z)


def check_torque(load=100.0):
    print("== 手里 %d 克举平（大臂、小臂都水平朝前），肩和肘要出多大力 ==" % load)
    pose = (90.0, 90.0, 0.0, 20.0)
    m, e = masses(pose)
    gp = arm.grasp_point(*pose)
    tot = {k: sum(r[1] for r in m[k]) for k in m}
    print("  估重：大臂这一节 %.0f g（含肘舵机），小臂 %.0f g（含手腕舵机），手 %.0f g（含夹爪舵机）；肩舵机以外会动的一共 %.0f g" % (
        tot["U"], tot["F"], tot["H"], sum(tot.values())))
    print("  夹持中心离肩轴 %.0f mm，离肘轴 %.0f mm" % (gp[1], gp[1] - e[1]))
    sh = sum(r[1] * r[2][1] for k in m for r in m[k]) / 10000.0            # g·mm → kg·cm
    el = sum(r[1] * (r[2][1] - e[1]) for k in "FH" for r in m[k]) / 10000.0
    shl, ell = load * gp[1] / 10000.0, load * (gp[1] - e[1]) / 10000.0
    for name, own, ld in (("肩", sh, shl), ("肘", el, ell)):
        t = own + ld
        print("  %s：手臂自重 %.1f + 负载 %.1f = %.1f kg·cm；堵转 %.1f，是它的 %.1f 倍；按 1/3 堵转长时间撑（%.1f），是它的 %.1f 倍" % (
            name, own, ld, t, sts.stall_kgcm, sts.stall_kgcm / t, sts.stall_kgcm / 3, sts.stall_kgcm / 3 / t))
    # 手腕：举平时手腕轴是竖的，不吃力。最吃力是小臂朝下（手腕轴水平）再把手往一边摆
    mh = xh = hh = 0.0
    for n, role, sld in arm.hand_parts(20.0, True):
        c = sld.center()
        mm = MASS.get(n, sld.volume / 1000 * (7.9 if role == "metal" else RHO[MAT.get(role, "gray")] * FILL))
        mh, xh, hh = mh + mm, xh + mm * (c.X + lay.hand_off), hh + mm * c.Y
    xh, hh = xh / mh, hh / mh
    for w in (0.0, 60.0):
        cw, sw = math.cos(math.radians(w)), math.sin(math.radians(w))
        t = (mh * (xh * cw + hh * sw) + load * (lay.hand_off * cw + arm.grasp_d(20.0) * sw)) / 10000.0
        print("  手腕（SC09，堵转 %.1f）：小臂朝下、手摆 %2.0f 度时 %.2f kg·cm，堵转是它的 %.1f 倍" % (sc.stall_kgcm, w, t, sc.stall_kgcm / t))
    # 夹持力：舵机力矩经 1:1 的齿，连杆长 link_len
    for frac in (1.0, 0.33):
        f = sc.stall_kgcm * frac * 9.81 / (ap.link_len / 10.0) / 2          # 舵机力矩经 1:1 的齿分给两根连杆，每边一半
        print("  夹持力（舵机出 %.0f%% 堵转力矩）：每边大约 %.1f N；垫子摩擦系数按 0.8 算，夹得住 %.0f 克" % (frac * 100, f, 2 * 0.8 * f / 9.81 * 1000))


def check_sweep():
    print("== 各关节能转多大 ==")
    # 肘：手和大臂/舵机舱的距离只跟肘的折角有关
    for sgn in (1, -1):
        last = None
        for phi in range(110, 151, 2):
            g = arm.groups((90.0, 90.0 + sgn * phi, 0.0, 3.0), False)
            d = comp(g["U"]).distance_to(comp(g["H"]))
            if d < 2.0:
                break
            last = (phi, d)
        print("  肘往%s折：到 %d 度还有 %.1f mm，再折就碰大臂；程序里限到 %d 度" % ("前" if sgn > 0 else "后", last[0], last[1], arm.ELBOW_MAX))
    # 手腕：手和小臂（去掉手腕轴周围那一圈）的距离
    far = arm.part("forearm") - arm.cy(lay.wrist_r + 0.6, -40, 40, x=lay.uf, z=-ap.fore_len)
    for sgn in (1, -1):
        last = None
        for w in range(0, 131, 5):
            g = arm.groups((90.0, 90.0, sgn * w, 30.0), False)
            U, F, H = arm.frames(90.0, 90.0, 0.0)
            d = min((F * far).distance_to(comp(g["H"])), comp(g["U"]).distance_to(comp(g["H"])))
            if d < 1.0:
                break
            last = (w, d)
        print("  手腕往%s摆：到 %d 度还有 %.1f mm" % ("里（朝身体）" if sgn > 0 else "外", last[0], last[1]))
    # 夹爪：0 到 62 每 2 mm 查一遍叠不叠，齿的最小间隙
    worst, bad = 9.0, []
    for k in range(0, 63, 2):
        hp = arm.hand_parts(float(k), True)
        ov = overlaps(hp)
        if ov:
            bad.append((k, ov))
        P = {n: s for n, r, s in hp}
        worst = min(worst, P["link_a_r"].distance_to(P["link_a_l"]))
    print("  夹爪 0 到 62：", "全程不叠" if not bad else "有叠 %s" % bad, "；两根带齿连杆之间最小 %.2f mm（就是齿的侧隙）" % worst)
    for k in (0.0, 30.0, 62.0):
        P = {n: s for n, r, s in arm.hand_parts(k, True)}
        ds = {"连杆-连杆": P["link_a_r"].distance_to(P["link_b_r"]), "夹板-手掌": P["jaw_r"].distance_to(P["palm"]),
              "外连杆框-手掌": P["link_b_r"].distance_to(P["palm"]), "外连杆框-底板": P["link_b_r"].distance_to(P["palm_plate"]),
              "夹板-夹板": P["jaw_r"].distance_to(P["jaw_l"]), "垫-垫": P["pad_r"].distance_to(P["pad_l"])}
        print("  夹爪 %2.0f（连杆 %.0f 度）：" % (k, arm.grip_angle(k)), "  ".join("%s %.1f" % kv for kv in ds.items()))


def check_wire():
    """肘舵机插口到肩舵机插口，线沿中心线要走多长。
    路线：肘舵机背面 → 舱里的竖线槽 → 出线缺口 → 大臂外侧到扎带孔 → 绕过板边到内侧 → 立板开口下面的缺口 → 肩舵机背面。
    插口位置按实测的 conn_x（插座中线离输出轴 13.95）；两头插头的弯、关节旁边留的弯另外加。"""
    L, sts, bk = arm.lay, arm.sts, arm.bk
    u1 = L.plate_u + L.plate_t
    pw, ze, zs, zlo, zhi = arm._pod_dims()
    ez = -ap.upper_len

    def ln(pts):
        return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))

    pu = u1 + sts.t_back                                  # 肘舵机背面（实测最远处）
    zc = zs + arm.G + L.pod_wire_d / 2                    # 靠肩那头竖线槽的中线
    uw = pu + sts.plug_h - 1.5                            # 线弯过去以后走的高度
    in_pod = [(pu + 8, 0, ez + sts.conn_x), (uw, 0, ez + sts.conn_x + 6), (uw, 0, zc), (u1 + 2.4, 0, zc), (u1 + 2.4, 0, zhi)]
    on_arm = [(u1 + 2.4, 0, zhi), (u1 + 1.5, 9.5, -22), (u1 + 1.5, pw + 1.5, -22), (L.plate_u - 1.5, pw + 1.5, -22), (L.plate_u - 1.5, 9.5, -22)]
    xb = -L.panel_t - bk.wall_t
    notch = (xb - 3, 0, sts.axis_end - sts.length - 8)
    sh_back = -L.panel_web - sts.t_back
    behind = [notch, (xb - 14, 3, -sts.conn_x - 16), (sh_back - 3, 0, -sts.conn_x)]
    fixed = ln(in_pod) + ln(on_arm) + ln(behind)
    print("== 肘到肩的线要多长（mm，沿中心线，不含插头的弯和留的余量）==")
    print("  舱里 %.0f（其中竖线槽 %.0f）  出舱到大臂内侧扎带孔 %.0f  立板缺口到肩舵机插口 %.0f" % (
        ln(in_pod), uw - (u1 + 2.4), ln(on_arm), ln(behind)))
    for th in (-30, 0, 30, 60, 90, 120, 150, 180):
        U, _, _ = arm.frames(float(th), 0.0, 0.0)
        tie = tuple((U * Pos(L.plate_u - 1.5, 9.5, -22)).position)
        free = ln([tie, (6, 4, notch[2] + 2), notch])
        print("  大臂 %4d 度：肩前面活动的那一段 %3.0f，合计 %3.0f；加两头插头的弯各 5：%3.0f" % (th, free, fixed + free, fixed + free + 10))
    print("  自带的线 %.0f（实测 20 cm；另买了 30 cm 的）" % sts.cable_len)


def _tube(points, r):
    """沿一串点的圆管：一段段圆柱，拐弯处垫一个球。"""
    s = None
    for a, b in zip(points[:-1], points[1:]):
        v = [b[i] - a[i] for i in range(3)]
        ln = math.sqrt(sum(c * c for c in v))
        z = tuple(c / ln for c in v)
        x = (1, 0, 0) if abs(z[0]) < 0.9 else (0, 1, 0)
        d = sum(x[i] * z[i] for i in range(3))
        x = tuple(x[i] - d * z[i] for i in range(3))
        seg = Plane(origin=tuple((a[i] + b[i]) / 2 for i in range(3)), x_dir=x, z_dir=z).location * Cylinder(r, ln)
        seg = seg + Pos(*a) * Sphere(r) + Pos(*b) * Sphere(r)
        s = seg if s is None else s + seg
    return s


def wrist_wire_paths():
    """手腕舵机三根尾线的中心线（小臂坐标）。k = 0 白（最靠身体那一侧）、1、2 黑。
    出线位置按 SC09.cable_side（实物照片）：靠手那头端面的最底下，贴着朝身体的侧面。"""
    L, F = lay, ap.fore_len
    w = sc.width / 2 + arm.G
    zc = -F + sc.axis_off
    zt, zend = zc + sc.length / 2 + arm.G, zc - sc.length / 2
    xs, x0 = L.uf - w, L.uf - L.fore_w / 2
    xc0, zq = xs - L.wire_ch_wall, zt - L.wire_hole_l
    yb, yu = L.y_wsb, -L.elbow_hub_r - sc.cable_d / 2 - 0.05
    xch = (xc0 + L.uf - sc.width / 2) / 2                 # 墙角线槽里、舵机侧面和槽壁中间
    out = []
    for k in range(3):
        xe = L.uf - (sc.width / 2 - 0.7 - k * 1.35)       # 出线处的横向位置
        ych = yb - 0.85 + k * 1.4                         # 三根在墙角里上下叠
        xr = x0 + 1.5 + 1.4 * k
        out.append([(xe, yb + 0.7, zend), (xe, yb + 0.7, zend - 1.15), (xch, ych, zend - 0.75), (xch, ych, zq + 1.5),
                    (xch, yb - 2.6, zq + 2.0 + 1.4 * k), (xr, yu, zt + 1.0), (xr, yu, arm.FORE_TIE_Z[1])])
    return out


def grip_wire_paths():
    """夹爪舵机三根尾线的中心线（手的设计坐标）：靠外那头端面的底角出来，在耳朵底下的空腔里贴着端面往后，
    从后壁的出线缺口（v3，底下敞开的方口）出去。线压在缺口顶上（胶带或热熔胶固定），三根并排平躺。"""
    L = lay
    gx = L.a_x - sc.axis_off
    xe, nx, zb, hs = gx + sc.length / 2, gx + sc.length / 2 + arm.G, L.y_gsb, L.hs
    out = []
    for k in range(3):
        h = hs + sc.width / 2 - 0.7 - k * 1.35            # 出线贴着朝前的侧面
        xw, zw = nx + 0.6 + 1.35 * k, zb + L.palm_wire_h - 0.75     # 缺口里：三根平躺并排，贴着缺口顶
        xc = xe + 1.0 + 1.35 * k
        out.append([(xe, h, zb + 0.7), (xc, h, zb + 0.7), (xc, hs - 4.6, zb + 1.3 + 0.4 * k),
                    (xw, L.palm_rear + 2.7, zw), (xw, L.palm_rear - 4.0, zw)])
    return out


def check_scwire():
    L, F = lay, ap.fore_len
    r = sc.cable_d / 2
    print("== 小舵机的尾线（出线位置按实物照片：输出轴那一头端面的底角，贴 +Y 侧面）==")
    # ---------- 手腕舵机 / 小臂 ----------
    f = arm.part("forearm")
    w = sc.width / 2 + arm.G
    zc = -F + sc.axis_off
    zt = zc + sc.length / 2 + arm.G
    ya, xs = L.y_wsb - L.wrist_floor, L.uf - w
    xc0, zq = xs - L.wire_ch_wall, zt - L.wire_hole_l
    servo = Pos(L.uf, L.y_wst, -F) * Rot(-90, 0, 0) * Rot(0, 0, 90) * arm.part("sc09_body")
    print("  手腕舵机和小臂叠 %.3f mm3" % (f & servo).volume)
    plug = Pos(xc0 + L.wire_hole_w / 2, ya + 3, (zq + zt) / 2) * Box(sc.plug_w, 30.0, 6.0)
    print("  小臂槽底方口 %.1f × %.1f：插头（按 %.0f 宽 × 6 厚）竖直穿过去碰到实体 %.3f mm3，四周各余 %.2f / %.2f" % (
        L.wire_hole_w, L.wire_hole_l, sc.plug_w, (f & plug).volume, (L.wire_hole_w - sc.plug_w) / 2, (L.wire_hole_l - 6) / 2))
    hole = arm.cy(L.pivot_r + 0.2, ya, L.y_wsb, x=L.uf, z=-F)
    ring = arm.cy(L.pivot_r + 0.7, ya, L.y_wsb, x=L.uf, z=-F) - arm.cy(L.pivot_r + 0.2, ya - 1, L.y_wsb + 1, x=L.uf, z=-F)
    print("  手腕下支点孔 Ø%.1f：孔里实体 %.4f mm3；孔外 0.5 mm 一圈实体占 %.1f%%（100 = 孔壁完整）；线槽斜面离孔边最近 %.2f（在槽底板顶面），往下 1 mm 处 %.2f；方口离孔边 %.1f" % (
        2 * L.pivot_r + 0.4, (f & hole).volume, 100 * (f & ring).volume / ring.volume,
        (L.uf - xs - L.wire_ch_drop) - (L.pivot_r + 0.2), (L.uf - xs - L.wire_ch_drop + 1.0) - (L.pivot_r + 0.2), (-F - L.pivot_r - 0.2) - zq if False else (zq - (-F + L.pivot_r + 0.2))))
    paths = wrist_wire_paths()
    wires = [_tube(p, r) for p in paths]
    ln = sum(math.dist(a, b) for a, b in zip(paths[1][:-1], paths[1][1:]))
    print("  三根线（Ø%.1f）沿线槽走：和小臂叠 %.4f mm3，和舵机叠 %.4f mm3（线头那一小段从舵机里出来不算）；到第二个扎带位 %.0f mm（线长 %.0f）" % (
        2 * r, sum((f & x).volume for x in wires), sum((servo & _tube(p[1:], r)).volume for p in paths), ln, sc.cable_len))
    lo = min(x.bounding_box().min.Y for x in wires)
    print("  线最低到 y = %.2f；手掌底板垫圈台顶 %.2f、底板上表面 %.2f → 线比会转的东西高 %.2f" % (lo, ya - 0.3, L.y_plate1, lo - (ya - 0.3)))
    U, Fr, H = arm.frames(90.0, 90.0, 0.0)
    worst = (9.0, 0)
    for wd in range(-110, 111, 10):
        g = arm.groups((90.0, 90.0, float(wd), 30.0), False)
        hand = comp(g["H"])
        d = min((Fr * x).distance_to(hand) for x in wires)
        worst = min(worst, (d, wd))
    print("  手腕 -110 到 110 度：线离手上的件（手掌、底板、短轴、舵盘）最近 %.2f mm（在 %d 度）" % worst)
    # ---------- 夹爪舵机 / 手掌 ----------
    pm = arm.part("palm")
    gs = Pos(L.a_x, L.hs, L.y_gst) * arm.part("sc09_body")
    gp = grip_wire_paths()
    gw = [_tube(p, r) for p in gp]
    print("  夹爪舵机的线走耳朵底下的空腔 → 后壁线口：和手掌叠 %.4f mm3，和舵机叠 %.4f mm3，离手掌最近 %.2f" % (
        sum((pm & x).volume for x in gw), sum((gs & _tube(p[1:], r)).volume for p in gp), min(pm.distance_to(x) for x in gw)))
    worst = (9.0, 0, "")
    for k in range(0, 63, 4):
        for n, role, s in arm.hand_parts(float(k), False):
            if n in ("palm",):
                continue
            d = min(s.distance_to(x) for x in gw)
            worst = min(worst, (d, k, n))
    print("  夹爪 0 到 62：线离会动的件最近 %.2f mm（张开 %d 时的 %s）；线最低 z = 手掌底面 + %.2f，下面那根连杆的上表面 = 手掌底面 - %.2f" % (
        worst[0], worst[1], worst[2], min(x.bounding_box().min.Z for x in gw) - L.y_gsb, L.y_gsb - L.y_bbar1))


def grip_screws(grip):
    """夹爪舵盘的螺丝（手的设计坐标）：原装中心螺丝（头沉在舵盘顶的凹窝里，不画），两颗 M2 自攻（长 6，圆头 Ø4×1.6）穿右内连杆拧进舵盘臂上的
    孔 2、孔 4。返回 [(名字, 实体)]。"""
    L = lay
    a = arm.grip_angle(grip) * arm.D2R
    out = []
    for r in arm.LINK_HOLE_R:
        x, y = L.a_x + r * math.sin(a), L.hs + r * math.cos(a)
        w = L.y_link1 + arm.HORN_WASHER_T
        out.append(("自攻7.5+垫圈@%.2f" % r, arm.cz(2.5, L.y_link1, w, x=x, y=y) + arm.cz(2.0, w, w + 1.6, x=x, y=y)
                    + arm.cz(1.0, w - arm.HORN_SCREW_LEN, w, x=x, y=y)))
    return out


def check_grip():
    """夹爪「舵盘不剪」做法（2026-12-13）：短单臂舵盘、右内连杆、两颗螺丝在夹爪 0–62 全程离各件多远。"""
    L = lay
    d = sc.horn_top_real - sc.horn_top
    stack = L.bar_t - d + sc.horn_plate_t
    below = sc.horn_top_real - sc.horn_plate_t
    sl, wt = arm.HORN_SCREW_LEN, arm.HORN_WASHER_T
    print("  原装自攻 %.1f + 打印垫圈 %.1f：夹爪尖离舵机顶 %.2f（不垫 %.2f）；手腕（上片 %.1f - 沉 0.8 + 臂）尖离舵机顶 %.2f（不垫 %.2f）" % (
        sl, wt, below - (sl - wt - stack), below - (sl - stack), L.arm_t, below - (sl - wt - (L.arm_t - 0.8 + sc.horn_plate_t)),
        below - (sl - (L.arm_t - 0.8 + sc.horn_plate_t))))
    print("== 夹爪舵盘（短单臂不剪，臂长包络 %.0f）和右内连杆 ==" % sc.horn_len)
    print("  舵盘臂顶比连杆层基准高 %.2f（估）；连杆底面让位槽深 %.2f；连杆在孔处厚 %.2f + 臂 %.2f = %.2f → 6 mm 自攻尖出臂底 %.2f，离舵机顶 %.2f；"
          "M2×8 的话离舵机顶 %.2f" % (d, d, L.bar_t - d, sc.horn_plate_t, stack, 6 - stack,
                                   sc.horn_top_real - sc.horn_plate_t - (6 - stack), sc.horn_top_real - sc.horn_plate_t - (8 - stack)))
    print("  连杆孔：孔 2（%.2f）圆孔 Ø%.1f，孔 4（%.2f）腰形孔 ±%.1f；中心通孔 Ø%.1f（原装螺丝头 %.1f）" % (
        arm.LINK_HOLE_R[0], arm.tol.m2_clear, arm.LINK_HOLE_R[1], arm.LINK_SLOT_EXTRA, arm.LINK_CENTER_D, sc.hub_screw_head_d))
    worst = {}
    pm = arm.part("palm")
    for k in range(0, 63, 2):
        P = {n: s for n, r, s in arm.hand_parts(float(k), True)}
        hn = P["grip_horn"]
        pairs = {"舵盘-手掌": (hn, pm), "舵盘-外连杆框右": (hn, P["link_b_r"]), "舵盘-左内连杆": (hn, P["link_a_l"]),
                 "舵盘-夹板右": (hn, P["jaw_r"]), "舵盘-舵机壳(去掉花键)": (hn, P["ph_servo_grip"] - arm.cz(4.0, L.y_gst - 0.01, L.y_gst + 10, x=L.a_x, y=L.hs)),
                 "右内连杆-手掌": (P["link_a_r"], pm), "右内连杆-外连杆框右": (P["link_a_r"], P["link_b_r"])}
        for n, sc_ in grip_screws(float(k)):
            pairs[n + "-手掌"] = (sc_, pm)
            pairs[n + "-外连杆框右"] = (sc_, P["link_b_r"])
        for n, (a_, b_) in pairs.items():
            dd = a_.distance_to(b_)
            if n not in worst or dd < worst[n][0]:
                worst[n] = (dd, k)
    for n, (dd, k) in worst.items():
        print("  %-22s 最近 %.2f（张开 %d）" % (n, dd, k))
    # 手掌切口离销孔的壁：在护板和顶板两层各取一片，看销孔周围 r+3 一圈里实体占多少
    for nm, (x, y) in (("右 B 销", (L.a_x + L.ab[0], L.hs + L.ab[1])), ("左 A 销", (-L.a_x, L.hs))):
        for lay_nm, z0, z1 in (("护板", L.y_guard0 + 0.2, L.y_guard1 - 0.2), ("顶板", L.y_deck - 2.0, L.y_deck - 1.0)):
            ring = arm.cz(arm.tol.pin_tight / 2 + 2.0, z0, z1, x=x, y=y) - arm.cz(arm.tol.pin_tight / 2 + 0.01, z0 - 1, z1 + 1, x=x, y=y)
            print("  %s 孔外 2 mm 一圈（%s）实体占 %.0f%%" % (nm, lay_nm, 100 * (ring & pm).volume / ring.volume))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("parts", "all"):
        check_parts()
    if what in ("fit", "all"):
        check_fit()
    if what in ("plugs", "all"):
        check_plugs()
    if what in ("poses", "all"):
        check_poses()
    if what in ("sweep", "all"):
        check_sweep()
    if what in ("reach", "all"):
        check_reach()
    if what in ("torque", "all"):
        check_torque()
    if what in ("wire", "all"):
        check_wire()
    if what in ("scwire", "all"):
        check_scwire()
    if what in ("grip", "all"):
        check_grip()
