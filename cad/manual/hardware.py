"""教程图里用到的买来的小件：螺丝、螺母、垫片、轴承、销、铜螺母、电机、联轴器。
只为了画图，外形按标准件的名义尺寸，不用来出打印文件。

每个件都建在原点：螺丝的头在 +Z 一侧，头底下的台面在 Z=0，螺杆朝 -Z。用 place() 摆到位。
"""
import math

from build123d import Box, Cone, Cylinder, Plane, Pos, RegularPolygon, Rot, chamfer, extrude, fillet, Axis

HEAD = {2: (3.8, 2.0, 1.5), 2.5: (4.5, 2.5, 2.0), 3: (5.5, 3.0, 2.5), 4: (7.0, 4.0, 3.0)}     # 内六角圆柱头：头径、头高、六角对边


def place(solid, at, z_dir=(0, 0, 1), x_dir=None):
    """把建在原点的件摆到 at：它的 +Z 对着 z_dir。"""
    z = _norm(z_dir)
    if x_dir is None:
        x_dir = (1, 0, 0) if abs(z[0]) < 0.9 else (0, 1, 0)
        d = sum(a * b for a, b in zip(x_dir, z))
        x_dir = tuple(a - d * b for a, b in zip(x_dir, z))
    return Plane(origin=tuple(at), x_dir=_norm(x_dir), z_dir=z).location * solid


def _norm(v):
    n = math.sqrt(sum(a * a for a in v))
    return tuple(a / n for a in v)


def cap_screw(d, length):
    """内六角圆柱头螺丝 Md × length。"""
    hd, hk, s = HEAD[d]
    head = Pos(0, 0, hk / 2) * Cylinder(hd / 2, hk)
    head = chamfer(head.edges().sort_by(Axis.Z)[-1], hk * 0.12)
    head -= Pos(0, 0, hk - hk * 0.3) * extrude(RegularPolygon(s / 2, 6, major_radius=False), hk)
    shank = Pos(0, 0, -length / 2) * Cylinder(d / 2, length)
    shank = chamfer(shank.edges().sort_by(Axis.Z)[0], d * 0.15)
    return head + shank


def pan_screw(d, length, head_d=None):
    """十字圆头自攻螺丝（尖尾）。"""
    hd = head_d or d * 1.9
    hk = d * 0.7
    head = Pos(0, 0, hk / 2) * Cylinder(hd / 2, hk)
    head = fillet(head.edges().sort_by(Axis.Z)[-1], hk * 0.6)
    head -= Pos(0, 0, hk) * Box(hd * 0.6, d * 0.22, hk * 0.8)
    head -= Pos(0, 0, hk) * Box(d * 0.22, hd * 0.6, hk * 0.8)
    tip = d * 0.9
    shank = Pos(0, 0, -(length - tip) / 2) * Cylinder(d / 2, length - tip)
    cone = Pos(0, 0, -(length - tip) - tip / 2) * Rot(180, 0, 0) * Cone(d / 2, 0.15, tip)
    return head + shank + cone


def nut(d, af=None, h=None):
    """六角螺母。原点在一个端面的中心，往 +Z 长。"""
    af = af or {3: 5.5, 4: 7.0}[d]
    h = h or {3: 2.4, 4: 3.2}[d]
    s = extrude(RegularPolygon(af / 2, 6, major_radius=False), h)
    return s - Cylinder(d / 2, 4 * h)


def nyloc_nut(d=4):
    """防松螺母（带尼龙圈）：比普通螺母高，一头是圆的。"""
    af, h = {3: 5.5, 4: 7.0}[d], {3: 4.0, 4: 5.0}[d]
    s = extrude(RegularPolygon(af / 2, 6, major_radius=False), h * 0.65)
    s += Pos(0, 0, h * 0.65 + h * 0.175) * Cylinder(af / 2 * 0.92, h * 0.35)
    return s - Cylinder(d / 2, 4 * h)


def washer(inner, outer, t=0.8):
    return Pos(0, 0, t / 2) * (Cylinder(outer / 2, t) - Cylinder(inner / 2, 2 * t))


