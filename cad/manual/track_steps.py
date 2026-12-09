"""第一册（履带小样）的分步图。零件都从 cad/stage1/track.py 里取，位置和 export.py 的 assembly() 一样。

试验架的坐标：X 沿两轮连线（驱动轮在 0，导向轮在 63），Y 是离墙方向（墙在 -7..0，+Y 是正面），Z 向上。
图里的颜色只是为了分清零件，实际这些件都是黑色的。
"""
import math

from build123d import Box, Plane, Pos, Rot, Vector

import hardware as HW
import track as T
from export import loop_points
from illus import ARROW, ARROW2, Scene

tp, rp = T.TrackParams(), T.RigParams()
P = tp.pitch
ZC = rp.axis_z + rp.base_t                      # 轮轴离桌面 47
Y0, Y1 = rp.standoff, rp.standoff + tp.wheel_w  # 轮子靠墙的面 14、朝外的面 40
YC = (Y0 + Y1) / 2
XI = rp.center                                  # 导向轮在 63
PIN_LEN = 35.0                                  # 实际买的是 Φ2×35（模型按 36 画的）
SLIDER_T = rp.standoff - 0.5 - 0.8

SCENES = {}
_PARTS = {}


def scene(name):
    def deco(fn):
        SCENES[name] = fn
        return fn
    return deco


def part(key, fn):
    if key not in _PARTS:
        _PARTS[key] = fn()
    return _PARTS[key]


def link(grade=0):
    return part(("link", grade), lambda: T.link(tp, grade))


def link_between(p, q, normal, grade=0):
    """把一节链节摆在两根销之间：p 是后端销的位置，q 是前端销，normal 是导向齿朝哪边。"""
    d = Vector(*q) - Vector(*p)
    pl = Plane(origin=tuple(p), x_dir=tuple(d.normalized()), z_dir=tuple(normal))
    return pl.location * Pos(0, 0, -tp.pin_z) * link(grade)


def steel_pin(at, axis=(0, 1, 0)):
    return HW.place(part("pin", lambda: HW.pin(2.0, PIN_LEN)), at, axis)


# ---------------- 试验架上每个件装好以后的位置 ----------------
def wheel_loc(side, x, phi=0.0):
    if side == "A":
        return Pos(x, Y0, ZC) * Rot(-90, 0, 0) * Rot(0, 0, -phi)
    return Pos(x, Y1, ZC) * Rot(90, 0, 0) * Rot(0, 0, phi)


def loop():
    return loop_points(tp.pitch_r, rp.center, 20, tp.pitch)


def drive_phi():
    wrapped = [p for p in loop() if p[0] < -5]
    return math.degrees(math.atan2(wrapped[0][1], wrapped[0][0]))


def rig_parts():
    """返回 {名字: 实体}，都在装好的位置。"""
    if "rig_all" in _PARTS:
        return _PARTS["rig_all"]
    R = {}
    R["rig"] = T.rig(tp, rp)
    R["motor"] = HW.place(HW.motor_jgb37(), (-rp.motor_off, -rp.wall_t, ZC), (0, 1, 0), (1, 0, 0))
    R["motor_screws"] = []
    for i in range(6):
        a = math.radians(30 + 60 * i)
        R["motor_screws"].append(HW.place(HW.cap_screw(3, 10), (-rp.motor_off + 15.5 * math.cos(a), 0, ZC - 15.5 * math.sin(a)), (0, 1, 0)))
    R["coupling"] = HW.place(HW.coupling(), (0, Y0, ZC), (0, 1, 0), (1, 0, 0))
    phi = drive_phi()
    R["drive_A"] = wheel_loc("A", 0, phi) * T.wheel_half(tp, "drive", "A")
    R["drive_B"] = wheel_loc("B", 0, phi) * T.wheel_half(tp, "drive", "B")
    R["drive_screws"] = []
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        p = (wheel_loc("B", 0, phi) * Pos(tp.flange_pcd / 2 * math.cos(a), tp.flange_pcd / 2 * math.sin(a), 3.2)).position
        R["drive_screws"].append(HW.place(HW.cap_screw(3, 30), tuple(p), (0, 1, 0)))
    R["idler_A"] = wheel_loc("A", XI) * T.wheel_half(tp, "idler", "A")
    R["idler_B"] = wheel_loc("B", XI) * T.wheel_half(tp, "idler", "B")
    R["bearing_A"] = HW.place(HW.bearing(), (XI, Y0, ZC), (0, 1, 0))
    R["bearing_B"] = HW.place(HW.bearing(), (XI, Y1, ZC), (0, -1, 0))
    R["spacer"] = HW.place(T.bearing_spacer(tp), (XI, Y0 + tp.brg_w, ZC), (0, 1, 0))
    R["idler_screws"], R["idler_nuts"] = [], []
    for i in range(3):
        a = i * 2 * math.pi / 3
        p = (wheel_loc("B", XI) * Pos(11.5 * math.cos(a), 11.5 * math.sin(a), 3.4)).position
        R["idler_screws"].append(HW.place(HW.cap_screw(3, 20), tuple(p), (0, 1, 0)))
        R["idler_nuts"].append(wheel_loc("A", XI) * Pos(11.5 * math.cos(a), 11.5 * math.sin(a), 2.6) * HW.nut(3))
    R["slider"] = Pos(XI, 0, ZC) * Rot(90, 0, 0) * Pos(0, 0, -SLIDER_T) * T.slider(tp, rp)
    R["slider_nut"] = HW.place(HW.nut(3), (XI + 14.3 - 1.2, 3.5, ZC), (1, 0, 0), (0, 1, 0))
    R["axle"] = HW.place(HW.cap_screw(4, 55), (XI, Y1, ZC), (0, 1, 0))
    R["washer_small"] = HW.place(HW.washer(4.3, 7.0), (XI, SLIDER_T + 0.2, ZC), (0, 1, 0))
    R["washer_big"] = HW.place(HW.washer(4.3, 9.0), (XI, -rp.wall_t, ZC), (0, -1, 0))
    R["axle_nut"] = HW.place(HW.nyloc_nut(4), (XI, -rp.wall_t - 0.8, ZC), (0, -1, 0))
    R["tension_screw"] = HW.place(HW.cap_screw(3, 20), (92, 3.5, ZC), (1, 0, 0))
    pts = loop()
    cx = rp.center / 2
    R["links"], R["pins"] = [], []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = Vector(cx - mid[0], 0, -mid[1]).normalized()
        d = Vector(q[0] - p[0], 0, q[1] - p[1]).normalized()
        n = (n - d * n.dot(d)).normalized()
        R["links"].append(link_between((p[0], YC, ZC + p[1]), (q[0], YC, ZC + q[1]), tuple(n)))
        R["pins"].append(steel_pin((p[0], YC, ZC + p[1])))
    R["pts"] = pts
    R["bushing"] = HW.place(T.drill_bushing(), (0, 1.6, ZC), (0, -1, 0))
    _PARTS["rig_all"] = R
    return R


