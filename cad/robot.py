"""整机外形模型 v1 预览（不拆件）。

build(p, pose) 返回一串 (名字, 角色, 实体)。角色决定渲染时的颜色：
  shell 外壳主色 / shell2 面板 / accent 点缀色 / dark 黑色结构件 / glass 烟色护目镜和屏
  eye 眼睛发光 / strip 灯带发光 / text 屏上文字 / red 红色 / lens 摄像头 / item 手里的小东西
  metal 螺丝和连杆 / label 铭牌 / ph_* 内部元件占位块（电池、舵机、板子、电机、喇叭、屏、树莓派）
"""
import math
from build123d import (Align, Axis, Box, Cylinder, Plane, Pos, Rectangle, RectangleRounded, RegularPolygon, Rot, SlotCenterToCenter,
                       Sphere, Text, Torus, Vector, extrude, fillet, loft, mirror)

from params import Params

D2R = math.pi / 180
CJK_FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"


# ---------- 小工具 ----------
def cyl_x(r, length):
    return Rot(0, 90, 0) * Cylinder(r, length)


def cyl_y(r, length):
    return Rot(90, 0, 0) * Cylinder(r, length)


def rbox(sx, sy, sz, r, axis=None):
    b = Box(sx, sy, sz)
    es = b.edges() if axis is None else b.edges().filter_by(axis)
    try:
        return fillet(es, r)
    except Exception:
        return b


def plate_xz(w, h, t, r):
    """正面看是圆角矩形的板，厚度沿 Y。"""
    return rbox(w, t, h, r, Axis.Y)


def link_plate(length, width, t):
    """一头在原点、另一头在 -Z 方向 length 处的连杆板，厚度沿 +X。"""
    s = extrude(SlotCenterToCenter(length, width), t)
    return Rot(0, 90, 0) * (Pos(length / 2, 0, 0) * s)


def text_front(txt, size, depth=0.6, align=(Align.MIN, Align.CENTER)):
    """朝前（+Y）的凸字：从原点开始往观察者的右边（-X）排，字高沿 Z，凸出 depth。"""
    try:
        s = Text(txt, size, font_path=CJK_FONT, align=align)
    except Exception:
        s = Text(txt, size, align=align)
    return Rot(0, 0, 180) * Rot(90, 0, 0) * extrude(s, depth)


def screw_y(x, y, z, sign=1):
    """头朝 ±Y 的螺丝：返回 (螺丝头, 内六角孔)。"""
    return (Pos(x, y + sign * 0.6, z) * cyl_y(2.3, 1.2), Pos(x, y + sign * 1.0, z) * cyl_y(1.1, 0.8))


def ik2(fwd, dz, l1, l2, elbow_up=True):
    """平面两连杆逆解。角度从“朝下”量起、向前为正。"""
    d = math.hypot(fwd, dz)
    d = min(d, l1 + l2 - 0.5)
    base = math.atan2(fwd, -dz)
    a = math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))
    th1 = base + a if elbow_up else base - a
    ex, ez = l1 * math.sin(th1), -l1 * math.cos(th1)
    th2 = math.atan2(fwd - ex, -(dz - ez))
    return th1 / D2R, th2 / D2R


# ---------- 车身 ----------
def body_solid(p: Params, inset=0.0):
    """车身外形。inset>0 往里缩（算内腔），inset<0 往外胀一点（贴在表面的分缝线、散热孔用）。"""
    z0, z1 = p.body_z0 + inset, p.body_z1 - inset
    bot = Pos(0, 0, z0) * Rectangle(p.body_w - 2 * inset, p.body_d - 2 * inset)
    top = Pos(0, (p.body_d - p.body_d_top) / 2, z1) * Rectangle(p.body_w_top - 2 * inset, p.body_d_top - 2 * inset)
    s = loft([bot, top])
    # 先倒圆角，再切斜面：斜面的棱保持利落
    r0 = max(p.body_r - inset, 1.0)
    for r in (r0, r0 * 0.6, r0 * 0.3):
        try:
            es = [e for e in s.edges() if e.center().Z > z0 + 1]
            s = fillet(es, r)
            break
        except Exception:
            continue
    # 前面两个角削掉一块斜面，和手臂的摆动平面平行，手往前伸时才不蹭车身
    u_cut = p.u_cut - inset
    for side in (-1, 1):
        cutter = Pos(side * p.shoulder_x, p.shoulder_y, p.shoulder_z) * Rot(0, 0, side * p.cant) * (
            Pos(side * (u_cut + 100), 150, 0) * Box(200, 300, 600))
        s = s - cutter
    # 顶前沿削一条 45° 斜面，放三个实体按钮
    c = p.btn_chamfer
    n = inset / math.sqrt(2)
    cutter = Pos(0, p.front_y - c / 2 - n, p.body_z1 - c / 2 - n) * Rot(-45, 0, 0) * (Pos(0, 0, 50) * Box(300, 300, 100))
    s = s - cutter
    if inset > 0:
        return s
    # 斜切面和按钮斜面切出来的棱倒圆，不留尖棱（只做外形；算内腔时不用）
    cc, sc = math.cos(p.cant * D2R), math.sin(p.cant * D2R)
    planes = [(Vector(sd * p.shoulder_x, p.shoulder_y, p.shoulder_z) + Vector(sd * cc, sc, 0) * u_cut, Vector(sd * cc, sc, 0))
              for sd in (-1, 1)]
    planes.append((Vector(0, p.front_y - c / 2 - n, p.body_z1 - c / 2 - n), Vector(0, 0.70711, 0.70711)))

    def on_plane(e):
        return any(all(abs((e @ t - o).dot(nv)) < 0.02 for t in (0.0, 0.5, 1.0)) for o, nv in planes)

    es = [e for e in s.edges() if e.center().Z > z0 + 0.5 and on_plane(e)]
    for r in (p.edge_r - inset, 2.0, 1.5, 1.0):
        try:
            return fillet(es, r)
        except Exception:
            continue
    print("车身棱边倒圆失败，保持尖棱")
    return s