def bearing(od=13.0, bore=4.0, w=5.0):
    """624ZZ 这类小轴承：外圈、内圈、两面凹进去一点的防尘盖。原点在一个端面中心，往 +Z 长。"""
    s = Pos(0, 0, w / 2) * (Cylinder(od / 2, w) - Cylinder(bore / 2, 2 * w))
    ro, ri = od / 2 - 1.1, bore / 2 + 1.0
    for z in (0.2, w - 0.2):
        s -= Pos(0, 0, z) * (Cylinder(ro, 0.41) - Cylinder(ri, 1))
    return s


def pin(d, length):
    """圆柱销，轴线沿 Z，中心在原点。"""
    s = Cylinder(d / 2, length)
    return chamfer(s.edges(), d * 0.12)


def insert(od=4.2, length=5.0, thread=3.0):
    """热熔铜螺母：滚花用几道环槽示意。原点在顶面中心，往 -Z 长。"""
    s = Pos(0, 0, -length / 2) * Cylinder(od / 2, length)
    for z in (-1.2, -2.5, -3.8):
        s -= Pos(0, 0, z) * (Cylinder(od / 2 + 1, 0.45) - Cylinder(od / 2 - 0.3, 1))
    s -= Cylinder(thread / 2 - 0.25, 3 * length)
    return s


def iron_tip(d=3.0):
    """烙铁的铜螺母压头（示意）：前面一小段细的导向头，后面粗。尖朝 -Z，肩在 Z=0。"""
    s = Pos(0, 0, -1.5) * Cylinder(d / 2 - 0.3, 3.0)
    s += Pos(0, 0, 4.0) * Cylinder(2.6, 8.0)
    s += Pos(0, 0, 8.0 + 14.0) * Cylinder(3.4, 28.0)
    return s


def motor_jgb37(length=57.0):
    """JGB37-520 减速电机（示意）。出轴沿 +Z，出轴那一面（贴墙的面）在 Z=0；出轴偏在 X=+7（电机中心在原点）。"""
    box = 22.0
    s = Pos(0, 0, -box / 2) * Cylinder(18.5, box)                     # 减速箱
    s += Pos(0, 0, -box - (length - box) / 2) * Cylinder(16.5, length - box)   # 电机
    s += Pos(0, 0, -length - 5.0) * Cylinder(13.0, 10.0)             # 编码器
    s += Pos(7, 0, 2.5) * Cylinder(6.0, 5.0)                          # 出轴凸台
    shaft = Pos(7, 0, 5 + 8) * Cylinder(3.0, 16.0)
    shaft -= Pos(7 + 2.5 + 2, 0, 5 + 8 + 2) * Box(4, 8, 14)            # D 形轴的平面
    s += shaft
    for i in range(6):
        a = math.radians(30 + 60 * i)
        s -= Pos(15.5 * math.cos(a), 15.5 * math.sin(a), 0) * Cylinder(1.3, 8)
    return s


def coupling(flange_d=22.0, flange_t=2.5, hub_d=12.0, total=12.5, pcd=16.0):
    """6 mm 孔法兰联轴器（示意）。法兰外表面在 Z=0，轴套朝 -Z。"""
    s = Pos(0, 0, -flange_t / 2) * Cylinder(flange_d / 2, flange_t)
    s += Pos(0, 0, -total / 2) * Cylinder(hub_d / 2, total)
    s -= Cylinder(3.0, 4 * total)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        s -= Pos(pcd / 2 * math.cos(a), pcd / 2 * math.sin(a), 0) * Cylinder(1.5, 4 * total)
    s -= Pos(hub_d / 2, 0, -total + 4.0) * Rot(0, 90, 0) * Cylinder(1.5, hub_d)      # 顶丝孔
    return s


def hex_rod(af=6.35, length=75.0):
    """六角批头杆，沿 Z，一头在原点往 +Z 长。"""
    return extrude(RegularPolygon(af / 2, 6, major_radius=False), length)
