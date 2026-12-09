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
PORT_U = U1 + sts.t_body + sts.bump_rear
PORT_Z = EZ + 24.0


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