COL = dict(rig="gray", motor="steel", coupling="brass", drive_A="orange", drive_B="yellow", idler_A="teal", idler_B="green",
           slider="purple", links="blue", pins="red", screws="red", bearing="steel", spacer="pink", bushing="pink")


def add_rig(sc, names, new=(), offsets=None, ghost=()):
    """把试验架上的件加进图里。names 里的都画；new 里的高亮；offsets={名字: 拆开多远}。返回 {名字: Obj 或 [Obj]}。"""
    R = rig_parts()
    offsets = offsets or {}
    out = {}
    colors = dict(rig="gray", motor="steel", motor_screws="red", coupling="brass", drive_A="orange", drive_B="yellow",
                  drive_screws="red", idler_A="teal", idler_B="green", bearing_A="steel", bearing_B="steel", spacer="pink",
                  idler_screws="red", idler_nuts="red", slider="purple", slider_nut="red", axle="red", washer_small="red",
                  washer_big="red", axle_nut="red", tension_screw="red", links="blue", pins="red", bushing="pink")
    for n in names:
        st = "new" if n in new else ("ghost" if n in ghost else "ctx")
        col = colors[n]
        if st != "new" and col == "red":
            col = "steel"
        off = offsets.get(n, (0, 0, 0))
        if isinstance(R[n], list):
            out[n] = [sc.add("%s_%d" % (n, i), s, col, st, off) for i, s in enumerate(R[n])]
        else:
            out[n] = sc.add(n, R[n], col, st, off)
    return out


# =====================================================================================
#  总览
# =====================================================================================
@scene("履带-00a-装好的样子")
def s00a():
    sc = Scene("", view=(40, 24), pad=(0.25, 0.25, 0.08, 0.05), tag="装好的样子")
    names = ["rig", "motor", "motor_screws", "coupling", "drive_A", "drive_B", "drive_screws", "idler_A", "idler_B", "bearing_B", "idler_screws",
             "slider", "axle", "tension_screw", "links", "pins"]
    o = add_rig(sc, names, new=names)
    sc.label(1, "试验架", (-25, 0, 12))
    sc.label(2, "驱动轮\n（带齿）", (-6, Y1, ZC + 6))
    sc.label(3, "电机\n（在墙背面）", (-22, -40, ZC + 12))
    sc.label(4, "履带\n20 节链节", (28, YC + 12, ZC + tp.pitch_r + 3))
    sc.label(5, "导向轮\n（光面）", (XI + 8, Y1, ZC + 6))
    sc.label(6, "张紧滑块", (XI + 14, 8, ZC + 5.5))
    sc.label(7, "调松紧的\n螺丝", (95, 3.5, ZC))
    return sc


def _layout(sc, items, gap=10.0, row_w=250.0, row_gap=14.0, color_state="new"):
    """把一堆件在桌面上排成几行。items: [(名字, 实体, 颜色)]。返回 {名字: Obj}。"""
    x, y, row_h, out = 0.0, 0.0, 0.0, {}
    for name, s, col in items:
        b = s.bounding_box()
        w, d = b.max.X - b.min.X, b.max.Y - b.min.Y
        if x + w > row_w and x > 0:
            x, y, row_h = 0.0, y - row_h - row_gap, 0.0
        out[name] = sc.add(name, Pos(x - b.min.X, y - b.max.Y, -b.min.Z) * s, col, color_state)
        x, row_h = x + w + gap, max(row_h, d)
    return out


@scene("履带-00b-打印件摆开")
def s00b():
    sc = Scene("", view=(-78, 52), pad=(0.25, 0.25, 0.08, 0.05), tag="打印件（实际都是黑色）")
    items = [("rig", T.rig(tp, rp), "gray"), ("slider", T.slider(tp, rp), "purple"),
             ("spacer", T.bearing_spacer(tp), "pink"), ("bushing", T.drill_bushing(), "pink"),
             ("drive_A", T.wheel_half(tp, "drive", "A"), "orange"), ("drive_B", T.wheel_half(tp, "drive", "B"), "yellow"),
             ("idler_A", T.wheel_half(tp, "idler", "A"), "teal"), ("idler_B", T.wheel_half(tp, "idler", "B"), "green"),
             ("sp2", T.test_sprocket(tp, 0.2), "brown"), ("sp3", T.test_sprocket(tp, 0.3), "brown"), ("sp4", T.test_sprocket(tp, 0.4), "brown")]
    for i in range(6):
        items.append(("link%d" % i, link(0), "blue"))
    o = _layout(sc, items, row_w=215.0)
    sc.label(1, "试验架\n（盘 4）", o["rig"])
    sc.label(2, "张紧滑块\n（盘 4）", o["slider"])
    sc.label(3, "轴承隔套\n（盘 4，用 1 备 1）", o["spacer"])
    sc.label(4, "电钻代测轴套\n（盘 4）", o["bushing"])
    sc.label(5, "驱动轮 A 半、B 半\n（盘 6）", o["drive_A"])
    sc.label(6, "导向轮 A 半、B 半\n（盘 6）", o["idler_B"])
    sc.label(7, "试装驱动轮 3 个\n（盘 1，薄的）", o["sp2"])
    sc.label(8, "链节\n盘 1 有 12 节\n盘 5 有 18 节", o["link5"])
    return sc


