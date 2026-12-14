"""改模型时出的“改前改后”对比图。存到 docs/装配教程/img/改动对比/。
python make_images.py change
"""
from build123d import Box, Pos

import arm as A
import arm_parts as AP
from illus import ARROW, Scene, tube

L, sts, ap = A.lay, A.sts, A.ap
SCENES = {}
X = (1, 0, 0)
U1 = L.plate_u + L.plate_t
EZ = -ap.upper_len
PORT_U = U1 + sts.t_back
PORT_Z = EZ + sts.conn_x


def scene(name):
    def deco(fn):
        SCENES[name] = fn
        return fn
    return deco


def _pod_without_slot():
    d, L.pod_wire_d = L.pod_wire_d, 0.0
    try:
        return A.pod()
    finally:
        L.pod_wire_d = d


@scene("改动-01-肘舵机舱线槽-改前改后")
def c01():
    """沿手臂中线切开看：左边是没有线槽的旧舱，右边是现在的。"""
    sc = Scene("", view=(177, 9), up=X, pad=(0.26, 0.26, 0.16, 0.08), tag="肘舵机舱：沿中线切开看，线怎么从舱底走到出线缺口")
    P = AP.local("U")
    half = Pos(60, 50, EZ + 12) * Box(140, 100, 100)                  # 只留 y > 0 的那一半
    G = A.G
    zs_in, ze_in = AP.ZS + G, AP.ZE - G                               # 两头端壁的内侧面
    uw = PORT_U + 6                                                   # 线在舵机背面上方走的高度
    for tagname, pod, dz in (("old", _pod_without_slot(), 44.0), ("new", A.part("pod"), -44.0)):
        off = (0, 0, dz)
        sc.add("plate_" + tagname, P["upper_arm"] & half & (Pos(U1 - 3, 0, EZ + 10) * Box(6.2, 200, 72)), "blue", "ctx", off)
        sc.add("servo_" + tagname, P["servo_el"] & half, "dark", "ctx", off)
        sc.add("pod_" + tagname, pod & half, "purple", "new", off)
        sc.add("plug_" + tagname, Pos(PORT_U + 2.5, 2.0, PORT_Z) * Box(5, 4, 9), "white", "new", off)
        y = 1.6
        if tagname == "new":
            zc_s, zc_e = zs_in + 1.6, ze_in - 1.6
            sc.add("w1_new", tube([(PORT_U + 3, y, PORT_Z + 3), (uw, y, PORT_Z + 8), (uw, y, zc_s), (U1 + 2.4, y, zc_s), (U1 + 2.4, y, AP.ZHI + 10)], 1.3),
                   "red", "new", off)
            sc.add("w2_new", tube([(PORT_U + 3, y, PORT_Z - 3), (uw, y, PORT_Z - 8), (uw, y, zc_e), (U1 + 2.4, y, zc_e), (U1 + 2.4, y, AP.ZLO - 10)], 1.3),
                   "green", "new", off)
        else:
            sc.add("w1_old", tube([(PORT_U + 3, y, PORT_Z + 3), (uw, y, PORT_Z + 8), (uw, y, zs_in - 1.5)], 1.3), "red", "new", off)
            sc.add("w2_old", tube([(PORT_U + 3, y, PORT_Z - 3), (uw, y, PORT_Z - 8), (uw, y, ze_in + 1.5)], 1.3), "green", "new", off)
    um = U1 + 18
    sc.mark("no", (um, 0, zs_in + 44), r=30)
    sc.mark("no", (um, 0, ze_in + 44), r=30)
    sc.mark("ok", (um + 6, 0, zs_in + 1.5 - 44), dx=-46, r=26)
    sc.note("改前", (PORT_U + 26, 0, EZ + 12 + 44), size=44)
    sc.note("改后", (PORT_U + 26, 0, EZ + 12 - 44), size=44)
    sc.label(1, "端壁离舵机端面\n只有 0.25 mm\n线下不去", (um, 0, zs_in + 44), side="L")
    sc.label(2, "出线缺口只在贴\n大臂板这 4.5 mm", (U1 + 2.4, 0, AP.ZHI - 3 + 44), side="L")
    sc.label(3, "插头在舵机背面\n舱底留的 10 mm 里", (PORT_U + 3, 0, PORT_Z + 44), side="L")
    sc.label(4, "新加的竖线槽\n宽 %.0f、深 %.0f mm\n两头各一道" % (L.pod_wire_w, L.pod_wire_d), (um, 0, ze_in - 1.6 - 44), side="R")
    sc.label(5, "端壁 %.0f → 剩 %.0f mm\n离铜螺母孔 3 mm" % (L.pod_end, L.pod_end - L.pod_wire_d), (um + 14, 0, ze_in - 5.5 - 44), side="R")
    sc.label(6, "线顺着槽下到\n出线缺口再出去", (U1 + 2.4, 0, AP.ZLO - 6 - 44), side="R")
    return sc


