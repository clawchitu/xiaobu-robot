"""整机关键尺寸（v1 预览）。单位 mm。坐标：+Y 是前，+X 是机器人自己的右手边，+Z 向上，地面 Z=0。

改这里的数字，重新运行 build.py，整台模型跟着变。
"""
from dataclasses import dataclass


@dataclass
class Params:
    # ---- 履带（自己打印的链节）----
    track_w: float = 38.0          # 履带宽
    track_cx: float = 64.5         # 履带中心到车中心的距离（整机宽 = 2*(track_cx + track_w/2 + 护板)）
    wheelbase: float = 140.0       # 驱动轮和导向轮的中心距
    pitch: float = 14.0            # 链节节距
    links: int = 31                # 每侧节数
    pitch_r: float = 24.85         # 11 齿驱动轮的节圆半径
    link_t: float = 3.2            # 链节板厚
    axle_z: float = 29.25          # 轮轴离地

    # ---- 护板 ----
    fender_gap: float = 2.2        # 护板内侧到履带外表面的间隙
    fender_t: float = 2.5
    fender_side_z: float = 36.0    # 外侧护板在两轮之间的下沿
    fender_end_z: float = 20.0     # 前后圆弧罩到离地多高

    # ---- 底盘槽 ----
    tub_w: float = 88.0
    tub_l: float = 184.0
    tub_z0: float = 14.0           # 离地间隙
    tub_z1: float = 62.0

    # ---- 车身 ----
    body_w: float = 146.0          # 下沿宽
    body_w_top: float = 116.0      # 上沿宽
    body_d: float = 125.0          # 下沿深
    body_d_top: float = 112.0      # 上沿深（前脸竖直，后背收进去）
    body_h: float = 120.0
    body_z0: float = 64.0          # 车身下沿离地
    wall: float = 2.5
    body_r: float = 8.0            # 车身棱边圆角
    edge_r: float = 2.5            # 前角斜切面、按钮斜面的棱倒圆
    btn_chamfer: float = 8.0       # 车身顶前沿削出的 45° 斜面（放三个实体按钮）

    # ---- 百宝箱和门 ----
    door_w: float = 84.0
    door_h: float = 60.0
    door_t: float = 3.0
    hinge_z: float = 68.0          # 合页离地
    box_h: float = 55.0            # 箱子内部是 T 形：前段宽（斗口），后段窄（给肩舵机让位）
    box_front_d: float = 30.0
    box_rear_w: float = 28.0
    box_rear_d: float = 35.0

    # ---- 胸口 ----
    strip_z: float = 132.0         # 心情灯带中心高度
    seam_z: float = 137.0          # 上下壳分缝
    screen_z: float = 156.0        # 信息屏中心高度
    screen_w: float = 100.0
    screen_h: float = 34.0

    # ---- 手臂 ----
    shoulder_x: float = 71.5       # 肩部安装面到车中心的距离
    shoulder_y: float = 12.5       # 肩轴在车身前脸后面 5 cm
    shoulder_z: float = 124.0      # 肩轴离地
    cant: float = 25.0             # 肩轴向内斜的角度：手往前伸时往中间收
    hub_len: float = 7.0           # 肩部橙色圆盖露在安装面外的厚度（车身前角的斜切面在它里面 2 mm）
    upper_len: float = 78.0        # 肩到肘
    fore_len: float = 54.0         # 肘到手腕转轴
    fore_t: float = 13.0           # 小臂横向厚度（里面是手腕小舵机，12 mm 厚）
    pod: tuple = (38.0, 30.0, 53.0)   # 肘舵机舱：横向、前后、沿大臂（装在大臂外侧靠肘那一头）
    # 手：平行连杆夹爪
    hand_off: float = 6.5          # 夹爪中线比小臂中线往外偏多少
    palm_w: float = 26.0
    palm_n: float = 30.0
    link_len: float = 34.0         # 夹爪连杆长
    jaw_len: float = 42.0          # 夹板长
    jaw_w: float = 22.0            # 夹板宽
    grip_open_max: float = 62.0    # 最大张开
    fork_t: float = 4.0            # 手腕叉厚（PETG）
    grip_link_t: float = 4.0       # 夹爪连杆厚（PETG，转轴是 M2 金属销）
    jaw_r: float = 3.0             # 夹板四个角的圆角
    wrist_in_max: float = 60.0     # 手腕向内摆的极限
    wrist_out_max: float = 30.0

    # ---- 脖子 ----
    neck_y: float = -8.0
    neck_base_z: float = 172.0     # 脖子根转轴（在车身顶盖下面）
    neck_l1: float = 34.0
    neck_l2: float = 34.0          # 上节：顶端就是头的转轴（球节中心）
    piv_in: float = 0.0            # 头的转轴在头底面往里多少（0 = 正好在头底面上）
    piv_y: float = -6.0            # 转轴在头中心后面多少（头的局部坐标）
    ball_r: float = 15.0           # 脖子顶的球节
    bowl_r: float = 22.0           # 头底的球碗（脖子在里面摆）

    # ---- 头 ----
    head_w: float = 140.0
    head_h: float = 65.0
    head_d: float = 90.0
    head_r: float = 28.0           # 正面看的圆角
    eye_dx: float = 32.5           # 眼睛中心到头中心（眼距 65）
    eye_screen_r: float = 16.2     # 1.28 寸圆屏可视半径
    ear_r: float = 19.0
    ear_t: float = 9.0
    # 眼皮：左右各一片，贴在护目镜外面，绕靠近鼻梁那一头的轴转
    lid_len: float = 40.0
    lid_h: float = 10.0
    lid_t: float = 2.2
    lid_pivot_x: float = 14.0
    lid_pivot_z: float = 24.0
    lid_open: float = -4.0         # 张开时外端的仰角（度）
    lid_closed: float = -40.0      # 垂下时外端的仰角

    # ---- 背包 ----
    pack_w: float = 96.0
    pack_d: float = 22.0
    pack_z0: float = 84.0
    pack_h: float = 84.0

    # ---- 雷达平台（背包顶上往后伸）----
    radar_y: float = -90.0         # 雷达帽中心：整个在车身后壁的后面
    radar_z0: float = 156.0        # 平台下沿；雷达扫描面大约在 radar_z0 + 36，高出车身顶面 8 mm
    kill_x: float = 29.5           # 执行器总闸：在雷达平台顶面的右前角（机器人自己的右手边）
    kill_y: float = -67.5

    @property
    def track_outer_r(self):
        return self.pitch_r + 1.2 + self.link_t

    @property
    def fender_ri(self):
        return self.track_outer_r + self.fender_gap

    @property
    def fender_ro(self):
        return self.fender_ri + self.fender_t

    @property
    def box_front_w(self):
        return self.door_w - 8

    @property
    def body_z1(self):
        return self.body_z0 + self.body_h

    @property
    def front_y(self):
        return self.body_d / 2

    @property
    def u_cut(self):
        """车身前角斜切面在手臂坐标里的横向位置。"""
        return self.hub_len - 2

    @property
    def front_half_w(self):
        """前脸（两个斜切面之间）的半宽。"""
        import math
        c, s = math.cos(math.radians(self.cant)), math.sin(math.radians(self.cant))
        v = (self.front_y - self.shoulder_y - s * self.u_cut) / c
        return self.shoulder_x + c * self.u_cut - s * v

    def body_half_w(self, z):
        t = (z - self.body_z0) / self.body_h
        return (self.body_w + (self.body_w_top - self.body_w) * t) / 2

    def body_back_y(self, z):
        t = (z - self.body_z0) / self.body_h
        return -self.body_d / 2 + (self.body_d - self.body_d_top) * t