def build_body(p: Params, door_deg):
    parts = []
    fy = p.front_y
    solid = body_solid(p)
    body = solid
    # 百宝箱：开口和内腔
    for vol in box_volumes(p, grow=0.0, front_extra=4.0):
        body = body - vol
    parts.append(("body", "shell", body))

    # 贴在表面的细节：分缝线、散热孔、侧面螺丝（往外胀 0.35 的车身和刀具求交）
    grown = body_solid(p, -0.35)
    dark_tool = Pos(0, 0, p.seam_z) * Box(300, 300, 0.8)                       # 上下壳分缝
    for z in (150, 156, 162, 168):                                             # 两侧上部散热孔
        dark_tool += Pos(0, -28, z) * Box(300, 22, 2.6)
    for sx in (-1, 1):                                                         # 背后背包两边的进风孔（每边 7 道）
        for i in range(7):
            dark_tool += Pos(sx * 57, -75, 96 + i * 6) * Box(11, 50, 2.4)
    # 肩模块：侧面肩盖周围一块能从外面卸的面板（连肩舵机一起抽出来），上沿就是上下壳的分缝
    y0, y1, pz0, pz1 = -16.0, 27.0, 86.0, p.seam_z + 1.0
    ring = Pos(0, (y0 + y1) / 2, (pz0 + pz1) / 2) * (rbox(40, y1 - y0, pz1 - pz0, 6, Axis.X)
                                                    - rbox(42, y1 - y0 - 1.6, pz1 - pz0 - 1.6, 5.2, Axis.X))
    for sx in (-1, 1):
        dark_tool += Pos(sx * 68, 0, 0) * ring
    try:
        parts.append(("body_lines", "dark", (dark_tool & grown) - solid))
    except Exception as e:
        print("body_lines failed:", e)
    tilt = math.degrees(math.atan((p.body_w - p.body_w_top) / 2 / p.body_h))        # 侧壁往里收的角度
    for i, (y, z) in enumerate(((-50, 76), (-48, 175), (-8, 175))):                  # 两侧螺丝，头顺着侧壁的斜度
        for s in (-1, 1):
            loc = Pos(s * (p.body_half_w(z) + 0.2), y, z) * Rot(0, -s * tilt, 0)
            parts.append((f"body_side_screw_{s}_{i}", "metal", loc * cyl_x(2.3, 1.4)))
            parts.append((f"body_side_screw_hex_{s}_{i}", "dark", loc * (Pos(s * 0.5, 0, 0) * cyl_x(1.1, 0.8))))
    for i, (y, z) in enumerate(((-11, 92), (22, 92), (-11, 131), (24, 106))):          # 肩模块的四颗沉头螺丝（几乎不凸出，手收回来不蹭）
        for s in (-1, 1):
            loc = Pos(s * (p.body_half_w(z) - 0.35), y, z) * Rot(0, -s * tilt, 0)
            parts.append((f"body_shoulder_screw_{s}_{i}", "metal", loc * cyl_x(2.3, 1.2)))
            parts.append((f"body_shoulder_screw_hex_{s}_{i}", "dark", loc * (Pos(s * 0.3, 0, 0) * cyl_x(1.1, 0.8))))
    # 前脸四颗螺丝
    xs = p.door_w / 2 + 4.2
    for i, (x, z) in enumerate(((xs, 72), (-xs, 72), (xs, 124), (-xs, 124))):
        a, b = screw_y(x, fy, z)
        parts.append((f"body_screw_{i}", "metal", a))
        parts.append((f"body_screw_hex_{i}", "dark", b))

    # 门：下合页，带两片侧挡
    hinge = Pos(0, fy + p.door_t / 2 - 0.5, p.hinge_z)
    rot = Rot(-door_deg, 0, 0)
    dy = p.door_t / 2
    panel = Pos(0, 0, p.door_h / 2) * plate_xz(p.door_w, p.door_h, p.door_t, 5)
    parts.append(("door", "shell2", hinge * rot * panel))
    parts.append(("door_handle", "accent", hinge * rot * (Pos(0, dy + 1, p.door_h - 13) * plate_xz(32, 6, 2.5, 2.5))))
    for s in (-1, 1):
        cheek = cyl_x(p.door_h / 2, 2) & (Pos(0, -30, 30) * Box(2, 60, 60))
        cheek = Pos(s * (p.door_w / 2 - 5), -dy, 0) * cheek
        parts.append((f"door_cheek_{s}", "shell2", hinge * rot * cheek))
    for i, x in enumerate((-30, 0, 30)):                                       # 合页筒
        parts.append((f"door_knuckle_{i}", "dark", hinge * rot * (Pos(x, 0.3, 0.5) * cyl_x(3.0, 15))))
    # 门上的小铭牌（我们自己的编号）和两颗铆钉、一道压线
    parts.append(("door_plate", "label", hinge * rot * (Pos(-27, dy + 0.3, 12) * plate_xz(28, 9, 0.8, 1.5))))
    parts.append(("door_plate_text", "dark", hinge * rot * (Pos(-27, dy + 0.6, 12)
                  * text_front("P-01", 5.2, 0.5, (Align.CENTER, Align.CENTER)))))
    for i, x in enumerate((-38.5, -15.5)):
        parts.append((f"door_rivet_{i}", "metal", hinge * rot * (Pos(x, dy + 0.9, 12) * cyl_y(0.9, 0.6))))
    parts.append(("door_groove", "dark", hinge * rot * (Pos(0, dy + 0.05, p.door_h - 24) * plate_xz(p.door_w - 14, 1.0, 0.5, 0.4))))
    for i, x in enumerate((-7, 0, 7)):                                         # 把手下面三个小箭头：从这里往下开
        tri = text_front("▼", 4.0, 0.5, (Align.CENTER, Align.CENTER))
        parts.append((f"door_arrow_{i}", "accent", hinge * rot * (Pos(x, dy + 0.3, p.door_h - 30) * tri)))

    # 胸口：信息屏和屏上的占位内容、心情灯带
    sz = p.screen_z
    parts.append(("info_screen", "glass", Pos(0, fy + 0.4, sz) * plate_xz(p.screen_w, p.screen_h, 2, 6)))
    ty = fy + 1.3
    parts.append(("info_time", "text", Pos(43, ty, sz + 5.5) * text_front("08:30", 11.5)))
    parts.append(("info_msg", "text", Pos(43, ty, sz - 8) * text_front("收到宝贝 #12", 6.4)))
    parts.append(("info_pct", "text", Pos(-5, ty, sz + 6) * text_front("86%", 5.6)))
    bx = -32.0                                                                 # 电量图标
    frame = Box(17, 0.6, 8.6) - Box(15.4, 2, 7.0)
    parts.append(("info_batt_frame", "text", Pos(bx, ty + 0.3, sz + 6) * frame))
    parts.append(("info_batt_nub", "text", Pos(bx - 9.3, ty + 0.3, sz + 6) * Box(1.4, 0.6, 3.6)))
    for i in range(3):
        parts.append((f"info_batt_bar_{i}", "text", Pos(bx + 5 - i * 4.4, ty + 0.4, sz + 6) * Box(3.4, 0.6, 5.2)))
    for i in range(3):                                                         # 右下角三个小圆点
        parts.append((f"info_dot_{i}", "text", Pos(-30 - i * 5, ty + 0.3, sz - 8) * cyl_y(1.2, 0.6)))
    sw = min(108.0, 2 * p.front_half_w - 10)
    parts.append(("mood_strip", "strip", Pos(0, fy + 0.3, p.strip_z) * plate_xz(sw, 5, 1.6, 2.4)))
    for i, x in enumerate((p.screen_w / 2 + 1.2, -p.screen_w / 2 - 1.2)):      # 屏两头的小螺丝
        if abs(x) + 2.3 < p.front_half_w:
            parts.append((f"screen_screw_{i}", "metal", Pos(x, fy + 0.5, sz) * cyl_y(1.6, 1.0)))

    # 顶前沿斜面上的三个实体按钮：播放/暂停、下一首、音量
    c = p.btn_chamfer
    on_strip = Pos(0, fy - c / 2, p.body_z1 - c / 2) * Rot(-45, 0, 0)
    parts.append(("btn_panel", "dark", on_strip * rbox(66, 9.4, 0.8, 0.3, Axis.Z)))
    for name, x, role in (("btn_play", 21, "accent"), ("btn_next", 0, "label"), ("btn_vol", -21, "label")):
        parts.append((name, role, on_strip * (Pos(x, 0, 1.0) * Cylinder(4.1, 2.4))))
    # 按钮上的小图标：播放的三角、下一首的两个尖、音量的加号
    icons = {21: [Rot(0, 0, 90) * extrude(RegularPolygon(2.1, 3), 0.4)],
             0: [Pos(dx, 0, 0) * Rot(0, 0, 90) * extrude(RegularPolygon(1.5, 3), 0.4) for dx in (-1.2, 1.2)],
             -21: [Box(4.2, 1.1, 0.4, align=(Align.CENTER, Align.CENTER, Align.MIN)), Box(1.1, 4.2, 0.4, align=(Align.CENTER, Align.CENTER, Align.MIN))]}
    for x, shapes in icons.items():
        for k, g in enumerate(shapes):
            parts.append((f"btn_mark_{x}_{k}", "dark", on_strip * (Pos(x, 0, 2.2) * Rot(0, 0, 180) * g)))

    # 脖子座
    parts.append(("neck_collar", "dark", Pos(0, p.neck_y, p.body_z1 + 1.5) * Cylinder(22, 5)))

    # 背包：大喇叭（放歌）、总开关、硬件急停、模式小按钮、充电口都在这
    py = p.body_back_y(p.pack_z0 + p.pack_h / 2) - p.pack_d / 2 + 4
    pz = p.pack_z0 + p.pack_h / 2
    pack = Pos(0, py, pz) * rbox(p.pack_w, p.pack_d, p.pack_h, 7)
    parts.append(("backpack", "shell2", pack))
    by = py - p.pack_d / 2
    # 背包后盖是检修盖：四颗螺丝卸下来，后壁上有窗，够得到树莓派的存储卡、USB 口和排线
    try:
        seam = (Pos(0, by + 6, pz) * Box(200, 0.8, 200)) & (Pos(0, py, pz) * rbox(p.pack_w + 0.6, p.pack_d + 0.6, p.pack_h + 0.6, 7.3))
        parts.append(("pack_lines", "dark", seam - pack))
    except Exception as e:
        print("pack_lines failed:", e)
    for i in range(5):  # 喇叭格栅
        parts.append((f"grille_{i}", "dark", Pos(0, by, pz + 18 - i * 6) * plate_xz(44, 2.4, 1.2, 1.1)))
    parts.append(("usb_c", "dark", Pos(-28, by, p.pack_z0 + 14) * plate_xz(10, 4, 1.6, 1.9)))
    parts.append(("usb_c_cover", "label", Pos(-28, by - 0.2, p.pack_z0 + 14) * plate_xz(16, 9, 0.8, 4)))
    parts.append(("main_switch", "dark", Pos(0, by - 1, p.pack_z0 + 14) * rbox(14, 3, 9, 1.2)))
    parts.append(("mode_button", "label", Pos(-28, by - 1, p.pack_z0 + 32) * cyl_y(4, 3)))
    parts.append(("mode_button_ring", "dark", Pos(-28, by - 0.2, p.pack_z0 + 32) * cyl_y(5.6, 1.0)))
    # 排风扇（3010）：从车身里往外抽，风从背后两排和两侧上部的孔进来，先过树莓派
    fx, fz = 29.0, p.pack_z0 + 17.5
    parts.append(("fan_grille", "dark", Pos(fx, by - 0.1, fz) * cyl_y(14.5, 1.0)))
    for k, (ro_, ri_) in enumerate(((11.6, 10.0), (7.2, 5.6))):
        parts.append((f"fan_guard_{k}", "shell2", Pos(fx, by - 0.5, fz) * (cyl_y(ro_, 1.0) - cyl_y(ri_, 2.0))))
    parts.append(("fan_guard_hub", "shell2", Pos(fx, by - 0.5, fz) * cyl_y(3.0, 1.0)))
    parts.append(("fan_guard_bar", "shell2", Pos(fx, by - 0.5, fz) * Box(27, 1.0, 1.6)))
    i = 0
    for x in (-1, 1):
        for z in (p.pack_z0 + 6, p.pack_z0 + p.pack_h - 6):
            a, b = screw_y(x * (p.pack_w / 2 - 6), by, z, -1)
            parts.append((f"pack_screw_{i}", "metal", a))
            parts.append((f"pack_screw_hex_{i}", "dark", b))
            i += 1
    # 雷达平台：背包顶上往后伸出的一块平台，上面是三根细钢针顶着一个帽子的“雷达帽”。
    # v2 在里面装 2D 激光雷达；v1 里面是空的，外形一样。平台后沿下面是指槽，当提手用。
    rc_y = p.radar_y
    dz0, dz1 = p.radar_z0, p.radar_z0 + 14
    parts.append(("radar_deck", "shell2", Pos(0, rc_y, (dz0 + dz1) / 2) * rbox(80, 64, dz1 - dz0, 6)))
    parts.append(("radar_bracket", "shell2", Pos(0, rc_y + 13, dz0 - 6) * rbox(60, 36, 12, 4)))
    # 提手：平台后沿往下垂 8 mm 的橙色握边，手指从后面勾进去（握边和支架之间留 18 mm）
    parts.append(("radar_grip", "accent", Pos(0, rc_y - 27.5, dz0 - 1) * rbox(60, 9, 14, 3)))
    # 执行器总闸：红色蘑菇头，在平台顶面右前角，从上面一巴掌能拍到；顶面比雷达扫描面低 13 mm
    kx, ky = p.kill_x, p.kill_y
    parts.append(("kill_base", "dark", Pos(kx, ky, dz1 + 1) * Cylinder(9.5, 2)))
    cap = Cylinder(7.5, 7)
    try:
        cap = fillet(cap.edges().sort_by(Axis.Z)[-1], 2.5)
    except Exception:
        pass
    parts.append(("kill_switch", "red", Pos(kx, ky, dz1 + 5.5) * cap))
    parts.append(("radar_drum", "dark", Pos(0, rc_y, dz1 + 15.5) * Cylinder(26.5, 31)))
    parts.append(("radar_window", "glass", Pos(0, rc_y, dz1 + 21) * Cylinder(27.2, 9)))
    # 护栏：三根 2.5 mm 的钢针。一根在正前方（本来就被脖子挡住），另两根在侧后方，少挡雷达的视线
    for k, deg in enumerate((90, 210, 330)):
        ang = deg * D2R
        parts.append((f"radar_post_{k}", "metal", Pos(31 * math.cos(ang), rc_y + 31 * math.sin(ang), dz1 + 16.5) * Cylinder(1.25, 33)))
    parts.append(("radar_cap", "shell2", Pos(0, rc_y, dz1 + 35) * Cylinder(33.5, 4)))
    parts.append(("radar_cap_ring", "label", Pos(0, rc_y, dz1 + 37.2) * (Cylinder(30, 0.8) - Cylinder(26.5, 2))))
    return parts


