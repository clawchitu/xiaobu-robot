"""生成 docs/img/ 下的工程框图（原创机器人方向）。运行：python make_diagrams.py"""
import datetime
import math
import os

from diagram import PALETTE, Diagram

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img")
os.makedirs(OUT, exist_ok=True)
M = PALETTE["muted"]


def hw_arch():
    d = Diagram(1500, 1150, "硬件框图：大脑是机器人身上的树莓派，两块 ESP32 各管一摊，机内全部用线连")
    d.box(60, 70, 300, 70, "云端大模型", "cloud", bold=True, sub="阿里云百炼，可换；只传文字")
    d.box(400, 70, 300, 70, "手机网页、蓝牙手柄", "cloud", bold=True, sub="遥控、看状态、编动作")
    d.box(740, 70, 300, 70, "我们远程维护", "cloud", bold=True, sub="通过 Tailscale 登进树莓派")
    d.box(1080, 70, 360, 70, "以后：平台、4G 上网棒", "cloud", bold=True, sub="现在只留接口和位置")
    for x in (210, 550, 890):
        d.line([(x, 140), (x, 168)], width=2.0)
    d.line([(1260, 140), (1260, 168)], width=2.0, dash=True)
    d.line([(210, 168), (890, 168)], width=2.0)
    d.line([(890, 168), (1260, 168)], width=2.0, dash=True)
    d.arrow([(535, 168), (535, 228)], "Wi-Fi 或手机热点", both=True, label_pos=(535, 190), width=2.2)

    # 树莓派
    d.group(60, 210, 1380, 172, "树莓派 5 和直接插在它上面的东西（在车身后壁里面；睡觉时断电）", "pi")
    d.box(85, 228, 900, 134, "树莓派 5（8GB）＋ 主动散热器", "pi", size=16, bold=True,
          sub="大脑服务：性格、记忆、对话、选行为、看摄像头、本地语音识别和合成、网页遥控\n给头部板和身体板刷固件；v2：建图和导航", sub_size=12)
    d.box(1045, 228, 370, 38, "双槽 M.2 扩展板：固态硬盘；v2 加 AI 加速模块", "plain", size=12)
    d.box(1045, 276, 370, 38, "USB 摄像头（在头里，两眼中间）", "plain", size=12)
    d.box(1045, 324, 370, 38, "v2：激光雷达（在雷达帽里）", "cloud", size=12)
    d.arrow([(985, 247), (1045, 247)], "M.2", both=True, label_pos=(1015, 247))
    d.arrow([(985, 295), (1045, 295)], "USB", both=True, label_pos=(1015, 295))
    d.arrow([(985, 343), (1045, 343)], "USB", both=True, dash=True, label_pos=(1015, 343))

    # 头部板
    gy = 440
    d.group(60, gy, 430, 470, "头部板  ESP32-S3（脸和声音）", "pi")
    d.box(150, gy + 30, 250, 70, "ESP32-S3 N16R8", "pi", size=15, bold=True, sub="睡觉时只有它醒着，听唤醒词")
    d.box(85, gy + 135, 180, 62, "眼睛：圆屏 ×2", "plain", bold=True, sub="1.28 寸，SPI")
    d.box(285, gy + 135, 180, 62, "耳朵：麦克风 ×2", "plain", bold=True, sub="INMP441，相距 14 cm")
    d.box(85, gy + 215, 180, 62, "功放 ×2", "plain", bold=True, sub="头里小喇叭、背包大喇叭")
    d.box(285, gy + 215, 180, 62, "头顶触摸片", "plain", bold=True, sub="摸头能感觉到")
    d.box(85, gy + 295, 380, 50, "隐私开关（硬件）：直接断麦克风和摄像头的电", "warn", size=12)
    d.box(85, gy + 360, 380, 90, "负责：唤醒词、降噪和回声消除、收声和播放、\n画眼睛、几句本地指令、\n喊醒后头 30 秒的应答", "plain", size=12)
    for x in (175, 375):
        d.arrow([(x, gy + 135), (x, gy + 117), (275, gy + 117), (275, gy + 100)], both=True)

    # 身体板
    d.group(540, gy, 560, 540, "身体板  ESP32-S3（运动和安全）", "esp")
    d.box(690, gy + 30, 250, 70, "ESP32-S3 N16R8", "esp", size=15, bold=True, sub="100 Hz 控制，安全规则都在这")
    d.box(565, gy + 135, 250, 62, "电机驱动 DRV8871 ×2", "plain", bold=True, sub="电池直通，油门上限 75%")
    d.box(835, gy + 135, 240, 62, "履带电机 ×2", "act", bold=True, sub="JGB37-520 1:56，带编码器")
    d.box(565, gy + 213, 250, 62, "舵机总线（一根线串 15 个）", "plain", bold=True, sub="6V，回读位置、受力、温度")
    d.box(835, gy + 213, 240, 62, "大舵机 STS3215 ×5", "act", bold=True, sub="脖子根、两肩、两肘")
    d.box(835, gy + 287, 240, 78, "小舵机 SC09 ×10", "act", bold=True, sub="点头、歪头、转头、两片眼皮\n两个手腕、两个夹爪、门")
    d.box(565, gy + 295, 250, 62, "防跌落测距 ×4（四个角）", "warn", bold=True, sub="VL53L0X，朝前下方")
    d.box(565, gy + 377, 250, 62, "前向测距 ×3、多区测距 ×1", "plain", bold=True, sub="VL53L1X、VL53L5CX")
    d.box(835, gy + 377, 240, 62, "姿态传感器 BNO085", "plain", bold=True, sub="倾斜、被拿起来")
    d.box(565, gy + 455, 250, 62, "电量计、电池温度", "power", bold=True, sub="INA226、温度探头")
    d.box(835, gy + 455, 240, 62, "灯带、风扇、4 个按钮", "plain", bold=True, sub="各路电源的开关也归它")
    d.arrow([(815, gy + 166), (835, gy + 166)], both=True)
    d.arrow([(815, gy + 244), (835, gy + 244)], both=True)
    d.arrow([(955, gy + 275), (955, gy + 287)])
    d.arrow([(690, gy + 135), (690, gy + 117), (815, gy + 117), (815, gy + 100)], both=True)

    # 右侧
    d.group(1150, gy, 290, 250, "信息屏一体板", "act")
    d.box(1172, gy + 30, 246, 80, "长条触摸屏", "plain", bold=True, sub="自带 ESP32-S3")
    d.box(1172, gy + 130, 246, 96, "歌名歌词、时间天气、电量、\n他在干嘛、宝贝清单\n点屏幕切歌、调音量", "plain", size=12)
    d.group(1150, gy + 300, 290, 240, "v2 再装", "cloud")
    d.box(1172, gy + 330, 246, 86, "回充座", "cloud", bold=True, sub="底盘后面一对弹簧顶针\n座上贴识别码，倒车进座")
    d.box(1172, gy + 432, 246, 86, "激光雷达、AI 加速模块", "plain", bold=True, sub="都接在树莓派上\n位置 v1 就留好了")

    # 连线
    d.arrow([(400, gy + 65), (690, gy + 65)], "串口＋喊醒线", both=True, label_pos=(545, gy + 47), width=2.2)
    d.arrow([(940, gy + 65), (1172, gy + 65)], "串口：显示内容", label_pos=(1045, gy + 47))
    d.arrow([(275, gy + 30), (275, 362)], "USB：声音、眼睛指令、刷固件", both=True, label_pos=(275, 411), width=2.4)
    d.arrow([(815, gy + 30), (815, 362)], "USB：状态、指令、刷固件", both=True, label_pos=(815, 411), width=2.4)

    by = 1045
    d.group(60, by - 22, 1380, 112, "电源（细节见电源树图）", "power")
    items = [("4 串锂电池 5000 mAh", "在底盘槽里", "power"), ("USB-C 充电板", "接在总开关前面", "power"),
             ("保险丝 15A、总开关", "", "power"), ("5V 常电", "头部板、身体板", "power"),
             ("5.1V 5A", "树莓派单独一路", "power"), ("6V 10A", "15 个舵机", "power"),
             ("执行器总闸", "一拍就断电机和舵机", "warn")]
    for i, (a, b, k) in enumerate(items):
        d.box(80 + i * 193, by, 180, 66, a, k, bold=True, size=12, sub=b or None)
    d.save(os.path.join(OUT, "hw-arch.png"))


