"""阶段 1 的右手臂：肩模块、大臂、肘舵机舱、小臂、手掌、夹爪、桌面支架。

单位 mm。每个零件都按“打印时的摆放”建模：Z=0 是贴热床的那一面。
装配用的手臂坐标（和 cad/robot.py 的 build_arm 一样）：原点在肩轴和安装面的交点，
X 向外（肩轴方向，文中叫 u），Y 向前，Z 向上；角度从“朝下”量起、向前为正。

这个文件的前半部分是参数：舵机的真实尺寸（每个数都写了来源）、公差、手臂自己的尺寸。
舵机尺寸分三种：
  [图纸]  官方图纸上标了数字的，可以当定位基准。
  [量图]  官方图纸上画了但没标数字，按像素量的，误差约 ±0.5。只用来留空间，不当基准。
  [待量]  查不到。设计不依赖它；名义值只为了把图画出来，到货后量了再改。
"""
import math
from dataclasses import dataclass

D2R = math.pi / 180


# ---------------- 舵机和板子的真实尺寸 ----------------
@dataclass
class STS3215:
    """飞特 STS3215（ST3215）。
    来源 A：飞特 ST-3215-C047 产品规格书 A/0（2023-7-20）第 6 页外观尺寸、第 7 页配件、第 8 页包装。
            https://files.seeedstudio.com/products/Feetech/108090003_FEETECH_ST-3215-C047-Datasheet.pdf
            （C047 是 12V 版，和 7.4V 版 C001 同一个壳。）
    来源 B：微雪 ST3215 Servo 文档的尺寸图。https://docs.waveshare.com/ST3215_Servo
    局部坐标（下面 sts_body 用的）：输出轴沿 +Z，轴心在原点；壳体的长方向沿 X，长的那一头在 -X；
    Z=0 是出轴那一头的壳面（厚 29 的那一段的正面）。"""
    # [实测] 是 12 月 9 日用卡尺量的实物（7.4V 版 STS3215），和图纸不一样的以实测为准
    length: float = 45.2         # [实测 45.2；图纸 A 45.23 / B 45.22] 壳长
    width: float = 24.85         # [实测 24.85；图纸 24.72] 壳宽
    axis_end: float = 9.9        # [实测 9.9；图纸 B 10.11] 输出轴离近的那一端（端面到轴远侧 12.80 减半径 2.9）
    t_shaft_end: float = 29.0    # [图纸 A、B] 出轴那一头的壳厚
    t_body: float = 32.0         # [图纸 A、B] 主体厚：正面、背面各比出轴那一头高 1.5。只用来定正面（贴板那一面）的台阶
    t_back: float = 33.0         # [实测 33，不含输出轴和背面凸台] 正面到背面最远处。背面的让位、顶柱、插头都从这里算
    t_total: float = 35.0        # [图纸 A、B] 含正面标签凸起和背面凸起的总厚
    step_x: float = 15.6         # [量图 A] 厚 29 的那一段从近端算起有多长
    bump_front: float = 0.6      # [量图 A] 正面凸起比主体高多少（在宽度方向中间约 14 宽的一条）
    bump_rear: float = 0.0       # 原来按图量的 1.6（背面远端那圈框）。实测的 t_back 33 已经含了它，按整个背面都到 33 算，所以这里是 0
    spline_h: float = 3.7        # [实测 3.7；图纸 A 3.4] 输出花键露出壳面
    spline_od: float = 5.8       # [实测 5.8；图纸 A 5.9] 25T
    idler_d: float = 6.0         # [实测 6；图纸 A 6.0] 背面和输出轴同轴的圆凸台（中间有螺丝孔）
    idler_h: float = 3.6         # [实测约 3.6；图纸 A 4.1] 凸台露出背面
    # 随机的金属舵盘（6061 铝，主、副各一个）
    horn_od: float = 19.95       # [图纸 A 19.95 / B 19.2] 两处对不上，按大的留位置
    horn_pcd: float = 14.0       # [图纸 A、B] 4 个孔所在圆的直径，孔和壳的长宽方向对齐
    horn_thread: str = "M3"      # [图纸 A] 4-M3 螺纹孔
    horn_flange_t: float = 2.5   # [图纸 A] 主舵盘法兰厚
    horn_h: float = 4.5          # [图纸 A] 主舵盘总高（凸台朝舵机，比法兰高 2.0）
    horn_hub_d: float = 9.0      # [图纸 A]
    horn_center_d: float = 3.2   # [图纸 A] 中心螺丝孔，中心螺丝 M3×6
    idler_horn_flange_t: float = 2.1   # [图纸 A] 副舵盘法兰厚
    idler_horn_h: float = 3.1    # [图纸 A] 副舵盘总高
    horns_span: float = 37.25    # [图纸 B] 主、副舵盘外表面之间的距离
    horn_face: float = 4.8       # [待量] 主舵盘外表面高出出轴那头的壳面。只知道在 4.3 到 5.2 之间
    #                              （主副加起来 37.25 - 29 = 8.25）。接舵盘的零件都留了 ±1 的余量
    # 壳上的安装孔（随机带 8 颗 PA2.0 自攻螺丝）
    mount_x: tuple = (18.41, 39.11)       # [图纸 B] 正面 4 个孔离出轴那一端的距离
    mount_ref: float = 10.11     # [图纸 B] 孔位按图纸“离输出轴”算（孔离端面 mount_x 减去图纸上轴离端面 10.11）：
    #                              孔和轴的相对位置由齿轮箱定，比实测轴离端面（9.9，量出来的，含误差）更可靠
    mount_x_rear: tuple = (18.41, 42.86)  # [图纸 B] 背面 4 个孔
    mount_y: float = 20.5        # [图纸 B] 宽度方向的孔距
    # 线
    conn_x: float = 13.95        # [实测：插口中线离凸台那头端面 23.85，减 9.9；图纸 A 12.5] 两个 5264-3P 插座左右并排在背面，
    #                              夹在凸台和背面那块长方形凹槽之间，插头垂直插进去
    cable_len: float = 200.0     # [实测 20 cm] 随机一根线（另买了 30 cm 5264-3P 反向线）
    plug_h: float = 12.4         # [实测] 插头插上、线弯过去以后，一共高出舵机背面多少
    plug_w: float = 21.0         # [量照片] 两个插座并排的总宽（舱里按舵机全宽让位，这个只给自查用）
    plug_len: float = 7.0        # [量照片] 插座沿舵机长度方向多长
    mass: float = 55.0           # [图纸 A] 克
    stall_kgcm: float = 19.5     # 7.4V 版堵转力矩（商品页；12V 版规格书是 30）
    rated_kgcm: float = 6.5      # 按 12V 版“额定 10 / 堵转 30”的比例折到 7.4V 版


@dataclass
class SC09:
    """飞特 SC09 / SCS0009。
    来源：飞特 SCS0009 产品规格书 A/0（2020-11-23）第 4、6、8 页。
          https://files.seeedstudio.com/products/Feetech/SCS0009-Specifications.pdf
    局部坐标（sc09_body 用的）：输出轴沿 +Z，轴心在原点；壳体长方向沿 X，长的那一头在 -X；
    Z=0 是壳体顶面（水滴形齿轮盖的顶）。"""
    length: float = 23.3         # [图纸] 壳长（规格表写 23.2，图上 23.3，按大的）
    width: float = 12.1          # [图纸]
    height: float = 25.25        # [图纸] 底到顶面
    step_h: float = 21.45        # [图纸] 齿轮盖以外的壳顶离底
    cover_len: float = 15.1      # [量图] 水滴形齿轮盖从近端往里有多长（轴往里约 9.2）
    spline_h: float = 3.2        # [图纸] 花键高出顶面
    spline_od: float = 3.95      # [图纸] 20T，中心 M2 内螺纹，舵盘螺丝 M2×4
    axis_off: float = 5.7        # [图纸] 输出轴离壳体中线（即离近端 5.95），宽度方向居中
    ear_span: float = 32.5       # [图纸] 耳尖到耳尖（16.25 + 16.25，以壳体中线对称）
    ear_w: float = 11.0          # [图纸] 耳宽
    ear_z0: float = 16.8         # [图纸] 耳的下表面离底
    ear_z1: float = 18.4         # [图纸] 耳的上表面离底
    ear_hole: float = 2.0        # [图纸] 2-Ø2
    ear_pitch: float = 28.5      # [图纸] 两个耳孔的距离（各离中线 14.25；近的那个离输出轴 8.55）
    cable_len: float = 150.0     # [图纸] 一根尾线，5264-3P
    # 尾线从哪里出来。[实物照片 2026-12-12，强哥拍的 SCS0009：043625 / 043824 / 044416 / 044621]
    # 图纸上看不出来，之前当成“离输出轴远的那一头”是错的。实物：从“输出轴那一头”的端面最底下水平伸出来，
    # 三根细线并排（黑、黑、白，白的最靠边），贴着印 FEETECH 字的那个侧面的角；对角是底盖螺丝。
    # 局部坐标里：端面 x = +5.95（近端），z = -height（底），y 从 +width/2 往里约 cable_w。
    cable_side: int = 1          # [照片] 出线靠 +Y 侧面（印 FEETECH 字的那面）。装进小臂以后是朝身体的那一侧
    cable_w: float = 3.88        # [实测 2026-12-13] 三根线并排的扁线束宽（照片估的是 4），厚约 1.3
    cable_d: float = 1.3         # [照片估] 单根线外径
    plug_w: float = 10.0         # [实测 2026-12-12] 尾线插头最宽处（带两边的卡扣翼）
    mass: float = 13.2           # [图纸]
    stall_kgcm: float = 2.3      # 6V 堵转（商品页）
    # 随机的塑料舵盘（单臂 2 个、十字 1 个、圆盘 1 个）：规格书没有图纸
    horn_plate_t: float = 1.49   # [实测] 一字舵盘平板部分的厚度
    horn_total: float = 4.03     # [实测] 含上下两面套筒凸起的总厚。上下各凸多少没量；零件按“上面最多凸 2.54（全部在上面）”让位
    horn_top: float = 3.2        # [估] 单臂舵盘装到底以后，臂的上表面高出舵机顶面多少（套筒底离壳顶约 0.3 + 下套筒约 1.27 + 平板 1.49 ≈ 3.1）。
    #                              名义值取“和花键顶一样高”。手腕那里靠下面的轴孔上下浮动 ±1.5 吸收；
    #                              夹爪那里靠垫片吸收
    horn_arm_w: float = 7.0      # [待量] 给舵盘臂留的空位宽度（不是舵盘的尺寸，是比它宽的让位）
    horn_keep: float = 9.0       # 旧做法（12-13 前）：夹爪舵盘臂剪到 9（顶板扇形口半径 10）。新做法不剪，见下面 horn_len
    # 夹爪「不剪舵盘」做法（2026-12-13 起，强哥的思路）：用每包里那个**短单臂**舵盘，整条臂压在右内连杆下面，
    # 两颗 M2 自攻（长 6） 穿连杆拧进臂上的孔 2、孔 4（HORN_HOLES）锁住连杆。舵盘顶面中心是个凹窝，原装中心螺丝的头沉在里面，
    # 所以不能靠螺丝头定心，定心靠孔 2 那颗（圆孔）。下面的外形是包络（比实物大，留空间用），不用再量
    horn_len: float = 18.0       # 轴心到臂尖的包络（短单臂实物约 16.5：孔 4 在 14.4）。连杆底槽和顶板口按这个留
    horn_arm_hw: float = 3.0     # 臂半宽的包络
    horn_hub_r: float = 3.5      # 中心圆盘半径的包络
    horn_top_real: float = 4.4   # [估] 舵盘压到底后臂上表面高出舵机顶面多少。horn_top 3.2 是旧估值，
    #                              现场连杆被抬高约 1.1–1.25 吃光护板间隙，按 horn_total 4.03 推 4.3–4.45。右内连杆底面按这个让位
    hub_screw_head_d: float = 3.3   # [实测 12-13] 原装中心螺丝头径约 3.3，头沉在舵盘顶面的凹窝里


