"""阶段 1 的履带试装件：链节（三档销孔）、试装驱动轮（三档齿窝间隙）、正式驱动轮、导向轮、履带试验架。

单位 mm。每个零件都按“打印时的摆放”建模：Z=0 是贴热床的那一面。
链节坐标：X 是履带前进方向，Y 是履带宽度方向，Z=0 是着地面（贴热床），往上是朝轮子的一面。
"""
import math
from dataclasses import dataclass

from build123d import (Axis, Box, Circle, Cylinder, Plane, Polygon, Pos, Rectangle, RegularPolygon, Rot, Text,
                       chamfer, extrude, fillet, loft, offset)


@dataclass
class TrackParams:
    pitch: float = 14.0          # 节距
    width: float = 38.0          # 履带宽
    plate_t: float = 3.2         # 链节板厚
    pin_z: float = 4.4           # 销轴中心离着地面
    barrel_r: float = 2.75       # 铰链筒半径（外径 5.5）
    pin_d: float = 2.0           # 钢销直径
    pin_len: float = 36.0
    hole_tight: float = 2.15     # 外侧两个筒的孔：销压进去不跑。12-10 定：盘 1v2 的 1 个坑（紧 2.15）销要用东西顶才出来，2.20 稍用力就拔出。
    #                              P1S 打 PETG 小孔约缩 0.2 到 0.25（第一轮 2.0 插不进）
    hole_loose: float = 2.30     # 其余筒的孔：销在里面转。12-10 定：2.30 那串提起来每节直直垂下、左右晃看不出错开；2.25 偏涩
    gap_x: float = 0.4           # 相邻两节之间沿前进方向的缝
    gap_y: float = 0.25          # 铰链筒之间的侧向缝
    lug_out: float = 6.5         # 前端外侧两个筒的宽
    lug_mid: float = 8.0         # 前端中间的筒、后端两个筒的宽
    guide_h: float = 6.5         # 导向齿高
    guide_w: float = 5.0         # 导向齿根宽
    guide_l: float = 6.0         # 导向齿根长
    teeth: int = 11
    pocket_c: float = 0.3        # 齿窝比铰链筒每边大多少。12-10 定 0.3（0.2 / 0.3 / 0.4 手上试不出差别，装整条履带跑时跳齿或卡顿再调）
    wheel_w: float = 26.0        # 轮子总宽：两片各 10，中间 6 的槽给导向齿
    groove_w: float = 6.0
    core_r: float = 17.5         # 槽底半径
    # 联轴器（6 mm 孔法兰联轴器）：法兰外径 22，四个 M3 孔，孔距 16（对角）。12-09 实测：内孔 6、孔约 2.8（M3 螺纹）、孔距 16，对得上
    # 电机 JGB37-520 12-09 实测：轴尖到齿轮箱前端面 15.14（含小圆台）。墙厚 7，轴伸出墙面 8.1，插进联轴器约 6.6（联轴器离墙 1.5），不用改
    flange_pcd: float = 16.0
    flange_len: float = 12.5     # 联轴器总长（法兰加轴套）
    # 导向轮轴承 624ZZ：4 × 13 × 5
    brg_od: float = 13.0
    brg_w: float = 5.0
    brg_fit: float = 0.1         # 轴承座直径比轴承大多少

    @property
    def pitch_r(self):
        return self.pitch / (2 * math.sin(math.pi / self.teeth))

    @property
    def tip_r(self):
        """齿顶半径：比链节板内面在弦中点的位置低 0.5。"""
        return self.pitch_r * math.cos(math.pi / self.teeth) + (self.pin_z - self.plate_t) - 0.55

    @property
    def rim_r(self):
        """导向轮轮面半径：托着铰链筒。"""
        return self.pitch_r - self.barrel_r - 0.15


def prism_y(sketch, y0, y1):
    """把 XZ 平面里的截面（局部 x→X，局部 y→Z）沿 Y 从 y0 拉到 y1。"""
    return Pos(0, y0, 0) * extrude(Plane.XZ * sketch, amount=-(y1 - y0))


def pin_hole(d):
    """横着打的销孔截面：圆加一个小屋顶（水滴形截掉尖），顶上不塌。"""
    r = d / 2
    k = 0.7071 * r
    return Circle(r) + Polygon((-k, k), (k, k), (0.214 * r, 1.2 * r), (-0.214 * r, 1.2 * r), align=None)