def power_tree():
    d = Diagram(1500, 960, "电源树（4 串锂电，标称 14.8V，范围 12.8–16.8V）")
    d.box(40, 380, 200, 110, "锂电池组\n4 串 21700", "power", bold=True, sub="5000 mAh ≈ 74 Wh\n带均衡保护板，持续 ≥15A")
    d.box(40, 550, 200, 84, "USB-C 充电板", "power", bold=True, sub="4 串，约 40 瓦\n接在总开关前面")
    d.box(40, 690, 200, 110, "两路进电\n各过一个防倒灌模块", "plain", size=12, bold=True, sub="Type-C 口：65W 充电器\nv2：充电座顶针，20V")
    d.arrow([(140, 690), (140, 634)])
    d.arrow([(140, 550), (140, 490)])
    d.box(285, 395, 125, 80, "主保险丝\n15A", "warn", size=12, bold=True)
    d.box(450, 395, 125, 80, "总开关", "plain", size=12, bold=True, sub="背包上")
    d.box(615, 395, 150, 80, "电量计 INA226\n电压、电流", "power", size=12, bold=True)
    d.arrow([(240, 435), (285, 435)])
    d.arrow([(410, 435), (450, 435)])
    d.arrow([(575, 435), (615, 435)])
    bx = 810
    d.line([(765, 435), (bx, 435)], width=2.4)
    d.line([(bx, 150), (bx, 700)], width=2.4)
    d.text(bx - 8, 132, "电池母线", size=12, fill=M, anchor="rm")

    d.group(860, 80, 610, 150, "常电（睡觉时也有电）", "pi")
    d.box(885, 110, 180, 90, "降压 5V / 3A", "power", bold=True, sub="轻载效率要高")
    d.box(1100, 110, 345, 90, "头部板（听唤醒词）\n身体板（浅睡）", "pi", size=12, sub="睡觉时一共约 0.5–0.8 瓦")
    d.arrow([(bx, 155), (885, 155)])
    d.arrow([(1065, 155), (1100, 155)])

    d.group(860, 270, 610, 250, "醒着才开（身体板控制的电子开关）", "esp")
    d.box(885, 300, 130, 56, "开关 1", "esp", bold=True)
    d.box(1040, 300, 150, 56, "降压\n5V / 3A", "power", size=12, bold=True)
    d.box(1215, 300, 230, 56, "信息屏、心情灯带、风扇", "act", size=12)
    d.box(885, 380, 130, 56, "开关 2", "esp", bold=True)
    d.box(1040, 380, 150, 56, "降压\n5.1V / 5A", "power", size=12, bold=True)
    d.box(1215, 380, 230, 56, "树莓派 5、固态硬盘、摄像头\nv2 加雷达和 AI 加速模块", "act", size=11)
    d.text(1165, 478, "树莓派单独一路，直接从电池取电，舵机使劲时它不掉电。\n关机顺序：先让树莓派正常关机，等它停稳，再断开关 2。", size=12, fill=M)
    for y in (328, 408):
        d.arrow([(bx, y), (885, y)])
        d.arrow([(1015, y), (1040, y)])
        d.arrow([(1190, y), (1215, y)])

    d.group(860, 560, 610, 360, "执行器（过总闸；总闸一拍，轮子和关节全部没劲）", "warn")
    d.box(885, 660, 140, 80, "大电流开关\n30A", "warn", size=12, bold=True)
    d.box(885, 800, 140, 90, "红色蘑菇头", "warn", size=12, bold=True, sub="只断上面这个\n开关的控制线\n不经过程序")
    d.arrow([(955, 800), (955, 740)], dash=True)
    d.line([(1025, 700), (1055, 700)], width=2.4)
    d.line([(1055, 620), (1055, 765)], width=2.4)
    d.box(1080, 595, 120, 50, "保险 7.5A", "plain", size=12)
    d.box(1220, 595, 225, 50, "电机驱动 → 履带电机 ×2", "act", size=12)
    d.text(1332, 660, "电池直通，油门上限 75%", size=11, fill=M)
    d.box(1080, 740, 120, 50, "开关 3", "esp", size=12, bold=True)
    d.box(1220, 740, 225, 50, "降压 6.0V / 10A", "power", size=12, bold=True)
    d.box(1080, 820, 365, 50, "舵机总线：STS3215 ×5 ＋ SC09 ×10，并 1000 uF 电容", "act", size=12)
    d.text(1262, 892, "平时 1 到 2 安，最大约 10.5 安", size=11, fill=M)
    d.arrow([(bx, 700), (885, 700)])
    d.arrow([(1055, 620), (1080, 620)])
    d.arrow([(1200, 620), (1220, 620)])
    d.arrow([(1055, 765), (1080, 765)])
    d.arrow([(1200, 765), (1220, 765)])
    d.arrow([(1332, 790), (1332, 820)])

    d.text(40, 90, "要点", size=14, bold=True, anchor="la")
    d.text(40, 118, "· 只有一块电池，全部电压从它降出来，所有地线共地\n· 充电板在总开关前面：关着机也能充\n· 插着充电线时履带锁住，不许走\n· 树莓派和舵机各走各的降压，互不拖累\n· 两种舵机共用一路 6V\n· 每一路降压都选固定输出的，不用带旋钮的\n· 电池端最大约 10.5 安，主保险丝 15 安\n· 第一次上电用可调电源限流 0.5 安",
           size=12, fill=M, anchor="la", spacing=7)
    d.save(os.path.join(OUT, "power-tree.png"))


