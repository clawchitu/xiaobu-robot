"""阶段 2 的打印件：分盘导出 3MF，另存每个零件的 STEP；自查装到车上的位置。
用法：python export.py            导出全部到 ../../models/stage2/
      python export.py 盘13       只重出这一盘
      python export.py check      自查：座子放到整机模型里，和车身外壳、别的占位块有没有打架
      python export.py meshes DIR 托板上摆好的样子（给渲染用）
盘上的零件是 (名字, 实体) 或 (名字, 实体, (x, y))：第三项是指定的位置（零件左前角在热床上的坐标），不参加自动排。
"""
import os
import sys

from build123d import Color, Compound, Mesher, Pos, Rot, export_step, export_stl

import power as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "models", "stage2")
BED = 256.0
BLACK = (0.08, 0.08, 0.09)


def arrange(items, margin=10.0, gap=6.0, y0=None):
    """y0：第一行离热床前沿多远（P1S 前左角有一块不能打的地方，大件要往后挪）。"""
    out, x, y, row_h = [], margin, (margin if y0 is None else y0), 0.0
    for it in items:
        name, s = it[0], it[1]
        b = s.bounding_box()
        if len(it) > 2:                                          # 指定了位置
            out.append((name, Pos(it[2][0] - b.min.X, it[2][1] - b.min.Y, -b.min.Z) * s))
            continue
        w, d = b.max.X - b.min.X, b.max.Y - b.min.Y
        if x + w > BED - margin:
            x, y, row_h = margin, y + row_h + gap, 0.0
        if y + d > BED - margin:
            raise ValueError("这一盘放不下：" + name)
        out.append((name, Pos(x - b.min.X, y - b.min.Y, -b.min.Z) * s))
        x, row_h = x + w + gap, max(row_h, d)
    return out


def write_3mf(path, placed, rgb):
    m = Mesher()
    for name, s in placed:
        s.label = name
        s.color = Color(*rgb)
        m.add_shape(s, linear_deflection=0.02, angular_deflection=0.15)
    m.write(path)


def plates():
    ubec, buck = P.cradle(P.UBEC), P.cradle(P.BUCK)
    return {
        # 托板 240 × 200，一盘只放它：左右各留 8，前面留 36（避开 P1S 前左角不能打的那块），后面留 20
        "盘12-电源托板-PETG哑光黑-0.4喷头": ([("电源托板", P.tray())], (8.0, 36.0)),
        # 第二块托板和第一块一样；前面留的 36 里放两个连接片（x 从 60 起，躲开前左角）
        "盘12b-第二块托板和连接片-PETG哑光黑-0.4喷头": ([("第二块托板", P.tray()), ("连接片-1", P.link_plate(), (80.0, 14.0)),
                                              ("连接片-2", P.link_plate(), (130.0, 14.0))], (8.0, 36.0)),
        "盘13-树莓派座-PETG哑光黑-0.4喷头": ([("树莓派座", P.pi_seat())], (10.0, 40.0)),
        "盘14-降压座和开关面板-PETG哑光黑-0.4喷头": ([("总闸和开关面板", P.switch_panel()), ("舵机降压座", ubec)]
                                          + [("5V降压座-%d" % (i + 1), buck) for i in range(3)], (10.0, 40.0)),
    }


def check():
    """把座子按 power.robot_poses() 放进整机模型（v1 预览，休息姿势），看：
    1. 有没有伸出车身外壳（车身在模型里是实心的，所以拿“往里缩一个壁厚的车身”当内腔，座子要整个在内腔里）；
    2. 和别的占位块（舵机、身体板、百宝箱、喇叭等）有没有重叠。被座子替换的占位块不算。"""
    sys.path.insert(0, os.path.join(HERE, ".."))
    import params as PR
    import robot as R
    p = PR.Params()
    lines = ["（座子连同模块的外形一起查）"]
    ph = [(n, s) for n, r, s in R.build_placeholders(p) if n not in ("ph_pi5", "ph_hailo_v2", "ph_ubec", "ph_buck")]
    inner = R.body_solid(p, p.wall)                              # 车身往里缩一个壁厚，当内腔
    for name, s, mod, loc in P.robot_poses():
        w = loc * s + loc * mod
        b = w.bounding_box()
        lines.append("%s：X %.1f ~ %.1f，Y %.1f ~ %.1f，Z %.1f ~ %.1f" % (name, b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z))
        sb = (loc * s).bounding_box()
        out_s = (loc * s - inner).volume
        lines.append("  座子本身（X %.1f ~ %.1f）：" % (sb.min.X, sb.max.X) + ("在车身内腔里" if out_s < 1.0 else "伸出壁外 %.0f mm³" % out_s))
        out = (w - inner).volume
        lines.append("  连模块、插线的地方：" + ("在里面" if out < 1.0 else "伸出壁外 %.0f mm³" % out))
        hits = []
        for n, q in ph:
            try:
                v = (w & q).volume
            except Exception:
                v = 0.0
            if v > 1.0:
                hits.append("%s %.0f mm³" % (n, v))
        lines.append("  占位块：" + ("不碰" if not hits else "、".join(hits)))
    names = [(n, l * s + l * m) for n, s, m, l in P.robot_poses()]
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = (names[i][1] & names[j][1]).volume
            if v > 1.0:
                lines.append("座子打架：%s 和 %s %.0f mm³" % (names[i][0], names[j][0], v))
    return lines