def box_volumes(p: Params, grow=0.0, front_extra=0.0):
    """百宝箱的内腔：前段宽（斗口），后段窄。grow 是往外加的壁厚。"""
    fy = p.front_y
    zc = p.hinge_z + 3 + p.box_h / 2
    d1 = p.box_front_d + front_extra
    front = Pos(0, fy - 2 + front_extra - d1 / 2, zc) * Box(p.box_front_w + 2 * grow, d1, p.box_h + 2 * grow)
    rear = Pos(0, fy - 2 - p.box_front_d - p.box_rear_d / 2 + 0.5, zc) * Box(p.box_rear_w + 2 * grow, p.box_rear_d + 1 + grow, p.box_h + 2 * grow)
    return [front, rear]


# ---------- 底盘和履带 ----------
def stadium_x(p: Params, r, x0, x1):
    w = x1 - x0
    cx = (x0 + x1) / 2
    s = Pos(cx, p.wheelbase / 2, p.axle_z) * cyl_x(r, w)
    s += Pos(cx, -p.wheelbase / 2, p.axle_z) * cyl_x(r, w)
    s += Pos(cx, 0, p.axle_z) * Box(w, p.wheelbase, 2 * r)
    return s


def build_chassis(p: Params):
    parts = []
    tub = Pos(0, 0, (p.tub_z0 + p.tub_z1) / 2) * rbox(p.tub_w, p.tub_l, p.tub_z1 - p.tub_z0, 8, Axis.X)
    parts.append(("chassis_tub", "dark", tub))
    # 前面的测距面板：三个前向测距
    ny = p.tub_l / 2
    parts.append(("tof_panel", "glass", Pos(0, ny, 41.5) * plate_xz(58, 24, 2, 5)))          # 黑色透红外的窗
    for x in (-18, 0, 18):
        parts.append((f"tof_front_{x}", "lens", Pos(x, ny + 1.2, 35.5) * cyl_y(3.2, 1.2)))
    # 多区测距（VL53L5CX，8×8 个点）：小黑窗，朝前上方斜 10°，补低矮和悬空的障碍
    parts.append(("tof_multizone", "lens", Pos(0, ny + 1.1, 48.5) * plate_xz(11, 6.5, 1.0, 1.5)))
    # 后面：v2 充电座的一对顶针触点位（v1 先留位置和盖片）
    parts.append(("charge_pad", "shell2", Pos(0, -ny, 36) * plate_xz(46, 15, 2, 4)))
    for x in (-13, 13):
        parts.append((f"charge_pin_{x}", "metal", Pos(x, -ny - 1.2, 36) * cyl_y(4.2, 1.2)))
    # 电池舱盖（底部，两颗螺丝）
    parts.append(("battery_hatch", "shell2", Pos(0, 0, p.tub_z0 - 0.5) * rbox(84, 84, 1.5, 4, Axis.Z)))

    half_w = p.track_w / 2
    ro, ri = p.fender_ro, p.fender_ri
    for s in (-1, 1):
        cx = s * p.track_cx
        # 链节和销
        per = 2 * p.wheelbase + 2 * math.pi * p.pitch_r
        for i in range(p.links):
            for kind, d in (("link", (i + 0.5) * per / p.links), ("pin", i * per / p.links)):
                y, z, phi = track_point(p, d)
                if kind == "link":
                    off = p.link_t / 2 + 1.2
                    solid = Box(p.track_w, p.pitch - 1.2, p.link_t)
                else:
                    off = 0.0
                    solid = cyl_x(2.8, p.track_w)
                loc = Pos(cx, y + off * math.cos(phi), z + off * math.sin(phi)) * Rot(phi / D2R - 90, 0, 0)
                parts.append((f"track_{kind}_{s}_{i}", "dark", loc * solid))
        # 轮子：驱动轮在对角（右前、左后），其余是导向轮
        for end in (-1, 1):
            y = end * p.wheelbase / 2
            drive = (s == end)
            parts.append((f"wheel_{s}_{end}", "dark", Pos(cx, y, p.axle_z) * cyl_x(p.pitch_r - 3.5, 24)))
            parts.append((f"hub_{s}_{end}", "accent" if drive else "shell2",
                          Pos(s * (p.track_cx + half_w - 2), y, p.axle_z) * cyl_x(9 if drive else 7, 5)))
        for y in (-24, 24):
            parts.append((f"roadwheel_{s}_{y}", "dark", Pos(cx, y, 17.2) * cyl_x(10, 22)))

        # 护板：盖住上方、外侧到轮轴高度、前后圆弧罩到离地 2 cm
        x_in = p.track_cx - half_w - 1.5
        x_out = p.track_cx + half_w + 1.5 + p.fender_t
        outer = stadium_x(p, ro, x_in, x_out)
        inner = stadium_x(p, ri, x_in - 1, x_out - p.fender_t)
        f = outer - inner
        big = 400
        f -= Pos(0, 0, p.fender_end_z - big / 2) * Box(big, big, big)
        f -= Pos((x_out - p.fender_t / 2), 0, p.fender_side_z - big / 2) * Box(p.fender_t + 0.2, 2 * (p.wheelbase / 2 + 12), big)
        f -= Pos((x_in + x_out) / 2, 0, p.axle_z - ri - big / 2 + 0.01) * Box(x_out - x_in + 1, p.wheelbase, big)
        if s < 0:
            f = mirror(f, Plane.YZ)
        parts.append((f"fender_{s}", "shell", f))
        for i, y in enumerate((-52, 0, 52)):                                    # 护板外侧的螺丝
            parts.append((f"fender_screw_{s}_{i}", "metal", Pos(s * (x_out + 0.4), y, 51) * cyl_x(2.3, 1.2)))
            parts.append((f"fender_screw_hex_{s}_{i}", "dark", Pos(s * (x_out + 0.8), y, 51) * cyl_x(1.1, 0.8)))
        # 四角的防跌落测距（朝前下方）
        for end in (-1, 1):
            pod = Rot(end * 40, 0, 0) * rbox(14, 9, 6, 1.5)
            parts.append((f"cliff_{s}_{end}", "dark", Pos(cx, end * (p.wheelbase / 2 + ro * 0.74), p.axle_z + ro * 0.74) * pod))
            dot = Rot(end * 40, 0, 0) * (Pos(0, end * 4.6, 0) * cyl_y(2.6, 1.0))
            parts.append((f"cliff_dot_{s}_{end}", "lens", Pos(cx, end * (p.wheelbase / 2 + ro * 0.74), p.axle_z + ro * 0.74) * dot))
    return parts


