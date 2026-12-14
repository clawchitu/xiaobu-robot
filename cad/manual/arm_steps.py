"""第二册（右手臂、肩膀、桌面支架）的分步图。步骤编号和 models/stage1/README.md 6.5 节的 28 步一一对应。
零件和螺丝的位置都从 arm_parts.py（也就是 cad/stage1/arm.py）里来。
图里的颜色只是为了分清零件：实际大件是深灰，三个盖是橙色，连杆、底板、支架是黑色。
"""
import math

from build123d import Box, Cylinder, Pos, Rot

import arm as A
import arm_parts as AP
import hardware as HW
from illus import ARROW, ARROW2, Scene, add_parts, tube

L, sts, sc9, ap, tol, bk = A.lay, A.sts, A.sc, A.ap, A.tol, A.bk
C = AP.COLORS
D = AP.D
SCENES = {}
STRAIGHT = (0.0, 0.0, 0.0, 30.0)          # 大臂小臂一条直线朝下：在桌上装的时候用
LEVEL = (90.0, 90.0, 0.0, 30.0)           # 向前伸直放平
REACH = (93.0, 32.0, 0.0, 30.0)           # 够桌面
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def scene(name):
    def deco(fn):
        SCENES[name] = fn
        return fn
    return deco


def add(sc, P, names, new=(), offsets=None, ghost=(), alpha=None):
    return add_parts(sc, P, C, names if isinstance(names, (list, tuple)) else names.split(), new if isinstance(new, (list, tuple)) else new.split(),
                     offsets, ghost if isinstance(ghost, (list, tuple)) else ghost.split(), alpha)


def cable(points, color="black", r=1.3):
    return tube(points, r)


# =====================================================================================
#  总览
# =====================================================================================
ALL_A = "bracket shoulder_module shoulder_cap servo_sh mod_screws adapter"
ALL_U = "upper_arm pod elbow_cap sh_m3x30 sh_washers servo_el"
ALL_F = "forearm servo_wr wr_screws horn_wr"
ALL_H = ("palm palm_plate wrist_cap link_a_r link_a_l link_b_r link_b_l jaw_r jaw_l pad_r pad_l servo_gr horn_gr la_screws pin_al "
         "pins_b_top pins_jaw_r pins_jaw_l wr_m2x6")
ALL = " ".join((ALL_A, ALL_U, ALL_F, ALL_H))


@scene("手臂-00a-装好的样子")
def s00a():
    sc = Scene("", view=(38, 16), pad=(0.25, 0.25, 0.08, 0.05), tag="装好的样子（伸手够桌面）")
    P = AP.assemble(REACH)
    add(sc, P, ALL, new=ALL)
    U, F, H = A.frames(*REACH[:3])
    at = lambda loc, p: tuple((loc * Pos(*p)).position)       # noqa: E731
    sc.label(1, "桌面支架", (-8, 20, -90))
    sc.label(2, "肩模块\n里面是肩舵机", (0, -L.mount_dy, A.SH_ZC + L.mount_dz))
    sc.label(3, "肩盖", (6, 0, 16))
    sc.label(4, "大臂", at(U, (27, 0, -30)))
    sc.label(5, "肘舵机舱\n里面是肘舵机", at(U, (73, 5, -60)))
    sc.label(6, "小臂\n远端是手腕舵机", at(F, (19.5, 0, -30)))
    sc.label(7, "手掌\n里面是夹爪舵机", at(H, (0, 22, 16)))
    sc.label(8, "夹板 ×2\n贴硅胶垫", at(H, (22, 62, 0)))
    return sc


def _layout(sc, items, gap=10.0, row_w=250.0, row_gap=14.0):
    x, y, row_h, out = 0.0, 0.0, 0.0, {}
    for name, s, col in items:
        b = s.bounding_box()
        w, d = b.max.X - b.min.X, b.max.Y - b.min.Y
        if x + w > row_w and x > 0:
            x, y, row_h = 0.0, y - row_h - row_gap, 0.0
        out[name] = sc.add(name, Pos(x - b.min.X, y - b.max.Y, -b.min.Z) * s, col, "new")
        x, row_h = x + w + gap, max(row_h, d)
    return out


PRINT_COL = {"肩模块": "teal", "大臂": "blue", "肘舵机舱": "purple", "小臂": "green", "手掌": "yellow", "夹板-右": "orange", "夹板-左": "orange",
             "肩盖": "orange", "肘盖": "orange", "手腕盖": "orange", "内连杆-右-装舵盘": "pink", "内连杆-左": "pink", "外连杆框-右": "teal",
             "外连杆框-左": "teal", "手掌底板": "brown", "桌面支架": "gray"}


@scene("手臂-00b-打印件摆开")
def s00b():
    sc = Scene("", view=(-80, 56), pad=(0.25, 0.25, 0.07, 0.04), tag="16 个打印件（按打印时的摆法）", size=(1600, 1240))
    pr = {name: s for name, s, m, lh, face in A.printable()}
    order = ["桌面支架", "肩模块", "大臂", "肘舵机舱", "小臂", "手掌", "手掌底板", "夹板-右", "夹板-左", "外连杆框-右", "外连杆框-左",
             "内连杆-右-装舵盘", "内连杆-左", "肩盖", "肘盖", "手腕盖"]
    o = _layout(sc, [(n, pr[n], PRINT_COL[n]) for n in order], gap=12.0, row_w=265.0, row_gap=14.0)
    plate = {"桌面支架": 11, "肩模块": 7, "大臂": 7, "肘舵机舱": 7, "小臂": 7, "手掌": 8, "夹板-右": 8, "夹板-左": 8, "肩盖": 9, "肘盖": 9, "手腕盖": 9,
             "内连杆-右-装舵盘": 10, "内连杆-左": 10, "外连杆框-右": 10, "外连杆框-左": 10, "手掌底板": 10}
    short = {"内连杆-右-装舵盘": "内连杆-右（底面有槽）"}
    for i, n in enumerate(order):
        sc.label(i + 1, "%s  盘 %d" % (short.get(n, n), plate[n]), o[n])
    return sc


