"""阶段 2 的打印件：桌面电源托板、树莓派座、降压模块座、总闸和开关面板。

所有零件都按打印姿态画：Z=0 贴热床，单位毫米。

安装接口（这一阶段定下来，以后车身、底盘照着留孔）：
- 托板是 20 mm 网格的孔板，每个网格点一个 M3 过孔。
- 每个座子的安装孔都落在 20 mm 网格上（孔距是 20 的整数倍），用 M3 × 10 从上面穿过座子，自攻拧进托板底下的小圆柱（不用螺母）。
- 搬上车的时候，车上在同样的孔位留 M3 热熔铜螺母（柱高不少于 6，螺丝换 M3 × 6 或 M3 × 8），座子连同捆在上面的模块原样拧上去。
"""
import math
import os
import sys
from dataclasses import dataclass

from build123d import Axis, Box, Cylinder, Plane, Pos, RegularPolygon, Rot, Text, extrude, fillet

GRID = 20.0                 # 网格孔距
M3_HOLE = 3.4               # M3 过孔（阶段 1 公差试片选定后可改）
M3_TAP = 2.8                # M3 自攻进 PETG 的底孔
M3_HEAD_D, M3_HEAD_H = 6.2, 3.0   # M3 圆柱头（外径 5.5）留的沉孔
M25_PILOT = 2.2             # M2.5 自攻 / 铜柱外螺纹拧进去的孔
M25_NUT_AF = 5.3            # M2.5 螺母对边 5.0，留 0.3
ZIP_W, ZIP_T = 3.4, 2.0     # 扎带孔：扎带宽 2.5、厚约 1


def label(txt, size, depth, x, y, z):
    """刻在顶面上的字。"""
    return Pos(x, y, z - depth) * extrude(Text(txt, size), depth + 0.01)


def rrect(w, d, t, r):
    """圆角矩形板，底面在 Z=0，中心在原点。"""
    s = Pos(0, 0, t / 2) * Box(w, d, t)
    r = min(r, w / 2 - 0.01, d / 2 - 0.01)
    if r > 0.05:
        s = fillet(s.edges().filter_by(Axis.Z), r)
    return s


def hole(x, y, d, h=50.0):
    return Pos(x, y, 0) * Cylinder(d / 2, 2 * h)


# ---------------------------------------------------------------- 电源托板
@dataclass
class TrayParams:
    nx: int = 12            # 网格点：X 方向 12 列
    ny: int = 10            # Y 方向 10 行
    deck_t: float = 2.0     # 面板厚
    rim_h: float = 10.0     # 连边框总高：螺丝尾巴碰不到桌面
    rim_t: float = 2.0
    win: float = 15.0       # 网格之间的方窗（横梁宽 5）
    win_r: float = 5.0
    boss_d: float = 7.0     # 网格点底下的小圆柱，M3 自攻拧进去
    boss_h: float = 6.0     # 连面板一起 6 mm：M3 × 10 穿过 2.5~3 的座子底板，拧进去约 6.5