@scene("履带-00c-买来的件摆开")
def s00c():
    sc = Scene("", view=(-78, 52), pad=(0.27, 0.27, 0.08, 0.05), tag="买来的件")
    up = Rot(0, 0, 0)
    lay = lambda s: Rot(0, 90, 0) * s                     # noqa: E731  螺丝放倒
    items = [("motor", Rot(-90, 0, 0) * HW.motor_jgb37(), "steel"), ("coupling", Rot(180, 0, 0) * HW.coupling(), "brass"),
             ("brg1", HW.bearing(), "steel"), ("brg2", HW.bearing(), "steel"),
             ("m4", lay(HW.cap_screw(4, 55)), "red"), ("nyloc", HW.nyloc_nut(4), "red"), ("w7", HW.washer(4.3, 7), "red"), ("w9", HW.washer(4.3, 9), "red")]
    items += [("m3x30_%d" % i, lay(HW.cap_screw(3, 30)), "orange") for i in range(4)]
    items += [("m3x20_%d" % i, lay(HW.cap_screw(3, 20)), "green") for i in range(4)]
    items += [("m3x10_%d" % i, lay(HW.cap_screw(3, 10)), "purple") for i in range(6)]
    items += [("nut_%d" % i, HW.nut(3), "teal") for i in range(4)]
    items += [("pin_%d" % i, Rot(90, 0, 0) * HW.pin(2, PIN_LEN), "blue") for i in range(5)]
    o = _layout(sc, items, gap=7.0, row_w=175.0, row_gap=10.0)
    sc.label(1, "履带电机\nJGB37-520", o["motor"])
    sc.label(2, "法兰联轴器\n内孔 6", o["coupling"])
    sc.label(3, "624 轴承 ×2", o["brg2"])
    sc.label(4, "M4×55 长螺丝 ×1", o["m4"])
    sc.label(5, "M4 防松螺母 ×1\nM4 垫片 小 ×1、大 ×1", o["w7"])
    sc.label(6, "M3×30 ×4", o["m3x30_0"])
    sc.label(7, "M3×20 ×4", o["m3x20_3"])
    sc.label(8, "M3×10 ×6", o["m3x10_0"])
    sc.label(9, "M3 螺母 ×4", o["nut_3"])
    sc.label(10, "Φ2×35 钢销\n20 根（另备几根）", o["pin_2"])
    return sc


# =====================================================================================
#  一、认零件
# =====================================================================================
@scene("履带-01-链节各部位")
def s01():
    sc = Scene("", view=(-52, 38), pad=(0.28, 0.28, 0.10, 0.10), tag="1  一节链节")
    sc.add("link", link(2), "blue", "new")
    sc.label(1, "导向齿\n（朝轮子的一面）", (P / 2, 0, tp.plate_t + 5))
    sc.label(2, "后端：2 个筒", (0, -8.5, tp.pin_z + 2))
    sc.label(3, "档位记号\n（小坑）", (P / 2, 11, tp.plate_t))
    sc.label(4, "前端：3 个筒\n外侧两个的孔是紧的", (P, 15.5, tp.pin_z + 2.5))
    sc.label(5, "着地面\n（朝下，图上看不到）", (P / 2 + 2, -19, 0.6))
    return sc


@scene("履带-02-链节三档怎么分")
def s02():
    sc = Scene("", view=(-90, 62), pad=(0.06, 0.06, 0.12, 0.30), tag="2  数小坑，分三档")
    v2 = ((2.25, 2.15), (2.3, 2.2), (2.35, 2.25))                      # 盘 1 第二轮（cad/stage1/export.py 的 LINK_V2）
    for g, x in ((1, 0.0), (2, 30.0), (3, 60.0)):
        sc.add("link%d" % g, Pos(x, 0, 0) * link(g), "blue", "new")
        sc.mark("ring", (x + P / 2, 11, tp.plate_t), r=44 + 6 * g)
        sc.note("%d 个坑\n松 %.2f 紧 %.2f" % ((g,) + v2[g - 1]), (x + P / 2, -19, 0), dy=120, size=40)
    return sc


@scene("履带-03-试装驱动轮三档")
def s03():
    sc = Scene("", view=(-90, 58), pad=(0.05, 0.05, 0.12, 0.26), tag="3  三个薄轮子，看顶面刻的数")
    for i, c in enumerate((0.2, 0.3, 0.4)):
        x = i * 68.0
        sc.add("sp%d" % i, Pos(x, 0, 0) * part(("sprocket", c), lambda c=c: T.test_sprocket(tp, c)), "brown", "new")
        sc.mark("ring", (x, 10.5, 8.0), r=62)
        sc.note("刻着 %.1f\n齿窝间隙 %.1f" % (c, c), (x, -tp.tip_r, 0), dy=110, size=40)
    return sc