@scene("手臂-00c-买来的件摆开")
def s00c():
    sc = Scene("", view=(-80, 56), pad=(0.27, 0.27, 0.07, 0.04), tag="买来的件", size=(1600, 1240))
    lay = lambda s: Rot(0, 90, 0) * s                     # noqa: E731
    big = Rot(0, 0, 0) * A.part("sts_body")
    small = A.part("sc09_body")
    items = [("sts1", big, "dark"), ("sts2", big, "dark"), ("hornA", A.part("sts_horn"), "brass"), ("hornB", A.part("sts_horn"), "brass"),
             ("sc1", small, "dark"), ("sc2", small, "dark"), ("hw1", A.sc09_horn(), "white"), ("hw2", A.sc09_horn_long(), "white"),
             ("adapter", Rot(0, 90, 0) * AP.adapter_board(), "green")]
    items += [("m3x30_%d" % i, lay(HW.cap_screw(3, 30)), "orange") for i in range(4)]
    items += [("wsh_%d" % i, Cylinder(4.5, 0.8) - Cylinder(2.15, 2), "steel") for i in range(8)]
    items += [("m3x20_%d" % i, lay(HW.cap_screw(3, 20)), "green") for i in range(4)]
    items += [("m3x8_%d" % i, lay(HW.cap_screw(3, 8)), "purple") for i in range(8)]
    items += [("ins_%d" % i, Rot(180, 0, 0) * HW.insert(), "brass") for i in range(8)]
    items += [("st_%d" % i, lay(HW.pan_screw(2, 8)), "teal") for i in range(7)]
    items += [("m2x6_%d" % i, lay(HW.pan_screw(1.8, 7.5)), "pink") for i in range(3)]
    items += [("m25_%d" % i, lay(HW.cap_screw(2.5, 6)), "yellow") for i in range(4)]
    items += [("pin_%d" % i, Rot(90, 0, 0) * HW.pin(2, 12), "blue") for i in range(11)]
    items += [("pad_%d" % i, Box(32, 18, 1), "white") for i in range(2)]
    o = _layout(sc, items, gap=6.0, row_w=150.0, row_gap=9.0)
    sc.label(1, "大舵机 STS3215 ×2\n（肩、肘）", o["sts1"])
    sc.label(2, "金属主舵盘 ×2\n（舵机自带）", o["hornB"])
    sc.label(3, "小舵机 SC09 ×2\n（手腕、夹爪）", o["sc1"])
    sc.label(4, "单臂塑料舵盘 ×2\n（舵机自带，用短的）", o["hw2"])
    sc.label(5, "舵机驱动板\n（转接板）", o["adapter"])
    sc.label(6, "M3×30 ×4\nM4 垫片 ×8", o["m3x30_0"])
    sc.label(7, "M3×20 ×4", o["m3x20_3"])
    sc.label(8, "M3×8 ×8", o["m3x8_0"])
    sc.label(9, "M3 热熔铜螺母 ×8", o["ins_7"])
    sc.label(10, "M2×8 自攻 ×7", o["st_0"])
    sc.label(11, "舵盘袋原装自攻 ×3（7.5）\nM2.5×6 ×4", o["m25_3"])
    sc.label(12, "Φ2×12 钢销 ×11", o["pin_2"])
    sc.label(13, "硅胶垫 32×18 ×2", o["pad_1"])
    return sc


# =====================================================================================
#  准备：第 1、2 步
# =====================================================================================
@scene("手臂-01a-支架烫铜螺母")
def s01a():
    sc = Scene("", view=(52, 14), pad=(0.26, 0.26, 0.08, 0.05), tag="1  铜螺母：支架立板正面 4 个")
    P = AP.local("A")
    add(sc, P, "bracket", new="bracket")
    o = add(sc, P, "br_inserts", new="br_inserts", offsets=dict(br_inserts=(20, 0, 0)))
    for ob in o["br_inserts"]:
        c = ob.center(final=True)
        sc.arrow((c[0] + 17, c[1], c[2] + 6), (c[0] + 3, c[1], c[2] + 6), width=9)
    sc.label(1, "桌面支架\n立板正面", (-5, 24, -70))
    sc.label(2, "M3 热熔铜螺母 ×4\n从正面压进去", o["br_inserts"][2])
    sc.label(3, "中间的大开口\n以后穿肩模块", (-5, 0, -20))
    return sc


@scene("手臂-01b-舵机舱烫铜螺母")
def s01b():
    sc = Scene("", view=(-68, 36), up=(-1, 0, 0), pad=(0.26, 0.26, 0.10, 0.06), tag="1  铜螺母：肘舵机舱开口那一圈 4 个")
    P = AP.local("U")
    add(sc, P, "pod", new="pod")
    o = add(sc, P, "pod_inserts", new="pod_inserts", offsets=dict(pod_inserts=(-20, 0, 0)))
    for ob in o["pod_inserts"]:
        c = ob.center(final=True)
        sc.arrow((c[0] - 19, c[1] + 5, c[2]), (c[0] - 5, c[1] + 5, c[2]), width=9)
    sc.label(1, "肘舵机舱\n开口朝上放", (40, -AP.PW, -70))
    sc.label(2, "M3 热熔铜螺母 ×4\n两头各 2 个", o["pod_inserts"][1])
    sc.label(3, "两头内壁上的竖槽\n是走线的，不是孔", (U1 + 12, 0, AP.ZE - A.G - 3.0))
    return sc


@scene("手臂-02-夹板贴硅胶垫")
def s02():
    sc = Scene("", view=(68, 40), pad=(0.26, 0.26, 0.10, 0.08), tag="2  硅胶垫贴进两块夹板内侧的浅槽")
    P = AP.local("H", 62.0)
    add(sc, P, "jaw_r jaw_l", new="jaw_r jaw_l")
    o = add(sc, P, "pad_r pad_l", new="pad_r pad_l", offsets=dict(pad_r=(-17, 0, 0), pad_l=(17, 0, 0)))
    for k, sg in (("pad_r", 1), ("pad_l", -1)):
        c = o[k].center(final=True)
        sc.arrow((c[0] - sg * 13, c[1], c[2] + 16), (c[0] - sg * 2, c[1], c[2] + 16), width=10)
    sc.label(1, "夹板-右", P["jaw_r"].center() if False else (o["pad_r"].center(final=True) + (4, 10, 9)))
    sc.label(2, "夹板-左", (o["pad_l"].center(final=True) + (-4, 10, 9)))
    sc.label(3, "硅胶垫 32×18 ×2\n撕掉背胶贴进浅槽", o["pad_l"])
    return sc


# =====================================================================================
#  大臂和肘：第 3 到 8 步（大臂坐标，画面里“上”是朝外的那一面）
# =====================================================================================
EZ = -ap.upper_len
U1 = L.plate_u + L.plate_t
PORT_U = U1 + sts.t_back
PORT_Z = EZ + sts.conn_x                     # 插座中线（实测离输出轴 13.95，往肩那头）
PLUG_T = sts.plug_h - 4.0                     # 插头本体露出背面多高；再加上线弯就是实测的 12.4
WIRE_U = PORT_U + sts.plug_h - 1.5            # 线弯过去以后走的高度


def _plugs(sc, state="new", offset=(0, 0, 0), routed=False):
    """肘舵机背面的两根线。routed=True 画成顺着舵机背面分别往两头去的样子。"""
    out = []
    for sy, name, zdir in ((-1, "wire_sh", 1), (1, "wire_fa", -1)):
        y = sy * 4.5
        if routed:
            # 顺着舵机背面走到头，贴着舵机端面下来（舱扣上以后这一段在竖线槽里），到大臂板再往外
            zend = (AP.ZS if zdir > 0 else AP.ZE) + zdir * (A.G + 1.6)
            yy = y * 0.4
            pts = [(PORT_U + PLUG_T, y, PORT_Z), (WIRE_U, y, PORT_Z + zdir * 6), (WIRE_U, yy, zend), (U1 + 2.4, yy, zend),
                   (U1 + 2.4, yy, zend + zdir * 22)]
        else:
            pts = [(PORT_U + PLUG_T, y, PORT_Z), (PORT_U + 16, y, PORT_Z), (PORT_U + 26, y, PORT_Z + zdir * 14), (PORT_U + 30, y, PORT_Z + zdir * 34)]
        plug = Pos(PORT_U + PLUG_T / 2, y, PORT_Z) * Box(PLUG_T, 7.5, 5)
        out.append(sc.add(name, plug + cable(pts), "black" if sy < 0 else "brown", state, offset))
    return out