def tray(tp: TrayParams = TrayParams()):
    """电源托板。打印时面板朝下贴热床（用的时候翻过来，平的那面朝上，边框是腿）。
    外形 240 × 200，网格点离边 10 mm。"""
    W, D = tp.nx * GRID, tp.ny * GRID
    s = Pos(W / 2, D / 2, 0) * rrect(W, D, tp.deck_t, 6)
    # 方窗：网格点之间
    for i in range(tp.nx - 1):
        for j in range(tp.ny - 1):
            cx, cy = GRID * (i + 1), GRID * (j + 1)
            s -= Pos(cx, cy, -1) * rrect(tp.win, tp.win, tp.deck_t + 2, tp.win_r)
    # 网格点：底下一根小圆柱（打印时朝上长），M3 自攻拧进去，不用螺母
    for i in range(tp.nx):
        for j in range(tp.ny):
            x, y = GRID * (i + 0.5), GRID * (j + 0.5)
            s += Pos(x, y, tp.boss_h / 2) * Cylinder(tp.boss_d / 2, tp.boss_h)
            s -= hole(x, y, M3_TAP)
            s -= Pos(x, y, 0) * Cylinder(M3_TAP / 2 + 0.4, 0.8)            # 孔口倒一点角，好对正
    # 边框（用的时候是腿）
    outer = Pos(W / 2, D / 2, 0) * rrect(W, D, tp.rim_h, 6)
    inner = Pos(W / 2, D / 2, -1) * rrect(W - 2 * tp.rim_t, D - 2 * tp.rim_t, tp.rim_h + 2, 6 - tp.rim_t)
    s += outer - inner
    # 两条加强筋（沿长边方向，从方窗正中穿过，不挡网格点和底下的螺母）
    for j in (3, 7):
        y = GRID * j
        s += Pos(W / 2, y, tp.rim_h / 2) * Box(W - 2 * tp.rim_t, 2.0, tp.rim_h)
    # 边框四边各开两个走线口，线可以从托板底下走
    for x in (W * 0.3, W * 0.7):
        for y in (0, D):
            s -= Pos(x, y, tp.deck_t + (tp.rim_h - tp.deck_t) / 2 + 1) * Box(24, 8, tp.rim_h - tp.deck_t)
    for y in (D * 0.3, D * 0.7):
        for x in (0, W):
            s -= Pos(x, y, tp.deck_t + (tp.rim_h - tp.deck_t) / 2 + 1) * Box(8, 24, tp.rim_h - tp.deck_t)
    return s


# ---------------------------------------------------------------- 树莓派座
@dataclass
class PiParams:
    w: float = 88.0         # 座子外形（X 沿树莓派长边），比树莓派宽 3 mm，比整机模型里的占位块还窄
    d: float = 60.0         # 和树莓派一样高（56 加 4），到车上不碰车身底和身体板
    t: float = 3.0
    holes: tuple = ((-30, -20), (-30, 20), (10, -20), (10, 20))   # 安装孔：40 × 40，在树莓派底下，要先拿下树莓派才拧得到
    cbore: float = 1.8      # 安装孔的螺丝头沉下去 1.8，头顶只比底板高 1.2
    pcb_w: float = 85.0     # 树莓派 5：85 × 56，孔距 58 × 49，孔离板边 3.5
    pcb_d: float = 56.0
    pi_hole_dx: float = 58.0
    pi_hole_dy: float = 49.0
    pi_hole_edge: float = 3.5
    post_d: float = 6.0     # 树莓派孔周围的禁区约 6.2
    post_h: float = 5.0     # 板子底下留 5 mm：螺丝头顶到板子底面还有 3.8，背面焊点（约 1.5）碰不到
    shift_x: float = 0.0    # 树莓派在座子上居中


def pi_post_xy(pp: PiParams = PiParams()):
    x0 = -pp.pcb_w / 2 + pp.pi_hole_edge + pp.shift_x
    return [(x0 + dx, s * pp.pi_hole_dy / 2) for dx in (0, pp.pi_hole_dx) for s in (-1, 1)]


def pi_seat(pp: PiParams = PiParams()):
    """树莓派座：平板加四根矮柱。树莓派（连同上面叠的 M.2 扩展板）用扩展板配的铜柱固定在矮柱上。
    矮柱孔 2.8 是通孔，背面有六角槽：铜柱是“一头螺杆”的，螺杆穿过来背面拧 M2.5 螺母；
    铜柱两头都是螺孔的，从背面穿 M2.5 × 10 螺丝，螺丝头沉在六角槽里。"""
    from build123d import Cone
    s = rrect(pp.w, pp.d, pp.t, 6)
    posts = pi_post_xy(pp)
    for x, y in posts:
        s += Pos(x, y, pp.t + pp.post_h / 2) * Cylinder(pp.post_d / 2, pp.post_h)
        s += Pos(x, y, pp.t + 1.25) * Cone(4.5, pp.post_d / 2, 2.5)             # 柱脚加粗
    for x, y in posts:
        s -= hole(x, y, 2.8)
        s -= Pos(x, y, -0.01) * extrude(RegularPolygon(M25_NUT_AF / 2, 6, major_radius=False), 2.0)
    # 通风窗：安装孔之间一个，两头各一个
    s -= Pos(-10, 0, -1) * rrect(28, 28, pp.t + 2, 4)
    s -= Pos(28, 0, -1) * rrect(16, 36, pp.t + 2, 4)
    # 安装孔，螺丝头沉下去
    for x, y in pp.holes:
        s -= hole(x, y, M3_HOLE)
        s -= Pos(x, y, pp.t - pp.cbore + 5) * Cylinder(M3_HEAD_D / 2, 10)
    s -= label("PI5", 4, 0.5, -10, -24, pp.t)
    return s