@dataclass
class BusAdapter:
    """微雪 Bus Servo Adapter (A)。来源：微雪 wiki 和商品页。"""
    length: float = 42.0         # wiki：板 42 × 33
    width: float = 33.0
    hole_d: float = 2.5          # wiki：安装孔直径
    hole_pitch: tuple = (37.0, 28.0)   # 只有商品页一处写了，没看到图。支架上同时留了扎带孔


# ---------------- 公差（试完公差试片报档位，改这里重出）----------------
@dataclass
class Tol:
    m3_clear: float = 3.4        # M3 过孔
    m3_head: float = 7.2         # M3 内六角圆柱头的沉孔直径：头 5.5 + 1.7（12-13 从 6.0 放宽；正好 7.0 时大臂的网格有切线面导不出，工具好进）
    m3_head_h: float = 3.2
    insert_d: float = 4.0        # M3 热熔铜螺母（外径 4.2、长 5）的孔
    insert_depth: float = 6.5
    m2_clear: float = 2.4        # M2 过孔
    m2_tap: float = 1.7          # M2 自攻螺丝的底孔
    pa2_clear: float = 2.8       # 舵机自带 PA2.0 自攻螺丝的过孔（故意大一点，孔位差 0.4 也能进；12-09 从 2.6 放大，Fable 审读意见）
    servo_gap: float = 0.25      # 舵机槽每边间隙
    pin_tight: float = 2.0       # M2 销压紧的孔
    pin_loose: float = 2.2       # M2 销在里面转的孔
    run_gap: float = 0.3         # 会动的面之间每边留的缝
    fit_gap: float = 0.15        # 不动的插接面每边留的缝


@dataclass
class ArmParams:
    """手臂自己的尺寸。带“定稿”的是预览模型（cad/params.py）里定下来的，不改。"""
    upper_len: float = 78.0      # 定稿：肩到肘
    fore_len: float = 54.0       # 定稿：肘到手腕转轴
    link_len: float = 34.0       # 定稿：夹爪连杆长
    jaw_len: float = 42.0        # 定稿：夹板长
    jaw_w: float = 22.0          # 定稿：夹板宽
    grip_open_max: float = 62.0  # 定稿：最大张开
    link_w: float = 7.0          # 定稿：连杆截面 4 × 7
    link_t: float = 4.0
    fork_t: float = 4.0          # 定稿：手腕叉厚
    shoulder_z: float = 124.0    # 定稿：肩轴离地（桌面支架上是离桌面）
    cant: float = 25.0           # 定稿：整机上肩轴向内斜（桌面支架不做这个斜度）


sts = STS3215()
sc = SC09()
adapter = BusAdapter()
tol = Tol()
ap = ArmParams()


# =====================================================================================
#  下面是建模。先是手臂自己的布局尺寸（都从上面的舵机尺寸推出来），再是零件。
# =====================================================================================
from build123d import (Axis, Box, Circle, Cylinder, Plane, Polygon, Pos, Rectangle, RectangleRounded, Rot,  # noqa: E402
                       SlotCenterToCenter, chamfer, extrude, fillet, mirror)


@dataclass
class Layout:
    """各层、各节的位置。u 是手臂坐标的 X（向外）。"""
    # ---- 肩 ----
    panel_t: float = 5.0          # 肩模块面板厚（u 从 -5 到 0）
    panel_web: float = 3.0        # 面板在舵机正面那里的厚度：舵机主体正面贴在 u = -3
    panel_w: float = 48.0         # 面板宽（前后）。12-13 从 43 放宽：M3 沉孔放到 Ø7 以后不破边
    panel_h: float = 55.0         # 面板高
    tub_wall: float = 2.5         # 槽的上、下壁
    tub_side: float = 1.8         # 槽的两侧壁：薄一点，给安装螺丝旁边留肉
    tub_depth: float = 25.0       # 兜住舵机的槽从面板内侧往里多深
    mount_dy: float = 19.0        # 4 颗安装螺丝：离舵机壳中心 ±19（前后）、±22（上下），躲开肩盖
    mount_dz: float = 22.0
    cap_r: float = 17.0           # 肩盖外半径（12-13 从 18 改小：离面板 M3 螺丝头 0.4 → 1.4）
    cap_h: float = 7.0
    hub_r: float = 10.5           # 肩毂半径
    # ---- 大臂 ----
    plate_u: float = 21.0         # 大臂板内侧面
    plate_t: float = 6.0
    pod_wall: float = 2.6         # 舵机舱侧壁
    pod_end: float = 7.0          # 舵机舱两头的壁（里面有铜螺母）
    pod_floor: float = 2.4        # 舵机舱最外面那层
    pod_wire_w: float = 12.0      # 舵机舱两头端壁内侧的竖线槽：宽（12-13 从 7 放宽；离开口 8 mm 以内还是 7，躲开铜螺母孔）
    pod_wire_d: float = 3.5       # 竖线槽往端壁里挖多深。端壁 7，挖完剩 3.5（12-13 从 3 加深）。设成 0 就是没有线槽的旧样子
    plug_gap: float = 3.0         # 插头（含线弯）顶到舱底之前再留多少（12-13 从 1 放宽到 3）
    # ---- 小臂 ----
    fore_w: float = 16.6          # 小臂横向厚（SC09 宽 12.1 + 间隙 + 两边各 2）
    fore_gap: float = 1.5         # 小臂和大臂板之间的缝
    elbow_hub_r: float = 13.0
    wrist_r: float = 12.0         # 小臂远端绕手腕轴的圆角半径
    wrist_floor: float = 3.9      # 手腕舵机底下那层
    pivot_r: float = 4.0          # 手掌底板上那根短轴的半径（插进小臂底下的孔）
    # 手腕舵机的线（v3，2026-12-12）：线从舵机“靠手那头”端面的底角出来（见 SC09.cable_side），不是靠肘那头。
    # 靠手端壁底下挖一个拐弯的窝 → 槽底靠身体那一侧的墙角挖一道线槽 → 靠肘那头槽底的大方口穿出去 → 底面的缺口引到扎带位
    wire_hole_w: float = 12.5     # 槽底方口：横向（插头最宽 10，强哥要求留余量 ≥ 12）。v1 是 6，v2 是 8
    wire_hole_l: float = 8.5      # 槽底方口：沿小臂长。v1 是 4.5，v2 是 11.5（那时插头竖着过）
    wire_ch_wall: float = 1.2     # 线槽往侧壁里挖多深（侧壁 2，剩 0.8 = 4 层，贴热床）
    wire_ch_drop: float = 1.6     # 线槽比舵机底面低多少（槽底板 3.9，剩 2.3）
    wire_ch_up: float = 3.0       # 线槽比舵机底面高多少
    wire_pocket_d: float = 2.4    # 靠手端壁底下拐弯的窝：往端壁里挖多深
    wire_pocket_w: float = 8.5    # 拐弯的窝：从靠身体的槽边往外侧多宽（出线在这一侧的 4 mm 里，多留一倍）
    # ---- 手 ----
    hand_off: float = 10.5        # 夹爪中线比手腕轴往外偏（预览是 6.5；真舵机带安装耳，手掌宽 38，偏少了手会蹭到身体那一侧）
    palm_rear: float = 13.5       # 手掌后沿离手腕轴
    palm_wall: float = 2.4
    palm_hw: float = 19.0         # 手掌半宽
    front_boss: float = 2.4       # 手掌前壁下半截加厚多少（拧底板螺丝）
    palm_wire_w: float = 6.0      # 手掌后壁出线缺口宽（v3）：扁线 3.88 + 2。v2 是 2.4 宽的进口加一个搭线的台阶
    palm_wire_h: float = 4.5      # 缺口高：线厚 1.3 + 2，再多给 1（12-13 下午 3.5 → 4.5）
    a_x: float = 6.0              # A 杆转轴离夹爪中线（右边那根就是夹爪舵机的输出轴）
    ab: tuple = (9.0, -4.0)       # B 转轴相对 A 转轴
    jaw_c: float = 4.1            # 硅胶垫表面比 A' 销往里多少
    deck_t: float = 3.0           # 手掌顶板比夹爪舵机顶面高多少
    bar_t: float = 4.4            # 连杆厚（定稿 4，加 0.4 是因为舵盘螺丝要沉进去）
    guard_gap: float = 1.25       # 连杆上表面到护板下表面
    guard_t: float = 3.0          # 齿轮护板厚
    gear_m: float = 1.0
    gear_z: int = 12
    arm_t: float = 4.4            # 手腕叉上片厚
    plate_t2: float = 4.0         # 手腕叉下片（手掌底板）厚
    bar_zone: float = 5.0         # 夹爪舵机底面到底板上表面：外连杆下面那根在这一层里

    # ---------- 推出来的量 ----------
    @property
    def uf(self):                 # 小臂中线
        return self.plate_u - self.fore_gap - self.fore_w / 2

    @property
    def elbow_horn_u(self):       # 肘舵机主舵盘外表面（朝里的那一面）
        return self.plate_u + self.plate_t + (sts.t_body - sts.t_shaft_end) / 2 - sts.horn_face

    @property
    def sh_horn_u(self):          # 肩舵机主舵盘外表面
        return -self.panel_web - (sts.t_body - sts.t_shaft_end) / 2 + sts.horn_face

    @property
    def hs(self):                 # 夹爪舵机输出轴离手腕轴
        return self.palm_rear + self.palm_wall + (sc.width + 2 * tol.servo_gap) / 2

    # 手的各层高度（y：沿手腕轴方向，0 是手的中面，也就是小臂的中面）。从底板下表面一层一层往上推
    y_plate0: float = -20.9       # 底板下表面

    @property
    def y_plate1(self):
        return self.y_plate0 + self.plate_t2

    @property
    def y_gsb(self):              # 夹爪舵机底面
        return self.y_plate1 + self.bar_zone

    @property
    def y_gst(self):              # 夹爪舵机顶面
        return self.y_gsb + sc.height

    @property
    def y_deck(self):             # 手掌顶板上表面
        return self.y_gst + self.deck_t

    @property
    def y_link0(self):            # 上层连杆下表面 = 夹爪舵盘臂上表面
        return self.y_gst + sc.horn_top

    @property
    def y_link1(self):
        return self.y_link0 + self.bar_t

    @property
    def y_guard0(self):
        return self.y_link1 + self.guard_gap

    @property
    def y_guard1(self):
        return self.y_guard0 + self.guard_t

    @property
    def y_arm0(self):             # 手腕叉上片下表面 = 手腕舵盘臂上表面
        return self.y_wst + sc.horn_top

    @property
    def y_arm1(self):
        return self.y_arm0 + self.arm_t

    @property
    def y_wst(self):              # 手腕舵机顶面
        return self.y_wsb + sc.height

    @property
    def y_wsb(self):              # 手腕舵机底面：底下那层加 1.45 的缝，正好到底板上表面
        return self.y_plate1 + 1.45 + self.wrist_floor

    @property
    def y_bbar0(self):            # 外连杆下面那根
        return self.y_plate1 + 0.3

    @property
    def y_bbar1(self):
        return self.y_bbar0 + self.bar_t