@scene("手臂-03-肘舵机装到大臂")
def s03():
    sc = Scene("", view=(-28, 16), up=X, pad=(0.25, 0.25, 0.09, 0.06), tag="3  肘舵机贴到大臂外侧，4 颗小螺丝从内侧拧")
    P = AP.local("U")
    add(sc, P, "upper_arm", new="upper_arm")
    o = add(sc, P, "servo_el el_pa2", new="servo_el el_pa2", offsets=dict(servo_el=(42, 0, 0), el_pa2=(-30, 0, 0)))
    sc.arrow((U1 + 40, 0, EZ - 24), (U1 + 8, 0, EZ - 24), width=13, label="1")
    sc.arrow((L.plate_u - 26, 0, EZ + 46), (L.plate_u - 4, 0, EZ + 46), width=11, label="2")
    sc.label(1, "大臂\n（朝外的平面朝上）", (U1, -8, -12))
    sc.label(2, "肘舵机（回中）\n输出轴朝下", o["servo_el"])
    sc.label(3, "输出轴穿过\n这个大孔", (U1, 0, EZ))
    sc.label(4, "舵机自带的\n小自攻螺丝 ×4", o["el_pa2"][1])
    sc.label(5, "肩毂（圆柱）\n以后接肩舵机", (8, 0, 0))
    return sc


@scene("手臂-04-肘舵机背面插两根线")
def s04():
    sc = Scene("", view=(-28, 26), up=X, pad=(0.26, 0.26, 0.09, 0.06), tag="4  肘舵机背面两个口各插一根线")
    P = AP.local("U")
    add(sc, P, "upper_arm servo_el el_pa2")
    w = _plugs(sc, "new", offset=(14, 0, 0))
    sc.arrow((PORT_U + 15, 12, PORT_Z), (PORT_U + 3, 12, PORT_Z), width=11)
    sc.label(1, "去肩舵机的线\n（要 30 cm 的）", (PORT_U + 14 + 30, -4.5, PORT_Z + 30))
    sc.label(2, "去小臂的线\n（SC09 带的延长线）", (PORT_U + 14 + 30, 4.5, PORT_Z - 30))
    sc.label(3, "肘舵机背面\n两个口随便插", (PORT_U, 0, PORT_Z + 2))
    return sc


@scene("手臂-05-扣上舵机舱")
def s05():
    sc = Scene("", view=(-28, 12), up=X, pad=(0.26, 0.26, 0.07, 0.05), tag="5  扣上舵机舱，4 颗 M3×8 从内侧拧")
    P = AP.local("U")
    add(sc, P, "upper_arm servo_el el_pa2")
    _plugs(sc, "ctx", routed=True)
    o = add(sc, P, "pod pod_inserts pod_screws", new="pod pod_screws", offsets=dict(pod=(58, 0, 0), pod_inserts=(58, 0, 0), pod_screws=(-30, 0, 0)))
    sc.arrow((U1 + 58 - 4, -AP.PW - 6, EZ - 4), (U1 + 6, -AP.PW - 6, EZ - 4), width=13, label="1")
    sc.arrow((L.plate_u - 26, 0, AP.ZHI + 6), (L.plate_u - 4, 0, AP.ZHI + 6), width=11, label="2")
    sc.label(1, "肘舵机舱\n开口朝下扣", (U1 + 58 + 30, -AP.PW, EZ))
    sc.label(2, "舱两头：里面一道竖线槽\n底下一个出线缺口", (U1 + 58 + 2, 0, AP.ZHI))
    sc.label(3, "M3×8 ×4\n拧进舱上的铜螺母", o["pod_screws"][0])
    sc.label(4, "两根线先理好：顺着背面\n走到头，贴着端面下来", (WIRE_U, -1.8, PORT_Z + 14))
    return sc


@scene("手臂-05b-线在舱里怎么走")
def s05b():
    """扣好以后沿手臂中线切开看：线从舵机背面走到头，顺着端壁上的竖线槽下来，从出线缺口出去。"""
    sc = Scene("", view=(177, 9), up=X, pad=(0.27, 0.27, 0.12, 0.08), tag="5（续）  切开看：线在舱里怎么走")
    P = AP.local("U")
    half = Pos(60, 50, EZ + 12) * Box(140, 100, 100)                  # 只留 y > 0 的那一半
    sc.add("plate", P["upper_arm"] & half & (Pos(U1 - 3, 0, EZ + 10) * Box(6.2, 200, 72)), C["upper_arm"], "ctx")
    sc.add("servo", P["servo_el"] & half, "dark", "ctx")
    sc.add("pod", P["pod"] & half, C["pod"], "new")
    sc.add("plug", Pos(PORT_U + PLUG_T / 2, 2.0, PORT_Z) * Box(PLUG_T, 4, 9), "white", "new")
    y, uw = 1.6, WIRE_U
    zs, ze = AP.ZS + A.G + 1.6, AP.ZE - A.G - 1.6
    sc.add("w_sh", cable([(PORT_U + PLUG_T, y, PORT_Z + 2), (uw, y, PORT_Z + 7), (uw, y, zs), (U1 + 2.4, y, zs), (U1 + 2.4, y, AP.ZHI + 12)]), "red", "new")
    sc.add("w_fa", cable([(PORT_U + PLUG_T, y, PORT_Z - 2), (uw, y, PORT_Z - 7), (uw, y, ze), (U1 + 2.4, y, ze), (U1 + 2.4, y, AP.ZLO - 12)]), "green", "new")
    sc.label(1, "去肩的线\n（往圆柱那头）", (U1 + 2.4, 0, AP.ZHI + 10), side="L")
    sc.label(2, "竖线槽：线贴着\n舵机的端面下来", (U1 + 20, 0, zs), side="L")
    sc.label(3, "插头在舵机背面\n和舱底之间", (PORT_U + 3, 0, PORT_Z), side="L")
    sc.label(4, "线先顺着舵机\n背面走到头", (uw, 0, PORT_Z - 16), side="R")
    sc.label(5, "出线缺口\n贴着大臂板", (U1 + 2.4, 0, AP.ZLO + 3), side="R")
    sc.label(6, "去小臂的线\n（往肘那头）", (U1 + 2.4, 0, AP.ZLO - 10), side="R")
    return sc


@scene("手臂-06-肘舵机装主舵盘")
def s06():
    sc = Scene("", view=(-150, 30), up=(-1, 0, 0), pad=(0.26, 0.26, 0.09, 0.06), tag="6  翻过来：主舵盘套到肘舵机上，孔摆成正十字")
    P = AP.local("U")
    add(sc, P, "upper_arm servo_el pod pod_screws el_pa2")
    F = AP._move(Pos(0, 0, EZ), AP.local("F"))
    o = add(sc, F, "horn_el horn_el_screw", new="horn_el horn_el_screw", offsets=dict(horn_el=(-24, 0, 0), horn_el_screw=(-40, 0, 0)))
    sc.arrow((L.plate_u - 36, 12, EZ), (L.plate_u - 4, 12, EZ), width=12)
    sc.label(1, "金属主舵盘\n4 个孔摆成正十字", o["horn_el"])
    sc.label(2, "舵盘中心螺丝\n（舵机自带）", o["horn_el_screw"])
    sc.label(3, "大臂内侧\n（现在朝上）", (L.plate_u, 8, -30))
    sc.label(4, "肘舵机的输出轴", (L.plate_u + 2, 0, EZ))
    return sc