# 托板上建议的摆法：(名字, 零件, 中心 (x, y), 模块, 安装孔)。两块托板并排：第一块（电源）x 0 到 240，
# 第二块（树莓派和小板）x 240 到 480，接缝两边的网格点正好相距 20，所以用同一套坐标，网格点在 10、30、50……
# 前沿是 y = 0。面板贴前沿，脸朝前；急停和开关的屁股朝后伸，后面 60 空着。
TRAY_W = 240.0
BATTERY = ((40, 52), (72, 86, 24))          # 电池：中心、长宽高
PANEL_XY = (170, 30)
PI_XY = (300, 150)
PANEL_REAR = 60.0       # 面板后面空出来的深度（急停、开关的屁股加接线）
USBC_CLEAR = 45.0       # 树莓派 USB-C 电源口前面空出来的长度（插头加线弯）


def desk_items():
    pp, pn = P.PiParams(), P.PanelParams()
    items = [("pi_seat", P.pi_seat(), PI_XY, "pi", pp.holes),
             ("ubec_seat", P.cradle(P.UBEC), (40, 180), "ubec", P.UBEC.holes)]
    for k, xy in enumerate(((140, 180), (40, 140), (140, 140))):
        items.append(("buck_%d" % k, P.cradle(P.BUCK), xy, "buck", P.BUCK.holes))
    items.append(("panel", P.switch_panel(), PANEL_XY, None, pn.holes))
    for k, y in enumerate((10, 190)):                            # 连接片跨在两块托板的接缝上
        items.append(("link_%d" % k, P.link_plate(), (TRAY_W, y), None, P.LINK_HOLES))
    return items


def desk_keepouts():
    """要空着的地方（不出图，只参加打架检查）：面板后面 60；树莓派 USB-C 电源口（在 −Y 那条长边上，离板子左边 11.2）前面 45。"""
    from build123d import Box
    pp, pn, H = P.PiParams(), P.PanelParams(), P.TrayParams().rim_h
    px, py = PANEL_XY
    rear = Pos(px, py + pn.base_d / 2 + PANEL_REAR / 2, H + pn.up_h / 2) * Box(72, PANEL_REAR, pn.up_h)
    ux = PI_XY[0] + pp.shift_x - pp.pcb_w / 2 + 11.2
    uy = PI_XY[1] - pp.pcb_d / 2
    usbc = Pos(ux, uy - USBC_CLEAR / 2 - 0.5, H + pp.t + pp.post_h + 6) * Box(16, USBC_CLEAR - 1, 12)
    return [("keep_panel_rear", rear), ("keep_pi_usbc", usbc)]


def desk_layout(with_modules=True):
    """托板上摆好的样子（托板用的时候翻过来，面板顶面在 Z=10）。返回 [(名字, 角色, 实体)]。
    模块画成方块：黄是电池，绿是板子，红是树莓派那一摞（带 USB 那头插线的地方）。"""
    from build123d import Box
    tp = P.TrayParams()
    H = tp.rim_h
    D = tp.ny * P.GRID
    out = [("tray", "dark", Pos(0, D, H) * Rot(180, 0, 0) * P.tray(tp)),
           ("tray2", "dark", Pos(TRAY_W, D, H) * Rot(180, 0, 0) * P.tray(tp))]
    for name, s, (x, y), mod, _ in desk_items():
        out.append((name, "shell2", Pos(x, y, H) * s))
        if with_modules and mod:
            out.append((name + "_mod", "ph_pi" if mod == "pi" else "ph_board", Pos(x, y, H) * P.module_box(mod)))
    if with_modules:
        (bx, by), (bl, bw, bh) = BATTERY
        out.append(("battery", "ph_batt", Pos(bx, by, H + bh / 2) * Box(bl, bw, bh)))
    return out