# =====================================================================================
#  二、试三档
# =====================================================================================
@scene("履带-04-两节插在一起穿销")
def s04():
    sc = Scene("", view=(-58, 36), pad=(0.24, 0.24, 0.10, 0.10), tag="4  插在一起，穿销")
    a = sc.add("link_a", link(2), "blue", "new")
    b = sc.add("link_b", Pos(P, 0, 0) * link(2), "teal", "new", offset=(13, 0, 0))
    pn = sc.add("pin", steel_pin((P, 0, tp.pin_z)), "red", "new", offset=(0, -52, 0))
    sc.arrow((P + 13 + P + 3, -6, 12), (P + P + 5, -6, 12), label="1")
    sc.arrow((P, -19 - 30, tp.pin_z), (P, -19 - 5, tp.pin_z), label="2")
    sc.label(1, "链节\n（前端 3 个筒）", (4, -12, tp.plate_t))
    sc.label(2, "下一节\n（后端 2 个筒）", (P + 13 + 8, 12, tp.plate_t))
    sc.label(3, "Φ2×35 钢销", (P, -52 - 10, tp.pin_z))
    return sc


@scene("履带-05-销顶到两头都缩进去")
def s05():
    sc = Scene("", view=(-90, 62), pad=(0.24, 0.24, 0.10, 0.10), tag="5  销要顶到两头都缩进去（图上把上半边切掉了）")
    cut = Pos(P, 0, tp.pin_z + 20) * Box(4 * P, 60, 40)              # 从销的中线往上切掉，露出销
    sc.add("link_a", link(2) - cut, "blue", "ctx")
    sc.add("link_b", Pos(P, 0, 0) * link(2) - cut, "teal", "ctx")
    sc.add("pin", steel_pin((P, 0, tp.pin_z)), "red", "new")
    sc.add("pusher", steel_pin((P, -PIN_LEN - 4, tp.pin_z)), "steel", "new", fit=False)
    sc.fit_pts.append((P, -19 - 20, 0))
    sc.arrow((P + 4, -19 - 17, tp.pin_z), (P + 4, -19 - 3, tp.pin_z), width=11)
    sc.label(1, "这头缩进去\n约 1.5 mm", (P, 19 - 0.7, tp.pin_z))
    sc.label(2, "这头也缩进去\n约 1.5 mm", (P, -19 + 0.7, tp.pin_z))
    sc.label(3, "拿另一根销\n从侧面顶", (P, -19 - 12, tp.pin_z))
    sc.label(4, "外侧这两个筒\n孔是紧的，卡住销", (P - 1.5, 16, tp.pin_z))
    return sc


def _hang_chain(sc, x0, angle, tag, grade=2):
    """一串 4 节：第一节平着（导向齿朝下），后面三节绕第一个铰链垂下 angle 度。"""
    a = math.radians(angle)
    p = [(x0, 0, 0), (x0 + P, 0, 0)]
    dx, dz = math.cos(a), -math.sin(a)
    for i in range(3):
        p.append((p[-1][0] + P * dx, 0, p[-1][2] + P * dz))
    objs = [sc.add("%s_0" % tag, link_between(p[0], p[1], (0, 0, -1), grade), "teal", "new")]
    n = (-math.sin(a), 0, -math.cos(a))
    for i in range(1, 4):
        objs.append(sc.add("%s_%d" % (tag, i), link_between(p[i], p[i + 1], n, grade), "blue", "new"))
    for i in range(1, 4):
        sc.add("%s_pin%d" % (tag, i), steel_pin(p[i]), "red", "ctx")
    return p


@scene("履带-06-提起一头看能不能垂下来")
def s06():
    sc = Scene("", view=(-74, 10), pad=(0.07, 0.07, 0.16, 0.16), tag="6  捏住一节，看后面的能不能自己垂下来")
    p = _hang_chain(sc, 0.0, 90.0, "ok")
    q = _hang_chain(sc, 62.0, 38.0, "no")
    sc.mark("ok", (p[4][0], -19, p[4][2]), dx=10, dy=70)
    sc.mark("no", (q[4][0], -19, q[4][2]), dx=10, dy=70)
    sc.note("捏住这一节\n（导向齿朝下）", (p[0][0] + 4, 0, 6), dy=-78, size=34)
    sc.note("垂到 90°：够松", (p[3][0], -19, p[3][2]), dx=210, dy=30, size=34)
    sc.note("卡在半路不往下掉：太紧", (q[2][0], -19, q[2][2]), dx=150, dy=-130, size=34)
    sc.arrow((p[1][0] + 16, -19, -1), (p[1][0] + 5, -19, -14), curve=-0.32, width=10)
    return sc


@scene("履带-07-量四根销的距离")
def s07():
    sc = Scene("", view=(-90, 34), pad=(0.07, 0.07, 0.16, 0.26), tag="7  拉直，量第 1 根销到第 4 根销")
    for i in range(4):
        sc.add("link%d" % i, Pos(i * P, 0, 0) * link(2), "blue" if i % 2 else "teal", "new")
    for i in range(1, 5):
        sc.add("pin%d" % i, steel_pin((i * P, 0, tp.pin_z)), "red", "new")
        sc.mark("ring", (i * P, -19, tp.pin_z), r=20)
    sc.line((P, -19, tp.pin_z), (P, -19, tp.pin_z), px0=(0, 24), px1=(0, 150))
    sc.line((4 * P, -19, tp.pin_z), (4 * P, -19, tp.pin_z), px0=(0, 24), px1=(0, 150))
    sc.arrow((P, -19, tp.pin_z), (4 * P, -19, tp.pin_z), double=True, px=(0, 125), width=8, color=ARROW)
    sc.note("应该是 42.0 mm（差 0.1 以内）", (2.5 * P, -19, tp.pin_z), dy=205, size=40, color=ARROW)
    sc.note("第 4 根销插在最前面空着的筒里", (4 * P, 19, tp.pin_z + 3), dx=-270, dy=-105, size=32)
    return sc


def _wrap_points(n, start_deg=200.0):
    """试装驱动轮齿窝里的销位：从 start_deg 开始逆时针数 n 个。"""
    pts = []
    for k in range(n):
        a = math.radians(start_deg) - k * 2 * math.pi / tp.teeth
        pts.append((tp.pitch_r * math.cos(a), tp.pitch_r * math.sin(a)))
    return pts