@scene("手臂-07-小臂装到肘舵盘")
def s07():
    sc = Scene("", view=(-150, 24), up=(-1, 0, 0), pad=(0.26, 0.26, 0.08, 0.05), tag="7  小臂贴住舵盘，和大臂摆成一条直线，4 颗 M3×20")
    P = AP.local("U")
    add(sc, P, "upper_arm servo_el pod pod_screws el_pa2")
    F = AP._move(Pos(0, 0, EZ), AP.local("F"))
    add(sc, F, "horn_el horn_el_screw")
    o = add(sc, F, "forearm el_m3x20", new="forearm el_m3x20", offsets=dict(forearm=(-34, 0, 0), el_m3x20=(-70, 0, 0)))
    x0 = L.uf - L.fore_w / 2
    sc.arrow((x0 - 34 + 2, -18, EZ - 30), (x0 - 4, -18, EZ - 30), width=13, label="1")
    sc.arrow((x0 - 68, 0, EZ + 16), (x0 - 34 - 4, 0, EZ + 16), width=11, label="2")
    sc.label(1, "小臂\n圆凸台对进大孔", (x0 - 34, 0, EZ - 40))
    sc.label(2, "M3×20 ×4", o["el_m3x20"][1])
    sc.label(3, "肘舵盘", (L.elbow_horn_u, 7, EZ))
    sc.label(4, "大臂", (L.plate_u, 8, -25))
    return sc


@scene("手臂-08-按上肘盖")
def s08():
    sc = Scene("", view=(-28, 26), up=X, pad=(0.26, 0.26, 0.09, 0.06), tag="8  肘盖按进舵机舱外面的孔")
    P = AP.local("U")
    add(sc, P, "upper_arm servo_el pod")
    F = AP._move(Pos(0, 0, EZ), AP.local("F"))
    add(sc, F, "forearm")
    o = add(sc, P, "elbow_cap", new="elbow_cap", offsets=dict(elbow_cap=(22, 0, 0)))
    c = o["elbow_cap"].center(final=True)
    sc.arrow((c[0] + 20, 16, c[2]), (c[0] + 3, 16, c[2]), width=12)
    sc.label(1, "肘盖（橙色）", o["elbow_cap"])
    sc.label(2, "肘舵机舱", (c[0] - 2, -10, EZ + 30))
    sc.label(3, "小臂", (L.uf, -8, EZ - 40))
    return sc


# =====================================================================================
#  手腕：第 9、10 步（小臂坐标，画面里“上”是手腕舵机的槽口那一面）
# =====================================================================================
WZ = -ap.fore_len


@scene("手臂-09-手腕舵机放进小臂")
def s09():
    sc = Scene("", view=(52, 28), up=Y, pad=(0.26, 0.26, 0.09, 0.06), tag="9  手腕舵机放进小臂远端的槽，2 颗 M2×8 自攻")
    F = AP.local("F")
    add(sc, F, "forearm", new="forearm")
    o = add(sc, F, "servo_wr wr_screws", new="servo_wr wr_screws", offsets=dict(servo_wr=(0, 34, 0), wr_screws=(0, 58, 0)))
    zc = WZ + sc9.axis_off
    sc.arrow((L.uf + 14, 34 + 2, zc), (L.uf + 14, 16, zc), width=12, label="1")
    sc.arrow((L.uf, 56, zc + 14.25 + 8), (L.uf, 36, zc + 14.25 + 8), width=9, label="2")
    sc.label(1, "手腕舵机（回中）\n输出轴朝上、靠手这头", o["servo_wr"])
    sc.label(2, "M2×8 自攻 ×2\n拧两个耳朵", o["wr_screws"][0])
    sc.label(3, "小臂远端的槽", (L.uf + 8.3, 0, zc))
    sc.label(4, "插头先穿过槽底的方口\n线放进墙角的线槽（下一页）", (L.uf - 1, L.y_wsb, zc + sc9.length / 2 - L.wire_hole_l / 2))
    sc.label(5, "这头接肘", (L.uf + 8.3, 0, -2))
    return sc


@scene("手臂-09b-手腕舵机的线怎么走")
def s09b():
    """切掉小臂朝外那堵墙看：线从舵机靠手那头的底角出来 → 端壁底下的窝 → 墙角的线槽 → 槽底方口。图和改动对比图是同一张。"""
    import change_steps as CH
    sc = CH.c02()
    sc.tag = "9（续）  切开看：手腕舵机的线怎么走"
    return sc


@scene("手臂-10-手腕舵机装单臂舵盘")
def s10():
    sc = Scene("", view=(52, 34), up=Y, pad=(0.26, 0.26, 0.10, 0.06), tag="10  单臂舵盘套上去，臂朝外（垂直于小臂）")
    F = AP.local("F")
    add(sc, F, "forearm servo_wr wr_screws")
    o = add(sc, F, "horn_wr horn_wr_screw", new="horn_wr horn_wr_screw", offsets=dict(horn_wr=(0, 16, 0), horn_wr_screw=(0, 30, 0)))
    sc.arrow((L.uf - 8, 34, WZ), (L.uf - 8, 20, WZ), width=11)
    sc.arrow((L.uf + 3, L.y_wst + 16 + 4, WZ - 9), (L.uf + 15, L.y_wst + 16 + 4, WZ - 9), width=9, color=ARROW)
    sc.note("臂朝外\n（背离身体）", (L.uf + 15, L.y_wst + 20, WZ - 9), dx=-40, dy=-95, size=32, color=ARROW)
    sc.label(1, "单臂舵盘\n（SC09 自带）", o["horn_wr"])
    sc.label(2, "舵盘中心螺丝\n（舵机自带）", o["horn_wr_screw"])
    sc.label(3, "手腕舵机", (L.uf, L.y_wst - 2, WZ + 10))
    return sc


# =====================================================================================
#  手：第 11 到 17 步（手的坐标：Z 朝上是手背，+Y 是指尖方向）
# =====================================================================================
HS = L.hs
HV = (62, 36)


@scene("手臂-11-夹爪舵机放进手掌")
def s11():
    sc = Scene("", view=(118, -28), pad=(0.26, 0.26, 0.08, 0.06), tag="11  夹爪舵机从手掌底下放进去，2 颗 M2×8 自攻从下往上拧")
    H = AP.local("H")
    add(sc, H, "palm", new="palm")
    o = add(sc, H, "servo_gr gr_screws", new="servo_gr gr_screws", offsets=dict(servo_gr=(0, 0, -44), gr_screws=(0, 0, -62)))
    gx = L.a_x - sc9.axis_off
    sc.arrow((gx - 20, HS, L.y_gsb - 40), (gx - 20, HS, L.y_gsb - 6), width=12, label="1")
    sc.arrow((gx + 14.25, HS + 8, L.y_gsb - 50), (gx + 14.25, HS + 8, L.y_gsb - 22), width=9, label="2")
    sc.label(1, "手掌\n（从下往上看）", (-L.palm_hw, L.palm_rear + 2, 0))
    sc.label(2, "夹爪舵机（回中）\n输出轴朝上", o["servo_gr"])
    sc.label(3, "M2×8 自攻 ×2", o["gr_screws"][0])
    sc.label(4, "线从后壁靠外这个\n缺口出来（下一页）", (gx + sc9.length / 2 + 2.0, L.palm_rear, L.y_gsb + 1.5))
    return sc