# 姿势：角度单位是度。
# 手臂写法：(大臂角, 小臂角, 手腕内摆角, 夹爪张开 mm)，角度从“朝下”量起、向前为正；
#          或 ("ik", 往前, 往上, 肘朝上?, 手腕内摆角, 夹爪张开)，由程序反算两个角。
# lid：0 睁开，1 垂到最低；可以写 (右, 左) 让两边不一样。eyes："open" 或 "closed"（屏幕上画的眼睛）。
REST_ARM = (60, 270, 15, 3)
POSES = {
    # 休息：大臂斜向前下，小臂水平折回来，手腕往里摆 15°，手贴着车身侧面收在肩膀下面、履带护板上面
    "rest": dict(door=0, lid=0.0, eyes="open", neck1=20, neck2=-15, yaw=0, nod=0, roll=0,
                 r_arm=REST_ARM, l_arm=REST_ARM),
    # 门开 55° 当斗，右手从上面绕过来、手腕往里摆，把东西送到斗的正上方
    "feed": dict(door=55, lid=(0.0, 0.35), eyes="open", neck1=28, neck2=5, yaw=-18, nod=22, roll=6,
                 r_arm=("ik", 108, 24, True, 42, 26), l_arm=REST_ARM, item=True),
    # 手臂和脖子伸展：右手往前递、夹爪张到最大，左手举起来
    "stretch": dict(door=0, lid=0.0, eyes="open", neck1=32, neck2=22, yaw=14, nod=-10, roll=-8,
                    r_arm=(100, 80, -10, 62), l_arm=(150, 115, -30, 40)),
    # 睡觉：垂头，眼皮垂下，屏幕上的眼睛闭成一条线
    "sleep": dict(door=0, lid=1.0, eyes="closed", neck1=38, neck2=30, yaw=0, nod=28, roll=0,
                  r_arm=REST_ARM, l_arm=REST_ARM),
    # 抬头看人：脖子两节的夹角和休息时一样（v1 第二节是固定的），只靠脖子根往后仰一点、头抬 55°
    "lookup": dict(door=0, lid=0.0, eyes="open", neck1=12, neck2=-23, yaw=-14, nod=-55, roll=6,
                   r_arm=REST_ARM, l_arm=REST_ARM),
}