def sw_arch():
    d = Diagram(1500, 1010, "软件框图：全部自己写")
    d.group(40, 70, 1420, 96, "机器人外面", "cloud")
    d.box(70, 92, 330, 54, "大模型 API（阿里云百炼，可换）", "cloud", size=12, sub="只收文字；你自己的账号，有月度上限")
    d.box(430, 92, 330, 54, "备用：云端语音识别和合成", "cloud", size=12, sub="本地实测不达标的那一块才走这里")
    d.box(790, 92, 300, 54, "Tailscale", "cloud", size=12, sub="我们远程登录、看日志、推更新")
    d.box(1120, 92, 310, 54, "以后：平台", "cloud", size=12, sub="“云端连接”模块现在关着")

    d.group(40, 205, 1420, 330, "大脑服务（Python，跑在机器人身上的树莓派里）", "pi")
    top = 240
    d.box(70, top, 210, 120, "视觉", "plain", bold=True, sub="摄像头：看到人、朝人走\n认家人的脸（做出来就上）\nv2：识别码、托盘抓取")
    d.box(300, top, 210, 120, "语音", "plain", bold=True, sub="本地识别（sherpa-onnx）\n→ 大模型 → 本地合成\n流式衔接，可以打断")
    d.box(530, top, 250, 120, "心智（核心）", "pi", bold=True, size=14, sub="需求和情绪\n选行为、对话管理\n大模型只能调几个“工具”")
    d.box(800, top, 200, 120, "动作库", "plain", bold=True, sub="关键姿势加时长和缓急\n眼睛和灯同步\n网页拖滑块或示教")
    d.box(1020, top, 200, 120, "记忆  SQLite", "plain", bold=True, sub="人、事件、宝贝\n日记和梦、成长、习惯\n分三层存，每天备份")
    d.box(1240, top, 190, 120, "网页", "plain", bold=True, sub="遥控、状态和心情\n动作编辑、设置\n体检报告")
    d.box(70, 385, 320, 120, "接入", "plain", bold=True, sub="USB 连头部板和身体板\n收发消息、心跳\n协议版本不对就拒绝运动")
    d.box(410, 385, 320, 120, "运维", "plain", bold=True, sub="给两块板刷固件（带回滚）\n每日体检、日志汇总\n假身体：没有硬件也能跑")
    d.box(750, 385, 340, 120, "v2：导航", "cloud", bold=True, sub="ROS 2 ＋ slam_toolbox ＋ Nav2\n在 Docker 里跑，和大脑服务隔开\n激光雷达、里程、姿态合起来用")
    d.box(1110, 385, 320, 120, "云端连接", "plain", bold=True, sub="给以后的平台留的接口\n机器人主动往外连\n现在关着")
    d.arrow([(405, 240), (405, 166)], "只传文字", both=True, label_pos=(405, 190))

    d.group(40, 590, 440, 380, "头部板固件（ESP-IDF，自己写）", "pi")
    d.box(65, 620, 390, 60, "唤醒词 ＋ 降噪 ＋ 回声消除（乐鑫 ESP-SR）", "plain", size=12, bold=True)
    d.box(65, 692, 390, 60, "收到的声音经 USB 传给大脑，回答经 USB 送来播放", "plain", size=12)
    d.box(65, 764, 390, 60, "双眼动画：眨眼、看向、情绪形状，30 帧以上", "plain", size=12)
    d.box(65, 836, 390, 60, "本地指令：睡觉、醒醒、转圈、停、开箱子、握手", "plain", size=12)
    d.text(260, 934, "树莓派开机的 30 秒里，由它先应答", size=12, fill=M)

    d.group(510, 590, 560, 380, "身体板固件（ESP-IDF，FreeRTOS）", "esp")
    d.box(535, 620, 250, 70, "底盘 100 Hz", "plain", bold=True, sub="编码器测速、闭环、限加速度")
    d.box(800, 620, 245, 70, "关节 50 Hz", "plain", bold=True, sub="轨迹平滑、软限位、限力")
    d.box(535, 702, 250, 70, "传感器 50 Hz", "plain", bold=True, sub="测距 ×8、姿态、电池")
    d.box(800, 702, 245, 70, "电源和状态", "plain", bold=True, sub="关机、睡觉、醒着的切换")
    d.box(535, 784, 510, 70, "安全（优先级最高，树莓派死机了照样管用）", "warn", bold=True, sub="防跌落、防夹、倾斜松劲、堵转、欠压、失联停车、充电时锁履带")
    d.box(535, 866, 510, 70, "喊醒时先抬头、眨眼、伸懒腰，不用等树莓派", "plain", size=12)

    d.group(1100, 590, 360, 170, "信息屏固件", "act")
    d.box(1125, 620, 310, 110, "收到什么显示什么\n几个固定页面：时钟、歌词、电量、\n宝贝清单、提示", "plain", size=12)
    d.group(1100, 800, 360, 170, "在你电脑上跑的小脚本", "plain")
    d.box(1125, 830, 310, 110, "阶段 1 调舵机用：设编号、回中、\n示教、回放、读受力\n树莓派到了以后就不用了", "plain", size=12)

    d.arrow([(300, 590), (300, 505)], "USB：声音、眼睛指令", both=True, width=2.4, label_pos=(205, 562))
    d.arrow([(790, 590), (790, 562), (350, 562), (350, 505)], "USB：状态和指令", both=True, width=2.4, label_pos=(580, 562))
    d.arrow([(480, 720), (510, 720)], "串口", both=True, label_pos=(495, 700))
    d.arrow([(1070, 660), (1100, 660)], "串口", label_pos=(1085, 640))
    d.save(os.path.join(OUT, "sw-arch.png"))