def mark_dots(n, x, y, z, r=0.7, depth=0.5, step=2.2):
    """n 个小圆坑当档位记号。"""
    s = None
    for i in range(n):
        c = Pos(x + (i - (n - 1) / 2) * step, y, z - depth / 2 + 0.01) * Cylinder(r, depth)
        s = c if s is None else s + c
    return s


def link(tp: TrackParams, grade=0):
    """一节链节。grade 1/2/3 在内面打 1/2/3 个小坑当记号，0 不打。"""
    P, W, zp, br = tp.pitch, tp.width, tp.pin_z, tp.barrel_r
    xb0, xb1 = br + tp.gap_x, P - br - tp.gap_x                 # 板身的前后沿
    body = Pos((xb0 + xb1) / 2, 0, tp.plate_t / 2) * Box(xb1 - xb0, W, tp.plate_t)
    # 铰链耳的截面：下半是方的（着地面平），上半是圆筒
    def lug_profile(xa, toward):                                 # toward=+1：耳朵从板身往 +X 伸
        x_in = xb1 if toward > 0 else xb0
        x_out = xa + toward * br
        web = Pos((x_in + x_out) / 2, tp.plate_t / 2) * Rectangle(abs(x_out - x_in), tp.plate_t)   # 板身到筒之间：只有板那么厚
        foot = Pos(xa, zp / 2) * Rectangle(2 * br, zp)                                               # 筒下面垫到着地面
        return web + foot + Pos(xa, zp) * Circle(br)
    w_o, w_m, g = tp.lug_out, tp.lug_mid, tp.gap_y
    front = [(-W / 2, -W / 2 + w_o), (-w_m / 2, w_m / 2), (W / 2 - w_o, W / 2)]
    rear = [(-W / 2 + w_o + g, -w_m / 2 - g), (w_m / 2 + g, W / 2 - w_o - g)]
    s = body
    for y0, y1 in front:
        s += prism_y(lug_profile(P, +1), y0, y1)
    for y0, y1 in rear:
        s += prism_y(lug_profile(0, -1), y0, y1)
    # 着地面前后两条棱倒角：绕轮子时不往外顶，第一层也好打
    for xa, sg in ((P, 1), (0, -1)):
        cut = Pos(xa + sg * br, 0, 0) * Rot(0, 45, 0) * Box(1.7, W + 2, 1.7)
        s -= cut
    # 导向齿：内面正中，根 6 × 5，顶 3 × 3，四面都斜
    xm = P / 2
    base = Pos(xm, 0, tp.plate_t - 0.01) * Rectangle(tp.guide_l, tp.guide_w)
    top = Pos(xm, 0, tp.plate_t + tp.guide_h) * Rectangle(3.0, 3.0)
    s += loft([base, top])
    # 销孔：前端外侧两个筒紧，其余松
    s -= Pos(P, 0, zp) * prism_y(pin_hole(tp.hole_loose), -w_m / 2 - 1, w_m / 2 + 1)
    for y0, y1 in (front[0], front[2]):
        s -= Pos(P, 0, zp) * prism_y(pin_hole(tp.hole_tight), y0 - 1, y1 + 1)
    s -= Pos(0, 0, zp) * prism_y(pin_hole(tp.hole_loose), -W / 2, W / 2)
    # 着地面一条横槽，以后粘防滑硅胶条（3 宽 1.2 深）
    s -= Pos(xm, 0, 0.6 - 0.01) * Box(3.0, W - 6, 1.2)
    if grade:
        s -= mark_dots(grade, xm, 11, tp.plate_t)
    return s


def tooth_profile(tp: TrackParams, c=None):
    """齿盘的平面轮廓：齿顶圆减去 11 个托住铰链筒的圆窝，齿顶的尖角磨圆。"""
    c = tp.pocket_c if c is None else c
    s = Circle(tp.tip_r)
    for i in range(tp.teeth):
        a = 2 * math.pi * i / tp.teeth
        s -= Pos(tp.pitch_r * math.cos(a), tp.pitch_r * math.sin(a)) * Circle(tp.barrel_r + c)
    return offset(offset(s, -0.5), 0.5)


def label(txt, size, depth, x, y, z):
    """刻在顶面上的字。"""
    return Pos(x, y, z - depth) * extrude(Text(txt, size), depth + 0.01)