def grid_check():
    """座子的安装孔是不是都落在托板的网格点上、有没有两个座子抢同一个网格点；摆在托板上的东西有没有互相打架、
    有没有占了要空着的地方；每个安装孔的正上方（螺丝刀竖直下去）有没有被别的东西挡住。"""
    from build123d import Box, Cylinder
    bad, used, notes = [], {}, []
    H = P.TrayParams().rim_h
    lay = [(n, s) for n, r, s in desk_layout() if not n.startswith("tray")]
    for n, s, (x0, y0), mod, holes in desk_items():
        for hx, hy in holes:
            x, y = x0 + hx, y0 + hy
            if (x - 10) % 20 or (y - 10) % 20 or not (0 < x < 2 * TRAY_W and 0 < y < P.TrayParams().ny * P.GRID):
                bad.append("%s 的孔 (%g, %g) 不在网格点上" % (n, x, y))
            if (x, y) in used:
                bad.append("%s 和 %s 抢同一个网格点 (%g, %g)" % (n, used[(x, y)], x, y))
            used[(x, y)] = n
            # 螺丝刀：螺丝头 5.5 每边加 1.5，从座子底板往上 80
            drv = Pos(x, y, H + 6.0 + 40) * Cylinder(P.M3_HEAD_D / 2 + P.HEAD_CLEAR, 80)
            for m, q in lay:
                v = (drv & q).volume
                if v > 0.5 and m == n + "_mod" and mod == "pi":   # 只会是 USB 那头插线的地方（板子本身挡住的话，下面的打架检查会报）
                    notes.append("  提示：%s 的螺丝 (%g, %g) 在 USB、网口插头正下方，插着线时要先拔线" % (n, x, y))
                elif v > 0.5:
                    bad.append("%s 的螺丝 (%g, %g) 上方被 %s 挡住 %.0f mm³" % (n, x, y, m, v))
    lay += desk_keepouts()
    for i in range(len(lay)):
        for j in range(i + 1, len(lay)):
            if lay[i][0].split("_mod")[0] == lay[j][0].split("_mod")[0]:
                continue
            v = (lay[i][1] & lay[j][1]).volume
            if v > 0.5:
                bad.append("托板上 %s 和 %s 打架 %.0f mm³" % (lay[i][0], lay[j][0], v))
    if bad:
        return bad
    # 报几个间距
    (bx, by), (bl, bw, bh) = BATTERY
    pp = P.PiParams()
    gap = (PI_XY[0] - pp.pcb_w / 2) - (bx + bl / 2)
    area = sum((s.bounding_box().max.X - s.bounding_box().min.X) * (s.bounding_box().max.Y - s.bounding_box().min.Y)
               for n, s in lay if not n.startswith("link"))
    # 树莓派那一摞本身（不算插线的地方）不能盖住自己的安装孔
    stack = Pos(PI_XY[0], PI_XY[1], H + pp.t + pp.post_h + 12) * Box(pp.pcb_w, pp.pcb_d, 24)
    for hx, hy in pp.holes:
        drv = Pos(PI_XY[0] + hx, PI_XY[1] + hy, H + 46) * Cylinder(P.M3_HEAD_D / 2 + P.HEAD_CLEAR, 80)
        if (drv & stack).volume > 0.5:
            return ["树莓派座的安装孔 (%g, %g) 在树莓派板子底下" % (hx, hy)]
    return ["托板上：座子的安装孔都在网格点上，摆的东西互不打架，安装螺丝正上方都是空的（有提示的除外）"] + notes + [
            "  面板后面空 %.0f；树莓派 USB-C 电源口前面空 %.0f；电池到树莓派板边 %.0f" % (PANEL_REAR, USBC_CLEAR, gap),
            "  占地（连要空着的地方）约 %.0f%%（两块托板 %d × %d）" % (100 * area / (2 * TRAY_W * 200), 2 * TRAY_W, 200)]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        print("\n".join(check() + grid_check()))
    elif len(sys.argv) > 2 and sys.argv[1] == "meshes":
        d = sys.argv[2]
        os.makedirs(d, exist_ok=True)
        by = {}
        for name, role, s in desk_layout():
            by.setdefault(role, []).append(s)
        for role, ss in by.items():
            export_stl(Compound(children=ss), os.path.join(d, role + ".stl"), tolerance=0.03, angular_tolerance=0.2)
        print("meshes ->", d)
    else:
        os.makedirs(os.path.join(OUT, "step"), exist_ok=True)
        only = sys.argv[1:]
        for pname, (items, margin) in plates().items():
            if only and pname.split("-")[0] not in only:
                continue
            placed = arrange(items, margin=margin[0], y0=margin[1])
            write_3mf(os.path.join(OUT, pname + ".3mf"), placed, BLACK)
            vol = sum(it[1].volume for it in items) / 1000.0
            print("%-36s %2d 件  实体体积 %.1f cm3（PETG 约 %.0f 克实心）" % (pname, len(items), vol, vol * 1.27))
            seen = set()
            for it in items:
                name, s = it[0], it[1]
                if name == "第二块托板":                          # 和盘 12 的托板是同一个零件，STEP 不重复存
                    continue
                name = name.rsplit("-", 1)[0] if name.startswith("连接片") else name
                key = pname.split("-")[0] + "-" + (name.rsplit("-", 1)[0] if name.startswith("5V降压座") else name)
                if key not in seen:
                    seen.add(key)
                    export_step(s, os.path.join(OUT, "step", key + ".step"))