def states():
    d = Diagram(1500, 650, "三种状态：关机、睡觉、醒着")
    d.box(60, 150, 360, 300, "彻底关机", "act", bold=True, size=18,
          sub="总开关断开\n\n什么都不耗电\n可以充电\n\n长时间不玩、出门、收纳时用")
    d.box(570, 150, 360, 300, "睡觉", "pi", bold=True, size=18,
          sub="头部板醒着，只听名字\n身体板浅睡，偶尔看一眼电量\n垂头，眼皮垂下\n舵机、屏、灯、树莓派全断电\n\n约 0.5–0.8 瓦，不插电能睡 3 到 4 天\n电量低于 15% 自动转成关机")
    d.box(1080, 150, 360, 300, "醒着", "esp", bold=True, size=18,
          sub="全部上电，树莓派开好机\n能聊、能动、有情绪\n\nv1 约 21 瓦，约 3 小时\nv2（加雷达）约 25 瓦，约 2.5 小时\n\n电量到 20%：v2 自己回充电座")
    d.arrow([(420, 250), (570, 250)], "拨总开关", label_pos=(495, 232), width=2.2)
    d.arrow([(570, 350), (420, 350)], "拨总开关\n或电量太低", label_pos=(495, 378), width=2.2)
    d.arrow([(930, 230), (1080, 230)], "喊名字、摸头\n按键、到起床时间", label_pos=(1005, 196), width=2.2)
    d.arrow([(1080, 370), (930, 370)], "说“睡觉”、到睡觉时间\n15 分钟没人理、电量低", label_pos=(1005, 404), width=2.2)
    d.box(60, 500, 1380, 110, "喊醒：头部板听到名字 → 0.5 秒内睁眼、出一声 → 身体板给舵机和树莓派上电，他抬头、眨眼、伸懒腰\n→ 树莓派约 30 秒后开好机，这时才能对话。这 30 秒里：听得懂本地指令、摸头有反应、会说几句存好的话\n去睡觉：身体板先让树莓派正常关机，等它停稳，再断它的电", "plain", size=12)
    d.save(os.path.join(OUT, "states.png"))


