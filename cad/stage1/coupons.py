"""阶段 1 的公差试片：每种配合三档松紧，打出来实际试，挑最合适的一档。Z=0 贴热床。"""
import math

from build123d import Box, Cylinder, Pos, RegularPolygon, Rot, extrude

from track import label


def plate_holes():
    """一块板上四排：M3 过孔、热熔铜螺母孔、轴承座（624，外径 13）、M3 方螺母槽。每排三档，旁边刻着尺寸。"""
    L, W, T = 96.0, 62.0, 8.0
    s = Pos(L / 2, W / 2, T / 2) * Box(L, W, T)
    xs = (30.0, 54.0, 78.0)
    rows = [("M3", 52.0, (3.2, 3.4, 3.6)), ("NUT", 38.0, (3.8, 4.0, 4.2)), ("BRG", 20.0, (13.0, 13.1, 13.2))]
    for name, y, ds in rows:
        s -= label(name, 5, 0.6, 9, y, T)
        for x, d in zip(xs, ds):
            if name == "M3":
                s -= Pos(x, y, T / 2) * Cylinder(d / 2, T + 2)
            elif name == "NUT":                                   # 铜螺母外径 4.2、长 5：孔深 6.5，口上倒一点角好对正
                s -= Pos(x, y, T - 3.25 + 0.01) * Cylinder(d / 2, 6.5)
                s -= Pos(x, y, T - 0.3) * Cylinder(d / 2 + 0.4, 0.62)
            else:                                                 # 轴承座深 5，底下留通孔方便顶出来
                s -= Pos(x, y, T - 2.5 + 0.01) * Cylinder(d / 2, 5.0)
                s -= Pos(x, y, T / 2) * Cylinder(4.5, T + 2)
            s -= label(("%.1f" % d), 3.6, 0.6, x + (11.5 if name == "BRG" else 7.5), y, T)
    # 方螺母槽（M3 方螺母 5.5 × 5.5 × 1.8）：从板的前沿（y=0）横着插进去，上面有 M3 过孔
    s -= label("SQ", 5, 0.6, 9, 5.5, T)
    for x, (w, t) in zip(xs, ((5.6, 2.0), (5.8, 2.2), (6.0, 2.4))):
        s -= Pos(x, 4.0 - 0.01, 4.0) * Box(w, 8.0, t)
        s -= Pos(x, 4.5, T / 2) * Cylinder(1.7, T + 2)
        s -= label("%.1f" % w, 3.6, 0.6, x + 7.5, 5.5, T)
    return s


def servo_frame(kind):
    """舵机槽：三个矩形窗口，每边间隙 0.15 / 0.25 / 0.35。kind："big" 是 STS3215（实测 45.2 × 24.85），"small" 是 SC09（23.2 × 12.0）。"""
    a, b = (45.2, 24.85) if kind == "big" else (23.2, 12.0)
    T, wall = 5.0, 4.0
    cs = (0.15, 0.25, 0.35)
    L = 3 * (a + 0.7) + 4 * wall
    W = b + 0.7 + 2 * wall + 7
    s = Pos(L / 2, W / 2, T / 2) * Box(L, W, T)
    for i, c in enumerate(cs):
        x = wall + (a + 0.7) / 2 + i * (a + 0.7 + wall)
        s -= Pos(x, wall + (b + 0.7) / 2, T / 2) * Box(a + 2 * c, b + 2 * c, T + 2)
        s -= label("%.2f" % c, 4, 0.6, x, W - 4.0, T)
    return s


def snap_base():
    """卡扣试片的座：三个方窗，卡钩从上面插进去，钩住窗下沿。"""
    L, W, T = 60.0, 16.0, 7.0
    s = Pos(L / 2, W / 2, T / 2) * Box(L, W, T)
    for i in range(3):
        s -= Pos(12 + i * 18, W / 2, T / 2) * Box(8.3, 4.3, T + 2)
    # 垫高的两条腿，卡钩头有地方伸出去
    for x in (2.0, L - 2.0):
        s += Pos(x, W / 2, T + 3.0) * Box(4.0, W, 6.0)
    return s


def snap_hook(catch):
    """一个卡钩：两片悬臂，头上各有一个倒钩，倒钩凸出 catch（0.6 / 0.9 / 1.2）。侧躺着打（厚度方向朝上）。
    局部：X 是窗的长方向（8），Z 是打印高度（钩厚 4），Y 是插入方向。"""
    w, t, arm, tk = 8.0, 4.0, 14.0, 1.2
    s = Pos(0, -2.0, t / 2) * Box(14.0, 4.0, t)                   # 把手
    for sg in (-1, 1):
        x = sg * (w / 2 - tk / 2)
        s += Pos(x, arm / 2, t / 2) * Box(tk, arm, t)             # 悬臂
        # 倒钩：一个斜坡
        pts = [(0, 0), (catch, 0), (0, 3.5)]
        from build123d import Polygon
        hook = extrude(Polygon(*pts, align=None), t)
        if sg < 0:
            hook = Rot(0, 180, 0) * Pos(0, 0, -t) * hook
        s += Pos(sg * (w / 2), 7.15, 0) * hook            # 座厚 7：插到底时倒钩正好过窗的下沿
    n = {0.6: 1, 0.9: 2, 1.2: 3}[catch]
    for i in range(n):
        s -= Pos(-3 + i * 3, -2.0, t - 0.25) * Cylinder(0.8, 0.52)
    return s