@scene("手臂-11b-夹爪舵机的线怎么走")
def s11b():
    """手掌底朝上从后面看：线从舵机靠外那头的底角出来，在耳朵底下的空腔里往后，搭在后壁线口的台阶上出去。"""
    import change_steps as CH
    sc = CH.c05()
    sc.tag = "11（续）  夹爪舵机的线怎么走（手掌底朝上）"
    return sc


@scene("手臂-12-夹爪舵盘装上拧中心螺丝")
def s12():
    sc = Scene("", view=HV, pad=(0.26, 0.26, 0.10, 0.06), tag="12  短单臂舵盘不剪，臂朝前、往外偏 20 度左右压到底，拧中心螺丝")
    H = AP.local("H")
    add(sc, H, "palm servo_gr")
    o = add(sc, H, "horn_gr horn_gr_screw", new="horn_gr horn_gr_screw", offsets=dict(horn_gr=(0, 0, 20), horn_gr_screw=(0, 0, 36)))
    sc.arrow((L.a_x - 10, HS, L.y_deck + 30), (L.a_x - 10, HS, L.y_deck + 6), width=11)
    sc.label(1, "单臂舵盘（不剪）\n臂朝前、偏向外侧", o["horn_gr"])
    sc.label(2, "舵盘中心螺丝（原装）\n头沉在舵盘顶的凹窝里", o["horn_gr_screw"])
    sc.label(3, "顶板上的口\n整条舵盘臂都能摆", (L.a_x + 8, HS + 14, L.y_deck))
    sc.label(4, "护板在这里切开了\n连杆从上面放", (L.a_x + 2, HS + 9, L.y_guard1))
    sc.label(5, "手腕叉上片\n（以后盖在手腕舵盘上）", (-12, -4, L.y_arm1))
    return sc


def _hand(sc, names, new="", offsets=None, ghost="", grip=30.0):
    return add(sc, AP.local("H", grip), names, new, offsets, ghost)


@scene("手臂-13-装右内连杆")
def s13():
    sc = Scene("", view=HV, pad=(0.26, 0.26, 0.10, 0.06), tag="13  右内连杆从上面放下，扣住舵盘臂，2 颗原装自攻带垫圈拧进孔 2、孔 4")
    _hand(sc, "palm servo_gr horn_gr horn_gr_screw")
    o = _hand(sc, "link_a_r la_screws", "link_a_r la_screws", dict(link_a_r=(0, 0, 26), la_screws=(0, 0, 36)))
    a = A.grip_angle(30) * A.D2R
    r = A.LINK_HOLE_R[1]
    sx, sy = L.a_x + r * math.sin(a), HS + r * math.cos(a)
    sc.arrow((L.a_x + 14, HS + 6, L.y_link1 + 30), (L.a_x + 14, HS + 6, L.y_link1 + 4), width=12, label="1")
    sc.arrow((sx + 7, sy, L.y_link1 + 44), (sx + 7, sy, L.y_link1 + 29), width=9, label="2")
    sc.label(1, "内连杆-右\n平面朝上，底下的槽扣住舵盘臂\n带齿的头朝里", o["link_a_r"])
    sc.label(2, "原装自攻 + 垫圈 ×2\n圆孔对孔 2，腰形孔对孔 4", o["la_screws"][1])
    sc.label(3, "中心的孔\n起子从这里拧中心螺丝", (L.a_x, HS, L.y_link1 + 26))
    return sc


@scene("手臂-14-装左内连杆")
def s14():
    sc = Scene("", view=HV, pad=(0.26, 0.26, 0.10, 0.06), tag="14  左内连杆插进去，齿咬上，1 根销从上面压下去")
    _hand(sc, "palm servo_gr horn_gr link_a_r la_screws")
    o = _hand(sc, "link_a_l pin_al", "link_a_l pin_al", dict(link_a_l=(-8, 34, 0), pin_al=(0, 0, 26)))
    sc.arrow((-L.a_x - 8 - 6, HS + 34 + 2, L.y_link1 + 8), (-L.a_x - 4, HS + 12, L.y_link1 + 8), width=12, label="1")
    sc.arrow((-L.a_x - 7, HS, L.y_guard1 + 28), (-L.a_x - 7, HS, L.y_guard1 + 4), width=9, label="2")
    sc.label(1, "内连杆-左", o["link_a_l"])
    sc.label(2, "Φ2×12 钢销 ×1", o["pin_al"])
    sc.label(3, "两根连杆的齿\n要咬上、左右对称", (0, HS + 5.5, L.y_link1))
    sc.label(4, "内连杆-右\n（上一步装好的）", (L.a_x + 9, HS + 22, L.y_link1))
    return sc


@scene("手臂-15-装两个外连杆框")
def s15():
    sc = Scene("", view=(78, 40), pad=(0.26, 0.26, 0.10, 0.06), tag="15  两个外连杆框从前面套上，上面各压 1 根销")
    _hand(sc, "palm servo_gr horn_gr link_a_r la_screws link_a_l pin_al")
    o = _hand(sc, "link_b_r link_b_l pins_b_top", "link_b_r link_b_l pins_b_top",
              dict(link_b_r=(14, 34, 0), link_b_l=(-14, 34, 0), pins_b_top=(0, 0, 26)))
    bx_, bh = L.a_x + L.ab[0], HS + L.ab[1]
    for sg in (1, -1):
        sc.arrow((sg * (bx_ + 14 + 10), bh + 34, L.y_link1 + 6), (sg * (bx_ + 10), bh + 8, L.y_link1 + 6), width=11)
        sc.arrow((sg * bx_ - 6, bh, L.y_guard1 + 28), (sg * bx_ - 6, bh, L.y_guard1 + 4), width=8)
    sc.label(1, "外连杆框-右\n竖板在外侧", o["link_b_r"])
    sc.label(2, "外连杆框-左\n竖板在外侧", o["link_b_l"])
    sc.label(3, "Φ2×12 钢销 ×2\n从护板往下压", o["pins_b_top"][0])
    sc.label(4, "上面那根杆\n进护板底下", (bx_, bh + 6, L.y_link1))
    return sc