START = 7 * 360.0 / tp.teeth       # 齿窝在 360/11 的整数倍上
SPROCKET_Z = 8.25 - 4.0          # 薄轮子（厚 8）卡在导向齿一侧：轮子中面对着链节的 y = 8.25（后端那个筒的正中）


@scene("履带-08-绕在试装驱动轮上")
def s08():
    sc = Scene("", view=(-58, 42), pad=(0.25, 0.25, 0.08, 0.06), tag="8  绕在薄轮子上，一节一节压进去再抬起来")
    c = 0.3
    sc.add("sprocket", part(("sprocket", c), lambda: T.test_sprocket(tp, c)), "brown", "new")
    pts = _wrap_points(5, START)
    zc = 4.0 - 8.25                                  # 链节中线的高度：薄轮子卡在导向齿的一侧
    ps = [(x, y, zc) for x, y in pts]
    seat = ps[4]
    # 最后一节抬起来：沿前一节的方向直着出去
    d = Vector(ps[3][0] - ps[2][0], ps[3][1] - ps[2][1], 0).normalized()
    ps[4] = (ps[3][0] + d.X * P, ps[3][1] + d.Y * P, zc)
    for i in range(4):
        mid = ((ps[i][0] + ps[i + 1][0]) / 2, (ps[i][1] + ps[i + 1][1]) / 2)
        n = Vector(-mid[0], -mid[1], 0).normalized()
        dd = (Vector(*ps[i + 1]) - Vector(*ps[i])).normalized()
        n = (n - dd * n.dot(dd)).normalized()
        sc.add("link%d" % i, link_between(ps[i], ps[i + 1], tuple(n), 2), "blue" if i % 2 else "teal", "new")
    for i in range(1, 4):
        sc.add("pin%d" % i, steel_pin(ps[i], (0, 0, 1)), "red", "ctx")
    tip = ps[4]
    out = Vector(tip[0], tip[1], 0).normalized()
    sc.arrow((tip[0] + out.X * 16, tip[1] + out.Y * 16, 19 + zc), (seat[0] + out.X * 7, seat[1] + out.Y * 7, 19 + zc), curve=0.25, width=11)
    sc.label(1, "试装驱动轮\n卡在导向齿的一侧", (6, -12, 8))
    sc.label(2, "一串 4 节\n（同一档）", ((ps[1][0] + ps[2][0]) / 2 - 2, (ps[1][1] + ps[2][1]) / 2 - 2, zc + 19))
    sc.label(3, "这一节：压进齿窝\n再抬起来，来回几次", (tip[0], tip[1], zc + 19))
    sc.label(4, "导向齿在轮子下面\n（不压在轮子上）", ((ps[0][0] + ps[1][0]) / 2 * 0.86, (ps[0][1] + ps[1][1]) / 2 * 0.86, zc))
    return sc


# =====================================================================================
#  三、连成一条
# =====================================================================================
@scene("履带-09-二十节连成一条")
def s09():
    sc = Scene("", view=(-72, 46), pad=(0.04, 0.04, 0.22, 0.22), tag="9  20 节连成一条，方向都一样")
    for i in range(20):
        sc.add("link%d" % i, Pos(i * P, 0, 0) * link(0), "teal" if i < 4 else "blue", "new")
    for i in range(1, 20):
        sc.add("pin%d" % i, steel_pin((i * P, 0, tp.pin_z)), "red", "ctx")
    sc.note("盘 1 选中那一档的 4 节", (2 * P, -19, 0), dx=120, dy=130, size=36)
    sc.note("盘 5 新打的 16 节", (12 * P, -19, 0), dy=150, size=36)
    sc.note("导向齿都朝同一面；每节都是“3 个筒”那头朝同一个方向", (10 * P, 19, 10), dy=-150, size=36)
    return sc


# =====================================================================================
#  四、轮子
# =====================================================================================
def _half(kind, side, flip, x, y):
    s = part(("half", kind, side), lambda: T.wheel_half(tp, kind, side))
    if flip:
        return Pos(x, y, 13.0 + (1.8 if side == "A" else 0)) * Rot(180, 0, 0) * s
    return Pos(x, y, 0) * s


@scene("履带-10-认四个半轮")
def s10():
    sc = Scene("", view=(-90, 50), pad=(0.04, 0.04, 0.17, 0.10), tag="10  四个半轮怎么分")
    cols = [("drive", "A", "orange", "驱动轮 A 半\n（靠电机）"), ("drive", "B", "yellow", "驱动轮 B 半\n（外侧）"),
            ("idler", "A", "teal", "导向轮 A 半"), ("idler", "B", "green", "导向轮 B 半")]
    feats = ["合面：2 个小凸台\n中间是圆孔", "合面：2 个小坑\n外面：六角孔、4 个沉孔", "外面：轴承座\n3 个六角螺母窝", "外面：轴承座\n3 个圆沉孔"]
    for i, (kind, side, col, name) in enumerate(cols):
        x = i * 62.0
        sc.add("top%d" % i, _half(kind, side, False, x, 34), col, "new")
        sc.add("bot%d" % i, _half(kind, side, True, x, -34), col, "new")
        sc.note(name, (x, 34 + 26, 13), dy=-92, size=34)
        sc.note(feats[i], (x, -34 - 26, 0), dy=92, size=29)
    sc.note("上排：合面朝上（两半合在一起的那一面）　　下排：翻过来，外面朝上", (93, 0, 6), dy=0, size=30, box=False)
    return sc