# =====================================================================================
#  2026-12-12：两个小舵机（SCS0009）的尾线。实物是从“输出轴那一头”端面的底角出来的，不是另一头
# =====================================================================================
import arm_check as CK      # noqa: E402

sc9 = A.sc
Y = (0, 1, 0)
WIRE_COL = ("white", "black", "black")


def _fore_wires(sc, off=(0, 0, 0), upto=None):
    for k, p in enumerate(CK.wrist_wire_paths()):
        sc.add("wire%d" % k, CK._tube(p[:upto] if upto else p, sc9.cable_d / 2), "red", "new", off)


def _fore_dims():
    F = ap.fore_len
    w = sc9.width / 2 + A.G
    zc = -F + sc9.axis_off
    zt, zh = zc + sc9.length / 2 + A.G, zc - sc9.length / 2 - A.G
    xs = L.uf - w
    return dict(F=F, zc=zc, zt=zt, zh=zh, xs=xs, xc0=xs - L.wire_ch_wall, zq=zt - L.wire_hole_l, ya=L.y_wsb - L.wrist_floor,
                x0=L.uf - L.fore_w / 2, zp=zc + sc9.ear_span / 2 + 1.0)


@scene("改动-02-小臂手腕走线-槽里")
def c02():
    """把小臂朝外那堵墙切掉、舵机提起来，从斜上方往槽里看：线从舵机靠手那头的底角出来，拐进墙角的线槽，走到靠肘那头的方口下去。"""
    sc = Scene("", view=(128, 44), up=Y, pad=(0.27, 0.27, 0.10, 0.07), tag="小臂 v3：切掉朝外那堵墙、舵机提起来看，手腕舵机的线怎么走")
    P = AP.local("F")
    d = _fore_dims()
    cut = Pos(L.uf + 4.7 + 20, 0, (d["zp"] + 2 - 70) / 2) * Box(40, 80, d["zp"] + 2 + 70)       # 朝外的墙连 1.6 宽的槽底
    sc.add("forearm", P["forearm"] - cut, "green", "ctx")
    lift = 26.0
    sc.add("servo", P["servo_wr"], "dark", "ctx", (0, lift, 0))
    _fore_wires(sc)
    yb = L.y_wsb
    for k, p in enumerate(CK.wrist_wire_paths()):                    # 线头到提起来的舵机之间画虚的一段
        sc.line((p[0][0], yb + 0.7, p[0][2]), (p[0][0], yb + 0.7 + lift, p[0][2]), color=(214, 40, 40), width=3)
    sc.arrow((L.uf + 2, yb + lift - 3, d["zc"] + 4), (L.uf + 2, yb + 9, d["zc"] + 4), width=11)
    sc.label(1, "线从舵机这个底角出来\n（输出轴这一头、\n朝身体那一侧）", (L.uf - 4.5, yb + 0.7 + lift, d["zh"] + 0.3), side="R")
    sc.label(2, "端壁底下新挖的窝\n线在这里拐弯", (L.uf - 3.5, yb + 0.5, d["zh"] - 1.2), side="R")
    sc.label(3, "手腕下支点孔\n（插手掌底板的短轴）\n不走线、没动", (L.uf, yb, -d["F"]), side="R")
    sc.label(4, "墙角新挖的线槽\n线放在这里\n舵机压不到", (d["xs"] + 0.3, yb - 0.5, d["zc"] + 1), side="L")
    sc.label(5, "槽底的方口加大到\n%.1f × %.1f mm\n插头从这里穿下去" % (L.wire_hole_w, L.wire_hole_l), (L.uf, yb, (d["zq"] + d["zt"]) / 2), side="L")
    sc.label(6, "线贴着底面\n去扎带位、3 口小板", (d["x0"] + 3, -L.elbow_hub_r - 1, A.FORE_TIE_Z[1] - 1), side="L")
    return sc


