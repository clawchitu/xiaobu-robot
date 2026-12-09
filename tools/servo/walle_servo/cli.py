"""命令行。每条命令一个函数，用法见 README.md。"""
from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path

from . import joints as J
from .bus import Bus, BusError, list_ports

HERE = Path(__file__).resolve().parent.parent
CALIB_FILE = HERE / "calib.json"

SCAN_IDS = range(1, 21)
V_MIN, V_MAX = 5.0, 8.4          # 电压低于 5V 或高于 8.4V，会动的命令一律不干
TEMP_MAX = 60                    # 温度到这个数就停。未实测：60 是保守值，舵机自己的过热保护大约在 70
LOAD_MAX = 80.0                  # 负载百分比到这个数（连续 3 次）就停。未实测：真机上可能要调
LOAD_HITS = 3
SPEED_DEFAULT = 30.0             # 度/秒
SPEED_CAP = 90.0                 # 度/秒，再快不让
SPEED_FLOOR = 5.0                # 度/秒，回放时单个关节最慢也有这么快
CENTER_SPEED = 20.0
TORQUE_DEFAULT = 500             # 千分比，只对大舵机起作用
TOL_DEG = 2.5                    # 离目标这么近就算到了


class Refuse(Exception):
    """条件不满足，不执行。"""


class SafetyStop(Exception):
    """温度或负载超了，停下并卸力。"""