@scene("履带-11-导向轮压轴承")
def s11():
    sc = Scene("", view=(-80, 40), pad=(0.25, 0.25, 0.10, 0.08), tag="11  轴承按进导向轮两半的外面")
    for i, (side, col) in enumerate((("A", "teal"), ("B", "green"))):
        x = i * 52.0
        sc.add("half%s" % side, _half("idler", side, True, x, 0), col, "ctx")
        zt = 13.0 + (1.8 if side == "A" else 0)
        b = sc.add("brg%s" % side, Pos(x, 0, zt - 5.0) * HW.bearing(), "steel", "new", offset=(0, 0, 26))
        sc.move_arrow(b, frac=(0.80, 0.18), shift=(0, -10, 0))
    sc.label(1, "导向轮 A 半\n（外面朝上）", (-14, -8, 12))
    sc.label(2, "导向轮 B 半\n（外面朝上）", (52 + 14, -8, 11))
    sc.label(3, "624 轴承 ×2", (52 + 5, 0, 13 + 26))
    return sc


@scene("履带-12-导向轮两半合起来")
def s12():
    sc = Scene("", view=(-14, 24), pad=(0.07, 0.07, 0.30, 0.24), tag="12  导向轮：隔套放中间，两半合起来，3 颗螺丝拉紧")
    o = add_rig(sc, ["idler_A", "bearing_A", "idler_B", "bearing_B"], new=["idler_A", "idler_B"],
                offsets=dict(idler_B=(0, 44, 0), bearing_B=(0, 44, 0)))
    add_rig(sc, ["spacer"], new=["spacer"], offsets=dict(spacer=(0, 12, 0)))
    add_rig(sc, ["idler_screws"], new=["idler_screws"], offsets=dict(idler_screws=(0, 84, 0)))
    add_rig(sc, ["idler_nuts"], new=["idler_nuts"], offsets=dict(idler_nuts=(0, -30, 0)))
    z = ZC
    sc.arrow((XI, Y1 + 84 - 22, z + 26), (XI, Y1 + 44 + 6, z + 26), width=11)
    sc.arrow((XI, Y1 + 44 - 15, z + 26), (XI, Y1 + 6, z + 26), width=11)
    sc.arrow((XI, Y0 - 30 + 6, z + 26), (XI, Y0 - 5, z + 26), width=11)
    sc.note("① M3×20 ×3", (XI, Y1 + 84 - 10, z), dy=175, size=34)
    sc.note("② 导向轮 B 半\n（轴承已按好）", (XI, Y1 + 44 - 6, z), dy=245, size=34)
    sc.note("③ 轴承隔套", (XI, Y0 + 5 + 12 + 8, z), dy=-170, size=34)
    sc.note("④ 导向轮 A 半\n（轴承已按好）", (XI, Y0 + 5, z), dy=245, size=34)
    sc.note("⑤ M3 螺母 ×3\n塞进六角窝", (XI, Y0 - 30, z), dy=215, size=34)
    return sc


# =====================================================================================
#  五、试验架
#  注意画面的左右：轮子在墙的正面，人站在正面看，驱动轮（X=0）在右手边，导向轮和调松紧的螺丝在左手边。
# =====================================================================================
DRIVE_SIDE = (150, 24)        # 从驱动轮那一头斜着看正面
IDLER_SIDE = (30, 26)         # 从导向轮那一头斜着看正面
RIG_PAD = (0.25, 0.25, 0.08, 0.05)
BASE1 = ["rig", "motor", "motor_screws", "coupling", "drive_A", "drive_B", "drive_screws"]


@scene("履带-13-电机装到墙背面")
def s13():
    sc = Scene("", view=(155, 30), pad=RIG_PAD, tag="13  电机贴在墙背面，6 颗螺丝从正面拧")
    o = add_rig(sc, ["rig", "motor", "motor_screws"], new=["motor", "motor_screws"],
                offsets=dict(motor=(0, -46, 0), motor_screws=(0, 34, 0)))
    z = ZC + 26
    sc.arrow((-rp.motor_off, -rp.wall_t - 40, z), (-rp.motor_off, -rp.wall_t - 4, z), width=13, label="1")
    sc.arrow((-rp.motor_off, 36, z), (-rp.motor_off, 5, z), width=13, label="2")
    sc.label(1, "试验架的墙\n这一面是正面", (60, 0, 20))
    sc.label(2, "电机\n出轴穿过大孔", (-rp.motor_off, -rp.wall_t - 46 - 30, ZC + 14))
    sc.label(3, "M3×10 ×6\n从正面拧进电机", o["motor_screws"][4])
    sc.label(4, "大孔", (0, 0, ZC))
    return sc


@scene("履带-14-联轴器套到电机轴上")
def s14():
    sc = Scene("", view=DRIVE_SIDE, pad=RIG_PAD, tag="14  联轴器套到电机轴上，法兰朝外")
    o = add_rig(sc, ["rig", "motor", "motor_screws", "coupling"], new=["coupling"], offsets=dict(coupling=(0, 36, 0)))
    sc.arrow((0, Y0 + 36 - 16, ZC + 19), (0, Y0 + 2, ZC + 19), width=13)
    sc.label(1, "联轴器\n法兰（大圆盘）朝外", (5, Y0 + 36, ZC + 8))
    sc.label(2, "电机轴\n有一个平面", (0, 9, ZC + 2))
    sc.label(3, "顶丝在这一段上\n先不拧紧", (0, Y0 + 36 - 8.5, ZC + 6))
    return sc