# ---------------------------------------------------------------- 模块座（降压、UBEC）
@dataclass
class CradleParams:
    inner_l: float          # 放模块的地方：长、宽
    inner_w: float
    lip_h: float            # 围边高
    holes: tuple            # 安装孔 (x, y)，都在 20 mm 网格上
    tag: str = ""
    base_t: float = 2.5
    wall: float = 2.0
    ties: tuple = ()        # 扎带的位置（沿长边）


# 安装孔在两头的耳朵上，模块捆着也拧得到；两种座子孔距一样（60），换着用
UBEC = CradleParams(inner_l=50.0, inner_w=30.0, lip_h=6.0, holes=((-30, 0), (30, 0)), tag="6V", ties=(-16.0, 0.0, 16.0))
BUCK = CradleParams(inner_l=44.0, inner_w=26.0, lip_h=4.0, holes=((-30, 0), (30, 0)), tag="5V", ties=(-14.0, 0.0, 14.0))


def cradle(cp: CradleParams):
    """模块座：底板加矮围边，模块放进去用扎带捆。两头的围边中间断开，进出线。
    扎带的口开在围边上（三道，长短模块都捆得住），扎带贴着模块两侧下去，沿底面的浅槽绕过去。
    模块尺寸各家不一样，按商品页常见的最大尺寸留了地方。"""
    L, Wd = cp.inner_l + 2 * cp.wall, cp.inner_w + 2 * cp.wall
    s = rrect(L, Wd, cp.base_t, 3)
    ear = max(abs(x) for x, _ in cp.holes) + 5.5
    s += rrect(2 * ear, 11, cp.base_t, 5.5)                        # 两头的耳朵
    # 围边
    rim = rrect(L, Wd, cp.base_t + cp.lip_h, 3) - Pos(0, 0, cp.base_t) * rrect(cp.inner_l, cp.inner_w, cp.lip_h + 1, 1)
    gap = cp.inner_w * 0.6
    for sx in (-1, 1):                                           # 两头进出线的口
        rim -= Pos(sx * (L / 2), 0, cp.base_t + cp.lip_h / 2 + 0.5) * Box(2 * cp.wall + 2, gap, cp.lip_h + 1)
    s += rim
    # 扎带：围边上开口（连底板一起），底面一道浅槽连起来，扎带绕到底下不会把座子垫起来
    for x in cp.ties:
        for sy in (-1, 1):
            s -= Pos(x, sy * (cp.inner_w / 2 + cp.wall / 2 - 0.3), 0) * Box(ZIP_W, cp.wall + 0.6, 40)
        s -= Pos(x, 0, 0) * Box(ZIP_W + 0.4, Wd + 2, 2 * 1.2)                   # 底面的槽深 1.2
    for x, y in cp.holes:
        s -= hole(x, y, M3_HOLE)
    if cp.tag:                                                   # 字刻在一侧围边的顶上
        s -= label(cp.tag, 1.8, 0.4, -cp.inner_l / 4 - 3, -(cp.inner_w / 2 + cp.wall / 2), cp.base_t + cp.lip_h)
    return s


# ---------------------------------------------------------------- 总闸和开关面板（桌面用）
@dataclass
class PanelParams:
    w: float = 92.0
    base_d: float = 40.0
    base_t: float = 3.5
    up_h: float = 56.0
    up_t: float = 4.0
    estop_d: float = 16.3       # 16 mm 开孔的蘑菇头急停
    estop_x: float = -20.0
    rocker_w: float = 30.2      # 船型开关开孔：按 15A 带护盖的常见尺寸（KCD4 一类，30 × 22）。到货量了再改
    rocker_h: float = 22.2
    rocker_x: float = 20.0
    z_c: float = 34.0           # 两个开孔中心离底面的高度
    holes: tuple = ((-30, -10), (30, -10), (-30, 10), (30, 10))
    rocker_wall: float = 2.0    # 船型开关的卡扣一般只能卡 2 mm 左右的板：开孔周围从背面挖薄到 2