@scene("改动-03-小臂手腕走线-底面")
def c03():
    """翻过来看底面：方口、底面的缺口、线去扎带位；圆孔是支点孔。"""
    sc = Scene("", view=(200, -40), up=X, pad=(0.26, 0.26, 0.14, 0.08), tag="小臂 v3：翻过来看底面（朝身体的那一面朝下）")
    P = AP.local("F")
    d = _fore_dims()
    sc.add("forearm", P["forearm"], "green", "ctx")
    sc.add("servo", P["servo_wr"], "dark", "ctx")
    _fore_wires(sc)
    pz = A.FORE_TIE_Z[1] + 5
    sc.add("plug", Pos(d["x0"] + 2.9, -L.elbow_hub_r - 0.7, pz) * Box(10, 5, 8), "white", "new")
    ya = d["ya"]
    sc.label(1, "圆孔：手腕下支点孔\n不是穿线的", (L.uf, ya, -d["F"]), side="R")
    sc.label(2, "方口 %.1f × %.1f mm\n（插头最宽 10）\n先把插头从槽里穿下来" % (L.wire_hole_w, L.wire_hole_l), (L.uf + 2, ya, (d["zq"] + d["zt"]) / 2), side="R")
    sc.label(3, "底面新让出来的缺口\n线从方口出来贴着梁底走\n不往下鼓", (d["x0"] + 3, -L.elbow_hub_r - 1.3, d["zt"] + 3), side="L")
    sc.label(4, "插头\n接 3 口小板", (d["x0"] + 2.9, -L.elbow_hub_r - 3.2, pz), side="L")
    sc.label(5, "这头接肘", (L.uf, -L.elbow_hub_r, 4), side="L")
    return sc


@scene("改动-04-小臂手腕走线-改前改后")
def c04():
    """从正上方往槽里看（不画舵机）：v2 和 v3。"""
    sc = Scene("", view=(90, 89), up=Y, pad=(0.25, 0.27, 0.14, 0.07), tag="小臂的手腕舵机槽，从槽口往下看：改前（v2）和改后（v3）")
    d = _fore_dims()
    keep = Pos(L.uf, 0, (d["zp"] + 6 - 70) / 2) * Box(40, 80, d["zp"] + 6 + 70)
    old = _forearm_v2()
    dx = 15.0
    sc.add("old", old & keep, "green", "ctx", (dx, 0, 0))
    sc.add("new", A.part("forearm") & keep, "green", "new", (-dx, 0, 0))
    yb = L.y_wsb
    p = CK.wrist_wire_paths()[0]
    sc.add("wire", CK._tube([(q[0] - dx + (0.9 if i in (2, 3) else 0), yb + 1.0, q[2]) for i, q in enumerate(p[:4])], 0.9), "red", "new")
    sc.note("改前 v2", (L.uf + dx, yb + 17, d["zp"] + 14), size=40)
    sc.note("改后 v3", (L.uf - dx, yb + 17, d["zp"] + 14), size=40)
    sc.mark("no", (L.uf + dx, yb, d["zt"] - 5.75), r=30)
    sc.label(1, "v2 的出线口 8 × 11.5\n在靠肘这头的正中\n线却从靠手那头出来\n只能压在舵机底下过", (L.uf + dx, yb, d["zt"] - 5.75), side="R")
    sc.label(2, "支点孔（两版一样）", (L.uf + dx, yb, -d["F"]), side="R")
    sc.label(3, "线从这个角出来", (L.uf - dx - 4.5, yb + 0.7, d["zh"] - 0.6), side="R")
    sc.label(4, "墙角的线槽\n（红的是线）", (d["xs"] - dx + 0.4, yb, d["zc"]), side="R")
    sc.label(5, "方口 %.1f × %.1f\n横过来、靠墙角" % (L.wire_hole_w, L.wire_hole_l), (L.uf - dx, yb, (d["zq"] + d["zt"]) / 2), side="R")
    return sc


