"""关节表、角度和位置的换算、软限位、姿态文件。

这个文件不碰串口，可以单独测（tests/test_logic.py）。
角度的说法和 cad/stage1/arm.py 一致，见下面每个关节的注释。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path


class LimitError(Exception):
    """角度超出软限位。"""


class PoseFileError(Exception):
    """姿态文件读不懂。"""


# ------------------------------------------------------------------ 舵机型号
@dataclass(frozen=True)
class Model:
    name: str
    end: int                       # 传给 scservo_sdk.PacketHandler(protocol_end) 的值：0 = STS（小端），1 = SCS（大端）
    steps: int                     # 全行程分成多少格
    span_deg: float                # 全行程是多少度
    center: int                    # 中位
    lock_addr: int                 # “EEPROM 锁”在哪个地址
    torque_limit_addr: int | None  # “扭矩上限”在哪个地址；没有就是 None
    has_acc: bool                  # 有没有加速度这一项
    id_bytes: tuple                # 地址 3、4 读出来的两个字节，用来认型号

    @property
    def max_pos(self) -> int:
        return self.steps - 1

    @property
    def steps_per_deg(self) -> float:
        return self.steps / self.span_deg


# 地址来自飞特的寄存器表（SMS_STS.h / SCSCL.h），和 LeRobot 的表对过，两边一致。
# 型号字节：LeRobot 写 STS3215 = 777（0x0309），SCS0009 = 1284（0x0504）。
# 未实测：SCS0009 这两个字节谁先谁后没核到，所以两种顺序都认。
STS3215 = Model("STS3215", 0, 4096, 360.0, 2048, 55, 48, True, ((9, 3),))
# 未实测：SCS0009 的 0–1023 对应 300 度是凭规格书写的。差一点只影响“度”的读数，不影响回放（回放用的是原始位置）。
SCS0009 = Model("SCS0009", 1, 1024, 300.0, 511, 48, None, False, ((5, 4), (4, 5)))

MODELS = {"sts": STS3215, "scs": SCS0009}


def model_from_bytes(b3: int, b4: int) -> Model | None:
    for m in (STS3215, SCS0009):
        if (b3, b4) in m.id_bytes:
            return m
    return None


def model_by_name(name: str) -> Model:
    for m in (STS3215, SCS0009):
        if m.name == name:
            return m
    raise PoseFileError("不认识的舵机型号：%s" % name)


# ------------------------------------------------------------------ 夹爪：张开毫米 ↔ 连杆摆角
# 抄自 cad/stage1/arm.py：grip_angle()、Layout.a_x = 6.0、Layout.jaw_c = 4.1、ArmParams.link_len = 34.0、grip_open_max = 62.0
GRIP_A_X = 6.0
GRIP_JAW_C = 4.1
GRIP_LINK = 34.0
GRIP_MAX_MM = 62.0
GRIP_CENTER_MM = 30.0      # 装配第 12 步：舵机在中位时夹爪张开 30 mm


def grip_mm_to_deg(mm: float) -> float:
    return math.degrees(math.asin((mm / 2 + GRIP_JAW_C - GRIP_A_X) / GRIP_LINK))


def grip_deg_to_mm(deg: float) -> float:
    return 2 * (GRIP_LINK * math.sin(math.radians(deg)) - GRIP_JAW_C + GRIP_A_X)


# ------------------------------------------------------------------ 关节
@dataclass(frozen=True)
class Joint:
    name: str
    aliases: tuple
    id: int
    model: Model
    zero_deg: float            # 舵机在中位时，这个关节是多少度
    lo: float                  # 软限位（度）
    hi: float
    what: str                  # 角度是什么意思，给人看的
    sign: int = 1              # 位置数字变大时角度是变大（1）还是变小（-1）
    sign_confirmed: bool = False   # 方向在真机上确认过没有
    center: int | None = None  # 中位的位置数字；None 就用型号的中位

    @property
    def center_pos(self) -> int:
        return self.model.center if self.center is None else self.center


ELBOW_MAX = 125.0   # 抄自 arm.py 的 ELBOW_MAX
WRIST_IN = 110.0    # 抄自 models/stage1/README.md 6.4：手腕往身体那边 110 度
WRIST_OUT = 80.0    # 往外 80 度

# 编号：README 里没有编号方案，用肩 11、肘 12、手腕 13、夹爪 14。
# 未实测：四个关节的方向（sign）都没在真机上看过，默认 1。到货后用“dir”命令确认，见 README。
DEFAULT_JOINTS = (
    Joint("肩", ("shoulder", "jian"), 11, STS3215, zero_deg=90.0, lo=30.0, hi=150.0,
          what="大臂离“朝下”多少度。90 = 朝正前方放平（装配第 26 步），大于 90 是往上抬"),
    # TODO 肩的范围：arm.py 没给（“肩不受零件限制，受桌面限制”）。先用 30 到 150，
    #      arm_check.py 查过的姿态都在 60 到 150 里面。真机试过再放宽。
    Joint("肘", ("elbow", "zhou"), 12, STS3215, zero_deg=0.0, lo=-ELBOW_MAX, hi=ELBOW_MAX,
          what="小臂相对大臂折多少度。0 = 和大臂成一条直线（装配第 7 步）。等于 arm.py 的 th2 - th1"),
    Joint("手腕", ("wrist", "shouwan"), 13, SCS0009, zero_deg=0.0, lo=-WRIST_OUT, hi=WRIST_IN,
          what="手往身体那边摆多少度。0 = 不摆，负数是往外"),
    Joint("夹爪", ("gripper", "grip", "jiazhua"), 14, SCS0009, zero_deg=grip_mm_to_deg(GRIP_CENTER_MM),
          lo=grip_mm_to_deg(0.0), hi=grip_mm_to_deg(GRIP_MAX_MM),
          what="夹爪连杆的摆角。约 -3 度 = 合拢，约 23 度 = 张开 30 mm，约 59 度 = 张开 62 mm。也可以用 --mm 直接给毫米"),
)

# arm.py / arm_check.py 里查过不打架的姿态，(th1, th2, wrist, grip 毫米)。只在测试里用，确认软限位没把它们挡掉。
ARM_PY_POSES = {
    "收起": (60.0, 295.0, 0.0, 3.0),
    "向前伸直": (90.0, 90.0, 0.0, 30.0),
    "桌面抓取-近": (106.0, 2.0, 0.0, 30.0),
    "桌面抓取-远": (93.0, 32.0, 0.0, 30.0),
    "举高": (150.0, 170.0, 0.0, 30.0),
}


def arm_pose_to_joint_deg(th1: float, th2: float, wrist: float, grip_mm: float) -> dict:
    """把 arm.py 的姿态换成四个关节的角度。"""
    elbow = (th2 - th1 + 180.0) % 360.0 - 180.0
    return {"肩": th1, "肘": elbow, "手腕": wrist, "夹爪": grip_mm_to_deg(grip_mm)}


def find_joint(joints, text: str) -> Joint | None:
    t = str(text).strip().lower()
    for j in joints:
        if t == j.name or t in j.aliases or t == str(j.id):
            return j
    return None


def limits(j: Joint) -> tuple:
    """这个关节现在允许的范围（度）。

    方向没确认之前，只放开“两边都安全”的那一段：
    万一方向是反的，往哪边转都不会超出零件允许的范围。
    """
    if j.sign_confirmed:
        return j.lo, j.hi
    half = min(j.hi - j.zero_deg, j.zero_deg - j.lo)
    return j.zero_deg - half, j.zero_deg + half


def deg_to_pos(j: Joint, deg: float, check: bool = True) -> int:
    if check:
        lo, hi = limits(j)
        if not (lo - 1e-6 <= deg <= hi + 1e-6):
            why = "" if j.sign_confirmed else "（方向还没确认，范围先收窄了，见 README 的“确认方向”）"
            raise LimitError("%s 要转到 %.1f 度，超出允许的 %.1f 到 %.1f 度%s" % (j.name, deg, lo, hi, why))
    pos = round(j.center_pos + j.sign * (deg - j.zero_deg) * j.model.steps_per_deg)
    if not 0 <= pos <= j.model.max_pos:
        raise LimitError("%s 的 %.1f 度换成位置是 %d，舵机只能到 0–%d" % (j.name, deg, pos, j.model.max_pos))
    return pos


def pos_to_deg(j: Joint, pos: int) -> float:
    return j.zero_deg + j.sign * (pos - j.center_pos) / j.model.steps_per_deg


def speed_to_steps(model: Model, deg_per_s: float) -> int:
    """度/秒 换成 格/秒。最少是 1：舵机把 0 当成“最快”，绝不能发 0。"""
    return max(1, round(abs(deg_per_s) * model.steps_per_deg))


# ------------------------------------------------------------------ 校准文件（方向、中位）
def load_calib(path, joints=DEFAULT_JOINTS) -> tuple:
    """读 calib.json，没有这个文件就用默认值。"""
    p = Path(path)
    if not p.exists():
        return tuple(joints)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise PoseFileError("校准文件 %s 读不懂：%s" % (p, e))
    out = []
    for j in joints:
        c = data.get(j.name, {})
        if "sign" in c:
            if c["sign"] not in (1, -1):
                raise PoseFileError("校准文件里 %s 的 sign 只能是 1 或 -1" % j.name)
            j = replace(j, sign=c["sign"], sign_confirmed=True)
        if "center" in c:
            if not (isinstance(c["center"], int) and 0 <= c["center"] <= j.model.max_pos):
                raise PoseFileError("校准文件里 %s 的 center 要在 0–%d" % (j.name, j.model.max_pos))
            j = replace(j, center=c["center"])
        if "id" in c:
            if not (isinstance(c["id"], int) and 1 <= c["id"] <= 253):
                raise PoseFileError("校准文件里 %s 的 id 要在 1–253" % j.name)
            j = replace(j, id=c["id"])
        out.append(j)
    return tuple(out)


def save_calib_sign(path, joint_name: str, sign: int) -> None:
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    data.setdefault(joint_name, {})["sign"] = sign
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ 姿态文件
POSE_VERSION = 1


def make_pose(joints, name: str, positions: dict) -> dict:
    """positions：{关节名: 位置数字}。"""
    by = {j.name: j for j in joints}
    return {
        "name": name,
        "pos": {k: int(v) for k, v in positions.items()},
        "deg": {k: round(pos_to_deg(by[k], v), 1) for k, v in positions.items()},   # 只是给人看的，回放不用
    }


def save_poses(path, joints, poses: list) -> None:
    doc = {
        "version": POSE_VERSION,
        "joints": {j.name: {"id": j.id, "model": j.model.name} for j in joints},
        "poses": poses,
    }
    Path(path).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_poses(path, joints) -> list:
    """读姿态文件，顺便查一遍：关节对不对得上、位置在不在舵机范围里。返回 [{name, pos}]。"""
    p = Path(path)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except OSError as e:
        raise PoseFileError("打不开姿态文件 %s：%s" % (p, e))
    except ValueError as e:
        raise PoseFileError("姿态文件 %s 不是合法的 JSON：%s" % (p, e))
    if not isinstance(doc, dict) or doc.get("version") != POSE_VERSION:
        raise PoseFileError("姿态文件 %s 的版本不对（要 version = %d）" % (p, POSE_VERSION))
    by = {j.name: j for j in joints}
    for name, info in doc.get("joints", {}).items():
        j = by.get(name)
        if j is None:
            raise PoseFileError("姿态文件里有不认识的关节：%s" % name)
        if info.get("id") != j.id or info.get("model") != j.model.name:
            raise PoseFileError("%s：录的时候是 %s 编号 %s，现在是 %s 编号 %d，对不上"
                                % (name, info.get("model"), info.get("id"), j.model.name, j.id))
    poses = doc.get("poses")
    if not isinstance(poses, list) or not poses:
        raise PoseFileError("姿态文件 %s 里一个姿态都没有" % p)
    out = []
    for i, ps in enumerate(poses, 1):
        pos = ps.get("pos") if isinstance(ps, dict) else None
        if not isinstance(pos, dict) or not pos:
            raise PoseFileError("第 %d 个姿态没有 pos" % i)
        for k, v in pos.items():
            if k not in by:
                raise PoseFileError("第 %d 个姿态里有不认识的关节：%s" % (i, k))
            if not (isinstance(v, int) and 0 <= v <= by[k].model.max_pos):
                raise PoseFileError("第 %d 个姿态里 %s 的位置 %r 不在 0–%d" % (i, k, v, by[k].model.max_pos))
        out.append({"name": str(ps.get("name", i)), "pos": dict(pos)})
    return out


def pose_limit_problems(joints, pose: dict) -> list:
    """这个姿态里哪些关节超了软限位。返回几句话，空的就是没问题。"""
    by = {j.name: j for j in joints}
    bad = []
    for k, v in pose["pos"].items():
        j = by[k]
        d = pos_to_deg(j, v)
        lo, hi = limits(j)
        if not (lo - 0.5 <= d <= hi + 0.5):
            bad.append("%s 在 %.1f 度，允许 %.1f 到 %.1f" % (k, d, lo, hi))
    return bad