def track_point(p: Params, d):
    """沿节线走 d 毫米后的位置 (y, z) 和外法线的角度（弧度，从 +Y 向 +Z 量）。"""
    r, L = p.pitch_r, p.wheelbase
    arc = math.pi * r
    per = 2 * L + 2 * arc
    d %= per
    if d < L:                                   # 上边，向前
        return -L / 2 + d, p.axle_z + r, math.pi / 2
    d -= L
    if d < arc:                                 # 前端圆弧
        phi = math.pi / 2 - d / r
        return L / 2 + r * math.cos(phi), p.axle_z + r * math.sin(phi), phi
    d -= arc
    if d < L:                                   # 下边，向后
        return L / 2 - d, p.axle_z - r, -math.pi / 2
    d -= L
    phi = -math.pi / 2 - d / r                  # 后端圆弧
    return -L / 2 + r * math.cos(phi), p.axle_z + r * math.sin(phi), phi


# ---------- 手臂 ----------
# 夹爪连杆在手掌上的两个转轴（相对夹爪中线的横向位置、离手腕转轴的距离）
PIV_A = (4.5, 24.0)
PIV_B = (10.0, 16.0)


def grip_geom(p: Params, grip):
    """夹爪张开 grip 时：连杆摆角（弧度）、连杆前端 A' 离手腕转轴的距离。"""
    sa = (grip / 2 + 2.5 - PIV_A[0]) / p.link_len
    a = math.asin(max(-0.3, min(0.95, sa)))
    return a, PIV_A[1] + p.link_len * math.cos(a)