def _forearm_v2():
    """2026-12-12 上午那一版（槽底正中 8 × 11.5 的出线口，没有线槽）。只给对比图用。"""
    from build123d import Solid
    d = _fore_dims()
    f = A.part("forearm")
    w = sc9.width / 2 + A.G
    ya, yb = d["ya"], L.y_wsb
    x0, x1 = d["x0"], d["x0"] + L.fore_w
    # 把 v3 新挖的地方补回去，再挖 v2 的口
    fill = A.bx(x0, x1, ya, yb, d["zh"] - 3.5, d["zp"] + 1.6)                                   # 槽底板
    fill += A.bx(x0, d["xs"], yb - 0.01, yb + L.wire_ch_up + 0.01, d["zh"] - 3.5, d["zt"])      # 侧壁
    fill += A.bx(d["xs"], d["xs"] + L.wire_pocket_w + 0.01, yb - 0.01, yb + L.wire_ch_up + 0.01, d["zh"] - L.wire_pocket_d - 0.01, d["zh"])
    fill &= A.cy(L.wrist_r - 0.81, ya, yb + 5, x=L.uf, z=-d["F"]) + A.bx(x0, x1, ya, yb + 5, -d["F"], 0)
    fill -= A.bx(L.uf - w, L.uf + w, yb, yb + 20, d["zh"], d["zt"])
    s = f + fill
    s -= A.bx(L.uf - 4.0, L.uf + 4.0, ya - 1, yb + 0.1, d["zt"] - 11.5, d["zt"])
    s -= A.cy(L.pivot_r + 0.2, ya - 1, yb + 0.1, x=L.uf, z=-d["F"])
    return s


@scene("改动-05-手掌夹爪舵机走线")
def c05():
    """手掌翻过来从后下方看：夹爪舵机的线从靠外那头的底角出来，在耳朵底下的空腔里往后，从后壁的出线缺口出去。"""
    sc = Scene("", view=(-62, -38), pad=(0.27, 0.27, 0.13, 0.07), tag="手掌 v3：从后下方看，夹爪舵机的线怎么走")
    pm = A.part("palm")
    sc.add("palm", pm, "yellow", "ctx")
    sc.add("servo", Pos(L.a_x, L.hs, L.y_gst) * A.part("sc09_body"), "dark", "ctx")
    for k, p in enumerate(CK.grip_wire_paths()):
        q = p + [(p[-1][0], p[-1][1] - 9, p[-1][2])]
        sc.add("gw%d" % k, CK._tube(q, sc9.cable_d / 2), "red", "new")
    gx = L.a_x - sc9.axis_off
    nx, zb = gx + sc9.length / 2 + A.G, L.y_gsb
    sc.label(1, "线从舵机这个底角出来\n（输出轴这一头，靠外）", (nx, L.hs + 4.5, zb + 0.5), side="R")
    sc.label(2, "耳朵底下的空腔\n线贴着舵机端面往后走", (nx + 2, L.hs - 1, zb + 1), side="R")
    sc.label(3, "后壁的出线缺口 6×4.5\n底下敞开，线从下面按进去\n压到口子顶上，胶带或热熔胶固定", (nx + 2, L.palm_rear, zb + 2.5), side="R")
    sc.label(5, "手掌（底朝上）", (-L.palm_hw + 6, L.palm_rear + 10, zb), side="L")
    return sc