def switch_panel(pp: PanelParams = PanelParams()):
    """总闸和总开关的桌面面板：L 形，底板拧在托板上，竖板上开急停的圆孔和船型开关的方孔。
    急停要经得起一巴掌：竖板 4 mm 厚，三块三角筋。先把面板拧到托板上，再装急停和开关（底板的螺丝在急停下面）。"""
    s = Pos(0, 0, 0) * rrect(pp.w, pp.base_d, pp.base_t, 4)
    yb = pp.base_d / 2 - pp.up_t / 2                              # 竖板在后沿
    s += Pos(0, yb, pp.up_h / 2) * Box(pp.w, pp.up_t, pp.up_h)
    # 三角筋：在竖板前面，避开两个开孔
    for x in (-pp.w / 2 + 1.5, -4.0, pp.w / 2 - 1.5):          # 中间那块在急停和开关之间
        rib = extrude(Plane.YZ * _tri(22.0, 30.0), 3.0)          # YZ 平面里的三角形，往 +X 拉 3
        s += Pos(x - 1.5, yb - pp.up_t / 2, pp.base_t) * rib
    s -= Pos(pp.estop_x, yb, pp.z_c) * Rot(90, 0, 0) * Cylinder(pp.estop_d / 2, 20)
    s -= Pos(pp.rocker_x, yb, pp.z_c) * Box(pp.rocker_w, 20, pp.rocker_h)
    pk = pp.up_t - pp.rocker_wall
    s -= Pos(pp.rocker_x, pp.base_d / 2 - pk / 2 + 0.01, pp.z_c) * Box(pp.rocker_w + 8, pk, pp.rocker_h + 8)
    for x, y in pp.holes:
        s -= hole(x, y, M3_HOLE)
    return s


def _tri(a, b):
    from build123d import Polyline, make_face
    return make_face(Polyline((0, 0), (-a, 0), (0, b), (0, 0)))


# ---------------------------------------------------------------- 装到车上的位置（给自查用）
# (名字, 零件, 车上的姿态)。车身还没拆件，这里是按总体规划的布局摆的建议位置；
# 阶段 5 拆车身时，车身在这些位置的安装孔上留 M3 铜螺母柱。
def module_box(kind):
    """模块本身的外形（按商品页常见的最大尺寸，放在座子里的样子，底面贴座子底板顶面）。给自查用。"""
    if kind == "pi":       # 树莓派 5 + 主动散热器 + M.2 扩展板：85 × 56，叠起来按 30 算（规划里估 27）
        pp = PiParams()
        z0 = pp.t + pp.post_h
        stack = Pos(pp.shift_x, 0, z0 + 12) * Box(pp.pcb_w, pp.pcb_d, 24)       # 叠起来按 24 算（再厚就顶到肩舵机）
        usb = Pos(pp.shift_x + pp.pcb_w / 2 + 2 + 15, 0, z0 + 10) * Box(30, 50, 18)   # USB 和网口那头插线要的地方
        return stack + usb
    cp = UBEC if kind == "ubec" else BUCK
    h = 16.0 if kind == "ubec" else 15.0
    return Pos(0, 0, cp.base_t + h / 2) * Box(cp.inner_l - 1, cp.inner_w - 1, h)


def robot_poses():
    """返回 [(名字, 座子, 模块外形, 车上的姿态)]。
    只摆树莓派座：它在总体规划里的位置是定的（竖着贴车身后壁）。降压座在车上放哪，阶段 3 定底盘甲板、阶段 5 拆车身时再定。"""
    pp = PiParams()
    # 竖着放在车身后壁里面，柱子朝前（+Y）。后壁上沿往前收，座子背面贴着后壁最靠前的那一点（座子上沿），
    # 下面空出来的 0 到 7 mm 由车身后壁上的螺丝柱补齐。中心高 Z=97，和整机模型的占位块一样
    return [("树莓派座", pi_seat(pp), module_box("pi"), Pos(0, -53.0, 97) * Rot(-90, 0, 0))]
