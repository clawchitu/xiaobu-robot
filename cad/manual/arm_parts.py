"""第二册用的零件表：手臂每个打印件、舵机，加上螺丝、销、铜螺母装好以后的位置。

打印件和舵机都从 cad/stage1/arm.py 里取；螺丝、销的位置按 arm.py 里开孔的位置算出来，模型改了这里跟着变。
四组各有自己的坐标（和 arm.py 一样）：
  A 不动的：手臂坐标（原点在肩轴和安装面的交点，X 向外，Y 向前，Z 向上）
  U 跟大臂：大臂朝下时和 A 一样
  F 跟小臂：原点在肘轴上，小臂沿 -Z
  H 手：X 是夹爪张开的方向，Y 往前（指尖），Z 沿手腕轴（朝上是手背那一面）
assemble(姿态) 把四组转到手臂坐标里。
"""
import math

from build123d import Box, Cylinder, Pos, Rot

import arm as A
import hardware as HW

L, sts, sc9, ap, tol, bk = A.lay, A.sts, A.sc, A.ap, A.tol, A.bk
D = (sts.t_body - sts.t_shaft_end) / 2
PW, ZE, ZS, ZLO, ZHI = A._pod_dims()
HORN4 = [(sts.horn_pcd / 2 * math.cos(a * math.pi / 2), sts.horn_pcd / 2 * math.sin(a * math.pi / 2)) for a in range(4)]

COLORS = dict(
    bracket="gray", shoulder_module="teal", shoulder_cap="orange", upper_arm="blue", pod="purple", elbow_cap="orange",
    forearm="green", palm="yellow", palm_plate="brown", wrist_cap="orange", link_a_r="pink", link_a_l="pink",
    link_b_r="teal", link_b_l="teal", jaw_r="orange", jaw_l="orange", pad_r="white", pad_l="white",
    servo_sh="dark", servo_el="dark", servo_wr="dark", servo_gr="dark", horn_sh="brass", horn_el="brass", horn_wr="white", horn_gr="white",
    adapter="green", table="brown", clamps="steel",
)
for _n in ("sh_pa2 mod_screws adapter_screws horn_sh_screw sh_m3x30 el_pa2 pod_screws horn_el_screw el_m3x20 wr_screws horn_wr_screw "
           "horn_gr_screw gr_screws la_screws sh_washers pin_al pins_b_top pins_b_bot pins_jaw_r pins_jaw_l wr_m2x6 plate_screws").split():
    COLORS[_n] = "red"
COLORS["br_inserts"] = COLORS["pod_inserts"] = "brass"
COLORS["sh_washers"] = "steel"



def _horn_screw():
    """舵盘袋原装小自攻（7.5）+ 头下的打印垫圈（盘 10b），画成一件。原点在垫圈顶面（螺丝头底）。"""
    return HW.pan_screw(1.8, A.HORN_SCREW_LEN) + Pos(0, 0, -A.HORN_WASHER_T) * A.horn_washer()

def _pin(x, y, z0, z1):
    return HW.place(HW.pin(2.0, abs(z1 - z0)), (x, y, (z0 + z1) / 2), (0, 0, 1))


def adapter_board():
    """微雪转接板的示意：一块板，上面几个凸起的座子。贴柱子的面在 X=0，往 -X 长。"""
    w, h = A.adapter.width, A.adapter.length
    s = Pos(-0.8, 0, 0) * Box(1.6, w, h)
    s += Pos(-1.6 - 2.5, 0, h / 2 - 5) * Box(5, 9, 8)                 # USB-C
    s += Pos(-1.6 - 3.5, -8, -h / 2 + 6) * Box(7, 8, 6)               # 舵机座
    s += Pos(-1.6 - 3.5, 8, -h / 2 + 6) * Box(7, 8, 6)
    s += Pos(-1.6 - 4.0, 9, 4) * Box(8, 10, 8)                        # 电源端子
    px, py = A.adapter.hole_pitch
    for sz in (-1, 1):
        for sy in (-1, 1):
            s -= Pos(0, sy * py / 2, sz * px / 2) * Rot(0, 90, 0) * Cylinder(1.3, 10)
    return s


def g_clamp():
    """G 字夹的示意。压脚的中心在原点（压在底板的圆窝里），开口朝 +X，夹住下面 31 厚的东西（底板 6 加桌板 25）。"""
    grip = 31.0
    s = Pos(-22, 0, 22) * Box(8, 10, grip + 60)                       # 背梁
    s += Pos(-9, 0, 48) * Box(34, 10, 8)                              # 上臂
    s += Pos(-7, 0, -grip - 4) * Box(38, 10, 8)                       # 下臂
    s += Pos(0, 0, 28) * Cylinder(3.5, 56)                            # 丝杆
    s += Pos(0, 0, 1.5) * Cylinder(9, 3)                              # 压脚
    s += Pos(0, 0, 58) * Rot(90, 0, 0) * Cylinder(2.5, 40)            # 手柄
    return s