def layout():
    d = Diagram(1400, 830, "内部布局示意（侧视方框图，左边是正面；只表示谁挨着谁，不是外形）")
    # 车身
    d.group(260, 120, 700, 440, "车身  下沿 146 宽 × 125 深 × 120 高（mm）", "pi")
    d.box(285, 150, 200, 90, "信息屏一体板", "plain", bold=True, sub="贴前面板，上沿")
    d.box(285, 252, 200, 40, "心情灯带", "plain", size=12)
    d.box(285, 310, 300, 220, "百宝箱", "power", bold=True, size=15, sub="前面是门，开 55° 当斗\n开 90° 展示宝贝\n\n左右两侧各夹着一个肩舵机\n（肩轴离地 12.4 cm，向内斜 25°）")
    d.box(505, 150, 200, 142, "脖子根舵机 STS3215", "act", bold=True, sub="顶部正中")
    d.box(605, 310, 150, 220, "身体板\n舵机转接板\n引脚扩展\n舵机降压（右后角）\n5V 降压（左后角）", "esp", size=12, bold=True)
    d.box(775, 150, 160, 380, "树莓派那一摞", "pi", bold=True, sub="竖着贴后壁\n\n树莓派 5\n主动散热器\n双槽 M.2 扩展板\n固态硬盘\nv2：AI 加速模块\n\n留了 90 × 60 × 30\n背后两排进风孔\n正对着它")
    # 背包和雷达平台
    d.group(1000, 60, 300, 100, "雷达平台", "cloud")
    d.box(1020, 82, 260, 62, "雷达帽（v1 里面空着）", "plain", bold=True, sub="右前角：执行器总闸；后沿：提手")
    d.group(1000, 200, 300, 330, "背包（后盖是检修盖）", "act")
    d.box(1020, 230, 260, 80, "放歌的大喇叭 40 mm", "plain", bold=True, sub="带腔体")
    d.box(1020, 325, 260, 180, "总开关、模式小按钮\nType-C 充电口\n调试用的 USB 口\n右下角：排风扇", "plain", size=12)
    # 底盘
    d.group(120, 610, 1180, 180, "底盘槽（两条履带之间，内宽 88 × 长 184 mm，最重的都在这）", "power")
    d.box(145, 642, 190, 120, "前电机", "act", bold=True, sub="带右履带\nJGB37-520")
    d.box(355, 642, 360, 120, "电池  4 串 21700", "power", bold=True, size=15, sub="72 × 86 × 24 mm，舱盖用螺丝固定\n上面一层：充电板、保险丝、\n电量计、电机驱动")
    d.box(735, 642, 190, 120, "后电机", "act", bold=True, sub="带左履带")
    d.box(945, 642, 330, 120, "四角：防跌落测距 ×4\n前脸：前向测距 ×3、多区测距 ×1\n正后面：v2 充电顶针的位置\n履带上方和外侧有护板", "warn", size=12)
    # 头
    d.group(40, 120, 180, 360, "头（≤270 g）", "cloud")
    d.box(55, 150, 150, 310, "圆屏 ×2、眼皮 ×2\n头部板\n摄像头\n小喇叭和功放\n耳朵里：麦克风\n球窝两边：点头、\n歪头舵机\n正上方：转头舵机\n眼皮舵机 ×2\n触摸片、隐私开关", "plain", size=12)
    d.arrow([(220, 280), (260, 280)], dash=True)
    d.text(130, 530, "脖子里的线：电源、\nUSB 两根（头部板、摄像头）、\n串口、舵机总线、喇叭线", size=11, fill=M)
    d.arrow([(960, 350), (1000, 350)], dash=True)
    d.save(os.path.join(OUT, "layout.png"))