def say(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ 公用的小工具
class Ctx:
    def __init__(self, args, sim=None):
        self.args = args
        self.dry = args.dry_run
        self.joints = J.load_calib(CALIB_FILE)
        if sim is None:
            sim = {j.id: j.model for j in self.joints}
        port = None
        if not self.dry:
            port = pick_port(args.port)
            say("串口：%s" % port)
        else:
            say("【演习】不开串口，下面只打印要发的指令。假装线上的舵机：%s"
                % "、".join("ID %d %s" % (i, m.name) for i, m in sorted(sim.items())))
        self.bus = Bus(port, dry=self.dry, sim_servos=sim, out=say)

    def ask(self, prompt: str, dry_answer: str = "") -> str:
        """等用户敲回车。演习时不等，直接当作敲了 dry_answer。"""
        if self.dry:
            say("%s【演习：自动回答“%s”】" % (prompt, dry_answer))
            return dry_answer
        return input(prompt).strip()

    def joint(self, text: str) -> J.Joint:
        j = J.find_joint(self.joints, text)
        if j is None:
            raise Refuse("不认识的关节“%s”。可以写：%s" % (text, "、".join(j.name for j in self.joints)))
        return j

    def present(self, js) -> list:
        """这些关节里哪些在线。"""
        return [j for j in js if self.bus.ping(j.id)]


def pick_port(given: str | None) -> str:
    if given:
        return given
    ports = list_ports()
    if not ports:
        raise Refuse("没找到转接板的串口。\n检查：USB 线插好了吗？线是不是只能充电的那种？换个口再试。")
    if len(ports) > 1:
        raise Refuse("找到不止一个串口，用 --port 指定一个：\n  " + "\n  ".join(ports))
    return ports[0]


def check_voltage(ctx: Ctx, targets: list):
    """targets：[(编号, 型号)]。有一个不在范围里就不干。"""
    for sid, model in targets:
        v = ctx.bus.status(sid, model).volt
        if v < V_MIN or v > V_MAX:
            raise Refuse("ID %d 读到的电压是 %.1f V，要在 %.1f 到 %.1f V 之间才动。\n检查电源：应该调在 6.0 V。" % (sid, v, V_MIN, V_MAX))
    say("电压正常。")


class Guard:
    """动的时候盯着温度和负载。"""

    def __init__(self, temp_max: float, load_max: float):
        self.temp_max, self.load_max = temp_max, load_max
        self.hits = {}

    def check(self, name: str, st) -> None:
        if st.temp >= self.temp_max:
            raise SafetyStop("%s 温度 %d℃，到了上限 %d℃。让它凉 10 分钟再试。" % (name, st.temp, self.temp_max))
        if abs(st.load) >= self.load_max:
            self.hits[name] = self.hits.get(name, 0) + 1
            if self.hits[name] >= LOAD_HITS:
                raise SafetyStop("%s 负载 %.0f%%，超过上限 %.0f%%。可能撞到东西或卡住了。" % (name, abs(st.load), self.load_max))
        else:
            self.hits[name] = 0


def wait_arrive(ctx: Ctx, goals: list, timeout: float, guard: Guard) -> bool:
    """goals：[(名字, 编号, 型号, 目标位置)]。都到了返回 True，超时返回 False。"""
    t0 = time.monotonic()
    while True:
        done = True
        for name, sid, model, goal in goals:
            st = ctx.bus.status(sid, model)
            guard.check(name, st)
            if abs(st.pos - goal) > TOL_DEG * model.steps_per_deg:
                done = False
        if done:
            return True
        if time.monotonic() - t0 > timeout:
            return False
        time.sleep(0.05)


def fmt_status(name: str, deg, st) -> str:
    d = "%6.1f°" % deg if deg is not None else "       "
    return "%s %s 位置 %4d 负载 %4.0f%% %2d℃ %.1fV" % (name, d, st.pos, st.load, st.temp, st.volt)


# ------------------------------------------------------------------ scan
def cmd_scan(args):
    ports = list_ports()
    say("找到的串口：" + ("、".join(ports) if ports else "（没有）"))
    ctx = Ctx(args)
    try:
        found = 0
        say("正在找编号 1 到 20 的舵机……")
        for sid in SCAN_IDS:
            if not ctx.bus.ping(sid):
                continue
            found += 1
            model, b3, b4 = ctx.bus.detect_model(sid)
            j = next((x for x in ctx.joints if x.id == sid), None)
            who = "（%s）" % j.name if j else ""
            if model is None:
                # 不认识的型号：两种读法都打出来，让人判断
                a, b = ctx.bus.status(sid, J.STS3215), ctx.bus.status(sid, J.SCS0009)
                say("ID %2d  不认识的型号（字节 %d、%d）%s  按 STS 读位置 %d，按 SCS 读位置 %d  电压 %.1fV  温度 %d℃"
                    % (sid, b3, b4, who, a.pos, b.pos, a.volt, a.temp))
                continue
            st = ctx.bus.status(sid, model)
            warn = ""
            if j and j.model is not model:
                warn = "  ← 注意：%s 应该是 %s" % (j.name, j.model.name)
            say("ID %2d  %s%s  位置 %d  电压 %.1fV  温度 %d℃%s" % (sid, model.name, who, st.pos, st.volt, st.temp, warn))
        if found == 0:
            say("一个都没找到。检查：电源开了吗（6V）？舵机线插紧了吗？")
        else:
            say("一共 %d 个。" % found)
    finally:
        ctx.bus.close()


# ------------------------------------------------------------------ set-id
def cmd_set_id(args):
    new, old = args.new_id, args.old_id
    if not 2 <= new <= 20:
        raise Refuse("新编号要在 2 到 20 之间。")
    if new == old:
        raise Refuse("新旧编号一样，不用改。")
    forced = J.MODELS[args.model] if args.model else None
    ctx = Ctx(args, sim={old: forced or J.STS3215})
    try:
        say("要把编号 %d 改成 %d。" % (old, new))
        say("总线上只能接这一个舵机。别的舵机先拔掉。")
        if ctx.ask("确认只接了一个，输入 yes 再回车：", "yes") != "yes":
            raise Refuse("没有输入 yes，不改。")
        found = [i for i in SCAN_IDS if ctx.bus.ping(i)]
        if found != [old]:
            raise Refuse("线上找到的编号是 %s，应该只有 %d。\n只留要改的那一个舵机再试。" % (found or "（没有）", old))
        model, b3, b4 = ctx.bus.detect_model(old)
        if forced is not None:
            if model is not None and model is not forced:
                raise Refuse("你说它是 %s，但读出来像 %s。先别改，把这句话告诉我们。" % (forced.name, model.name))
            model = forced
        if model is None:
            raise Refuse("认不出型号（字节 %d、%d）。\n大舵机加 --model sts，小舵机加 --model scs 再试，并把这两个数告诉我们。" % (b3, b4))
        say("型号：%s" % model.name)
        ctx.bus.change_id(old, new, model)
        j = next((x for x in ctx.joints if x.id == new), None)
        say("改好了：现在是编号 %d%s。贴上标签。" % (new, "（%s）" % j.name if j else ""))
        if j and j.model is not model:
            say("注意：编号 %d 是给%s用的，应该是 %s，这个是 %s。是不是拿错舵机了？" % (new, j.name, j.model.name, model.name))
    finally:
        ctx.bus.close()


# ------------------------------------------------------------------ 会动的命令共用的外壳
def moving(fn, sim=None):
    """包一层：出什么事都卸力、关串口。sim：演习时假装线上有哪些舵机。"""
    def run(args):
        ctx = Ctx(args, sim=sim(args) if sim else None)
        try:
            fn(ctx, args)
        finally:
            ctx.bus.relax_all([j.id for j in ctx.joints])
            say("已卸力。")
            ctx.bus.close()
    return run


def resolve_target(ctx: Ctx, text: str):
    """关节名或编号 → (名字, 编号, 型号, 关节或 None)。"""
    j = J.find_joint(ctx.joints, text)
    if j is not None:
        return j.name, j.id, j.model, j
    if not text.isdigit() or not 1 <= int(text) <= 253:
        raise Refuse("“%s”既不是关节名也不是编号。关节名：%s" % (text, "、".join(x.name for x in ctx.joints)))
    sid = int(text)
    if not ctx.bus.ping(sid):
        raise Refuse("编号 %d 没有回应。先用 scan 看看线上有谁。" % sid)
    model, b3, b4 = ctx.bus.detect_model(sid)
    if model is None:
        raise Refuse("认不出编号 %d 的型号（字节 %d、%d），把这两个数告诉我们。" % (sid, b3, b4))
    return "ID %d" % sid, sid, model, None


# ------------------------------------------------------------------ center
def _center(ctx: Ctx, args):
    name, sid, model, _ = resolve_target(ctx, args.target)
    if not ctx.bus.ping(sid):
        raise Refuse("%s（编号 %d）没有回应。先用 scan 看看线上有谁。" % (name, sid))
    check_voltage(ctx, [(sid, model)])
    st = ctx.bus.status(sid, model)
    say("%s 现在在 %d，慢慢转到中位 %d。" % (name, st.pos, model.center))
    ctx.bus.set_torque_limit(sid, model, TORQUE_DEFAULT)
    ctx.bus.goto(sid, model, model.center, J.speed_to_steps(model, CENTER_SPEED))
    timeout = abs(st.pos - model.center) / model.steps_per_deg / CENTER_SPEED + 3.0
    ok = wait_arrive(ctx, [(name, sid, model, model.center)], timeout, Guard(TEMP_MAX, LOAD_MAX))
    st = ctx.bus.status(sid, model)
    if not ok:
        raise Refuse("%s 没转到中位，停在 %d。是不是被什么卡住了？" % (name, st.pos))
    say("到了，现在在 %d。舵机正用力顶着，这时装舵盘、拧中心螺丝。" % st.pos)
    ctx.ask("装好以后按回车卸力：")


def _center_sim(args):
    """演习：给的是不在关节表里的编号（比如刚到货的 1），就假装线上有这么一个大舵机。"""
    if args.target.isdigit() and J.find_joint(J.DEFAULT_JOINTS, args.target) is None:
        return {int(args.target): J.STS3215}
    return None


cmd_center = moving(_center, _center_sim)


# ------------------------------------------------------------------ move
def _move(ctx: Ctx, args):
    j = ctx.joint(args.joint)
    if args.mm is not None:
        if j.name != "夹爪":
            raise Refuse("--mm 只能用在夹爪上。")
        if not 0 <= args.mm <= J.GRIP_MAX_MM:
            raise Refuse("夹爪张开只能在 0 到 %.0f mm。" % J.GRIP_MAX_MM)
        deg = J.grip_mm_to_deg(args.mm)
    elif args.deg is not None:
        deg = args.deg
    else:
        lo, hi = J.limits(j)
        raise Refuse("要给一个角度。%s：%s。现在允许 %.1f 到 %.1f 度。" % (j.name, j.what, lo, hi))
    goal = J.deg_to_pos(j, deg)                       # 超软限位在这里就拦下了
    speed = min(abs(args.speed), SPEED_CAP)
    if not ctx.bus.ping(j.id):
        raise Refuse("%s（编号 %d）没有回应。先用 scan 看看线上有谁。" % (j.name, j.id))
    check_voltage(ctx, [(j.id, j.model)])
    st = ctx.bus.status(j.id, j.model)
    now = J.pos_to_deg(j, st.pos)
    say("%s：从 %.1f 度转到 %.1f 度（位置 %d → %d），速度 %.0f 度/秒。" % (j.name, now, deg, st.pos, goal, speed))
    if not ctx.bus.set_torque_limit(j.id, j.model, args.torque):
        say("（小舵机没有扭矩上限这一项，靠慢速和负载监视保护。）")
    ctx.bus.goto(j.id, j.model, goal, J.speed_to_steps(j.model, speed))
    timeout = abs(deg - now) / max(speed, 1.0) + 3.0
    ok = wait_arrive(ctx, [(j.name, j.id, j.model, goal)], timeout, Guard(args.temp_max, args.load_max))
    st = ctx.bus.status(j.id, j.model)
    say(("到了。" if ok else "没到位（可能被挡住了）。") + fmt_status(j.name, J.pos_to_deg(j, st.pos), st))
    ctx.ask("按回车卸力。卸力后手臂会掉下来，先用手托住：")


cmd_move = moving(_move)


# ------------------------------------------------------------------ read
def cmd_read(args):
    ctx = Ctx(args)
    try:
        js = ctx.present(ctx.joints)
        if not js:
            raise Refuse("四个关节一个都没回应。先用 scan 看看线上有谁。")
        missing = [j.name for j in ctx.joints if j not in js]
        if missing:
            say("没回应的关节：%s" % "、".join(missing))
        say("按 Ctrl-C 退出。")
        n = 0
        while True:
            parts = []
            for j in js:
                st = ctx.bus.status(j.id, j.model)
                parts.append(fmt_status(j.name, J.pos_to_deg(j, st.pos), st))
            say(" | ".join(parts))
            n += 1
            if ctx.dry and n >= 3:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        say("\n退出。")
    finally:
        ctx.bus.close()


# ------------------------------------------------------------------ teach
def _teach(ctx: Ctx, args):
    path = Path(args.file)
    if path.exists() and not args.overwrite:
        raise Refuse("%s 已经有了。换个名字，或者加 --overwrite 覆盖。" % path)
    js = ctx.present(ctx.joints)
    if len(js) != len(ctx.joints):
        raise Refuse("要四个关节都在线才能录。没回应的：%s" % "、".join(j.name for j in ctx.joints if j not in js))
    ctx.ask("马上卸力，手臂会掉下来。先用手托住，再按回车：")
    ctx.bus.relax_all([j.id for j in js])
    say("已卸力。用手把手臂摆到想要的样子。")
    poses = []
    while True:
        n = len(poses) + 1
        ans = ctx.ask("第 %d 个姿态：摆好按回车记录（可以先打个名字）；录完了输入 q 回车：" % n,
                      "" if n <= 2 else "q")
        if ans.lower() == "q":
            break
        pos = {j.name: ctx.bus.status(j.id, j.model).pos for j in js}
        bad_raw = [k for k, v in pos.items() if not 0 <= v <= J.find_joint(js, k).model.max_pos]
        if bad_raw:
            say("  %s 读到的位置不对，这个不记。再摆一次。" % "、".join(bad_raw))
            continue
        pose = J.make_pose(js, ans or str(n), pos)
        poses.append(pose)
        say("  记下了：" + "  ".join("%s %.1f°" % kv for kv in pose["deg"].items()))
        for line in J.pose_limit_problems(js, pose):
            say("  注意：%s。回放时会被拦下。" % line)
    if not poses:
        raise Refuse("一个姿态都没录，不存文件。")
    J.save_poses(path, js, poses)
    say("存好了：%s，一共 %d 个姿态。" % (path, len(poses)))


cmd_teach = moving(_teach)


# ------------------------------------------------------------------ replay
def _replay(ctx: Ctx, args):
    poses = J.load_poses(args.file, ctx.joints)
    by = {j.name: j for j in ctx.joints}
    problems = [("第 %d 个姿态“%s”：%s" % (i, p["name"], line))
                for i, p in enumerate(poses, 1) for line in J.pose_limit_problems(ctx.joints, p)]
    if problems:
        say("有姿态超出软限位：\n  " + "\n  ".join(problems))
        if not args.ignore_limits:
            raise Refuse("不回放。方向确认过以后范围会放开（见 README“确认方向”）；确实要放就加 --ignore-limits。")
        say("加了 --ignore-limits，照样回放。")
    used = [by[k] for k in by if any(k in p["pos"] for p in poses)]
    missing = [j.name for j in used if not ctx.bus.ping(j.id)]
    if missing:
        raise Refuse("没回应的关节：%s。先用 scan 看看。" % "、".join(missing))
    check_voltage(ctx, [(j.id, j.model) for j in used])
    speed = min(abs(args.speed), SPEED_CAP)
    guard = Guard(args.temp_max, args.load_max)
    for j in used:
        ctx.bus.set_torque_limit(j.id, j.model, args.torque)
    say("一共 %d 个姿态，放 %d 遍，最快的关节 %.0f 度/秒。按 Ctrl-C 随时停。" % (len(poses), args.loops, speed))
    ctx.ask("手离开手臂，按回车开始：")
    first = True
    for loop in range(1, args.loops + 1):
        for i, p in enumerate(poses, 1):
            v = speed / 2 if first else speed          # 第一步不知道手臂在哪，走慢一点
            first = False
            now = {k: ctx.bus.status(by[k].id, by[k].model).pos for k in p["pos"]}
            delta = {k: abs(p["pos"][k] - now[k]) / by[k].model.steps_per_deg for k in p["pos"]}
            far = max(max(delta.values()), 0.1)
            goals = []
            for k, goal in p["pos"].items():
                j = by[k]
                # 各关节按路程分速度，差不多同时到；路程很短的也不低于 SPEED_FLOOR，免得一直磨蹭
                ctx.bus.goto(j.id, j.model, goal, J.speed_to_steps(j.model, max(v * delta[k] / far, SPEED_FLOOR)))
                goals.append((k, j.id, j.model, goal))
            ok = wait_arrive(ctx, goals, far / v + 2.0, guard)
            say("第 %d 遍 第 %d 个“%s”：%s" % (loop, i, p["name"], "到了" if ok else "有关节没到位（夹着东西时夹爪到不了是正常的），继续"))
            end = time.monotonic() + args.pause
            while time.monotonic() < end:              # 停顿的时候也盯着
                for k, sid, model, _ in goals:
                    guard.check(k, ctx.bus.status(sid, model))
                time.sleep(0.05)
    say("放完了。")
    ctx.ask("按回车卸力。卸力后手臂会掉下来，先用手托住：")


cmd_replay = moving(_replay)


# ------------------------------------------------------------------ relax
def cmd_relax(args):
    ctx = Ctx(args)
    try:
        ctx.bus.relax_all([j.id for j in ctx.present(ctx.joints)])
        say("全部卸力了。")
    finally:
        ctx.bus.close()


# ------------------------------------------------------------------ dir（确认方向）
def cmd_dir(args):
    js = J.load_calib(CALIB_FILE)
    j = J.find_joint(js, args.joint)
    if j is None:
        raise Refuse("不认识的关节“%s”。" % args.joint)
    sign = j.sign if args.result == "对" else -j.sign
    if args.dry_run:
        say("【演习】会把 %s 的方向记成 %+d，写进 %s" % (j.name, sign, CALIB_FILE))
        return
    J.save_calib_sign(CALIB_FILE, j.name, sign)
    j2 = J.find_joint(J.load_calib(CALIB_FILE), j.name)
    say("记下了：%s 的方向%s。现在允许 %.1f 到 %.1f 度。" % ((j.name, "是对的" if args.result == "对" else "反过来了，已改") + J.limits(j2)))


# ------------------------------------------------------------------ 入口
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="servo.py", description="阶段 1 舵机测试工具。每条命令的用法见 README.md。")
    p.add_argument("--port", help="串口，例如 /dev/tty.usbmodem1101。只有一个转接板时不用写")
    p.add_argument("--dry-run", action="store_true", help="演习：不开串口，只打印要发的指令")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="命令")

    def limits_opts(s):
        s.add_argument("--temp-max", type=float, default=TEMP_MAX, help="温度到多少度就停（默认 %d）" % TEMP_MAX)
        s.add_argument("--load-max", type=float, default=LOAD_MAX, help="负载到百分之多少就停（默认 %d）" % LOAD_MAX)
        s.add_argument("--torque", type=int, default=TORQUE_DEFAULT, help="大舵机的扭矩上限，千分比（默认 %d）" % TORQUE_DEFAULT)

    s = sub.add_parser("scan", help="看线上有哪些舵机")
    s.set_defaults(fn=cmd_scan)

    s = sub.add_parser("set-id", help="给一个舵机改编号（线上只能接这一个）")
    s.add_argument("new_id", type=int, help="新编号：肩 11、肘 12、手腕 13、夹爪 14")
    s.add_argument("--from", dest="old_id", type=int, default=1, help="原来的编号（默认 1，出厂就是 1）")
    s.add_argument("--model", choices=["sts", "scs"], help="认不出型号时手动指定：大舵机 sts，小舵机 scs")
    s.set_defaults(fn=cmd_set_id)

    s = sub.add_parser("center", help="把一个舵机慢慢转到中位（装舵盘前用）")
    s.add_argument("target", help="关节名（肩/肘/手腕/夹爪）或编号")
    s.set_defaults(fn=cmd_center)

    s = sub.add_parser("read", help="一直打印各关节的位置、负载、温度、电压")
    s.add_argument("--interval", type=float, default=0.2, help="隔几秒打一行（默认 0.2）")
    s.set_defaults(fn=cmd_read)

    s = sub.add_parser("move", help="把一个关节转到指定角度")
    s.add_argument("joint", help="肩/肘/手腕/夹爪")
    s.add_argument("deg", type=float, nargs="?", help="角度（度）")
    s.add_argument("--mm", type=float, help="只对夹爪：张开多少毫米")
    s.add_argument("--speed", type=float, default=SPEED_DEFAULT, help="度/秒（默认 %d，最多 %d）" % (SPEED_DEFAULT, SPEED_CAP))
    limits_opts(s)
    s.set_defaults(fn=cmd_move)

    s = sub.add_parser("teach", help="卸力，用手摆姿态，按回车记录，存成文件")
    s.add_argument("file", help="存到哪个文件，例如 糖.json")
    s.add_argument("--overwrite", action="store_true", help="文件已有时覆盖")
    s.set_defaults(fn=cmd_teach)

    s = sub.add_parser("replay", help="按录好的文件回放")
    s.add_argument("file", help="teach 存的文件")
    s.add_argument("--speed", type=float, default=SPEED_DEFAULT, help="最快的关节每秒多少度（默认 %d，最多 %d）" % (SPEED_DEFAULT, SPEED_CAP))
    s.add_argument("--loops", type=int, default=1, help="放几遍（默认 1）")
    s.add_argument("--pause", type=float, default=0.5, help="每个姿态停几秒（默认 0.5）")
    s.add_argument("--ignore-limits", action="store_true", help="姿态超出软限位也照放")
    limits_opts(s)
    s.set_defaults(fn=cmd_replay)

    s = sub.add_parser("relax", help="全部卸力")
    s.set_defaults(fn=cmd_relax)

    s = sub.add_parser("dir", help="确认一个关节的转动方向（见 README）")
    s.add_argument("joint", help="肩/肘/手腕/夹爪")
    s.add_argument("result", choices=["对", "反"], help="刚才 move 的方向和 README 说的一样写“对”，相反写“反”")
    s.set_defaults(fn=cmd_dir)
    return p


def _term(signum, frame):
    raise KeyboardInterrupt


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    signal.signal(signal.SIGTERM, _term)       # 被别的程序结束时也走卸力那条路
    try:
        args.fn(args)
        return 0
    except KeyboardInterrupt:
        say("\n中断了。")
        return 130
    except SafetyStop as e:
        say("停下了：%s" % e)
        return 2
    except (Refuse, J.LimitError, J.PoseFileError) as e:
        say("不执行：%s" % e)
        return 1
    except BusError as e:
        say("通信出错：%s\n检查：电源开着吗？线松了吗？" % e)
        return 3


if __name__ == "__main__":
    sys.exit(main())