def grasp_d(p: Params, grip):
    """夹持中心离手腕转轴多远。"""
    return grip_geom(p, grip)[1] + 8.0


def arm_angles(p: Params, spec):
    """返回 (大臂角, 小臂角, 手腕内摆角, 夹爪张开)。"""
    if spec[0] == "ik":
        _, fwd, dz, up, wrist, grip = spec
        w = wrist * D2R
        l2 = p.fore_len + grasp_d(p, grip) * math.cos(w) + p.hand_off * math.sin(w)
        th1, th2 = ik2(fwd, dz, p.upper_len, l2, up)
        return th1, th2, wrist, grip
    return spec


def build_arm(p: Params, spec, side, with_item=False):
    """side=+1 右手，-1 左手。先在局部坐标里建（X 向外、Y 向前、Z 向上，原点在肩），再放到车身上。

    从里到外的层次：肩盖 | 小臂和手（厚 13）| 大臂板和肘舵机舱。
    肘舵机固定在大臂上、输出轴朝里带动小臂；手腕舵机在小臂末端，让手左右摆；夹爪舵机在手掌里。
    """
    th1, th2, wrist, grip = arm_angles(p, spec)
    u0 = p.hub_len
    ft = p.fore_t
    uf = u0 + ft / 2                  # 小臂这一层的中线
    uu = u0 + ft                      # 大臂板的内侧面
    L1, F = p.upper_len, p.fore_len
    px, py, pz = p.pod
    local = []
    # 肩
    local.append(("shoulder_cap", "accent", Pos((u0 - 7) / 2, 0, 0) * cyl_x(18, u0 + 7)))
    local.append(("shoulder_boss", "dark", Pos(u0 + ft / 2, 0, 0) * cyl_x(10.5, ft)))
    # 大臂：一块板，靠肘那一头的外侧是肘舵机舱
    up = Rot(th1, 0, 0)
    local.append(("upper_arm", "dark", up * (Pos(uu, 0, 0) * link_plate(L1, 24, 5))))
    pod_c = -(L1 - 12.1)              # 舵机轴离舵机一头 10.5，舱体中心因此往肩这边偏
    local.append(("elbow_pod", "shell", up * (Pos(uu + px / 2, 0, pod_c) * rbox(px, py, pz, 9))))
    # 从肩到舵机舱的过渡：肩这头又薄又窄，往肘越来越鼓，看起来是一条胳膊而不是板上挂个盒子
    try:
        s0 = Pos(uu + 3.5, 0, -9) * RectangleRounded(7, 21, 3.2)
        s1 = Pos(uu + px / 2, 0, pod_c + pz / 2 - 10) * RectangleRounded(px, py, 9)
        local.append(("upper_fairing", "shell", up * loft([s0, s1], ruled=True)))
    except Exception as ex:
        print("fairing failed:", ex)
    local.append(("elbow_cap", "accent", up * (Pos(uu + px + 0.8, 0, -L1) * cyl_x(11, 2.4))))
    local.append(("ph_servo_elbow", "ph_servo", up * (Pos(uu + 1.5 + 17.5, 0, pod_c) * Box(35, 24.7, 45.2))))
    # 小臂：肘毂 + 细梁 + 手腕舵机壳
    e = (0.0, L1 * math.sin(th1 * D2R), -L1 * math.cos(th1 * D2R))
    fore = Pos(*e) * Rot(th2, 0, 0)
    local.append(("elbow_hub", "shell2", fore * (Pos(uf, 0, 0) * cyl_x(12, ft))))
    local.append(("forearm", "shell2", fore * (Pos(uf, 0, -(F - 14) / 2) * rbox(ft - 3, 17, F - 14, 3))))
    wc = -(F - 5.6)                   # 手腕舵机中心：轴离舵机一头 6
    local.append(("wrist_house", "shell2", fore * (Pos(uf, 0, wc + 0.4) * rbox(ft, 29, 27, 4))))
    local.append(("ph_servo_wrist", "ph_servo_s", fore * (Pos(uf, 0, wc) * Box(12, 25.5, 23.2))))
    # 手：绕手腕轴左右摆（wrist>0 往身体中间摆）
    hand = fore * Pos(uf, 0, -F) * Rot(0, wrist, 0)
    o = p.hand_off
    ftk = p.fork_t
    local.append(("wrist_pin", "accent", hand * cyl_y(5.5, 29.8 + 2 * ftk + 0.8)))
    for sg in (-1, 1):
        local.append((f"wrist_fork_{sg}", "dark", hand * (Pos(o / 2, sg * (14.9 + ftk / 2), -2.5) * rbox(11 + o, ftk, 17, 1.2))))
    local.append(("palm", "dark", hand * (Pos(o, 0, -18) * rbox(p.palm_w, p.palm_n, 17, 3))))
    local.append(("ph_servo_grip", "ph_servo_s", hand * (Pos(o, 0, -18) * Box(23.2, 25.5, 12))))
    a, ah = grip_geom(p, grip)
    ca, sa = math.cos(a), math.sin(a)
    lt = p.grip_link_t
    ly = 15.2 + lt / 2
    bar = Rot(90, 0, 0) * (Pos(0, 0, -lt / 2) * extrude(SlotCenterToCenter(p.link_len, 7), lt))
    for sg in (-1, 1):
        beta = math.atan2(ca, sg * sa) / D2R
        for nm, (pg, ph) in (("a", PIV_A), ("b", PIV_B)):
            mx = o + sg * (pg + p.link_len / 2 * sa)
            mh = ph + p.link_len / 2 * ca
            for layer in (-1, 1):
                local.append((f"grip_link_{nm}_{sg}_{layer}", "dark",
                              hand * (Pos(mx, layer * ly, -mh) * Rot(0, beta, 0) * bar)))
                for k, (ex, eh) in enumerate(((o + sg * pg, ph), (o + sg * (pg + p.link_len * sa), ph + p.link_len * ca))):
                    local.append((f"grip_pin_{nm}_{sg}_{layer}_{k}", "metal",       # M2 金属销的头
                                  hand * (Pos(ex, layer * (ly + lt / 2 + 0.2), -eh) * cyl_y(1.7, 0.6))))
        gi = grip / 2                                   # 硅胶垫内表面
        # 夹板根部（连杆前端的两个轴都在这上面）、夹板、硅胶垫
        local.append((f"jaw_root_{sg}", "shell2", hand * (Pos(o + sg * (gi + 6.1), 0, -(ah - 4)) * rbox(9.8, 30, 16, 2))))
        z0, z1 = ah - 14, ah - 14 + p.jaw_len
        jaw = rbox(4, p.jaw_w, p.jaw_len, p.jaw_r, Axis.X)
        try:
            jaw = fillet(jaw.edges(), 1.0)
        except Exception:
            pass
        local.append((f"jaw_{sg}", "shell2", hand * (Pos(o + sg * (gi + 3.2), 0, -(z0 + z1) / 2) * jaw)))
        local.append((f"jaw_pad_{sg}", "accent", hand * (Pos(o + sg * (gi + 0.6), 0, -(z0 + z1) / 2 - 3) * Box(1.2, p.jaw_w - 4, p.jaw_len - 10))))
    if with_item:
        local.append(("item", "item", hand * (Pos(o, 0, -(ah + 8)) * Sphere(grip / 2 - 0.5))))

    place = Pos(side * p.shoulder_x, p.shoulder_y, p.shoulder_z) * Rot(0, 0, side * p.cant)
    out = []
    tag = "r" if side > 0 else "l"
    for name, role, solid in local:
        if side < 0:
            solid = mirror(solid, Plane.YZ)
        out.append((f"{tag}_{name}", role, place * solid))
    return out