def grp_a():
    P = {}
    P["bracket"], P["shoulder_module"], P["shoulder_cap"] = A.part("bracket"), A.part("shoulder_module"), A.part("shoulder_cap")
    P["servo_sh"] = Pos(-L.panel_web - D, 0, 0) * Rot(180, 0, 0) * Rot(0, 90, 0) * A.part("sts_body")
    z1 = sts.axis_end
    P["sh_pa2"] = [HW.place(HW.pan_screw(2.0, 6), (0, sy * sts.mount_y / 2, sts.mount_ref - dx), (1, 0, 0)) for dx in sts.mount_x for sy in (-1, 1)]
    mz = [(sy * L.mount_dy, A.SH_ZC + sz * L.mount_dz) for sy in (-1, 1) for sz in (-1, 1)]
    P["mod_screws"] = [HW.place(HW.cap_screw(3, 8), (-2.5, y, z), (1, 0, 0)) for y, z in mz]
    P["br_inserts"] = [HW.place(HW.insert(), (-L.panel_t, y, z), (1, 0, 0)) for y, z in mz]
    xb = -L.panel_t - bk.wall_t
    P["adapter"] = Pos(xb - 5.0, 0, bk.board_z) * adapter_board()
    px, py = A.adapter.hole_pitch
    P["adapter_screws"] = [HW.place(HW.cap_screw(2.5, 6), (xb - 5.0 - 1.6, sy * py / 2, bk.board_z + sz * px / 2), (-1, 0, 0)) for sy in (-1, 1) for sz in (-1, 1)]
    zb = -ap.shoulder_z + bk.base_t - 0.6
    P["clamps_back"] = [Pos(x, y, zb) * g_clamp() for x, y in bk.clamp_at[:2]]
    P["table"] = Pos(60, -10, -ap.shoulder_z - 12.5) * Box(330, 300, 25)
    return P


def grp_u():
    P = {}
    P["upper_arm"], P["pod"], P["elbow_cap"] = A.part("upper_arm"), A.part("pod"), A.part("elbow_cap")
    P["horn_sh"] = Pos(-L.panel_web - D, 0, 0) * Rot(0, 90, 0) * A.part("sts_horn")
    P["horn_sh_screw"] = HW.place(HW.pan_screw(3.0, 6, 5.5), (L.sh_horn_u, 0, 0), (1, 0, 0))
    u0, u1 = L.plate_u, L.plate_u + L.plate_t
    P["sh_m3x30"] = [HW.place(HW.cap_screw(3, 30), (u1 + A.SH_WASHERS, y, z), (1, 0, 0)) for y, z in HORN4]   # 头下垫 2 片 M4 垫片
    P["sh_washers"] = [HW.place(Cylinder(4.5, A.SH_WASHERS) - Cylinder(2.15, 5), (u1 + A.SH_WASHERS / 2, y, z), (1, 0, 0)) for y, z in HORN4]
    P["servo_el"] = Pos(u1 + D, 0, -ap.upper_len) * Rot(180, 0, 0) * Rot(0, -90, 0) * A.part("sts_body")
    P["el_pa2"] = [HW.place(HW.pan_screw(2.0, 6), (u0 + L.plate_t - L.panel_web, sy * sts.mount_y / 2, -A.ap.upper_len - sts.mount_ref + dx), (-1, 0, 0)) for dx in sts.mount_x for sy in (-1, 1)]
    pz = [(sy * 8.5, z) for z in (ZLO + L.pod_end / 2, ZHI - L.pod_end / 2) for sy in (-1, 1)]
    P["pod_screws"] = [HW.place(HW.cap_screw(3, 8), (u0 + tol.m3_head_h, y, z), (-1, 0, 0)) for y, z in pz]
    P["pod_inserts"] = [HW.place(HW.insert(), (u1, y, z), (-1, 0, 0)) for y, z in pz]
    return P


