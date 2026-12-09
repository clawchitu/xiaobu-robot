"""阶段 2 的打印件：分盘导出 3MF，另存每个零件的 STEP；自查装到车上的位置。
用法：python export.py            导出全部到 ../../models/stage2/
      python export.py 盘13       只重出这一盘
      python export.py check      自查：座子放到整机模型里，和车身外壳、别的占位块有没有打架
      python export.py meshes DIR 托板上摆好的样子（给渲染用）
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
    for name, s in items:
        b = s.bounding_box()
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
        out = (w - inner).volume
        lines.append("  车身内腔：" + ("在里面" if out < 1.0 else "伸出壁外 %.0f mm³" % out))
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


# 托板上建议的摆法：(名字, 零件, 中心 (x, y), 模块, 安装孔)。托板左下角是 (0, 0)，网格点在 10、30、50……
# 树莓派 USB 那头（x 105 到 150、y 120 到 180）空着插线；急停和开关的屁股朝后伸，后面也空着
def desk_items():
    pp, pn = P.PiParams(), P.PanelParams()
    items = [("pi_seat", P.pi_seat(), (60, 150), "pi", pp.holes),
             ("ubec_seat", P.cradle(P.UBEC), (200, 170), "ubec", P.UBEC.holes)]
    for k, xy in enumerate(((200, 130), (200, 90), (120, 90))):
        items.append(("buck_%d" % k, P.cradle(P.BUCK), xy, "buck", P.BUCK.holes))
    items.append(("panel", P.switch_panel(), (180, 20), None, pn.holes))
    return items


def desk_layout(with_modules=True):
    """托板上摆好的样子（托板用的时候翻过来，面板顶面在 Z=10）。返回 [(名字, 角色, 实体)]。
    模块画成方块：黄是电池，绿是板子，红是树莓派那一摞（带 USB 那头插线的地方）。"""
    from build123d import Box
    tp = P.TrayParams()
    H = tp.rim_h
    D = tp.ny * P.GRID
    out = [("tray", "dark", Pos(0, D, H) * Rot(180, 0, 0) * P.tray(tp))]
    for name, s, (x, y), mod, _ in desk_items():
        out.append((name, "shell2", Pos(x, y, H) * s))
        if with_modules and mod:
            out.append((name + "_mod", "ph_pi" if mod == "pi" else "ph_board", Pos(x, y, H) * P.module_box(mod)))
    if with_modules:
        out.append(("battery", "ph_batt", Pos(40, 52, H + 12) * Box(72, 86, 24)))
    return out


def grid_check():
    """座子的安装孔是不是都落在托板的网格点上；摆在托板上的东西有没有互相打架。"""
    bad = []
    for n, s, (x0, y0), mod, holes in desk_items():
        for hx, hy in holes:
            x, y = x0 + hx, y0 + hy
            if (x - 10) % 20 or (y - 10) % 20:
                bad.append("%s 的孔 (%g, %g) 不在网格点上" % (n, x, y))
    lay = [(n, s) for n, r, s in desk_layout() if n != "tray"]
    for i in range(len(lay)):
        for j in range(i + 1, len(lay)):
            if lay[i][0].split("_mod")[0] == lay[j][0].split("_mod")[0]:
                continue
            v = (lay[i][1] & lay[j][1]).volume
            if v > 0.5:
                bad.append("托板上 %s 和 %s 打架 %.0f mm³" % (lay[i][0], lay[j][0], v))
    return bad or ["托板上：座子的安装孔都在网格点上，摆的东西互不打架"]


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
            vol = sum(s.volume for _, s in items) / 1000.0
            print("%-36s %2d 件  实体体积 %.1f cm3（PETG 约 %.0f 克实心）" % (pname, len(items), vol, vol * 1.27))
            seen = set()
            for name, s in items:
                key = pname.split("-")[0] + "-" + (name.rsplit("-", 1)[0] if name.startswith("5V降压座") else name)
                if key not in seen:
                    seen.add(key)
                    export_step(s, os.path.join(OUT, "step", key + ".step"))