lay = Layout()


# ---------------- 小工具 ----------------
def bx(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cz(r, z0, z1, x=0.0, y=0.0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def cx(r, x0, x1, y=0.0, z=0.0):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cy(r, y0, y1, x=0.0, z=0.0):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def prism(sketch, z0, z1):
    """XY 平面里的截面，从 z0 拉到 z1。"""
    out = extrude(sketch, z1 - z0)
    if out.bounding_box().min.Z < -1e-6:          # 截面是顺时针画的：法线朝下，反过来拉
        out = extrude(sketch, -(z1 - z0))
    return Pos(0, 0, z0) * out


def valid(s):
    v = s.is_valid
    return v() if callable(v) else bool(v)


def soften(s, r=1.0, pick=None):
    """外露的棱倒圆；倒不动就退成小一点的，再不行保持原样。pick 是挑棱的函数。"""
    for rr in (r, r * 0.7, r * 0.45):
        try:
            es = s.edges() if pick is None else [e for e in s.edges() if pick(e)]
            if not es:
                return s
            out = fillet(es, rr)
            if valid(out) and len(out.solids()) == 1:
                return out
        except Exception:
            continue
    return s


def bevel(s, d, pick):
    for dd in (d, d * 0.6):
        try:
            es = [e for e in s.edges() if pick(e)]
            if not es:
                return s
            out = chamfer(es, dd)
            if valid(out) and len(out.solids()) == 1:
                return out
        except Exception:
            continue
    return s


def one(s):
    """布尔运算以后只留最大的那一块（防止留下碎片），并确认是一个实体。"""
    ss = s.solids()
    return s if len(ss) == 1 else max(ss, key=lambda q: q.volume)


# ---------------- 舵机占位块 ----------------
def sts_body():
    """STS3215 的外形（局部坐标见 STS3215 的说明）。"""
    L, w = sts.length, sts.width / 2
    x1, x0 = sts.axis_end, sts.axis_end - sts.length
    xs = x1 - sts.step_x
    d = (sts.t_body - sts.t_shaft_end) / 2
    s = bx(xs, x1, -w, w, -sts.t_shaft_end, 0)
    s += bx(x0, xs, -w, w, d - sts.t_back, d)                       # 背面按实测的最远处（t_back）画成平的
    s += bx(x0 + 1, xs - 3, -7, 7, d, d + sts.bump_front)
    if sts.bump_rear > 0:
        s += bx(x0 + 5.6, x0 + 17.4, -11, 11, d - sts.t_back - sts.bump_rear, d - sts.t_back)
    s += cz(sts.spline_od / 2, 0, sts.spline_h)
    s += cz(sts.idler_d / 2, -sts.t_shaft_end - sts.idler_h, -sts.t_shaft_end)
    return s


def sts_plugs():
    """背面两个插头连同弯过去的线占的地方（局部坐标同 sts_body）。只给自查用。"""
    d = (sts.t_body - sts.t_shaft_end) / 2
    zb = d - sts.t_back
    xc = -sts.conn_x
    return bx(xc - sts.plug_len / 2, xc + sts.plug_len / 2, -sts.plug_w / 2, sts.plug_w / 2, zb - sts.plug_h, zb)


def sts_horn():
    """主舵盘：法兰外表面在 z = horn_face。"""
    z1 = sts.horn_face
    s = cz(sts.horn_od / 2, z1 - sts.horn_flange_t, z1) + cz(sts.horn_hub_d / 2, z1 - sts.horn_h, z1)
    return s - cz(sts.spline_od / 2 + 0.05, -1, z1 + 1)


def sc09_body():
    """SC09 的外形（局部坐标见 SC09 的说明）。"""
    x1 = sc.length / 2 - sc.axis_off          # 近端：轴离近端 5.95
    x0 = x1 - sc.length
    w = sc.width / 2
    s = bx(x0, x1, -w, w, -sc.height, -(sc.height - sc.step_h))
    s += bx(x1 - sc.cover_len, x1, -w, w, -(sc.height - sc.step_h), 0)
    xc = (x0 + x1) / 2
    s += bx(xc - sc.ear_span / 2, xc + sc.ear_span / 2, -sc.ear_w / 2, sc.ear_w / 2, -sc.height + sc.ear_z0, -sc.height + sc.ear_z1)
    s += cz(sc.spline_od / 2, 0, sc.spline_h)
    return s


SC_SLEEVE_UP = sc.horn_total - sc.horn_plate_t                  # 舵盘上面的套筒最多高出臂的上表面多少（2.54）


def sc09_horn(keep=None):
    """单臂塑料舵盘的示意：臂朝 +X。尺寸是名义的（真尺寸待量），只用来看位置和算让位。"""
    L = keep or 14.0
    t = sc.horn_top
    tp = sc.horn_plate_t
    up = (sc.horn_total - tp) / 2                                   # 示意按上下套筒一样高画
    s = cz(3.0, t - tp - up, t + up) + bx(0, L - 2.5, -2.5, 2.5, t - tp, t) + cz(2.5, t - tp, t, x=L - 2.5)
    return s - cz(sc.spline_od / 2 + 0.05, -1, t + 1)


def sc09_horn_long():
    """夹爪用的单臂舵盘（不剪）的示意：臂朝 +X，臂上表面在 z = horn_top_real，套筒朝下。尺寸是估的（待量），
    按包络画：中心圆盘 r horn_hub_r，臂从半宽 horn_arm_hw 收到尖上 1.5。另画臂上的 4 个孔（HORN_HOLES）。"""
    t, tp, L, hw = sc.horn_top_real, sc.horn_plate_t, sc.horn_len, sc.horn_arm_hw
    sk = Circle(sc.horn_hub_r) + Polygon((0, -hw), (L - 2.5, -hw), (L, -1.5), (L, 1.5), (L - 2.5, hw), (0, hw), align=None)
    s = prism(sk, t - tp, t)
    s += cz(2.9, t - sc.horn_total, t - tp + 0.01)                             # 下面的套筒，套在花键上（总厚 4.03 实测）
    s -= cz(sc.spline_od / 2 + 0.05, -1, t - 0.6) + cz(1.1, -1, t + 1)
    for r in HORN_HOLES:
        s -= cz(0.5, t - tp - 1, t + 1, x=r)
    return s


HORN_HOLES = (7.4, 9.75, 12.1, 14.4)   # 短单臂舵盘臂上 4 个通孔离轴多远（12-13 强哥量孔 2 ≈ 9.75、孔 4 ≈ 14.4，1、3 按孔距推）。
#                                         最里面还有一个没打通的盲孔，不算。连杆用孔 2、孔 4
LINK_HOLE_R = (HORN_HOLES[1], HORN_HOLES[3])


# =====================================================================================
#  零件。每个函数返回“装配坐标”里的实体；PRINT 里记着怎么转成打印姿态（Z=0 贴热床）。
#  肩模块、肩盖、支架：手臂坐标 A。大臂、舵机舱、肘盖：大臂坐标 U（原点在肩轴，大臂沿 -Z）。
#  小臂：小臂坐标 F（原点在肘轴上 u=0 处，小臂沿 -Z）。手上的件：手的设计坐标（见 hand 部分）。
# =====================================================================================
SH_ZC = sts.axis_end - sts.length / 2          # 肩舵机壳中心在肩轴下面 12.5
G = tol.servo_gap


def _is_x(e):
    t = e.tangent_at(0.5)
    return abs(abs(t.X) - 1) < 1e-6


def shoulder_module():
    """肩模块：面板 + 兜住肩舵机的槽。面板外表面在 u=0，舵机从背后（-u）放进去。"""
    L = lay
    hw, hh = L.panel_w / 2, L.panel_h / 2
    z1, z0 = sts.axis_end, sts.axis_end - sts.length       # 舵机壳的上、下端
    w = sts.width / 2
    panel = bx(-L.panel_t, 0, -hw, hw, SH_ZC - hh, SH_ZC + hh)
    panel = fillet(panel.edges().filter_by(Axis.X), 6.0)
    tw = L.tub_wall
    tub = bx(-L.panel_t - L.tub_depth, -L.panel_t + 0.01, -w - G - L.tub_side, w + G + L.tub_side, z0 - G - tw, z1 + G + tw)
    tub = fillet(tub.edges().filter_by(Axis.X), 2.5)
    s = panel + tub
    # 舵机槽：一直通到背后；舵机主体正面贴在 u = -panel_web
    s -= bx(-L.panel_t - L.tub_depth - 1, -L.panel_web, -w - G, w + G, z0 - G, z1 + G)
    # 正面中间那条凸起的让位（只让两条边带接触）
    s -= bx(-L.panel_web - 0.01, -L.panel_web + 1.2, -w + 4.5, w - 4.5, z0 - G, z1 - sts.step_x + 1.0)
    # 舵盘从这个孔露出去
    s -= cx(sts.horn_od / 2 + 0.8, -L.panel_t - 1, 1)                          # 12-13：每边 0.45 → 0.8
    # 舵机正面 4 个 PA2.0 孔
    for dx in sts.mount_x:
        for sy in (-1, 1):
            s -= cx(tol.pa2_clear / 2, -L.panel_t - 1, 1, y=sy * sts.mount_y / 2, z=sts.mount_ref - dx)
    # 4 颗 M3 安装螺丝：沉 2.5
    for sy in (-1, 1):
        for sz in (-1, 1):
            y, z = sy * L.mount_dy, SH_ZC + sz * L.mount_dz
            s -= cx(tol.m3_clear / 2, -L.panel_t - 1, 1, y=y, z=z)
            s -= cx(tol.m3_head / 2, -2.5, 1, y=y, z=z)
    # 肩盖的两个定位销孔
    for sy in (-1, 1):
        s -= cx(1.55, -3.5, 1, y=sy * 14.75, z=0)
    # 槽壁上的扎带槽（兜底：一根扎带从背后勒住舵机）
    for dz in (-12, 12):
        s -= bx(-L.panel_t - L.tub_depth + 3, -L.panel_t - L.tub_depth + 7, -40, 40, SH_ZC + dz - 1.3, SH_ZC + dz + 1.3)
    s = bevel(s, 0.8, lambda e: abs(e.center().X) < 1e-6 and e.length > 20)
    return one(s)


def shoulder_cap():
    """橙色肩盖：套在肩毂外面的环，两个销压进面板。不转。"""
    L = lay
    u0, u1 = 0.2, L.cap_h
    s = cx(L.cap_r, u0, u1) - cx(L.hub_r + 1.0, u0 - 1, u1 + 1)
    s = bevel(s, 1.2, lambda e: abs(e.center().X - u1) < 1e-6 and e.length > 100)
    for sy in (-1, 1):
        s += cx(1.45, -3.0, u0 + 0.5, y=sy * 14.75, z=0)
        s -= cx(3.0, u0 - 0.1, u0 + 2.2, y=sy * sts.mount_y / 2, z=sts.mount_ref - sts.mount_x[0])   # 让开两颗 PA2.0 的头（12-13：Ø5.2 → 6.0）
    return one(s)


def _pod_dims():
    L = lay
    pw = sts.width / 2 + G + L.pod_wall
    ze = -ap.upper_len - sts.axis_end              # 舵机壳靠肘那一端
    zs = -ap.upper_len + sts.length - sts.axis_end  # 舵机壳靠肩那一端
    return pw, ze, zs, ze - G - L.pod_end, zs + G + L.pod_end


SH_SCREW_LEN = 30.0
SH_WASHERS = 1.6        # 肩那 4 颗 M3×30 每颗头下垫 2 片 M4×9×0.8 垫片（买了的）：尖退回 1.6，离舵机壳 0 → 1.6，螺纹吃进法兰 1.7


def upper_arm():
    """大臂：6 厚的板 + 内侧的肩毂。外侧面（u=27）是平的，贴热床。"""
    L = lay
    u0, u1 = L.plate_u, L.plate_u + L.plate_t
    pw, ze, zs, zlo, zhi = _pod_dims()
    plate = bx(u0, u1, -pw, pw, zlo, 0)
    plate = fillet([e for e in plate.edges().filter_by(Axis.X) if e.center().Z < zlo + 1], 5.0)
    s = plate + cx(pw, u0, u1)
    s = soften(s, 1.2, lambda e: abs(e.center().X - u0) < 1e-6 and e.length > 15)
    s = bevel(s, 0.8, lambda e: abs(e.center().X - u1) < 1e-6 and e.length > 15)
    hu = L.sh_horn_u
    # 肩毂：贴舵盘的那一小段做细（比面板上的孔小），舵盘比估的矮 0.5 也能贴到，不会先顶在面板上
    hub = cx(L.hub_r, hu + 0.9, u0 + 0.01) + cx(sts.horn_od / 2 - 0.2, hu, hu + 0.91)
    s += hub
    s -= cx(3.6, hu - 1, hu + 4.2)                                   # 舵盘中心螺丝头的窝
    for a in range(4):                                               # 4 颗 M3×30 穿到主舵盘，头下各垫 2 片 M4 垫片（SH_WASHERS）
        y, z = sts.horn_pcd / 2 * math.cos(a * math.pi / 2), sts.horn_pcd / 2 * math.sin(a * math.pi / 2)
        s -= cx(tol.m3_clear / 2, hu - 1, u1 + 1, y=y, z=z)
    # 肘：舵盘孔、舵机正面凸起的让位、4 个 PA2.0 孔（内侧沉头）、舵机舱的 4 颗 M3（内侧沉头）
    ez = -ap.upper_len
    s -= cx(sts.horn_od / 2 + 0.8, u0 - 1, u1 + 1, z=ez)                         # 12-13：每边 0.45 → 0.8
    s -= bx(u1 - 1.2, u1 + 0.1, -sts.width / 2 + 4.5, sts.width / 2 - 4.5, ze + sts.step_x - 1.0, zs + G)
    for dx in sts.mount_x:
        for sy in (-1, 1):
            s -= cx(tol.pa2_clear / 2, u0 - 1, u1 + 1, y=sy * sts.mount_y / 2, z=-ap.upper_len - sts.mount_ref + dx)
            s -= cx(2.5, u0 - 1, u0 + L.plate_t - L.panel_web, y=sy * sts.mount_y / 2, z=-ap.upper_len - sts.mount_ref + dx)   # 螺丝头底下留 3 厚；12-13：Ø4.6 → 5.0，中心和过孔对齐（原来偏 0.21）
    for z in (zlo + L.pod_end / 2, zhi - L.pod_end / 2):
        for sy in (-1, 1):
            s -= cx(tol.m3_clear / 2, u0 - 1, u1 + 1, y=sy * 8.5, z=z)
            s -= cx(tol.m3_head / 2, u0 - 1, u0 + tol.m3_head_h, y=sy * 8.5, z=z)
    for sy in (-1, 1):                                               # 扎带孔：线从舵机舱到肩膀这一段
        s -= bx(u0 - 1, u1 + 1, sy * 9.5 - 1.75, sy * 9.5 + 1.75, -24.5, -19.5)      # 12-13：2.6×4 → 3.5×5
    return one(s)


def pod_floor_in():
    """舵机舱盒底内表面的 u：大臂板外表面 + 舵机正面到背面 + 插头 + 余量。"""
    return lay.plate_u + lay.plate_t + sts.t_back + sts.plug_h + lay.plug_gap


def pod():
    """肘舵机舱：开口朝大臂板的盒子。舵机背面到盒底留 plug_h + plug_gap 走线、放插头；
    两头端壁内侧各有一道竖线槽，线从舱底顺着槽走到出线缺口。"""
    L = lay
    u0 = L.plate_u + L.plate_t
    pw, ze, zs, zlo, zhi = _pod_dims()
    uf_in = pod_floor_in()                                           # 盒底内表面
    u1 = uf_in + L.pod_floor
    s = bx(u0, u1, -pw, pw, zlo, zhi)
    s = fillet(s.edges().filter_by(Axis.X), 5.0)
    s = bevel(s, 1.5, lambda e: abs(e.center().X - u1) < 1e-6)
    w = sts.width / 2 + G
    s -= bx(u0 - 1, uf_in, -w, w, ze - G, zs + G)
    # 四角的顶柱：顶住舵机背面，舵机不会往外窜
    d = (sts.t_body - sts.t_shaft_end) / 2
    for sy in (-1, 1):
        # 两头都按实测的背面最远处 33 + 0.4 算，不依赖出轴那一段有多厚（没量）。那一段薄的话肘端那对顶柱就离开 1.5 左右，
        # 舵机靠 4 颗螺丝固定，顶柱只是兜底
        s += bx(u0 + sts.t_back + 0.4, uf_in + 0.1, sy * w, sy * (w - 3), zs + G - 3, zs + G)
        s += bx(u0 + sts.t_back + 0.4, uf_in + 0.1, sy * w, sy * (w - 3), ze - G, ze - G + 3)
    for z in (zlo + L.pod_end / 2, zhi - L.pod_end / 2):             # 4 个铜螺母
        for sy in (-1, 1):
            s -= cx(tol.insert_d / 2, u0 - 1, u0 + tol.insert_depth, y=sy * 8.5, z=z)
    s -= bx(u0 - 1, u0 + 4.5, -3.5, 3.5, zhi - L.pod_end - 1, zhi + 1)       # 线口：往肩膀
    s -= bx(u0 - 1, u0 + 4.5, -3.5, 3.5, zlo - 1, zlo + L.pod_end + 1)       # 线口：往小臂
    # 竖线槽：插头在舵机背面（舱底那 13.4 mm 里），出线缺口在贴大臂板那 4.5 mm，中间隔着 30 多 mm 的实心端壁，
    # 端壁离舵机端面只有 servo_gap，线过不去。所以两头端壁内侧各挖一道槽，从舱底一直通到出线缺口
    if L.pod_wire_d > 0:
        # 离开口 8 以内宽 7（铜螺母孔边在 ±6.5），往里 45° 放宽到 pod_wire_w（斜面：开口朝上打的时候不悬空）
        w0, w1, ua = 3.5, L.pod_wire_w / 2, u0 + 8.0
        sk = Polygon((u0 - 1, -w0), (ua, -w0), (ua + (w1 - w0), -w1), (uf_in, -w1), (uf_in, w1), (ua + (w1 - w0), w1), (ua, w0), (u0 - 1, w0), align=None)
        s -= prism(sk, zs + G - 0.01, zs + G + L.pod_wire_d)                    # 往肩膀那头
        s -= prism(sk, ze - G - L.pod_wire_d, ze - G + 0.01)                    # 往小臂那头
    s -= cx(4.05, u1 - 1.8, u1 + 1, z=-ap.upper_len)                         # 肘盖的插孔（深 1.8，底下留 0.6，不再是一层膜）
    return one(s)


def elbow_cap():
    """橙色肘盖：压在舵机舱外表面、对着肘轴的圆片。"""
    L = lay
    u1 = pod_floor_in() + L.pod_floor
    s = cx(11.0, u1, u1 + 2.4, z=-ap.upper_len)
    s = bevel(s, 0.8, lambda e: abs(e.center().X - u1 - 2.4) < 1e-6)
    s += cx(3.95, u1 - 1.6, u1 + 0.1, z=-ap.upper_len)
    return one(s)


FORE_TIE_Z = (-9.0, -27.0)     # 小臂底面两处扎带位离肘轴多远


def forearm():
    """小臂：肘毂（接肘舵机主舵盘）+ 梁 + 手腕舵机的槽。小臂坐标：原点在肘轴上 u=0 处，小臂沿 -Z。"""
    L = lay
    x0, x1 = L.uf - L.fore_w / 2, L.uf + L.fore_w / 2
    F = ap.fore_len
    hu = L.elbow_horn_u
    ya, yb = L.y_wsb - L.wrist_floor, L.y_wsb + sc.ear_z0            # 槽体的底、耳朵搭的台阶
    zc = -F + sc.axis_off                                            # 手腕舵机壳中心
    zp = zc + sc.ear_span / 2 + 1.0                                  # 槽体靠肘那一头
    s = cx(L.elbow_hub_r, x0, x1)
    s += bx(x0, x1, -L.elbow_hub_r, yb, zp, 0)
    s += bx(x0, x1, ya, yb, -F, zp)
    s += bx(x0, x1, ya, yb, -F - L.wrist_r - 1, -F) & cy(L.wrist_r, ya, yb, x=L.uf, z=-F)
    s = soften(s, 1.5, lambda e: _is_x(e) and e.center().Z > zp - 1 and e.center().Z < -1)
    s = bevel(s, 0.8, lambda e: abs(e.center().X - x0) < 1e-6 and e.length > 12)
    s = soften(s, 1.0, lambda e: abs(e.center().X - x1) < 1e-6 and e.length > 12)
    s += cx(sts.horn_od / 2 - 0.2, x1 - 0.01, hu)                    # 伸进大臂板孔里、贴舵盘的凸台
    seat = hu - (20.0 - 2.0)                                         # M3×20：拧进舵盘 2.0（12-13 从 2.8 改：尖离舵机壳 0.5 → 1.3）
    for a in range(4):
        y, z = sts.horn_pcd / 2 * math.cos(a * math.pi / 2), sts.horn_pcd / 2 * math.sin(a * math.pi / 2)
        s -= cx(tol.m3_clear / 2, x0 - 1, hu + 1, y=y, z=z)
        s -= cx(min(tol.m3_head, 6.6) / 2, x0 - 1, seat, y=y, z=z)        # 受舵盘孔距限制最多 Ø6.6
    s -= cx(3.6, x0 - 1, hu + 1)                                     # 够得到舵盘中心螺丝（12-13：Ø6.8 → 7.2）
    # 手腕舵机槽
    w = sc.width / 2 + G
    s -= bx(L.uf - w, L.uf + w, L.y_wsb, yb + 1, zc - sc.length / 2 - G, zc + sc.length / 2 + G)
    for sg in (-1, 1):                                               # 耳孔：M2 自攻
        s -= cy(tol.m2_tap / 2, yb - 7.0, yb + 1, x=L.uf, z=zc + sg * sc.ear_pitch / 2)
    # ---- 手腕舵机的线（v3）。线从舵机靠手那头端面的底角出来、贴着朝身体的那个侧面（SC09.cable_side，实物照片）----
    zt, zh = zc + sc.length / 2 + G, zc - sc.length / 2 - G           # 槽靠肘那头、靠手那头
    xs = L.uf - w                                                    # 槽靠身体那一侧的边（SC09 局部 +Y → 小臂 -X）
    xc0 = xs - L.wire_ch_wall                                        # 线槽往侧壁里挖到这里
    yl, yh = L.y_wsb - L.wire_ch_drop, L.y_wsb + L.wire_ch_up
    zq = zt - L.wire_hole_l                                          # 方口靠手那条边
    # 1. 靠手端壁底下的窝：线水平伸出来以后在这里拐向身体那一侧（端壁离舵机端面只有 0.25，不挖线没地方去）
    s -= bx(xs - 0.01, xs + L.wire_pocket_w, yl, yh, zh - L.wire_pocket_d, zh + 0.01)
    # 2. 墙角的线槽：往侧壁里挖 1.2（上到舵机底面以上 3），再把槽底板的墙角削一个 45° 斜面（侧躺着打不悬空），
    #    线放在这个角里，舵机压下来压不到它。斜面顶宽 1.6，离手腕下支点孔（Ø8.4）最近处 0.5，往下越来越厚
    s -= bx(xc0, xs + 0.01, yl, yh, zh - 1.5, zt)
    d = L.wire_ch_drop
    s -= prism(Polygon((xs - 0.01, yl), (xs - 0.01, L.y_wsb + 0.01), (xs + d, L.y_wsb + 0.01), align=None), zh - 0.01, zq + 0.01)
    # 3. 槽底的方口（靠肘那头）：横向 12.5，插头（最宽 10）横着直接掉下去。靠外侧留 1.4 宽的一条底板给上面那堵墙搭桥
    s -= bx(xc0, xc0 + L.wire_hole_w, ya - 1, L.y_wsb + 0.1, zq, zt)
    # 4. 底面靠身体那一侧的缺口：从方口到梁底，把槽体比梁低的那 2.45 让掉，线贴着梁底直接去扎带位，
    #    不往下鼓到手掌底板转的那一层（底板上表面离槽体底面只有 1.45）。缺口开到贴热床那一面，打印不悬空
    s -= bx(x0 - 0.1, x0 + 6.5, ya - 0.1, -L.elbow_hub_r, zt - 0.01, zp + 1.6)
    # 内侧的线槽（贴热床的那一面）
    s -= bx(x0 - 0.1, x0 + 4.5, -5.5, 1.5, zp + 2, -L.elbow_hub_r - 3)
    # 底面（-Y 面）两处扎带位：一条横穿的缝，两头各让一个小缺口，扎带不会高出侧面。绑 3 口小板和线
    for z in FORE_TIE_Z:
        s -= bx(x0 - 1, x1 + 1, -L.elbow_hub_r + 2.8, -L.elbow_hub_r + 4.6, z - 1.7, z + 1.7)
        for xa, xb in ((x0 - 1, x0 + 1.4), (x1 - 1.4, x1 + 1)):
            s -= bx(xa, xb, -L.elbow_hub_r - 1, -L.elbow_hub_r + 4.6, z - 1.7, z + 1.7)
    # 底下的孔：手掌底板上的短轴插在这里（手腕的下支点）
    s -= cy(L.pivot_r + 0.2, ya - 1, L.y_wsb + 0.1, x=L.uf, z=-F)
    return one(s)


# 装配坐标 → 打印姿态
ROT_OUT_DOWN = Rot(0, 90, 0)        # 朝外（+u）的面贴热床
ROT_IN_DOWN = Rot(0, -90, 0)        # 朝里（-u）的面贴热床


# =====================================================================================
#  手。设计坐标：X = x（夹爪张开的方向，0 是夹爪中线），Y = h（往前，0 是手腕轴），
#  Z = y（沿手腕轴，0 是手的中面）。手腕轴在 x = -hand_off。装配时用 HAND_TO_F 转到小臂坐标。
# =====================================================================================
def grip_angle(grip):
    """夹爪张开 grip 时连杆的摆角（度）。0 = 连杆朝正前。"""
    return math.degrees(math.asin((grip / 2 + lay.jaw_c - lay.a_x) / ap.link_len))


def grasp_d(grip):
    """夹持中心（硅胶垫中心）离手腕轴多远。"""
    return lay.hs + ap.link_len * math.cos(grip_angle(grip) * D2R) + PAD_C


JAW_H0, JAW_H1 = -6.0, 36.0          # 夹板相对 A' 销的前后范围（长 42）
PAD_H0, PAD_H1 = 2.0, 34.0           # 硅胶垫槽
PAD_C = (PAD_H0 + PAD_H1) / 2
WEB_S0, WEB_S1 = 17.5, 26.0          # 外连杆（C 形框）竖板在杆上的位置


def gear_sketch(phase_deg, th0, th1):
    """一段渐开线齿轮：模数 gear_m、gear_z 齿。角度都从“杆的方向”逆时针量。
    phase_deg：某个齿的中心在哪个角度；th0..th1：只留这一段的齿。"""
    m, z = lay.gear_m, lay.gear_z
    pa = 20 * D2R
    r = m * z / 2
    rb, ra, rf = r * math.cos(pa), r + 0.85 * m, r - 1.15 * m
    inv = lambda t: math.tan(t) - t                                   # noqa: E731
    half = math.pi / (2 * z) - 0.15 / (2 * r)                         # 每个齿面让 0.075 的侧隙
    thb = half + inv(pa)
    pts = []
    for k in range(z):
        c = (90 + phase_deg) * D2R + 2 * math.pi * k / z
        fl = []
        for i in range(7):
            R = rb + (ra - rb) * i / 6
            fl.append((R, thb - inv(math.acos(rb / R))))
        ring = [(rf, -thb)] + [(R, -t) for R, t in fl] + [(R, t) for R, t in reversed(fl)] + [(rf, thb)]
        pts += [(R * math.cos(c + t), R * math.sin(c + t)) for R, t in ring]
    g = Polygon(*pts, align=None)
    a0, a1 = (90 + th0) * D2R, (90 + th1) * D2R
    n = 16
    wedge = Polygon((0, 0), *[(9 * math.cos(a0 + (a1 - a0) * i / n), 9 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)], align=None)
    return (g & wedge) + Circle(ap.link_w / 2)


def bar_sketch(length=None, w=None):
    length = length or ap.link_len
    w = w or ap.link_w
    return Pos(0, length / 2) * Rot(0, 0, 90) * SlotCenterToCenter(length, w)


LINK_SLOT_EXTRA = 0.6        # 孔 4 那个腰形孔沿臂方向每头多放 0.6（孔距是卡尺量的，吸收误差）。孔 2 是圆孔，管定心
LINK_HUB_CLEAR = 0.5         # 中心窝比舵盘臂顶再高多少
HORN_SCREW_LEN = 7.5          # 舵盘袋原装自攻，头底到尖（强哥 12-13 实测）
HORN_WASHER_T = 1.5           # 打印垫圈厚：垫在这颗自攻头下，夹爪尖离舵机顶 1.6、手腕 2.0（不垫的话夹爪只剩 0.1）
LINK_CENTER_D = 5.0          # 中心通孔：原装中心螺丝头 3.3 + 1.5 + 起子能伸进去


def link_a(side):
    """内连杆（A 杆）。side=+1 右边那根：直接装在夹爪舵机的舵盘上；side=-1 左边那根：套在销上。
    两根的齿互相咬着。建在原点，杆朝 +h；z 就是装配时的 y。"""
    L = lay
    z0, z1 = L.y_link0, L.y_link1
    if side > 0:
        sk = bar_sketch() + gear_sketch(0.0, 46, 190)
    else:
        sk = bar_sketch() + gear_sketch(15.0, -190, -46)
    s = prism(sk, z0, z1)
    s -= cz(tol.pin_loose / 2, z0 - 1, z1 + 1, y=ap.link_len)                    # 前端的销孔
    if side > 0:
        # v2（2026-12-13）：短单臂舵盘不剪，整条臂压在连杆底下，两颗 M2 自攻（长 6） 穿连杆拧进臂上的孔 2（圆孔，定心）和孔 4（腰形孔）
        d = sc.horn_top_real - sc.horn_top                                       # 舵盘臂实际比连杆层基准高多少（估 1.2）
        s -= bx(-(sc.horn_arm_hw + 0.6), sc.horn_arm_hw + 0.6, 0, sc.horn_len + 1.5, z0 - 1, z0 + d)   # 底面让舵盘臂的浅槽（整宽）
        s -= cz(sc.horn_hub_r + 1.0, z0 - 1, z0 + d + LINK_HUB_CLEAR)            # 中心圆盘和套筒顶的窝，比臂再高 0.5
        s -= cz(LINK_CENTER_D / 2, z0 - 1, z1 + 1)                               # 中心通孔：起子从这里拧原装中心螺丝
        r2, r4 = LINK_HOLE_R
        s -= cz(tol.m2_clear / 2, z0 - 1, z1 + 1, y=r2)                          # 孔 2：圆孔
        s -= cz(tol.m2_clear / 2, z0 - 1, z1 + 1, y=r4 - LINK_SLOT_EXTRA) + cz(tol.m2_clear / 2, z0 - 1, z1 + 1, y=r4 + LINK_SLOT_EXTRA)
        s -= bx(-tol.m2_clear / 2, tol.m2_clear / 2, r4 - LINK_SLOT_EXTRA, r4 + LINK_SLOT_EXTRA, z0 - 1, z1 + 1)   # 孔 4：腰形孔
    else:
        s -= cz(tol.pin_loose / 2, z0 - 1, z1 + 1)
    return one(s)


def link_b(side):
    """外连杆（B 框）：上下各一根 4.4 × 7 的杆，中间一段竖板连成 C 形。建在原点，杆朝 +h。"""
    L = lay
    top = prism(bar_sketch(), L.y_link0, L.y_link1)
    bot = prism(bar_sketch(), L.y_bbar0, L.y_bbar1)
    xw = (-0.5, ap.link_w / 2) if side > 0 else (-ap.link_w / 2, 0.5)            # 竖板靠外侧，和杆的外侧面平齐
    web = bx(xw[0], xw[1], WEB_S0, WEB_S1, L.y_bbar0, L.y_link1)
    s = top + bot + web
    for y in (0, ap.link_len):
        s -= cz(tol.pin_loose / 2, L.y_bbar0 - 1, L.y_link1 + 1, y=y)
    return one(s)


def _jaw_outline():
    c = lay.jaw_c
    bxv, bh = lay.ab
    xi = -c + 0.4                                                                # 夹板内侧面（垫子高出 0.4）
    return xi, [(xi, -4.0), (bxv - 3.5, -4.0), (bxv, bh - 3.5), (bxv + 3.5, bh - 3.5), (bxv + 3.5, bh + 3.5),
                (bxv, 3.5), (4.5, 3.5), (4.5, 7.5), (xi, 7.5)]


def jaw(side):
    """夹板和它的根部（一件）。建在 A' 销为原点的坐标里，右边的；side=-1 镜像成左边的。"""
    L = lay
    xi, outline = _jaw_outline()
    bxv, bh = L.ab
    plate = bx(xi, xi + 4.0, JAW_H0, JAW_H1, -ap.jaw_w / 2, ap.jaw_w / 2)
    plate = fillet(plate.edges().filter_by(Axis.X), 3.0)
    plate = soften(plate, 1.0, lambda e: abs(e.center().X - xi - 4.0) < 1e-6)
    # 朝外的棱倒圆 1（贴热床那一面的棱不动）。分开倒完再并，合起来倒会失败
    up = lambda e: abs(e.tangent_at(0.5).Z) > 0.99 and e.center().X > xi + 0.5      # noqa: E731
    root = soften(prism(Polygon(*outline, align=None), L.y_gsb, L.y_deck), 1.0, up)
    yt0 = L.y_link1 + 0.25
    tab = soften(bx(xi, 4.5, -4.0, 7.5, yt0, yt0 + 3.0), 1.0, up)
    tab += soften(bx(xi, 4.5, 4.0, 7.5, L.y_deck - 0.01, yt0 + 0.01), 1.0, lambda e: up(e) and e.center().Y > 7.0)
    s = plate + root + tab
    s -= bx(xi - 0.01, xi + 0.6, PAD_H0, PAD_H1, -ap.jaw_w / 2 + 2, ap.jaw_w / 2 - 2)        # 硅胶垫的浅槽
    s -= cz(tol.pin_tight / 2, yt0 + 3.0 - 12.0 - 0.2, yt0 + 4)                              # A' 销：护桥 - 杆 - 根部
    s -= cz(tol.pin_tight / 2, L.y_link1 - 12.0 - 0.3, L.y_deck + 1, x=bxv, y=bh)            # B' 上销
    s -= cz(tol.pin_tight / 2, L.y_gsb - 1, L.y_bbar0 + 12.0 + 0.3, x=bxv, y=bh)             # B' 下销
    s = one(s)
    return s if side > 0 else mirror(s, Plane.YZ)


def _sweep_band(hw, R, a_from, a_to, steps=24):
    """一条半宽 hw、长 R、从轴心出发的带子，从 a_from 摆到 a_to（度，从 +Y 往 +X 量）扫过的区域。轴心在原点。"""
    u = lambda a: (math.sin(a * D2R), math.cos(a * D2R))                         # noqa: E731
    n = lambda a: (math.cos(a * D2R), -math.sin(a * D2R))                        # noqa: E731
    pts = [(-hw * n(a_from)[0], -hw * n(a_from)[1]), (-hw * n(a_from)[0] + R * u(a_from)[0], -hw * n(a_from)[1] + R * u(a_from)[1])]
    pts += [(R * u(a_from + (a_to - a_from) * i / steps)[0], R * u(a_from + (a_to - a_from) * i / steps)[1]) for i in range(steps + 1)]
    pts += [(hw * n(a_to)[0] + R * u(a_to)[0], hw * n(a_to)[1] + R * u(a_to)[1]), (hw * n(a_to)[0], hw * n(a_to)[1])]
    return Polygon(*pts, align=None)


def _sector(R, d0, d1, steps=40):
    """扇形：方向从 +Y 顺时针量，d0 到 d1（度）。"""
    return Polygon((0, 0), *[(R * math.sin((d0 + (d1 - d0) * i / steps) * D2R), R * math.cos((d0 + (d1 - d0) * i / steps) * D2R))
                             for i in range(steps + 1)], align=None)


def palm():
    """手掌：夹爪舵机的槽、顶板、手腕叉上片、齿轮护板，一体。侧躺着打（x = -palm_hw 那面贴热床）。"""
    L = lay
    W, hs = L.palm_hw, L.hs
    bw = sc.width / 2 + G
    h0, h1 = L.palm_rear, hs + bw + L.palm_wall
    wx = -L.hand_off                                                             # 手腕轴
    gx = L.a_x - sc.axis_off                                                     # 夹爪舵机壳中心
    def xedge(y, z):                                                             # 挑一条沿 x 的棱（打印时是竖的）
        return lambda e: _is_x(e) and abs(e.center().Y - y) < 1e-3 and abs(e.center().Z - z) < 1e-3

    # 朝外的棱各自先倒圆再并到一起（并完再倒会失败）
    s = soften(bx(-W, W, h0, h1, L.y_gsb, L.y_deck), 1.5, xedge(h0, L.y_gsb))    # 主体
    hb = h1 + L.front_boss
    boss = bx(-W, W, h1 - 0.01, hb, L.y_gsb, L.y_gsb + 9.0)                      # 前壁下半截加厚：底板螺丝拧在这
    s += soften(boss, 1.0, lambda e: _is_x(e) and abs(e.center().Y - hb) < 1e-3)
    arm_x1 = 8.0
    top = bx(-W, arm_x1, -9.0, h0 + 0.01, L.y_arm0, L.y_arm1)                    # 手腕叉上片
    s += soften(top, 2.5, lambda e: abs(e.tangent_at(0.5).Z) > 0.99 and e.center().Y < 0 and e.center().X > 0)
    s += bx(-W, arm_x1, h0 - 0.01, h0 + 0.8, L.y_deck - 0.01, L.y_arm1)          # 上片和主体之间填实（12-13：1.2 → 0.8，离右内连杆的齿尖 1.05）
    guard = bx(-W, W, 7.5, hs + 3.5, L.y_guard0, L.y_guard1)                     # 齿轮护板
    s += soften(guard, 1.0, lambda e: _is_x(e) and abs(e.center().Z - L.y_guard1) < 1e-3)
    s += bx(-W, arm_x1, 7.5, h0 + 0.8, L.y_arm1 - 0.01, L.y_guard0 + 0.01)       # 护板的根
    # 夹爪舵机：从底下放进来。壳体的槽到顶板底，耳朵的槽到耳朵上表面
    s -= bx(gx - sc.length / 2 - G, gx + sc.length / 2 + G, hs - bw, hs + bw, L.y_gsb - 1, L.y_gst + 0.15)
    ew = sc.ear_w / 2 + 0.3
    s -= bx(gx - sc.ear_span / 2 - 0.3, gx + sc.ear_span / 2 + 0.3, hs - ew, hs + ew, L.y_gsb - 1, L.y_gsb + sc.ear_z1 + 0.15)
    for sg in (-1, 1):                                                           # 耳孔：M2 自攻，从下往上拧
        s -= cz(tol.m2_tap / 2, L.y_gsb + sc.ear_z1, L.y_gsb + sc.ear_z1 + 6.5, x=gx + sg * sc.ear_pitch / 2, y=hs)
    # 顶板上给舵盘留的口（v3，2026-12-13）：舵盘不剪，整条臂跟着右内连杆摆。口 = 臂（半宽 + 1）沿夹爪 0–62 的扫掠，
    # 两头再多 2°，一直开穿前壁顶和外侧壁顶（臂尖会伸出手掌），加中间的圆
    a0, a1 = grip_angle(0), grip_angle(ap.grip_open_max)
    s -= Pos(L.a_x, hs, 0) * prism(_sweep_band(sc.horn_arm_hw + 1.0, 30.0, a0 - 2, a1 + 2), L.y_gst - 0.5, L.y_deck + 1)
    s -= Pos(L.a_x, hs, 0) * prism(Circle(sc.horn_hub_r + 1.5), L.y_gst - 0.5, L.y_deck + 1)
    # 右内连杆扫过的地方顶板再压低 0.8：连杆底面离顶板 0.2 → 1.0（不该碰的地方留 1）。左内连杆还坐在顶板上
    for k in (Circle(lay.gear_m * lay.gear_z / 2 + 0.85 * lay.gear_m + 1.0), _sweep_band(ap.link_w / 2 + 1.0, 30.0, a0 - 2, a1 + 2)):
        s -= Pos(L.a_x, hs, 0) * prism(k, L.y_deck - 0.8, L.y_deck + 1)
    # 销孔：左 A（护板 - 杆 - 顶板）、两个 B 上销（护板 - 杆 - 顶板）
    s -= cz(tol.pin_tight / 2, L.y_guard1 - 12.0 - 0.2, L.y_guard1 + 1, x=-L.a_x, y=hs)
    for sg in (-1, 1):
        s -= cz(tol.pin_tight / 2, L.y_guard1 - 12.0 - 0.2, L.y_guard1 + 1, x=sg * (L.a_x + L.ab[0]), y=hs + L.ab[1])
    # 护板在右内连杆摆的范围里切开（v3，2026-12-13）：右连杆全程不在护板底下，连杆和舵盘可以从上面放下去、螺丝从上面拧。
    # 切口 = 轴心 r4.7 + 有齿那一侧 R8 的扇形（从 +Y 顺时针 159° 经后、左到 21°）+ 连杆杆身（半宽 3.5 + 1.2）的扫掠，开到前沿。
    # 右后那一段只留 r4.7（整圈 R8 的话右 B 销的壁只剩 0.85），顶上做 45° 尖（侧躺着打 +x 朝上，不悬空）
    gr = 4.7
    tear = Circle(gr) + Polygon((gr * math.cos(D2R * 45), -gr * math.sin(D2R * 45)), (gr * math.sqrt(2), 0),
                                (gr * math.cos(D2R * 45), gr * math.sin(D2R * 45)), align=None)
    for k in (tear, _sector(8.0, 159, 381), _sweep_band(ap.link_w / 2 + 1.2, 30.0, a0, a1)):
        s -= Pos(L.a_x, hs, 0) * prism(k, L.y_guard0 - 1, L.y_guard1 + 1)
    # 12-13 晚：侧躺着打（+x 朝上）时，r4.7 圆和 159° 那条边夹出一个朝下的尖，切片报「悬空」。从尖往下按 45° 补一块到 R8 圆弧，
    # 下面就有东西托着。只在护板这一层，连杆在下面隔着 1.25，不碰；夹爪张开 18 以上（装的时候按 30）连杆照样能从上面放下去
    u = lambda t, r: (r * math.sin(t * D2R), r * math.cos(t * D2R))             # noqa: E731
    cx_, cy_ = u(159.0, 4.5)
    t45 = 3.42 + 0.2
    pts = [(cx_, cy_), (cx_ - t45 - 0.2, cy_ - t45 - 0.2)] + [u(192.0 - i * 33.5 / 10, 8.1) for i in range(11)] + [u(159.0, 8.1)]
    s += Pos(L.a_x, hs, 0) * prism(Polygon(*pts, align=None), L.y_guard0, L.y_guard1)
    # 手腕舵盘：中心孔 + 沿舵盘臂（朝 +x）的长缝，螺丝头沉 0.8
    s -= cz(4.25, L.y_arm0 - 1, L.y_arm1 + 1, x=wx, y=0)
    s -= bx(wx + 3.5, wx + 12.0, -tol.m2_clear / 2, tol.m2_clear / 2, L.y_arm0 - 1, L.y_arm1 + 1)
    s -= bx(wx + 2.5, wx + 13.0, -2.7, 2.7, L.y_arm1 - 0.8, L.y_arm1 + 1)       # 螺丝头 3.8 + 1.5（12-13 从 4.4 放宽）
    # 底板的 3 颗 M2×8 自攻螺丝
    for x in PLATE_SCREW_X:
        s -= cz(tol.m2_tap / 2, L.y_gsb - 1, L.y_gsb + 5.5, x=x, y=h1)           # 打在前壁加厚以后那 4.8 厚的正中间
    # 后壁底下的出线缺口（v3，2026-12-13）。夹爪舵机的线从“输出轴那一头”（+x，靠外）端面的底角出来、贴着朝前的那个侧面
    # （SC09.cable_side），出来就在靠外那个耳朵底下的空腔里，贴着舵机端面往后走，从后壁这个口出去。
    # v2 的口：2.4 宽的进口 + 搭线的台阶，扁线 3.88 过不去，现场把台阶剪了。v3 去掉台阶：底下敞开的方口，
    # 宽 = 线宽 + 2，高 = 线厚 + 2，插头不用穿，线从下面按进去，压到口子顶上用胶带或热熔胶固定。
    # 线不能垂到手掌底面以下：底面下 0.3 就是外连杆框下面那根杆。侧躺着打时口子顶是一座 3.5 长的小桥
    nx = gx + sc.length / 2 + G                                                  # 舵机槽靠外那头的端面
    zb = L.y_gsb
    # 12-13 下午（强哥看了 v2 实物）：口子在后壁外侧往手腕那边（-x）斜着放宽 3（45°），线出来顺着去手腕，不在棱上折、不割线。
    # 插头不用穿这个口（底下敞开，线从下面按进去），所以按线 + 2 定，不按插头
    xi0, xi1, hm = nx - 1.0, nx - 1.0 + L.palm_wire_w, h0 + 1.5
    flare = Polygon((xi0, hs - ew + 0.1), (xi1, hs - ew + 0.1), (xi1, h0 - 1), (xi0 - 3.0 - 2.5, h0 - 1), (xi0 - 3.0, h0), (xi0, hm), align=None)
    s -= prism(flare, zb - 1, zb + L.palm_wire_h)
    s -= bx(nx - 0.01, nx + 3.0, hs + ew - 0.01, hs + bw, zb - 1, zb + 3.0)       # 出线那个角：耳朵空腔比壳体窄 0.5，补齐，最靠边那根线不被挤
    return one(s)


PLATE_SCREW_X = (-6.0, 0.0, 6.0)


def palm_plate():
    """手腕叉下片 + 手掌底板（一件，PETG）。平着打，筋朝上。"""
    L = lay
    W, hs = L.palm_hw, L.hs
    bw = sc.width / 2 + G
    h0, h1 = L.palm_rear, hs + bw + L.palm_wall
    wx = -L.hand_off
    z0, z1 = L.y_plate0, L.y_plate1
    sk = Pos(0, (h0 + h1 + L.front_boss) / 2) * RectangleRounded(2 * W, h1 + L.front_boss - h0, 2.0)
    sk += Pos((-W + 8.0) / 2, (h0 - 9.0) / 2 + 1) * RectangleRounded(W + 8.0, h0 + 9.0 + 2, 2.5)
    s = prism(sk, z0, z1)
    s = bevel(s, 0.6, lambda e: abs(e.center().Z - z0) < 1e-6 and e.length > 3)
    zr = L.y_gsb - 0.15
    s += bx(-10.5, 3.0, h0, h0 + L.palm_wall, z1 - 0.01, zr)                     # 后筋（右边留线口）
    s += bx(-9.0, 9.0, h1 - L.palm_wall, h1 + L.front_boss, z1 - 0.01, zr)       # 前筋（两头让开外连杆框下面那根杆）
    ya = L.y_wsb - L.wrist_floor                                                 # 小臂槽体的底面
    s += cz(L.pivot_r + 2.0, z1 - 0.01, ya - 0.3, x=wx, y=0)                     # 垫圈台：顶住小臂底面，手不会往上窜
    s += cz(L.pivot_r, z1 - 0.01, L.y_wsb - 0.45, x=wx, y=0)                     # 短轴：插进小臂底下的孔
    for sg in (-1, 1):                                                           # B 下销
        s -= cz(tol.pin_tight / 2, z0 - 1, z1 + 1, x=sg * (L.a_x + L.ab[0]), y=hs + L.ab[1])
    for x in PLATE_SCREW_X:
        y = h1
        s -= cz(tol.m2_clear / 2, z0 - 1, zr + 1, x=x, y=y)
        s -= cz(2.2, z0 - 1, zr - 4.0, x=x, y=y)                                 # 螺丝头沉进去，留 4 厚
    return one(s)


def horn_washer():
    """舵盘螺丝（原装 7.5 自攻）的打印垫圈：外径 5（手腕叉上片的沉槽宽 5.4 放得下），孔 2.4，厚 1.5。
    右内连杆是上表面朝下打的，顶上加凸台就悬空了，所以做成单独的垫圈，3 颗螺丝各垫 1 片。"""
    return cz(2.5, 0, HORN_WASHER_T) - cz(1.2, -1, HORN_WASHER_T + 1)


def shim_ring():
    """肘那 4 颗 M3×20 的打印垫圈（12-13 起，给已经打好的旧小臂用）：外径 5.6 放得进旧小臂 Ø6.0 的沉孔，厚 0.8，
    螺丝尖退回 0.8，离舵机壳 0.5 → 1.3。新版小臂螺丝座已经下移 0.8，不用垫。"""
    return cz(2.8, 0, 0.8) - cz(1.75, -1, 2)


def wrist_cap():
    """橙色手腕盖：盖住手腕叉上片中间拧舵盘螺丝的孔。"""
    L = lay
    s = cz(5.2, L.y_arm1, L.y_arm1 + 0.85)                                       # 12-13：r6.5 → 5.2，不压手腕舵盘那颗螺丝的头
    # 插进上片中间孔里的短管：舵盘上面的套筒最多凸到上片里 2.54，加上中心螺丝的头，所以只插 1.6 深、中间空 4.6
    s += cz(4.15, L.y_arm1 - 1.6, L.y_arm1 + 0.01) - cz(2.3, L.y_arm1 - 2.0, L.y_arm1 - 0.0)
    return Pos(-L.hand_off, 0, 0) * one(s)


HAND_TO_F = Rot(-90, 0, 0)       # 手的设计坐标 (x, h, y) → (x, y, -h)


def hand_parts(grip, with_hardware=True):
    """手上所有的件，在手的设计坐标里。返回 [(名字, 角色, 实体)]。"""
    L = lay
    a = grip_angle(grip)
    hs = L.hs
    out = [("palm", "shell", palm()), ("palm_plate", "dark", palm_plate()), ("wrist_cap", "accent", wrist_cap())]
    for sg in (1, -1):
        tag = "r" if sg > 0 else "l"
        A = (sg * L.a_x, hs)
        B = (sg * (L.a_x + L.ab[0]), hs + L.ab[1])
        rot = Rot(0, 0, -sg * a)
        out.append((f"link_a_{tag}", "dark", Pos(A[0], A[1], 0) * rot * link_a(sg)))
        out.append((f"link_b_{tag}", "dark", Pos(B[0], B[1], 0) * rot * link_b(sg)))
        ax = sg * (L.a_x + ap.link_len * math.sin(a * D2R))
        ah = hs + ap.link_len * math.cos(a * D2R)
        out.append((f"jaw_{tag}", "shell2", Pos(ax, ah, 0) * jaw(sg)))
        if with_hardware:
            pad = bx(-L.jaw_c, -L.jaw_c + 1.0, PAD_H0 + 0.3, PAD_H1 - 0.3, -ap.jaw_w / 2 + 2.3, ap.jaw_w / 2 - 2.3)
            if sg < 0:
                pad = mirror(pad, Plane.YZ)
            out.append((f"pad_{tag}", "accent", Pos(ax, ah, 0) * pad))
            pins = cz(1.0, L.y_guard1 - 12, L.y_guard1, x=B[0], y=B[1]) + cz(1.0, L.y_plate0, L.y_plate0 + 12, x=B[0], y=B[1])
            bxw, bhw = ax + sg * L.ab[0], ah + L.ab[1]
            pins += cz(1.0, L.y_link1 - 12, L.y_link1, x=bxw, y=bhw) + cz(1.0, L.y_bbar0, L.y_bbar0 + 12, x=bxw, y=bhw)
            pins += cz(1.0, L.y_link1 + 3.25 - 12, L.y_link1 + 3.25, x=ax, y=ah)
            if sg < 0:
                pins += cz(1.0, L.y_guard1 - 12, L.y_guard1, x=A[0], y=A[1])
            out.append((f"pins_{tag}", "metal", pins))
    if with_hardware:
        out.append(("ph_servo_grip", "ph_servo_s", Pos(L.a_x, hs, L.y_gst) * sc09_body()))
        out.append(("grip_horn", "metal", Pos(L.a_x, hs, L.y_gst) * Rot(0, 0, 90 - a) * sc09_horn_long()))
    return out


# =====================================================================================
#  桌面支架（手臂坐标 A，桌面在 Z = -shoulder_z）。立板正面朝下打。
# =====================================================================================
@dataclass
class Bracket:
    wall_t: float = 6.0           # 立板厚
    wall_hw: float = 29.0         # 立板半宽
    wall_top: float = 19.0        # 立板顶比肩轴高多少
    base_t: float = 6.0
    base_x: float = 90.0          # 底板从立板正面往后伸多少
    base_y0: float = -55.0        # 底板后沿
    base_y1: float = 35.0         # 底板前沿
    rib_t: float = 4.0
    rib_d: float = 14.0           # 立板背后两条筋的深度
    open_gap: float = 1.0         # 立板开口比肩模块的槽每边大多少（12-13 从 0.3 放宽：不是定位面，还有象脚）
    board_z: float = -84.0        # 转接板中心高度
    clamp_r: float = 12.0         # G 型夹压脚的浅窝半径
    clamp_at: tuple = ((-76.0, -41.0), (-76.0, 20.0), (-38.0, -44.0))    # 12-13：第三个 y -42 → -44，离筋 1 → 3


bk = Bracket()


def bracket():
    """桌面支架：立板（肩模块 4 颗螺丝装在正面）+ 底板（G 型夹压在上面）+ 两条筋。"""
    L = lay
    xf = -L.panel_t                       # 立板正面 = 面板背面
    xb = xf - bk.wall_t
    zt = -ap.shoulder_z                   # 桌面
    zb = zt + bk.base_t
    hw = bk.wall_hw
    wall = bx(xb, xf, -hw, hw, zt, bk.wall_top)
    wall = fillet([e for e in wall.edges().filter_by(Axis.X) if e.center().Z > 0], 6.0)
    base = bx(xf - bk.base_x, xf, bk.base_y0, bk.base_y1, zt, zb)
    base = fillet([e for e in base.edges().filter_by(Axis.Z) if e.center().X < xf - 1], 8.0)
    s = wall + base
    # 两条筋：从立板顶一路到底板，底下放大成三角撑
    prof = Polygon((xb + 0.01, bk.wall_top - 8), (xb - bk.rib_d, bk.wall_top - 8 - bk.rib_d), (xb - bk.rib_d, -72.0), (xb - 47.0, zb - 0.01),
                   (xb + 0.01, zb - 0.01), align=None)
    rib = Rot(90, 0, 0) * prism(prof, 0, bk.rib_t)                   # (x, z, t) → (x, -t, z)
    for y1 in (hw, -hw + bk.rib_t):
        s += Pos(0, y1, 0) * rib
    # 开口：肩模块的槽从这里穿到背后；下面多开一截走线
    z1, z0 = sts.axis_end, sts.axis_end - sts.length
    oy = sts.width / 2 + G + L.tub_side + bk.open_gap
    oz0, oz1 = z0 - G - L.tub_wall - bk.open_gap, z1 + G + L.tub_wall + bk.open_gap
    hole = bx(xb - 1, xf + 1, -oy, oy, oz0, oz1)
    hole = fillet(hole.edges().filter_by(Axis.X), 2.0)
    s -= hole
    s -= bx(xb - 1, xf + 1, -7.0, 7.0, oz0 - 9.0, oz0 + 1.0)
    # 4 个 M3 铜螺母（从正面烫进去）
    for sy in (-1, 1):
        for sz in (-1, 1):
            s -= cx(tol.insert_d / 2, xb - 1, xf + 1, y=sy * L.mount_dy, z=SH_ZC + sz * L.mount_dz)
    # 转接板：4 个小柱子（M2.5 自攻进去），旁边 4 个扎带孔兜底
    px, py = adapter.hole_pitch
    for sz in (-1, 1):
        for sy in (-1, 1):
            y, z = sy * py / 2, bk.board_z + sz * px / 2
            s += cx(3.25, xb - 5.0, xb + 0.01, y=y, z=z)
            s -= cx(1.05, xb - 6.0, xb + 3.5, y=y, z=z)
        for sy in (-1, 1):
            s -= bx(xb - 1, xf + 1, sy * 19.5 - 1.5, sy * 19.5 + 1.5, bk.board_z + sz * 9.0 - 2.25, bk.board_z + sz * 9.0 + 2.25)   # 12-13：1.8×3.4 → 3×4.5
    # G 型夹压脚的浅窝
    for x, y in bk.clamp_at:
        s -= cz(bk.clamp_r, zb - 0.6, zb + 1, x=x, y=y)
    s = bevel(s, 0.6, lambda e: abs(e.center().X - xf) < 1e-6 and e.length > 30)
    return one(s)


# =====================================================================================
#  装配。角度和预览模型一样：th1 大臂、th2 小臂，都从“朝下”量、往前为正（th2 是绝对角）；
#  wrist 手腕（正的往身体那边摆）；grip 夹爪张开的毫米数。
# =====================================================================================
_CACHE = {}


def part(name, *args):
    """零件只建一次。"""
    key = (name,) + args
    if key not in _CACHE:
        _CACHE[key] = globals()[name](*args)
    return _CACHE[key]


STOW = (60.0, 295.0, 0.0, 3.0)        # 桌面上收起来的姿态。预览的收纳姿态 60/270/15/3 真零件做不到（手会撞大臂和肩盖），见 README
ELBOW_MAX = 125.0                     # 肘相对大臂最多折多少度（两个方向都是）；再折手就碰到大臂和舵机舱


def frames(th1, th2, wrist):
    U = Rot(th1, 0, 0)
    e = (0.0, ap.upper_len * math.sin(th1 * D2R), -ap.upper_len * math.cos(th1 * D2R))
    F = Pos(*e) * Rot(th2, 0, 0)
    H = F * Pos(lay.uf, 0, -ap.fore_len) * Rot(0, wrist, 0) * Pos(lay.hand_off, 0, 0) * HAND_TO_F
    return U, F, H


def grasp_point(th1, th2, wrist, grip):
    """夹持中心在手臂坐标里的位置。"""
    U, F, H = frames(th1, th2, wrist)
    p = (H * Pos(0, grasp_d(grip), 0)).position
    return p.X, p.Y, p.Z


def groups(pose=STOW, with_bracket=True, hardware=True):
    """按“跟着哪一节动”分组：A 不动的、U 跟大臂、F 跟小臂、H 跟手。每组是 [(名字, 角色, 实体)]，都在手臂坐标里。"""
    th1, th2, wrist, grip = pose
    L = lay
    U, F, H = frames(th1, th2, wrist)
    d = (sts.t_body - sts.t_shaft_end) / 2
    g = {"A": [], "U": [], "F": [], "H": []}
    g["A"] += [("shoulder_module", "shell", part("shoulder_module")), ("shoulder_cap", "accent", part("shoulder_cap"))]
    if with_bracket:
        g["A"].append(("bracket", "dark", part("bracket")))
    g["U"] += [("upper_arm", "shell", U * part("upper_arm")), ("pod", "shell", U * part("pod")), ("elbow_cap", "accent", U * part("elbow_cap"))]
    g["F"] += [("forearm", "shell", F * part("forearm"))]
    for n, r, s in hand_parts(grip, hardware):
        g["H"].append((n, r, H * s))
    if hardware:
        sh = Pos(-L.panel_web - d, 0, 0)
        g["A"].append(("ph_servo_shoulder", "ph_servo", sh * Rot(180, 0, 0) * Rot(0, 90, 0) * part("sts_body")))
        g["U"].append(("shoulder_horn", "metal", U * sh * Rot(0, 90, 0) * part("sts_horn")))
        el = Pos(L.plate_u + L.plate_t + d, 0, -ap.upper_len)
        g["U"].append(("ph_servo_elbow", "ph_servo", U * el * Rot(180, 0, 0) * Rot(0, -90, 0) * part("sts_body")))
        g["F"].append(("elbow_horn", "metal", F * Pos(L.plate_u + L.plate_t + d, 0, 0) * Rot(0, -90, 0) * part("sts_horn")))
        wr = Pos(L.uf, L.y_wst, -ap.fore_len)
        g["F"].append(("ph_servo_wrist", "ph_servo_s", F * wr * Rot(-90, 0, 0) * Rot(0, 0, 90) * part("sc09_body")))
        g["H"].append(("wrist_horn", "metal", F * Pos(L.uf, 0, -ap.fore_len) * Rot(0, wrist, 0) * Pos(0, L.y_wst, 0) * Rot(-90, 0, 0) * part("sc09_horn")))
        # 看得见的螺丝头：面板 4 颗 M3
        heads = None
        for sy in (-1, 1):
            for sz in (-1, 1):
                h = cx(2.75, -2.5, 0.5, y=sy * L.mount_dy, z=SH_ZC + sz * L.mount_dz)
                heads = h if heads is None else heads + h
        g["A"].append(("panel_screws", "metal", heads))
    return g


def assembly(pose=STOW, with_bracket=True, hardware=True):
    """装好的样子。返回 [(名字, 角色, 实体)]，手臂坐标（肩轴在原点，桌面在 Z = -shoulder_z）。"""
    g = groups(pose, with_bracket, hardware)
    return g["A"] + g["U"] + g["F"] + g["H"]


# =====================================================================================
#  打印清单：每个零件转成打印姿态（Z=0 贴热床）。
#  每项：(中文名, 实体, 材料, 层高, 这一面贴热床)。材料：gray = 哑光 PLA 深灰，orange = 哑光 PLA 橙，black = PETG 黑。
# =====================================================================================
def _bed(s, rot=None):
    s = rot * s if rot is not None else s
    b = s.bounding_box()
    return Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * s


FLIP = Rot(180, 0, 0)


def printable():
    P = part
    return [
        ("肩模块", _bed(P("shoulder_module"), ROT_OUT_DOWN), "gray", 0.2, "面板正面"),
        ("大臂", _bed(P("upper_arm"), ROT_OUT_DOWN), "gray", 0.2, "朝外的平面"),
        ("肘舵机舱", _bed(P("pod"), ROT_OUT_DOWN), "gray", 0.2, "最外面那一面，开口朝上"),
        ("小臂", _bed(P("forearm"), ROT_IN_DOWN), "gray", 0.2, "朝身体的那一面"),
        ("手掌", _bed(P("palm"), ROT_IN_DOWN), "gray", 0.12, "朝身体的侧面"),
        ("夹板-右", _bed(P("jaw", 1), ROT_IN_DOWN), "gray", 0.12, "贴硅胶垫的那一面"),
        ("夹板-左", _bed(P("jaw", -1), ROT_OUT_DOWN), "gray", 0.12, "贴硅胶垫的那一面"),
        ("肩盖", _bed(P("shoulder_cap"), ROT_OUT_DOWN), "orange", 0.12, "朝外的那一面，两个销朝上"),
        ("肘盖", _bed(P("elbow_cap"), ROT_OUT_DOWN), "orange", 0.12, "朝外的那一面，插销朝上"),
        ("手腕盖", _bed(P("wrist_cap"), FLIP), "orange", 0.12, "朝外的那一面，插销朝上"),
        *[("肘螺丝垫圈-%d" % (k + 1), shim_ring(), "orange", 0.12, "平放") for k in range(4)],
        ("内连杆-右-装舵盘", _bed(P("link_a", 1), FLIP), "black", 0.12, "上表面（平的那面，底面的让位槽朝上）"),
        *[("舵盘螺丝垫圈-%d" % (k + 1), horn_washer(), "black", 0.12, "平放") for k in range(4)],
        ("内连杆-左", _bed(P("link_a", -1)), "black", 0.12, "平放"),
        ("外连杆框-右", _bed(P("link_b", 1), ROT_OUT_DOWN), "black", 0.12, "带竖板的那一侧"),
        ("外连杆框-左", _bed(P("link_b", -1), ROT_IN_DOWN), "black", 0.12, "带竖板的那一侧"),
        ("手掌底板", _bed(P("palm_plate")), "black", 0.12, "平的那一面，筋和短轴朝上"),
        ("桌面支架", _bed(P("bracket"), ROT_OUT_DOWN), "black", 0.2, "立板正面"),
    ]