def hand_local(p: Params, spec):
    """夹持中心在手臂坐标里的位置 (横向 u, 往前 v, 往上 z)。"""
    th1, th2, wrist, grip = arm_angles(p, spec)
    w = wrist * D2R
    d = grasp_d(p, grip)
    u = p.hub_len + p.fore_t / 2 + p.hand_off * math.cos(w) - d * math.sin(w)
    l2 = p.fore_len + d * math.cos(w) + p.hand_off * math.sin(w)
    v = p.upper_len * math.sin(th1 * D2R) + l2 * math.sin(th2 * D2R)
    z = -p.upper_len * math.cos(th1 * D2R) - l2 * math.cos(th2 * D2R)
    return u, v, z


def hand_world(p: Params, spec, side):
    """夹持中心在世界坐标里的位置，用来核对够不够得着。"""
    u, v, z = hand_local(p, spec)
    c, s = math.cos(p.cant * D2R), math.sin(p.cant * D2R)
    x = p.shoulder_x + c * u - s * v
    y = p.shoulder_y + s * u + c * v
    return side * x, y, p.shoulder_z + z


# ---------- 脖子和头 ----------
def neck_points(p: Params, a1, a2):
    b = (0.0, p.neck_y, p.neck_base_z)
    m = (0.0, b[1] + p.neck_l1 * math.sin(a1 * D2R), b[2] + p.neck_l1 * math.cos(a1 * D2R))
    t = (0.0, m[1] + p.neck_l2 * math.sin(a2 * D2R), m[2] + p.neck_l2 * math.cos(a2 * D2R))
    return b, m, t


def head_place(p: Params, pose):
    """头的摆放：绕脖子顶的球节中心转。转头（绕竖轴）在最外，然后点头、歪头。"""
    _, _, t = neck_points(p, pose["neck1"], pose["neck2"])
    return (Pos(*t) * Rot(0, 0, pose["yaw"]) * Rot(-pose["nod"], 0, 0) * Rot(0, pose["roll"], 0)
            * Pos(0, -p.piv_y, p.head_h / 2 - p.piv_in))


def build_neck(p: Params, pose):
    """脖子：两节都是朝后开口的 U 形槽（线走里面）加卡扣盖板；根部有跟着转的圆弧罩，顶上是球节。"""
    parts = []
    a1, a2 = pose["neck1"], pose["neck2"]
    b, m, t = neck_points(p, a1, a2)
    lo = Pos(*b) * Rot(-a1, 0, 0)
    up = Pos(*m) * Rot(-a2, 0, 0)
    parts.append(("neck_lower", "dark", lo * (Pos(0, 0, p.neck_l1 / 2) * rbox(22, 16, p.neck_l1 + 6, 4))))
    parts.append(("neck_lower_cover", "shell2", lo * (Pos(0, -8.2, p.neck_l1 / 2 + 3) * rbox(13, 1.2, p.neck_l1 - 16, 0.5))))
    # 上节做成接近圆的管（16×16，圆角 7），头往哪边歪都不容易碰到碗沿
    parts.append(("neck_upper", "dark", up * (Pos(0, 0, p.neck_l2 / 2) * rbox(16, 16, p.neck_l2 + 4, 7, Axis.Z))))
    parts.append(("neck_upper_cover", "shell2", up * (Pos(0, -7.9, p.neck_l2 / 2 - 1) * rbox(7, 1.2, p.neck_l2 - 22, 0.5))))
    parts.append(("neck_joint", "accent", Pos(*m) * cyl_x(10, 26)))
    # 脖子根的合页罩：和转轴同心的一段圆弧，跟着脖子转，转到哪都不露缝（只画露在车身顶上的部分）
    drum = Pos(*b) * cyl_x(19, 27)
    parts.append(("neck_base_cover", "accent", drum & (Pos(0, b[1], p.body_z1 - 1.5 + 50) * Box(60, 80, 100))))
    # 球节：里面是万向节，头的重量和撞击由它扛，点头和歪头的小舵机只通过短连杆推
    parts.append(("neck_ball", "accent", Pos(*t) * Sphere(p.ball_r)))
    return parts


def build_neck_head(p: Params, pose):
    parts = build_neck(p, pose)
    place = head_place(p, pose)
    lid = pose.get("lid", 0.0)
    lids = lid if isinstance(lid, tuple) else (lid, lid)
    for name, role, solid in build_head_local(p, lids, pose.get("eyes", "open")):
        parts.append((name, role, place * solid))
    return parts, place