def grp_f():
    P = {}
    P["forearm"] = A.part("forearm")
    u1 = L.plate_u + L.plate_t
    hu = L.elbow_horn_u
    P["horn_el"] = Pos(u1 + D, 0, 0) * Rot(0, -90, 0) * A.part("sts_horn")
    P["horn_el_screw"] = HW.place(HW.pan_screw(3.0, 6, 5.5), (hu, 0, 0), (-1, 0, 0))
    seat = hu - (20.0 - 2.0)
    P["el_m3x20"] = [HW.place(HW.cap_screw(3, 20), (seat, y, z), (-1, 0, 0)) for y, z in HORN4]
    P["servo_wr"] = Pos(L.uf, L.y_wst, -ap.fore_len) * Rot(-90, 0, 0) * Rot(0, 0, 90) * A.part("sc09_body")
    zc = -ap.fore_len + sc9.axis_off
    ear_top = L.y_wsb + sc9.ear_z1
    P["wr_screws"] = [HW.place(HW.pan_screw(2.0, 8), (L.uf, ear_top, zc + sg * sc9.ear_pitch / 2), (0, 1, 0)) for sg in (-1, 1)]
    P["horn_wr"] = Pos(L.uf, L.y_wst, -ap.fore_len) * Rot(-90, 0, 0) * A.part("sc09_horn")
    P["horn_wr_screw"] = HW.place(HW.pan_screw(2.0, 4), (L.uf, L.y_wst + sc9.horn_top, -ap.fore_len), (0, 1, 0))
    return P


def grp_h(grip=30.0):
    P = {}
    for n, role, s in A.hand_parts(grip, True):
        P[n] = s
    P["servo_gr"], P["horn_gr"] = P.pop("ph_servo_grip"), P.pop("grip_horn")
    for k in ("pins_r", "pins_l"):
        P.pop(k)
    a = A.grip_angle(grip)
    hs = L.hs
    sa, ca = math.sin(a * A.D2R), math.cos(a * A.D2R)
    P["horn_gr_screw"] = HW.place(HW.pan_screw(2.0, 4, 3.3), (L.a_x, hs, L.y_gst + sc9.horn_top_real - 1.2), (0, 0, 1))   # 原装中心螺丝，头沉在舵盘顶的凹窝里
    gx = L.a_x - sc9.axis_off
    P["gr_screws"] = [HW.place(HW.pan_screw(2.0, 8), (gx + sg * sc9.ear_pitch / 2, hs, L.y_gsb + sc9.ear_z0), (0, 0, -1)) for sg in (-1, 1)]
    P["la_screws"] = [HW.place(_horn_screw(), (L.a_x + r * sa, hs + r * ca, L.y_link1 + A.HORN_WASHER_T), (0, 0, 1)) for r in A.LINK_HOLE_R]
    P["pin_al"] = _pin(-L.a_x, hs, L.y_guard1 - 12, L.y_guard1)
    bxv, bh = L.ab
    P["pins_b_top"] = [_pin(sg * (L.a_x + bxv), hs + bh, L.y_guard1 - 12, L.y_guard1) for sg in (1, -1)]
    P["pins_b_bot"] = [_pin(sg * (L.a_x + bxv), hs + bh, L.y_plate0, L.y_plate0 + 12) for sg in (1, -1)]
    for sg, tag in ((1, "r"), (-1, "l")):
        ax, ah = sg * (L.a_x + ap.link_len * sa), hs + ap.link_len * ca
        P["pins_jaw_" + tag] = [_pin(ax, ah, L.y_link1 + 3.25 - 12, L.y_link1 + 3.25),
                                _pin(ax + sg * bxv, ah + bh, L.y_link1 - 12, L.y_link1),
                                _pin(ax + sg * bxv, ah + bh, L.y_bbar0, L.y_bbar0 + 12)]
    wx = -L.hand_off
    P["wr_m2x6"] = HW.place(_horn_screw(), (wx + A.HORN_HOLES[1], 0, L.y_arm1 - 0.8 + A.HORN_WASHER_T), (0, 0, 1))   # 手腕舵盘臂上的孔 2
    h1 = hs + sc9.width / 2 + A.G + L.palm_wall
    P["plate_screws"] = [HW.place(HW.pan_screw(2.0, 8), (x, h1, L.y_gsb - 0.15 - 4.0), (0, 0, -1)) for x in A.PLATE_SCREW_X]
    return P


_CACHE = {}


def _get(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


def local(group, grip=30.0):
    """某一组在它自己坐标里的件。"""
    if group == "H":
        return _get(("H", grip), lambda: grp_h(grip))
    return _get(group, {"A": grp_a, "U": grp_u, "F": grp_f}[group])


def _move(loc, d):
    return {k: ([loc * s for s in v] if isinstance(v, list) else loc * v) for k, v in d.items()}


def assemble(pose):
    """整只手臂在手臂坐标里，姿态 = (大臂角, 小臂角, 手腕角, 夹爪张开)。返回 {名字: 实体 或 [实体]}。"""
    def build():
        th1, th2, wrist, grip = pose
        U, F, H = A.frames(th1, th2, wrist)
        P = dict(local("A"))
        P.update(_move(U, local("U")))
        P.update(_move(F, local("F")))
        P.update(_move(H, local("H", grip)))
        return P
    return _get(("asm",) + tuple(pose), build)