def test_sprocket(tp: TrackParams, c, t=8.0):
    """薄的试装驱动轮：只为了手上绕着试齿窝松紧。顶面刻着间隙数。"""
    s = extrude(tooth_profile(tp, c), t)
    s -= Cylinder(2.15, 3 * t)
    s -= label("%.1f" % c, 7, 0.6, 0, 10.5, t)
    return s


def wheel_half(tp: TrackParams, kind, side):
    """轮子的一半（轮面朝下贴热床打，槽底那一截在上面）。两半背靠背用螺丝拉在一起。
    kind："drive" 驱动轮（带齿），"idler" 导向轮（光面，带轴承座）。
    side："A" 靠电机（墙）的一半，"B" 外面的一半。"""
    w = (tp.wheel_w - tp.groove_w) / 2                            # 一片的宽：10
    h = w + tp.groove_w / 2                                       # 一半的总高：13
    if kind == "drive":
        s = extrude(tooth_profile(tp), w)
    else:
        s = Pos(0, 0, w / 2) * Cylinder(tp.rim_r, w)
        s = chamfer(s.edges().sort_by(Axis.Z)[0], 0.6)
    s += Pos(0, 0, w + tp.groove_w / 4) * Cylinder(tp.core_r, tp.groove_w / 2)
    if kind == "drive":
        # 四颗 M3 穿过两半拧进联轴器的法兰；B 半外面沉头
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            x, y = tp.flange_pcd / 2 * math.cos(a), tp.flange_pcd / 2 * math.sin(a)
            s -= Pos(x, y, h / 2) * Cylinder(1.7, h + 1)
            if side == "B":
                s -= Pos(x, y, 1.6 - 0.01) * Cylinder(3.1, 3.2)
        if side == "A":
            s -= Pos(0, 0, h / 2) * Cylinder(3.4, h + 1)          # 电机轴伸进来的让位孔
        else:
            s -= Pos(0, 0, h / 2) * extrude(RegularPolygon(6.6 / 2, 6, major_radius=False), h + 1, both=True)  # 6.35 六角批头
    else:
        s -= Pos(0, 0, tp.brg_w / 2 - 0.01) * Cylinder((tp.brg_od + tp.brg_fit) / 2, tp.brg_w)   # 轴承座（朝外的一面）
        s -= Pos(0, 0, h / 2) * Cylinder(4.6, h + 1)                                              # 中间通孔，轴套从这里过
        for i in range(3):                                                                         # 三颗 M3×20 把两半拉住
            a = i * 2 * math.pi / 3
            x, y = 11.5 * math.cos(a), 11.5 * math.sin(a)
            s -= Pos(x, y, h / 2) * Cylinder(1.7, h + 1)
            if side == "B":
                s -= Pos(x, y, 1.7 - 0.01) * Cylinder(3.1, 3.4)
            else:
                s -= Pos(x, y, -0.01) * extrude(RegularPolygon(5.8 / 2, 6, major_radius=False), 5.0)        # M3 螺母窝（深 5）
    # 两半对齿用的定位：A 半两个小凸台，B 半两个坑
    # B 半是绕 X 轴翻过来扣上去的（角度 a 变成 -a），两个定位不对称，装反了扣不上
    for a in (60.0, 180.0):
        if side == "A":
            s += Rot(0, 0, a) * Pos(14.0, 0, h + 0.9) * Cylinder(2.0, 1.8)
        else:
            s -= Rot(0, 0, -a) * Pos(14.0, 0, h - 1.0) * Cylinder(2.12, 2.01)
    return s


def bearing_spacer(tp: TrackParams):
    """导向轮两个轴承内圈之间的隔套。"""
    L = tp.wheel_w - 2 * tp.brg_w
    return Pos(0, 0, L / 2) * Cylinder(3.4, L) - Cylinder(2.2, 3 * L)


# ---------------- 履带试验架 ----------------
@dataclass
class RigParams:
    axis_z: float = 42.0          # 轮轴离底板上表面
    wall_t: float = 7.0
    base_t: float = 5.0
    center: float = 63.0          # 20 节小圈的两轮中心距
    adj: float = 4.0              # 导向轮前后可调 ±4
    motor_off: float = 7.0        # 电机中心相对出轴的偏心
    standoff: float = 14.0        # 轮子内侧面离墙（联轴器的长度加 1.5）