def head_shell(p: Params, grow=0.0):
    """头壳外形。头底绕转轴挖一个球碗，脖子在里面摆。grow<0 往里缩（算内腔时碗跟着变大，等于留出壁厚）。"""
    s = fillet(Box(p.head_w + 2 * grow, p.head_d + 2 * grow, p.head_h + 2 * grow).edges().filter_by(Axis.Y), p.head_r + grow)
    try:
        s = fillet(s.edges().filter_by(Axis.Y, reverse=True), 8 + grow)
    except Exception:
        pass
    return s - Pos(0, p.piv_y, -p.head_h / 2 + p.piv_in) * Sphere(p.bowl_r - grow)


def build_head_local(p: Params, lids=(0.0, 0.0), eyes="open"):
    """头的局部坐标：原点在头中心（两只耳朵的连线上），+Y 是脸。lids=(右, 左)：0 睁开，1 垂到最低。"""
    parts = []
    shell = head_shell(p)
    parts.append(("head_shell", "shell", shell))
    # 球碗里衬一层深色，看上去是一个球窝
    pc = Pos(0, p.piv_y, -p.head_h / 2 + p.piv_in)
    liner = (pc * (Sphere(p.bowl_r) - Sphere(p.bowl_r - 0.8))) & (Pos(0, 0, 50 - p.head_h / 2 + 0.05) * Box(200, 200, 100))
    parts.append(("head_socket", "dark", liner))
    fy = p.head_d / 2
    top = p.head_h / 2
    parts.append(("head_visor", "glass", Pos(0, fy, 0) * plate_xz(118, 44, 2.4, 20)))
    for s in (-1, 1):
        ex = s * p.eye_dx
        parts.append((f"head_eye_ring_{s}", "dark", Pos(ex, fy + 1.3, 0) * cyl_y(p.eye_screen_r + 1.2, 0.5)))
        parts.append((f"head_eye_screen_{s}", "glass", Pos(ex, fy + 1.5, 0) * cyl_y(p.eye_screen_r, 0.5)))
        if eyes == "closed":                       # 屏幕上画的闭眼：一条微微发光的线
            parts.append((f"head_eye_{s}", "eye", Pos(ex, fy + 1.9, -2.5) * plate_xz(21, 2.4, 0.6, 1.1)))
        else:
            parts.append((f"head_eye_{s}", "eye", Pos(ex, fy + 1.9, 0) * cyl_y(10.5, 0.6)))
            parts.append((f"head_eye_core_{s}", "eye_core", Pos(ex - 2.5, fy + 2.3, 2.5) * cyl_y(4.2, 0.4)))
        # 耳朵：不动，里面是麦克风
        earx = s * (p.head_w / 2 + p.ear_t / 2 - 1)
        parts.append((f"head_ear_{s}", "accent", Pos(earx, 0, 0) * fillet(cyl_x(p.ear_r, p.ear_t).edges(), 2.5)))
        for k in (-1, 0, 1):
            parts.append((f"head_ear_mic_{s}_{k}", "dark", Pos(s * (p.head_w / 2 + p.ear_t - 1), 0, k * 6) * cyl_x(1.3, 1.2)))
    # 摄像头小窗（v2 才装摄像头）
    parts.append(("head_cam_window", "lens", Pos(0, fy + 1.4, 0) * cyl_y(5, 0.6)))
    parts.append(("head_cam_lens", "dark", Pos(0, fy + 1.9, 0) * cyl_y(2.2, 0.5)))

    # 眼皮：左右各一片，贴在护目镜外面，绕靠近鼻梁那一头的轴转，各用一个小舵机
    c2c = p.lid_len - p.lid_h
    for s, k in ((1, lids[0]), (-1, lids[1])):
        e = p.lid_open + (p.lid_closed - p.lid_open) * k
        plate = Rot(90, 0, 0) * extrude(SlotCenterToCenter(c2c, p.lid_h), p.lid_t)
        plate = Pos(s * c2c / 2, 0, 0) * plate
        loc = Pos(s * p.lid_pivot_x, fy + 2.6 + p.lid_t, p.lid_pivot_z) * Rot(0, -s * e, 0)
        parts.append((f"head_lid_{s}", "accent", loc * plate))
        parts.append((f"head_lid_boss_{s}", "dark", Pos(s * p.lid_pivot_x, fy + 2.0, p.lid_pivot_z) * cyl_y(3.6, 1.6)))
        parts.append((f"head_lid_screw_{s}", "metal", Pos(s * p.lid_pivot_x, fy + 2.6 + p.lid_t + 0.3, p.lid_pivot_z) * cyl_y(1.9, 0.8)))

    # 贴在头壳表面的细节：下巴的喇叭缝（说话用的小喇叭在后面）、后盖分缝
    grown = head_shell(p, 0.3)
    tool = Pos(0, -22, 0) * Box(300, 0.8, 300)
    for i in range(7):
        tool += Pos(-15 + i * 5, fy - 2, -27.2) * Box(1.8, 16, 5.6)
    try:
        parts.append(("head_lines", "dark", (tool & grown) - shell))
    except Exception as ex:
        print("head_lines failed:", ex)
    # 头顶触摸区：拍一下 = 回应/唤醒
    disc = Pos(0, -2, top + 0.1) * Cylinder(21, 1.0)
    parts.append(("head_touch", "shell2", disc))
    parts.append(("head_touch_ring", "accent", Pos(0, -2, top + 0.2) * (Cylinder(22.6, 1.0) - Cylinder(21, 3))))
    # 头后面：凹进去的隐私拨动开关（硬件断开麦克风和摄像头的电）和指示灯、四颗螺丝
    by = -fy
    parts.append(("head_privacy_bezel", "dark", Pos(-34, by - 0.2, -8) * plate_xz(30, 13, 1.2, 3)))
    parts.append(("head_privacy_slot", "glass", Pos(-37, by - 0.7, -8) * plate_xz(16, 6, 0.6, 2.5)))
    parts.append(("head_privacy_knob", "red", Pos(-40.5, by - 1.2, -8) * rbox(7, 2.2, 5, 0.8)))
    parts.append(("head_privacy_led", "strip", Pos(-24.5, by - 0.8, -8) * cyl_y(1.7, 0.8)))
    i = 0
    for x in (-50, 50):
        for z in (-17, 17):
            a, b = screw_y(x, by, z, -1)
            parts.append((f"head_screw_{i}", "metal", a))
            parts.append((f"head_screw_hex_{i}", "dark", b))
            i += 1
    # 弹簧天线
    # 软的：弹簧钢丝套硅胶管，高 2 cm，碰到会弯、不戳人
    ax, ay, az = 40, -14, top
    parts.append(("head_antenna_rod", "dark", Pos(ax, ay, az + 8) * Cylinder(1.6, 18)))
    for i in range(3):
        parts.append((f"head_antenna_coil_{i}", "dark", Pos(ax, ay, az + 3 + i * 3.0) * Torus(3.0, 0.9)))
    parts.append(("head_antenna_ball", "strip", Pos(ax, ay, az + 20) * Sphere(5.0)))
    # 头里的占位块
    for s in (-1, 1):
        parts.append((f"ph_eye_screen_{s}", "ph_screen", Pos(s * p.eye_dx, fy - 6, 0) * Box(37.5, 6, 40.4)))
        parts.append((f"ph_mic_{s}", "ph_board", Pos(s * (p.head_w / 2 - 5.2), 0, 0) * Box(4, 14, 14)))
        # 眼皮舵机：在圆屏后面、贴着头顶，轴从屏的上方伸到前面
        parts.append((f"ph_servo_lid_{s}", "ph_servo_s", Pos(s * (p.lid_pivot_x + 5.6), 20.5, p.lid_pivot_z) * Box(23.2, 25.5, 12)))
    parts.append(("ph_head_board", "ph_board", Pos(0, -28, 6) * Box(70, 9, 26)))
    parts.append(("ph_amp_head", "ph_board", Pos(-50, -18, -10) * Box(20, 18, 5)))
    # 点头、歪头的小舵机在球碗两边，用短连杆推万向节；转头的小舵机在球碗正上方
    parts.append(("ph_servo_nod", "ph_servo_s", Pos(-31.5, p.piv_y, -14) * Box(12, 23.2, 25.5)))
    parts.append(("ph_servo_roll", "ph_servo_s", Pos(31.5, p.piv_y, -14) * Box(12, 23.2, 25.5)))
    parts.append(("ph_servo_yaw", "ph_servo_s", Pos(0, p.piv_y, 5.5) * Box(12, 23.2, 25.5)))
    parts.append(("ph_camera", "ph_pi", Pos(0, fy - 16, -2) * Box(25, 12, 24)))
    # 说话用的小喇叭：20×30×7 的腔体喇叭，平放在下巴前面
    parts.append(("ph_speaker_head", "ph_speaker", Pos(0, fy - 16, -25.5) * Box(30, 20, 7)))
    return parts