@scene("手臂-16-装两块夹板")
def s16():
    sc = Scene("", view=(64, 30), pad=(0.26, 0.26, 0.08, 0.06), tag="16  夹板：根部插到外连杆框中间，每块 3 根销")
    _hand(sc, "palm servo_gr horn_gr link_a_r la_screws link_a_l pin_al link_b_r link_b_l pins_b_top")
    H = AP.local("H")
    offs = dict(jaw_r=(0, 30, 0), jaw_l=(0, 30, 0), pad_r=(0, 30, 0), pad_l=(0, 30, 0))
    o = _hand(sc, "jaw_r jaw_l pad_r pad_l", "jaw_r jaw_l", offs)
    a = A.grip_angle(30) * A.D2R
    for sg, tag in ((1, "r"), (-1, "l")):
        pins = H["pins_jaw_" + tag]
        for i, s in enumerate(pins):
            sc.add("pin_%s%d" % (tag, i), s, "red", "new", (0, 0, 26 if i < 2 else -26))
        ax, ah = sg * (L.a_x + ap.link_len * math.sin(a)), HS + ap.link_len * math.cos(a)
        sc.arrow((ax + sg * 12, ah + 30 + 12, 0), (ax + sg * 12, ah + 14, 0), width=11)
    sc.label(1, "夹板-右", o["jaw_r"])
    sc.label(2, "夹板-左", o["jaw_l"])
    axr, ahr = L.a_x + ap.link_len * math.sin(a), HS + ap.link_len * math.cos(a)
    sc.label(3, "护桥上面往下 1 根", (axr, ahr, L.y_link1 + 3.25 + 26 - 6))
    sc.label(4, "外连杆框上面往下 1 根", (axr + L.ab[0], ahr + L.ab[1], L.y_link1 + 26 - 6))
    sc.label(5, "外连杆框下面往上 1 根", (axr + L.ab[0], ahr + L.ab[1], L.y_bbar0 - 26 + 6))
    sc.label(6, "左边一样\n也是 3 根", (-axr - L.ab[0], ahr + L.ab[1], L.y_link1 + 20))
    return sc


HAND_BUILT = ("palm servo_gr horn_gr link_a_r la_screws link_a_l pin_al link_b_r link_b_l pins_b_top jaw_r jaw_l pad_r pad_l "
              "pins_jaw_r pins_jaw_l")


@scene("手臂-17-用手开合检查")
def s17():
    sc = Scene("", view=(90, 62), pad=(0.05, 0.05, 0.14, 0.20), tag="17  用手开合几次：不卡，两边对称")
    for grip, dx, text in ((62.0, 62.0, "张到最大：约 62 mm"), (0.0, -62.0, "合拢：两块垫子贴上")):
        H = AP._move(Pos(dx, 0, 0), AP.local("H", grip))
        add(sc, H, HAND_BUILT, new=HAND_BUILT)
        sc.note(text, (dx, L.palm_rear, 0), dy=120, size=38)
    return sc


# =====================================================================================
#  手装到小臂：第 18 到 20 步（手臂坐标，大臂小臂朝下一条直线；画面里“上”是手背）
# =====================================================================================
def _hand_on_arm():
    P = AP.assemble(STRAIGHT)
    return P


FA = "forearm servo_wr wr_screws horn_wr horn_wr_screw"
WRIST = (L.uf, 0, EZ + WZ)                       # 手腕轴上的一点（手臂坐标）


@scene("手臂-18-手套到小臂上")
def s18():
    sc = Scene("", view=(140, 34), up=Y, pad=(0.26, 0.26, 0.09, 0.06), tag="18  手沿手腕轴从上面落下，上片盖住手腕舵盘")
    P = _hand_on_arm()
    add(sc, P, FA)
    names = HAND_BUILT.split()
    add(sc, P, names, new=["palm"], offsets={n: (0, 36, 0) for n in names})
    sc.arrow((WRIST[0] - 16, L.y_arm1 + 50, WRIST[2] - 20), (WRIST[0] - 16, L.y_arm1 + 18, WRIST[2] - 20), width=13)
    sc.label(1, "装好的手\n（还没装底板）", (WRIST[0] + L.hand_off + 19, 5 + 36, WRIST[2] - 30))
    sc.label(2, "手腕叉上片的长缝\n对着舵盘臂", (WRIST[0] + 6, L.y_arm1 + 36, WRIST[2]))
    sc.label(3, "手腕舵盘\n臂朝外", (WRIST[0] + 8, L.y_wst + 3, WRIST[2]))
    sc.label(4, "小臂", (L.uf + 8, 0, EZ - 20))
    return sc


@scene("手臂-19-装手掌底板")
def s19():
    sc = Scene("", view=(150, -32), up=Y, pad=(0.26, 0.26, 0.08, 0.06), tag="19  底板从下面盖上：3 颗 M2×8 自攻，再压 2 根销")
    P = _hand_on_arm()
    add(sc, P, FA)
    add(sc, P, HAND_BUILT)
    o = add(sc, P, "palm_plate plate_screws pins_b_bot", new="palm_plate plate_screws pins_b_bot",
            offsets=dict(palm_plate=(0, -30, 0), plate_screws=(0, -52, 0), pins_b_bot=(0, -52, 0)))
    c = o["palm_plate"].center(final=True)
    sc.arrow((c[0] - 26, c[1] - 28, c[2] + 6), (c[0] - 26, c[1] - 4, c[2] + 6), width=12, label="1")
    sc.label(1, "手掌底板\n短轴插进小臂底下的孔", o["palm_plate"])
    sc.label(2, "M2×8 自攻 ×3\n拧进手掌前壁", o["plate_screws"][2])
    sc.label(3, "Φ2×12 钢销 ×2\n穿过外连杆框下面那根杆", o["pins_b_bot"][0])
    sc.label(4, "小臂底下的孔", (L.uf, L.y_wsb - L.wrist_floor, WRIST[2]))
    return sc


@scene("手臂-20-拧手腕舵盘螺丝盖手腕盖")
def s20():
    sc = Scene("", view=(140, 42), up=Y, pad=(0.26, 0.26, 0.10, 0.06), tag="20  1 颗原装自攻带垫圈穿过长缝拧进手腕舵盘，按上手腕盖")
    P = _hand_on_arm()
    add(sc, P, FA)
    add(sc, P, HAND_BUILT + " palm_plate")
    o = add(sc, P, "wr_m2x6 wrist_cap", new="wr_m2x6 wrist_cap", offsets=dict(wr_m2x6=(0, 22, 0), wrist_cap=(0, 36, 0)))
    c = o["wr_m2x6"].center(final=True)
    sc.arrow((c[0] + 1, c[1] + 22, c[2] - 9), (c[0] + 1, c[1] + 5, c[2] - 9), width=9, label="1")
    k = o["wrist_cap"].center(final=True)
    sc.arrow((k[0] - 10, k[1] + 34, k[2]), (k[0] - 10, k[1] + 6, k[2]), width=11, label="2")
    sc.label(1, "原装自攻 + 垫圈 ×1\n拧进舵盘臂的孔 2", o["wr_m2x6"])
    sc.label(2, "手腕盖（橙色）", o["wrist_cap"])
    sc.label(3, "上片的长缝", (c[0] - 1, L.y_arm1, c[2] + 1))
    return sc


# =====================================================================================
#  肩和支架：第 21 到 28 步（手臂坐标，Z 朝上）
# =====================================================================================
@scene("手臂-21-肩舵机放进肩模块")
def s21():
    sc = Scene("", view=(-62, 22), pad=(0.26, 0.26, 0.09, 0.06), tag="21  肩舵机从背后放进肩模块，4 颗小螺丝从正面拧")
    P = AP.local("A")
    add(sc, P, "shoulder_module", new="shoulder_module")
    o = add(sc, P, "servo_sh sh_pa2", new="servo_sh sh_pa2", offsets=dict(servo_sh=(-52, 0, 0), sh_pa2=(26, 0, 0)))
    sc.arrow((-L.panel_t - 50, 0, 26), (-L.panel_t - 22, 0, 26), width=13, label="1")
    sc.arrow((24, 0, 8), (4, 0, 8), width=11, label="2")
    sc.label(1, "肩舵机（回中）\n输出轴在上面那一头", o["servo_sh"])
    sc.label(2, "肩模块\n面板正面", (0, -18, -30))
    sc.label(3, "舵机自带的\n小自攻螺丝 ×4", o["sh_pa2"][0])
    sc.label(4, "背后是兜住\n舵机的槽", (-L.panel_t - 20, -12, -30))
    return sc