@scene("履带-15-驱动轮两半装到联轴器上")
def s15():
    sc = Scene("", view=(152, 22), pad=RIG_PAD, tag="15  驱动轮：A 半贴法兰，B 半扣上，4 颗长螺丝")
    o = add_rig(sc, BASE1, new=["drive_A", "drive_B", "drive_screws"],
                offsets=dict(drive_A=(0, 30, 0), drive_B=(0, 66, 0), drive_screws=(0, 122, 0)))
    z = ZC + tp.tip_r + 9
    sc.arrow((0, Y0 + 30 - 3, z), (0, Y0 + 3, z), width=12, label="1")
    sc.arrow((0, Y1 + 66 - 16, z), (0, Y1 + 30 - 10, z), width=12, label="2")
    sc.arrow((0, Y1 + 122 - 26, z), (0, Y1 + 66 + 4, z), width=12, label="3")
    sc.label(1, "驱动轮 A 半\n2 个小凸台朝外", (-4, Y0 + 30 + 13, ZC - 12))
    sc.label(2, "驱动轮 B 半\n六角孔朝外", (-6, Y1 + 66, ZC - 14))
    sc.label(3, "M3×30 ×4", o["drive_screws"][0])
    sc.label(4, "联轴器的法兰", (4, Y0 - 1, ZC + 9))
    return sc


@scene("履带-15b-电机没到时用电钻代测")
def s15b():
    sc = Scene("", view=(152, 22), pad=RIG_PAD, tag="备选  电机没到：轴套塞进大孔，插六角批头杆")
    add_rig(sc, ["rig"])
    add_rig(sc, ["bushing"], new=["bushing"], offsets=dict(bushing=(0, 32, 0)))
    sc.add("rod", HW.place(HW.hex_rod(length=80), (0, -6, ZC), (0, 1, 0)), "red", "new", offset=(0, 70, 0))
    sc.arrow((0, 32 - 6, ZC + 16), (0, 4, ZC + 16), width=12, label="1")
    sc.arrow((0, 70 + 46, ZC + 16), (0, 70 + 6, ZC + 16), width=12, label="2")
    sc.label(1, "电钻代测轴套\n（盘 4）", (5, 30, ZC + 5))
    sc.label(2, "六角批头杆\n6.35 mm", (2, 70 + 50, ZC))
    sc.label(3, "墙上的大孔", (-6, 0, ZC + 2))
    return sc


@scene("履带-16-滑块卡进长槽")
def s16():
    sc = Scene("", view=IDLER_SIDE, pad=RIG_PAD, tag="16  螺母塞进滑块，滑块的榫卡进墙上的长槽")
    add_rig(sc, BASE1)
    o = add_rig(sc, ["slider", "slider_nut"], new=["slider", "slider_nut"], offsets=dict(slider=(0, 34, 0), slider_nut=(0, 34 + 22, 0)))
    x = XI + 13.1
    sc.arrow((x, 34 + 22 - 1, ZC + 9), (x, 34 + SLIDER_T + 1, ZC + 9), width=10, label="1")
    sc.arrow((XI - 4, 34 - 4, ZC + 15), (XI - 4, 3, ZC + 15), width=13, label="2")
    sc.label(1, "张紧滑块\n背面有一条榫", (XI - 6, 34 + SLIDER_T, ZC - 5))
    sc.label(2, "M3 螺母 ×1\n塞进滑块上的窄槽", o["slider_nut"])
    sc.label(3, "墙上的长槽", (XI - 7, 0, ZC))
    sc.label(4, "拉杆座\n（墙这一头的小耳朵）", (89, 6.5, ZC + 6))
    return sc


@scene("履带-17-导向轮穿到滑块和墙上")
def s17():
    sc = Scene("", view=(18, 36), pad=(0.25, 0.25, 0.08, 0.05), tag="17  M4 长螺丝一路穿过去，先不拧死")
    add_rig(sc, BASE1 + ["slider", "slider_nut"])
    wheel = ["idler_A", "idler_B", "bearing_B", "idler_screws"]
    new = wheel + ["axle", "washer_small", "washer_big", "axle_nut"]
    add_rig(sc, new, new=new,
            offsets=dict(idler_A=(0, 40, 0), idler_B=(0, 40, 0), bearing_B=(0, 40, 0), idler_screws=(0, 40, 0), axle=(0, 104, 0),
                         washer_small=(0, 16, 0), washer_big=(0, -18, 0), axle_nut=(0, -34, 0)))
    z = ZC + 25
    sc.arrow((XI, Y1 + 104 - 10, z), (XI, Y1 + 40 + 8, z), width=12)
    sc.arrow((XI, Y0 + 40 - 6, z), (XI, SLIDER_T + 5, z), width=12)
    sc.arrow((XI, -rp.wall_t - 40, z), (XI, -rp.wall_t - 5, z), width=12)
    sc.label(1, "M4×55 长螺丝", (XI, Y1 + 104 + 3, ZC))
    sc.label(2, "导向轮", (XI, YC + 40, ZC - 14))
    sc.label(3, "小垫片（外径 7）", (XI, SLIDER_T + 16.5, ZC + 2))
    sc.label(4, "滑块", (XI + 12, 9, ZC + 7))
    sc.label(5, "墙", (XI + 20, -3.5, ZC + 22))
    sc.label(6, "大垫片（外径 9）", (XI, -rp.wall_t - 18.5, ZC + 3))
    sc.label(7, "M4 防松螺母", (XI, -rp.wall_t - 34 - 3, ZC + 2))
    return sc


@scene("履带-18-装调松紧的螺丝")
def s18():
    sc = Scene("", view=(34, 26), pad=RIG_PAD, tag="18  调松紧的螺丝：穿过小耳朵，拧进滑块里的螺母")
    add_rig(sc, BASE1 + ["slider", "slider_nut"])
    add_rig(sc, ["idler_A", "idler_B", "bearing_B", "idler_screws", "axle"], ghost=["idler_A", "idler_B", "bearing_B", "idler_screws", "axle"])
    o = add_rig(sc, ["tension_screw"], new=["tension_screw"], offsets=dict(tension_screw=(36, 0, 0)))
    sc.arrow((92 + 36 - 2, 3.5, ZC + 11), (96, 3.5, ZC + 11), width=12)
    sc.label(1, "M3×20 ×1", o["tension_screw"])
    sc.label(2, "拉杆座\n（墙这一头的小耳朵）", (89, 6.5, ZC + 9))
    sc.label(3, "滑块里的螺母\n（上一步塞好的）", (XI + 13.1, SLIDER_T, ZC))
    return sc