def arm_reach():
    d = Diagram(1300, 780, "手臂可达范围（侧面投影，按模型尺寸画的线条图）")
    s = 2.0   # px / mm
    ox, gy = 540, 690  # 履带最前端的 x、地面 y
    FRONT = 99.25      # 履带最前端在车身坐标里的前后位置

    def P(y, z):
        """y：车身坐标里往前多少 mm（车中心是 0）；z：离地多少 mm。"""
        return (ox + (y - FRONT) * s, gy - z * s)
    d.line([(60, gy), (890, gy)], width=3)
    # 履带（两头是圆弧，这里用折线近似）
    R, AX, AZ = 29.25, 70.0, 29.25
    pts = []
    for k in range(0, 181, 15):
        a = math.radians(90 - k)
        pts.append(P(AX + R * math.cos(a), AZ + R * math.sin(a)))
    for k in range(0, 181, 15):
        a = math.radians(270 - k)
        pts.append(P(-AX + R * math.cos(a), AZ + R * math.sin(a)))
    pts.append(pts[0])
    d.line(pts, color="#8A8A85", width=2)
    d.text(*P(0, 30), "履带和底盘", size=12, fill=M)
    # 车身
    d.line([P(62.5, 64), P(62.5, 184), P(-49.5, 184), P(-62.5, 64), P(62.5, 64)], color="#8A8A85", width=2)
    d.text(*P(-34, 92), "车身", size=12, fill=M)
    # 门 55°
    hinge = P(62.5, 68)
    ang = math.radians(55)
    tip = P(62.5 + 60 * math.sin(ang), 68 + 60 * math.cos(ang))
    d.line([hinge, tip], color="#C07A12", width=4)
    d.text(tip[0] + 44, tip[1] + 22, "门开 55°", size=12, fill="#C07A12")
    # 肩
    S = (12.5, 124.0)
    L1, L2, L3 = 78.0, 54.0, 63.0
    LL = L2 + L3

    def ik(ty, tz, elbow_up=True):
        dy, dz = ty - S[0], tz - S[1]
        dist = math.hypot(dy, dz)
        a = math.atan2(dz, dy)
        b = math.acos(max(-1, min(1, (L1 * L1 + dist * dist - LL * LL) / (2 * L1 * dist))))
        e = a + b if elbow_up else a - b
        E = (S[0] + L1 * math.cos(e), S[1] + L1 * math.sin(e))
        elbow = math.degrees(math.acos(max(-1, min(1, (L1 * L1 + LL * LL - dist * dist) / (2 * L1 * LL)))))
        return E, elbow

    targets = [((FRONT + 25, 20), "#3B6FB6", "地面：履带前 2.5 cm，离地 2 cm", True, (116, 26)),
               ((88, 108), "#C07A12", "斗的上方", True, (56, -2)),
               ((70, 236), "#2E8B57", "举到脸前", True, (52, 0))]
    cx, cy = P(*S)
    r = (L1 + LL) * s
    d.d.arc([(cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2], start=-100, end=62, fill="#C9C4B8", width=3)
    d.text(cx + r * 0.80, cy - r * 0.80, "伸直能到的最远处\n（半径 19.5 cm）", size=11, fill=M)
    angles = []
    for (ty, tz), col, label, up, off in targets:
        E, elbow = ik(ty, tz, up)
        angles.append(elbow)
        Wp = (E[0] + (ty - E[0]) * L2 / LL, E[1] + (tz - E[1]) * L2 / LL)
        d.line([P(*S), P(*E)], color=col, width=5)
        d.line([P(*E), P(ty, tz)], color=col, width=5)
        d.circle(*P(*E), 6, outline=col)
        d.circle(*P(*Wp), 4, outline=col)
        d.circle(*P(ty, tz), 7, fill=col, outline=col)
        px, py = P(ty, tz)
        d.text(px + off[0], py + off[1], label, size=12, fill=col)
    d.circle(cx, cy, 9, fill="#22262B")
    d.text(cx - 36, cy + 22, "肩轴", size=12)
    # 标注
    d.arrow([P(-135, 0), P(-135, 124)], both=True, color=M)
    d.text(P(-135, 96)[0] + 44, P(-135, 96)[1], "肩轴离地\n12.4 cm", size=12, fill=M)
    d.line([P(-135, 124), P(8, 124)], color="#C9C4B8", width=1, dash=True)
    d.box(920, 100, 340, 560, "读图", "plain", bold=True, size=14,
          sub="大臂 7.8 cm ＋ 小臂 5.4 cm ＋ 手 6.3 cm\n伸直 19.5 cm\n大圈是肘，小圈是手腕\n\n蓝：够地面时肘弯约 %d°，\n不在伸直的极限，好控制\n\n橙：把东西放进斗里。\n手腕往里摆，手才到正中\n\n绿：举到脸前，“看手”\n\n平时折起来贴在身侧，\n收在肩膀下面、护板上面\n\n肩轴向内斜 25°，\n这张图没有画出这个斜度" % round(angles[0]), sub_size=12)
    d.save(os.path.join(OUT, "arm-reach.png"))


def mind_loop():
    d = Diagram(1500, 760, "“生命力”的一圈：感知 → 评估 → 需求和情绪 → 选行为 → 表达")
    d.box(40, 110, 230, 250, "感知", "plain", bold=True, size=15,
          sub="听到名字、说话内容\n声音从哪边来（两只耳朵）\n被摸头、被抱起、被推\n有人靠近、撞到、桌子边\n电量、时间、多久没人理\n摄像头：看见人、认出是谁")
    d.box(330, 110, 230, 250, "事件评估", "plain", bold=True, size=15,
          sub="每种事件一张小表：\n对心情加减多少\n对各项需求加减多少\n值不值得记住\n\n性格参数决定加减的幅度")
    d.box(620, 80, 260, 130, "需求（0–1，慢慢变化）", "pi", bold=True, size=14, sub="电量、陪伴、好奇、\n收集、安全感、困")
    d.box(620, 230, 260, 130, "情绪（开心度 × 兴奋度）", "pi", bold=True, size=14,
          sub="短期情绪：一两分钟回落\n长期心情：一天的底色\n映射成：开心、好奇、无聊、\n委屈、害怕、困、得意")
    d.box(940, 110, 250, 250, "行为选择", "esp", bold=True, size=15,
          sub="每个行为按当前需求和\n情绪打分，最高的上场\n有冷却和粘性，不会抽风\n\n层级（高的压低的）：\n安全反射 > 人的指令 >\n对话 > 自发行为 > 发呆小动作")
    d.box(1250, 110, 215, 250, "表达", "plain", bold=True, size=15,
          sub="顺序：先眼，后头，再身体\n眼睛形状、两片眼皮\n心情灯带\n音调和短句\n手、脖子、走位\n信息屏上一行“心事”")
    for x1, x2 in ((270, 330), (560, 620), (880, 940), (1190, 1250)):
        d.arrow([(x1, 235), (x2, 235)], width=2.2)
    d.group(40, 430, 1425, 290, "记忆（存在他身上的树莓派里）和大模型的位置", "cloud")
    d.box(70, 465, 250, 110, "人", "plain", bold=True, sub="名字、称呼、声音\n亲密度、上次一起玩\n认脸做出来以后加脸")
    d.box(345, 465, 250, 110, "事件和宝贝", "plain", bold=True, sub="发生了什么、当时的心情\n每件宝贝：谁给的、哪天、\n在哪捡的")
    d.box(620, 465, 260, 110, "日记、梦、成长进度", "plain", bold=True, sub="睡前写日记和一个梦\n陪得久了解锁新动作和口头禅")
    d.box(905, 465, 250, 110, "习惯", "plain", bold=True, sub="作息、常玩的游戏\n自己的小偏好（慢慢长出来）")
    d.box(1180, 465, 260, 110, "大模型做三件事", "cloud", bold=True, sub="① 对话（带人设、心情、记忆）\n② 睡前写日记和梦\n③ v2：你挑的玩法")
    d.box(70, 600, 1370, 90, "大模型不直接开电机。它只能调用有限的几个“工具”（做表情、播动作、记住一件事、开百宝箱、放首歌），\n真正的运动和安全永远由身体板负责。断网时他照样会动、会出声、有情绪，只是不能自由聊天。", "warn", size=13)
    d.arrow([(455, 360), (455, 465)], "值得记的进记忆", label_pos=(455, 408))
    d.arrow([(750, 465), (750, 360)], "取回相关记忆", label_pos=(750, 408))
    d.arrow([(1065, 360), (1065, 408), (1310, 408), (1310, 465)], both=True)
    d.save(os.path.join(OUT, "mind-loop.png"))


def schedule():
    day0 = datetime.date(2026, 12, 6)

    def D(m, dd):
        y = 2026 if m == 12 else 2027
        return (datetime.date(y, m, dd) - day0).days

    rows = [
        ("0  拆件、下单", "act", (12, 6), (12, 9)),
        ("1  试装件、履带小样、右手臂", "power", (12, 10), (12, 20)),
        ("2  电源上桌、树莓派上线", "power", (12, 21), (1, 3)),
        ("3  履带底盘", "power", (1, 4), (1, 17)),
        ("4  头和表情", "power", (1, 18), (1, 31)),
        ("5  车身总装", "power", (2, 1), (2, 21)),
        ("6  大脑：对话、性格、记忆", "pi", (2, 22), (3, 7)),
        ("7  自主行为", "pi", (3, 8), (3, 21)),
        ("8  v1 整机验收", "warn", (3, 22), (3, 28)),
        ("9  激光雷达和导航", "cloud", (3, 29), (4, 25)),
        ("10  回充座", "cloud", (4, 26), (5, 16)),
        ("11  托盘抓取和玩法", "cloud", (5, 17), (6, 6)),
        ("12  v2 整机验收", "warn", (6, 7), (6, 20)),
    ]
    orders = [("1", (12, 6)), ("2", (12, 14)), ("3", (12, 27)), ("4", (1, 10)), ("5", (1, 20)),
              ("9", (3, 21)), ("10", (4, 18)), ("11", (5, 9))]
    total = D(6, 20) + 1
    left, top, rh, pd = 300, 120, 38, 5.3
    W = int(left + pd * total + 60)
    nrow = len(rows) + 1
    H = top + rh * nrow + 90
    d = Diagram(W, H, "里程碑：13 个阶段，每个阶段验收过了才进下一个")

    def X(day):
        return left + pd * day
    for r in range(nrow):
        y = top + rh * r
        if r % 2 == 0:
            d.d.rectangle([20 * 2, y * 2, (W - 20) * 2, (y + rh) * 2], fill="#FAF8F4")
    months = [("12 月", (12, 6)), ("1 月", (1, 1)), ("2 月", (2, 1)), ("3 月", (3, 1)), ("4 月", (4, 1)), ("5 月", (5, 1)), ("6 月", (6, 1))]
    for i, (name, md) in enumerate(months):
        x = X(D(*md))
        d.line([(x, top - 30), (x, top + rh * nrow)], color="#D9D5CC", width=1)
        d.text(x + 6, top - 20, name, size=12, fill=M, anchor="lm")
    d.line([(X(total), top - 30), (X(total), top + rh * nrow)], color="#D9D5CC", width=1)
    # 春节
    xs = X(D(2, 6))
    d.line([(xs, top - 6), (xs, top + rh * len(rows))], color=PALETTE["warn"][1], width=1.2, dash=True)
    d.text(xs + 5, top - 46, "春节 2 月 6 日", size=11, fill=PALETTE["warn"][1], anchor="lm")
    for r, (name, kind, a, b) in enumerate(rows):
        y = top + rh * r
        d.text(30, y + rh / 2, name, size=12, anchor="lm")
        fill, outline = PALETTE[kind]
        x0, x1 = X(D(*a)) + 1, X(D(*b) + 1) - 1
        col = outline if kind == "warn" else fill
        d.d.rounded_rectangle([x0 * 2, (y + 8) * 2, x1 * 2, (y + rh - 8) * 2], radius=9, fill=col, outline=outline, width=3)
        label = "%d/%d–%d/%d" % (a[0], a[1], b[0], b[1])
        if kind == "warn":
            label = ("v1 验收 3 月 28 日" if r == 8 else "v2 验收 6 月 20 日")
        if x1 < left + pd * total * 0.72 and r != 4:
            d.text(x1 + 8, y + rh / 2, label, size=11, fill=PALETTE["warn"][1] if kind == "warn" else M, anchor="lm")
        else:
            d.text(x0 - 8, y + rh / 2, label, size=11, fill=PALETTE["warn"][1] if kind == "warn" else M, anchor="rm")
    # 下单
    y = top + rh * len(rows)
    d.text(30, y + rh / 2, "下单（圈里是第几批）", size=12, anchor="lm")
    for name, md in orders:
        x = X(D(*md)) + pd / 2
        d.circle(x, y + rh / 2, 11, fill=PALETTE["power"][0], outline=PALETTE["power"][1])
        d.text(x, y + rh / 2, name, size=10, bold=True)
    yb = top + rh * nrow + 34
    lx = 30
    for kind, name in (("power", "硬件阶段：你动手多"), ("pi", "软件阶段：我们写，你陪他试"), ("cloud", "v2")):
        d.box(lx, yb, 22, 16, "", kind, r=4)
        d.text(lx + 30, yb + 8, name, size=12, anchor="lm")
        lx += 60 + len(name) * 13
    d.d.rounded_rectangle([lx * 2, yb * 2, (lx + 22) * 2, (yb + 16) * 2], radius=8, fill=PALETTE["warn"][1])
    d.text(lx + 30, yb + 8, "整机验收", size=12, anchor="lm")
    d.text(lx + 120, yb + 8, "阶段都在周日结束。第 5 批要在 1 月 20 日前下单。", size=12, anchor="lm", fill=M)
    d.save(os.path.join(OUT, "schedule.png"))


if __name__ == "__main__":
    for old in ("neck-linkage.png",):
        p = os.path.join(OUT, old)
        if os.path.exists(p):
            os.remove(p)
    hw_arch()
    power_tree()
    sw_arch()
    states()
    layout()
    arm_reach()
    mind_loop()
    schedule()