def slider(tp: TrackParams, rp: RigParams):
    """导向轮的张紧滑块：夹在墙和导向轮之间，M4 轴穿过它，M3 螺丝拉着它调松紧。
    背面有一条榫，卡在墙的长槽里，滑块只能前后滑、不会转。
    局部坐标：X 沿调节方向（+X 是拉紧），Y 是离墙方向（0 贴墙），Z 向上。打印时朝导向轮的那面朝下。"""
    t = rp.standoff - 0.5 - 0.8                                   # 和导向轮之间垫一片 M4 垫片
    s = Pos(5, t / 2, 0) * Box(26, t, 14)                         # x 从 -8 到 18
    s += Pos(0, -1.5, 0) * Box(10, 3.0, 4.1)                      # 榫
    s -= Pos(0, t / 2, 0) * Rot(90, 0, 0) * Cylinder(2.2, 3 * t)   # M4 轴
    s -= Pos(12, 3.5, 0) * Rot(0, 90, 0) * Cylinder(1.7, 14)       # M3 拉杆螺丝
    s -= Pos(14.3, (0.6 + t + 1) / 2, 0) * Box(2.7, t + 1 - 0.6, 5.7)   # M3 螺母槽（从朝导向轮的那面塞进去）
    return Pos(0, 0, t) * Rot(-90, 0, 0) * s                      # 摆成打印姿态：朝导向轮的面贴热床，榫在上


def rig(tp: TrackParams, rp: RigParams):
    """试验架：底板加一面墙。墙背面装电机，正面是驱动轮和导向轮。
    坐标：X 沿两轮连线，Y 是离墙方向（墙在 y -7..0），底板贴热床（Z=0 是底板下表面）。"""
    bt, wt = rp.base_t, rp.wall_t
    zc = rp.axis_z + bt
    x0, x1 = -34.0, 94.0
    top = zc + 22.0
    wall = Pos((x0 + x1) / 2, -wt / 2, top / 2) * Box(x1 - x0, wt, top)
    base = Pos((x0 + x1) / 2, 2.5, bt / 2) * Box(x1 - x0, 95, bt)                        # y 从 -45 到 50
    s = wall + base
    for x in (x0 + 2.5, 30.0, x1 - 2.5):                                                 # 墙背后的三道筋
        rib = Polygon((0, 0), (-36, 0), (0, 40), align=None)
        s += Pos(x, -wt, bt) * extrude(Plane.YZ * rib, 2.5, both=True)
    # 电机：出轴在 (0, zc)，电机中心往 -X 偏 7。出轴凸台孔 13，十二个 M3 孔（两种孔位朝向都能装）
    s -= Pos(0, -wt / 2, zc) * Rot(90, 0, 0) * Cylinder(6.6, wt + 2)
    for i in range(12):
        a = i * math.pi / 6
        s -= Pos(-rp.motor_off + 15.5 * math.cos(a), -wt / 2, zc + 15.5 * math.sin(a)) * Rot(90, 0, 0) * Cylinder(1.7, wt + 2)
    # 导向轮的长槽：滑块的榫（长 10）在里面滑，中心距 center ± adj
    xa, xb = rp.center - rp.adj - 5.2, rp.center + rp.adj + 5.2
    s -= Pos((xa + xb) / 2, -wt / 2, zc + 0.05) * Box(xb - xa, wt + 2, 4.5)      # 槽顶是搭桥打的，多留 0.1
    # 拉杆座：贴着墙，厚 6.5（履带从它外面过）；下面垫一个 45° 的斜坡，不用支撑
    tab = Pos(89, 3.25, zc) * Box(6, 6.5, 21.4)
    wedge = Polygon((0, 0), (6.5, 0), (0, -6.5), align=None)
    tab += Pos(89, 0, zc - 10.7) * extrude(Plane.YZ * wedge, 3, both=True)
    tab -= Pos(89, 3.5, zc) * Rot(0, 90, 0) * Cylinder(1.7, 10)
    s += tab
    # 刻度：墙顶上每 2 mm 一道，中间那道长
    for k in range(-2, 3):
        s -= Pos(rp.center + 2 * k, -wt / 2, top) * Box(0.6, wt if k == 0 else wt / 2, 1.0)
    return s


def drill_bushing():
    """电机没到时用电钻代测：塞进墙上 13 mm 孔里的轴套，六角批头杆从里面过。法兰朝下打。"""
    s = Pos(0, 0, 0.8) * Cylinder(9, 1.6) + Pos(0, 0, 1.6 + 3.4) * Cylinder(6.4, 6.8)
    return s - Cylinder(3.9, 30)