def _chain_on_rig(sc, state="new", open_at=None):
    """把 20 节履带画到架子上。open_at：这根销不画（留给本步去装）。"""
    R = rig_parts()
    for i, s in enumerate(R["links"]):
        sc.add("link_%d" % i, s, "blue", state)
    for i, s in enumerate(R["pins"]):
        if open_at is not None and i == open_at:
            continue
        sc.add("pin_%d" % i, s, "steel", "ctx")


MOUNTED = BASE1 + ["slider", "idler_A", "idler_B", "bearing_B", "idler_screws", "axle", "tension_screw"]


@scene("履带-19-履带绕上去合拢")
def s19():
    sc = Scene("", view=(32, 26), pad=RIG_PAD, tag="19  履带绕在两个轮子上，在上边合拢最后一根销")
    add_rig(sc, MOUNTED)
    R = rig_parts()
    pts = R["pts"]
    k = min(range(len(pts)), key=lambda i: abs(pts[i][0] - 28) + (0 if pts[i][1] > 0 else 1000))     # 上边中间那根销
    _chain_on_rig(sc, "new", open_at=k)
    px, pz = pts[k][0], ZC + pts[k][1]
    sc.add("last_pin", steel_pin((px, YC, pz)), "red", "new", offset=(0, 52, 0))
    sc.arrow((px, Y1 + 30, pz), (px, Y1 + 3, pz), width=10)
    sc.mark("ring", (px, Y1, pz), r=24)
    sc.label(1, "最后一根\nΦ2×35 钢销\n穿进红圈里的孔", (px, YC + 52 + 12, pz))
    sc.label(2, "履带 20 节\n导向齿朝里", (pts[k][0] - 26, YC - 10, ZC + tp.pitch_r + 3))
    sc.label(3, "导向齿要落在\n轮子中间的槽里", (XI + tp.pitch_r + 2, YC, ZC - 6))
    return sc


@scene("履带-19b-套不上时先放导向轮再穿轴")
def s19b():
    sc = Scene("", view=(32, 26), pad=RIG_PAD, tag="备选  整圈已经合好：导向轮先放进圈里，再穿长螺丝")
    add_rig(sc, BASE1 + ["slider", "tension_screw", "washer_small"])
    _chain_on_rig(sc, "ctx")
    add_rig(sc, ["idler_A", "idler_B", "bearing_B", "idler_screws"], new=["idler_A", "idler_B"])
    add_rig(sc, ["axle"], new=["axle"], offsets=dict(axle=(0, 66, 0)))
    sc.arrow((XI, Y1 + 66 - 6, ZC + 11), (XI, Y1 + 8, ZC + 11), width=12)
    sc.label(1, "导向轮\n先放进履带圈里", (XI + 5, Y1, ZC - 10))
    sc.label(2, "M4×55\n最后再穿", (XI, Y1 + 66 + 4, ZC))
    return sc


FULL = MOUNTED + ["washer_big", "axle_nut"]


@scene("履带-20-调松紧")
def s20():
    sc = Scene("", view=(16, 30), pad=(0.25, 0.25, 0.14, 0.05), tag="20  调松紧，再拧紧 M4 螺母")
    add_rig(sc, FULL, new=["tension_screw", "axle_nut"])
    _chain_on_rig(sc, "ctx")
    top = ZC + tp.pitch_r + 3
    sc.arrow((XI / 2, YC, top + 36), (XI / 2, YC, top + 6), width=13, color=ARROW)
    sc.note("上边中间用手指按\n能按下 3 到 5 mm", (XI / 2, YC, top + 36), dy=-64, size=34, color=ARROW)
    sc.label(1, "拧这颗 M3\n调松紧", (95, 3.5, ZC))
    sc.label(2, "墙顶的刻度\n每格 2 mm", (XI, -3.5, ZC + 22))
    sc.label(3, "调好以后拧紧\n墙背面的 M4 防松螺母", (XI, -rp.wall_t - 4, ZC + 3))
    return sc


@scene("履带-21-装完核对-正面")
def s21():
    sc = Scene("", view=(40, 24), pad=(0.26, 0.26, 0.08, 0.05), tag="装完应该是这样")
    add_rig(sc, FULL, new=FULL)
    _chain_on_rig(sc, "new")
    sc.label(1, "销两头都缩在\n链节里面", (28, Y1 - 1, ZC + tp.pitch_r))
    sc.label(2, "驱动轮的齿\n托着铰链筒", (-tp.pitch_r + 3, Y1, ZC - 6))
    sc.label(3, "上边按下\n3 到 5 mm", (XI / 2 - 8, YC, ZC + tp.pitch_r + 3))
    sc.label(4, "导向齿在\n两个轮子的槽里", (XI + tp.pitch_r + 2, YC, ZC + 6))
    sc.label(5, "M4 螺丝头\n不蹭轴承", (XI, Y1 + 4, ZC))
    sc.label(6, "调松紧的螺丝", (95, 3.5, ZC))
    return sc


@scene("履带-22-装完核对-侧面")
def s22():
    sc = Scene("", view=(90, 2), pad=(0.10, 0.10, 0.20, 0.16), tag="装完应该是这样（正对着看）")
    add_rig(sc, FULL, new=FULL)
    _chain_on_rig(sc, "new")
    top = ZC + tp.pitch_r
    sc.note("上下两段都是直的，不往下塌", (XI / 2, Y1, top + 4), dy=-110, size=36)
    sc.note("驱动轮", (0, Y1, ZC), dy=-78, size=34)
    sc.note("导向轮", (XI, Y1, ZC), dy=-78, size=34)
    sc.note("两轮中心距约 63 mm", (XI / 2, Y1, ZC - tp.pitch_r - 4), dy=74, size=34)
    return sc