@scene("手臂-22-肩舵机装主舵盘")
def s22():
    sc = Scene("", view=(-50, 20), pad=(0.26, 0.26, 0.10, 0.06), tag="22  主舵盘套到肩舵机上，孔摆成正十字")
    P = AP.local("A")
    add(sc, P, "shoulder_module servo_sh sh_pa2")
    U = AP.local("U")
    o = add(sc, U, "horn_sh horn_sh_screw", new="horn_sh horn_sh_screw", offsets=dict(horn_sh=(24, 0, 0), horn_sh_screw=(40, 0, 0)))
    sc.arrow((36, 0, 16), (5, 0, 16), width=12)
    sc.label(1, "金属主舵盘\n4 个孔摆成正十字", o["horn_sh"])
    sc.label(2, "舵盘中心螺丝\n（舵机自带）", o["horn_sh_screw"])
    sc.label(3, "肩舵机的输出轴", (-2, 0, 0))
    return sc


ARM_NAMES = " ".join(("upper_arm pod elbow_cap servo_el", "forearm servo_wr horn_wr", ALL_H))


@scene("手臂-23-按上肩盖")
def s23():
    sc = Scene("", view=(50, 16), pad=(0.26, 0.26, 0.07, 0.05), tag="23  肩盖的两个销对准面板上的两个小孔按进去")
    P = AP.local("A")
    U = AP.local("U")
    add(sc, P, "shoulder_module servo_sh sh_pa2")
    add(sc, U, "horn_sh horn_sh_screw")
    o = add(sc, P, "shoulder_cap", new="shoulder_cap", offsets=dict(shoulder_cap=(30, 0, 0)))
    sc.arrow((30, 0, 30), (9, 0, 30), width=12)
    sc.label(1, "肩盖（橙色）\n背面有 2 个销", o["shoulder_cap"])
    sc.label(2, "面板上的 2 个小孔\n在舵盘左右两边", (0, 14.75, 0))
    sc.label(3, "肩舵盘", (0.3, 0, 4))
    return sc


@scene("手臂-24-整只手臂装到肩模块上")
def s24():
    sc = Scene("", view=(62, 20), pad=(0.24, 0.24, 0.07, 0.05), tag="24  在桌上把手臂装到肩模块上：大臂朝正前方，4 颗 M3×30 各垫 2 片垫片")
    P = AP.assemble(LEVEL)
    add(sc, P, "shoulder_module shoulder_cap servo_sh horn_sh")
    names = ARM_NAMES.split()
    off = (44, 0, 0)
    add(sc, P, names, new=["upper_arm"], offsets={n: off for n in names})
    s = add(sc, P, "sh_m3x30 sh_washers", new="sh_m3x30 sh_washers", offsets=dict(sh_m3x30=(92, 0, 0), sh_washers=(66, 0, 0)))
    sc.arrow((40, 0, 30), (4, 0, 30), width=13, label="1")
    sc.arrow((U1 + 92 + 4, 0, 20), (U1 + 44 + 6, 0, 20), width=10, label="2")
    sc.label(1, "M3×30 ×4", s["sh_m3x30"][0])
    sc.label(5, "M4 垫片 每颗 2 片", s["sh_washers"][1])
    sc.label(2, "大臂\n背面的圆柱贴住肩舵盘", (U1 + 44, -14, 6))
    sc.label(3, "肩舵盘", (0.3, 0, 0))
    sc.label(4, "肩模块\n（还没上支架）", (0, L.mount_dy, A.SH_ZC + L.mount_dz))
    return sc


SH_BACK = -L.panel_web - sts.t_back         # 肩舵机背面的 X
SH_PORT_Z = -sts.conn_x


@scene("手臂-25-肩舵机背面插两根线")
def s25():
    sc = Scene("", view=(-140, 22), pad=(0.26, 0.26, 0.10, 0.06), tag="25  肩舵机背面插两根线：去转接板的、从肘过来的")
    P = AP.local("A")
    add(sc, P, "shoulder_module servo_sh")
    for k, (y, tag) in enumerate(((-4.5, "a"), (4.5, "b"))):
        plug = Pos(SH_BACK - PLUG_T / 2, y, SH_PORT_Z) * Box(PLUG_T, 7.5, 5)
        drop = -40 if k == 0 else -34
        sc.add("wire_" + tag, plug + cable([(SH_BACK - PLUG_T, y, SH_PORT_Z), (SH_BACK - 16, y, SH_PORT_Z), (SH_BACK - 24, y, SH_PORT_Z - 14),
                                             (SH_BACK - 26, y + (0 if k == 0 else 10), SH_PORT_Z + drop)]),
               "black", "new", (-14, 0, 0))
        sc.arrow((SH_BACK - 18, y + (-12 if k == 0 else 12), SH_PORT_Z), (SH_BACK - 4, y + (-12 if k == 0 else 12), SH_PORT_Z), width=11)
    sc.label(1, "去转接板的线", (SH_BACK - 14 - 25, -4.5, SH_PORT_Z - 30))
    sc.label(2, "从肘过来的线\n（第 4 步那根 30 cm 的）", (SH_BACK - 14 - 26, 14.5, SH_PORT_Z - 30))
    sc.label(3, "肩舵机背面", (SH_BACK, 0, -5))
    return sc


@scene("手臂-26-肩模块装到支架")
def s26():
    sc = Scene("", view=(50, 16), pad=(0.24, 0.24, 0.07, 0.05), tag="26  肩模块连手臂一起，槽和两根线穿过立板开口，4 颗 M3×8")
    A0 = AP.local("A")
    P = AP.assemble(LEVEL)
    add(sc, A0, "bracket br_inserts")
    off = (48, 0, 0)
    names = ["shoulder_module", "shoulder_cap", "servo_sh", "horn_sh", "sh_m3x30", "sh_washers"] + ARM_NAMES.split()
    add(sc, P, names, new=["shoulder_module"], offsets={n: off for n in names})
    s = add(sc, A0, "mod_screws", new="mod_screws", offsets=dict(mod_screws=(82, 0, 0)))
    sc.arrow((40, 30, A.SH_ZC), (-2, 30, A.SH_ZC), width=13, label="1")
    sc.arrow((78, L.mount_dy, A.SH_ZC + L.mount_dz + 7), (54, L.mount_dy, A.SH_ZC + L.mount_dz + 7), width=10, label="2")
    sc.label(1, "肩模块（带着手臂）\n两根线先从开口穿到背后", (48, -20, -34))
    sc.label(2, "M3×8 ×4\n拧进立板上的铜螺母", s["mod_screws"][2])
    sc.label(3, "桌面支架", (-5, 24, -80))
    sc.label(4, "立板的开口", (-5, -8, -30))
    return sc


