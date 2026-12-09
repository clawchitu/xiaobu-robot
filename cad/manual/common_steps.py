"""通用页的图：热熔铜螺母怎么压。尺寸取自 cad/stage1/arm.py 的 Tol（孔 4.0、深 6.5）和铜螺母 M3×5×4.2。"""
from build123d import Box, Cylinder, Pos, Rot

import arm as A
import hardware as HW
from illus import ARROW, Scene

SCENES = {}


def scene(name):
    def deco(fn):
        SCENES[name] = fn
        return fn
    return deco


def block(cut=False, w=17.0, h=10.0):
    s = Pos(0, 0, -h / 2) * Box(w, w, h)
    s -= Pos(0, 0, -A.tol.insert_depth / 2 + 0.01) * Cylinder(A.tol.insert_d / 2, A.tol.insert_depth)
    if cut:
        s -= Pos(0, -w / 2, -h / 2) * Box(w + 2, w, h + 2)          # 切掉靠近相机的一半，露出孔
    return s


@scene("通用-铜螺母-01-怎么压")
def s01():
    sc = Scene("", view=(-62, 24), pad=(0.27, 0.27, 0.12, 0.06), tag="铜螺母怎么压", size=(1600, 1000))
    sc.add("block", block(), "gray", "ctx")
    ins = sc.add("insert", HW.insert(), "brass", "new", offset=(0, 0, 9))
    tip = sc.add("tip", Pos(0, 0, 0.5) * HW.iron_tip(), "red", "new", offset=(0, 0, 9 + 12))
    sc.arrow((9, -9, 30), (9, -9, 8), width=13)
    sc.label(1, "打印件上的孔\n（比铜螺母小一点）", (-5, -8.5, -2))
    sc.label(2, "M3 热熔铜螺母\n外径 4.2、长 5", (1.5, -1.5, 9 - 2.5))
    sc.label(3, "烙铁 + M3 压头\n220–240 度起", (2, -2, 9 + 12 + 16))
    sc.note("竖直往下\n轻轻压", (9, -9, 19), dx=150, dy=0, size=34)
    return sc


@scene("通用-铜螺母-02-压完的四种样子")
def s02():
    sc = Scene("", view=(-90, 24), pad=(0.04, 0.04, 0.16, 0.30), tag="压完看这里（切开看）", size=(1600, 900))
    cases = [(0.0, 0.0, "ok", "齐平\n和表面一样高"), (0.0, 9.0, "no", "歪了\n螺丝会拧斜"), (1.6, 0.0, "no", "没压到底\n凸出来"), (-1.6, 0.0, "no", "压太深\n陷进去")]
    for i, (dz, tilt, kind, text) in enumerate(cases):
        x = i * 27.0
        sc.add("blk%d" % i, Pos(x, 0, 0) * block(cut=True), "gray", "ctx")
        sc.add("ins%d" % i, Pos(x, 0, dz) * Rot(0, tilt, 0) * HW.insert(), "brass", "new")
        sc.mark(kind, (x, 0, 0), dy=-150, r=40)
        sc.note(text, (x, -8.5, -10), dy=105, size=36)
    return sc