def head_placeholder_check(p: Params):
    """头里的占位块有没有互相重叠、有没有伸出头壳。返回 (重叠列表, 伸出列表)。"""
    parts = build_head_local(p)
    ph = [(n, s) for n, r, s in parts if r.startswith("ph_")]
    inner = head_shell(p, -2.5)
    return ph, inner


# ---------- 车身和底盘里的占位块 ----------
def build_placeholders(p: Params):
    ph = []
    fy = p.front_y
    # 底盘槽：电池在中间，电机对角
    ph.append(("ph_battery", "ph_batt", Pos(0, 0, 16 + 12) * Box(72, 86, 24)))
    ph.append(("ph_motor_front", "ph_motor", Pos(p.tub_w / 2 - 2 - 37.5, p.wheelbase / 2, p.axle_z + 7) * cyl_x(18.5, 75)))
    ph.append(("ph_motor_rear", "ph_motor", Pos(-p.tub_w / 2 + 2 + 37.5, -p.wheelbase / 2, p.axle_z + 7) * cyl_x(18.5, 75)))
    ph.append(("ph_charger", "ph_board", Pos(-20, -25, 50) * Box(40, 30, 10)))
    ph.append(("ph_fuse_ina", "ph_board", Pos(25, -25, 50) * Box(30, 30, 10)))
    ph.append(("ph_motor_drv", "ph_board", Pos(0, 20, 50) * Box(50, 25, 10)))
    # 车身：肩舵机夹在百宝箱两侧（轴沿肩轴方向），脖子根舵机在顶部
    sx = p.shoulder_x
    for s in (-1, 1):
        servo = Pos(-(20 + 15), 0, 10.5 - 22.6) * Box(40, 24.7, 45.2)   # 轴朝 +X，轴心在原点
        if s < 0:
            servo = mirror(servo, Plane.YZ)
        ph.append((f"ph_servo_shoulder_{s}", "ph_servo", Pos(s * sx, p.shoulder_y, p.shoulder_z) * Rot(0, 0, s * p.cant) * servo))
    ph.append(("ph_servo_neck", "ph_servo", Pos(0, p.neck_y + 4, p.neck_base_z - 10) * Box(40, 45.2, 24.7)))
    ph.append(("ph_servo_door", "ph_servo_s", Pos(p.box_front_w / 2 + 8.5, fy - 31, p.hinge_z + 10.6) * Box(12, 25.5, 23.2)))
    ph.append(("ph_info_screen", "ph_screen", Pos(0, fy - 9, p.screen_z) * Box(100, 12, 32)))
    ph.append(("ph_buttons", "ph_board", Pos(0, fy - 13, p.body_z1 - 8) * Box(60, 8, 6)))
    ph.append(("ph_body_board", "ph_board", Pos(0, -37, 153) * Box(72, 20, 50)))
    ph.append(("ph_ubec", "ph_board", Pos(55, -36, 93) * Box(16, 34, 46)))
    ph.append(("ph_buck", "ph_board", Pos(-58, -36, 82) * Box(14, 30, 24)))
    # 树莓派 5（带主动散热）v1 就装：竖着贴在后壁里面，背后两排进风孔正对着它，热风从两侧上部的孔出去
    ph.append(("ph_pi5", "ph_pi", Pos(0, -41.5, 97) * Box(90, 23, 60)))
    ph.append(("ph_hailo_v2", "ph_board", Pos(0, -26.5, 97) * Box(65, 7, 57)))       # v2 的加速板叠在树莓派上
    ph.append(("ph_lidar_v2", "ph_lidar", Pos(0, p.radar_y, p.radar_z0 + 6 + 20.65) * Box(55.6, 55.6, 41.3)))
    ph.append(("ph_tof_multizone", "ph_board", Pos(0, p.tub_l / 2 - 3.4, 49.5) * Box(13, 2.6, 8)))
    for i, solid in enumerate(box_volumes(p, grow=2.0)):
        ph.append((f"ph_box_{i}", "ph_box", solid))
    ph.append(("ph_speaker", "ph_speaker", Pos(0, p.body_back_y(134) - 10, 134) * cyl_y(20, 18)))
    ph.append(("ph_fan", "ph_fan", Pos(29, p.body_back_y(p.pack_z0 + p.pack_h / 2) - p.pack_d + 4 + 7, p.pack_z0 + 17.5) * Box(30, 10, 30)))
    return ph


# ---------- 总装 ----------
def build(p: Params, pose, with_placeholders=True):
    parts = []
    parts += build_chassis(p)
    parts += build_body(p, pose["door"])
    parts += build_arm(p, pose["r_arm"], +1, with_item=pose.get("item", False))
    parts += build_arm(p, pose["l_arm"], -1)
    head_parts, _ = build_neck_head(p, pose)
    parts += head_parts
    if with_placeholders:
        parts += build_placeholders(p)
    else:
        parts = [x for x in parts if not x[1].startswith("ph_")]
    return parts