@scene("手臂-27-转接板装到支架背面")
def s27():
    sc = Scene("", view=(205, 16), pad=(0.26, 0.26, 0.07, 0.05), tag="27  转接板装到支架背面的 4 个小柱子上")
    P = AP.assemble(LEVEL)
    add(sc, P, "bracket shoulder_module servo_sh")
    o = add(sc, P, "adapter adapter_screws", new="adapter adapter_screws", offsets=dict(adapter=(-26, 0, 0), adapter_screws=(-46, 0, 0)))
    xb = -L.panel_t - bk.wall_t
    sc.arrow((xb - 5 - 24, 26, bk.board_z), (xb - 8, 26, bk.board_z), width=12)
    sc.label(1, "舵机驱动板\n（转接板）", o["adapter"])
    sc.label(2, "M2.5×6 ×4", o["adapter_screws"][0])
    sc.label(3, "4 个小柱子", (xb - 5, 14, bk.board_z + 18.5))
    sc.label(4, "肩舵机背面\n（线从这里接过来）", (SH_BACK, 0, -20))
    sc.label(5, "扎带孔\n（孔位对不上时用）", (xb, -19.5, bk.board_z + 9))
    return sc


@scene("手臂-28-夹到桌边")
def s28():
    sc = Scene("", view=(140, 22), pad=(0.24, 0.24, 0.07, 0.05), tag="28  支架放到桌边，2 个 G 字夹压在底板的圆窝上")
    P = AP.assemble(A.STOW)
    t = add(sc, P, ["table"], ghost=["table"], alpha=0.5)["table"]
    for ob in (t if isinstance(t, list) else [t]):
        ob.fit = False
    add(sc, P, "bracket shoulder_module shoulder_cap servo_sh adapter " + ARM_NAMES)
    o = add(sc, P, ["clamps_back"], new=["clamps_back"])
    zb = -ap.shoulder_z + bk.base_t
    sc.label(1, "G 字夹 ×2\n压脚压在圆窝里", (bk.clamp_at[0][0], bk.clamp_at[0][1], zb + 50))
    sc.label(2, "第三个圆窝\n桌边在侧面时用", (bk.clamp_at[2][0], bk.clamp_at[2][1], zb))
    sc.label(3, "桌面", (0, 130, -ap.shoulder_z), side="L")
    sc.label(4, "手臂往前伸的这一侧\n不要放夹子", (10, 45, zb), side="L")
    return sc


# =====================================================================================
#  走线、装完核对
# =====================================================================================
def _polyline(sc, pts, color, width=9):
    for a, b in zip(pts[:-1], pts[1:]):
        sc.line(a, b, color=(255, 255, 255), width=width + 6)
    for a, b in zip(pts[:-1], pts[1:]):
        sc.line(a, b, color=color, width=width)


@scene("手臂-29-走线示意")
def s29():
    sc = Scene("", view=(128, 18), pad=(0.25, 0.25, 0.08, 0.05), tag="走线：转接板 → 肩 → 肘 → 3 口小板 → 手腕、夹爪")
    pose = (70.0, 20.0, 0.0, 30.0)
    P = AP.assemble(pose)
    add(sc, P, "bracket shoulder_module servo_sh adapter upper_arm pod servo_el forearm servo_wr " + ALL_H)
    U, F, H = A.frames(*pose[:3])
    at = lambda loc, p: tuple((loc * Pos(*p)).position)       # noqa: E731
    xb = -L.panel_t - bk.wall_t
    board = (xb - 8, -8, bk.board_z - 15)
    sh_back = (SH_BACK - 3, 0, SH_PORT_Z)
    notch = (xb - 3, 0, sts.axis_end - sts.length - 8)
    tie_u = at(U, (L.plate_u - 1, 9.5, -22))
    pod_sh = at(U, (U1 + 3, 0, AP.ZHI + 1))
    pod_el = at(U, (U1 + 3, 0, AP.ZLO - 1))
    tie_f1 = at(F, (L.uf, -L.elbow_hub_r - 1, A.FORE_TIE_Z[0]))
    tie_f2 = at(F, (L.uf, -L.elbow_hub_r - 1, A.FORE_TIE_Z[1]))
    wr = at(F, (L.uf - 4, L.y_wsb - 5, -ap.fore_len + sc9.axis_off + sc9.length / 2 - L.wire_hole_l / 2))     # 槽底方口
    gr = at(H, (L.a_x - sc9.axis_off + sc9.length / 2 + 1.5, L.palm_rear - 2, L.y_gsb + 2))
    red, blue, green = (214, 40, 40), (20, 96, 200), (30, 150, 70)
    _polyline(sc, [board, (xb - 22, -6, -50), sh_back], red)
    _polyline(sc, [sh_back, (xb - 14, 3, SH_PORT_Z - 16), notch, (6, 4, notch[2] + 2), tie_u, pod_sh], blue)
    _polyline(sc, [pod_el, at(U, (L.plate_u - 4, 0, AP.ZLO - 6)), tie_f1, tie_f2], green)
    _polyline(sc, [tie_f2, wr], (150, 90, 200), 7)
    _polyline(sc, [tie_f2, at(F, (L.uf + 12, -16, -ap.fore_len + 6)), gr], (230, 140, 20), 7)
    sc.label(1, "转接板 → 肩舵机", (xb - 22, -6, -50))
    sc.label(2, "肩 → 肘\n从立板开口下面的缺口\n穿到前面", notch)
    sc.label(3, "大臂上的扎带孔\n在这里绑一下", tie_u)
    sc.label(4, "肘 → 3 口小板\n绕过大臂板的端头", at(U, (L.plate_u - 4, 0, AP.ZLO - 6)))
    sc.label(5, "3 口小板\n扎带绑在小臂底面", tie_f2)
    sc.label(6, "手腕舵机的线", wr)
    sc.label(7, "夹爪舵机的线\n手腕旁边留一个弯", gr)
    return sc


@scene("手臂-30-装完核对-收起")
def s30():
    sc = Scene("", view=(42, 16), pad=(0.26, 0.26, 0.07, 0.05), tag="装完应该是这样（收起的姿态）")
    P = AP.assemble(A.STOW)
    add(sc, P, ALL, new=ALL)
    U, F, H = A.frames(*A.STOW[:3])
    at = lambda loc, p: tuple((loc * Pos(*p)).position)       # noqa: E731
    sc.label(1, "肩盖不跟着转\n大臂的圆柱在中间转", (L.cap_h, 0, 17))
    sc.label(2, "肘盖按到底", at(U, (75, 0, EZ)))
    sc.label(3, "大臂", at(U, (27, 8, -30)))
    sc.label(4, "手腕盖按到底", at(H, (-L.hand_off, 0, L.y_arm1 + 1)))
    sc.label(5, "夹板互相平行\n垫子朝里", at(H, (0, 70, 0)))
    sc.label(6, "肘舵机舱\n和大臂之间没有缝", at(U, (60, 8, -60)))
    return sc


@scene("手臂-31-装完核对-举平")
def s31():
    sc = Scene("", view=(62, 20), pad=(0.08, 0.08, 0.16, 0.12), tag="装完应该是这样（向前伸直）", size=(1600, 1000))
    P = AP.assemble(LEVEL)
    add(sc, P, ALL, new=ALL)
    sc.note("四个舵机都回中时：大臂、小臂、手是一条直线", (40, 120, 40), dy=-150, size=36)
    return sc
