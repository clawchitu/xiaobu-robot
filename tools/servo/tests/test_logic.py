"""纯逻辑的测试，不需要舵机。运行：在 tools/servo 里 .venv/bin/python -m pytest -q"""
import json
import re
import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from walle_servo import joints as J  # noqa: E402

JS = J.DEFAULT_JOINTS
SHOULDER, ELBOW, WRIST, GRIP = JS
CONFIRMED = tuple(replace(j, sign_confirmed=True) for j in JS)


# ---------------------------------------------------------------- 角度 ↔ 位置
def test_center_is_assembly_zero():
    assert J.deg_to_pos(SHOULDER, 90.0) == 2048      # 大臂朝前放平
    assert J.deg_to_pos(ELBOW, 0.0) == 2048          # 小臂和大臂成直线
    assert J.deg_to_pos(WRIST, 0.0) == 511
    assert J.deg_to_pos(GRIP, J.grip_mm_to_deg(30.0)) == 511   # 夹爪张开 30 mm


def test_known_values():
    assert J.deg_to_pos(SHOULDER, 100.0) == 2048 + round(10 * 4096 / 360)    # 2162
    assert J.deg_to_pos(ELBOW, -90.0) == 1024
    assert J.deg_to_pos(WRIST, 30.0) == 511 + round(30 * 1024 / 300)         # 613


def test_sign_flips_direction():
    flipped = replace(SHOULDER, sign=-1)
    assert J.deg_to_pos(flipped, 100.0) == 2048 - 114
    assert J.pos_to_deg(flipped, 2048 - 114) == pytest.approx(100.0, abs=0.1)


@pytest.mark.parametrize("j", CONFIRMED)
def test_round_trip(j):
    lo, hi = J.limits(j)
    for k in range(11):
        deg = lo + (hi - lo) * k / 10
        back = J.pos_to_deg(j, J.deg_to_pos(j, deg))
        assert back == pytest.approx(deg, abs=0.5 / j.model.steps_per_deg + 1e-9)


def test_custom_center():
    j = replace(ELBOW, center=2100)
    assert J.deg_to_pos(j, 0.0) == 2100
    assert J.pos_to_deg(j, 2100) == 0.0


def test_grip_mm_deg():
    assert J.grip_mm_to_deg(0.0) == pytest.approx(-3.2, abs=0.1)
    assert J.grip_mm_to_deg(62.0) - J.grip_mm_to_deg(0.0) == pytest.approx(62.0, abs=0.5)   # README：连杆转 62 度
    for mm in (0, 3, 30, 62):
        assert J.grip_deg_to_mm(J.grip_mm_to_deg(mm)) == pytest.approx(mm)


def test_speed_never_zero():
    assert J.speed_to_steps(J.STS3215, 0.0) == 1     # 0 在舵机那里是“最快”
    assert J.speed_to_steps(J.SCS0009, 0.001) == 1
    assert J.speed_to_steps(J.STS3215, 30.0) == 341


# ---------------------------------------------------------------- 软限位
def test_limits_confirmed_match_arm_py():
    assert J.limits(CONFIRMED[1]) == (-125.0, 125.0)
    assert J.limits(CONFIRMED[2]) == (-80.0, 110.0)


def test_limits_narrow_until_direction_confirmed():
    assert J.limits(WRIST) == (-80.0, 80.0)          # 方向没确认：两边都只放 80
    lo, hi = J.limits(GRIP)
    assert lo == pytest.approx(J.grip_mm_to_deg(0.0))
    assert hi < J.grip_mm_to_deg(62.0)


def test_out_of_range_refused():
    with pytest.raises(J.LimitError):
        J.deg_to_pos(ELBOW, 126.0)
    with pytest.raises(J.LimitError):
        J.deg_to_pos(WRIST, 100.0)                   # 没确认方向时 100 不让
    assert J.deg_to_pos(CONFIRMED[2], 100.0) > 511   # 确认后可以
    with pytest.raises(J.LimitError):
        J.deg_to_pos(SHOULDER, 20.0)
    J.deg_to_pos(ELBOW, 125.0)
    J.deg_to_pos(ELBOW, -125.0)


def test_limits_fit_inside_servo_travel():
    for j in CONFIRMED:
        for sign in (1, -1):
            jj = replace(j, sign=sign)
            for deg in J.limits(jj):
                assert 0 <= J.deg_to_pos(jj, deg) <= jj.model.max_pos


def test_arm_py_poses_allowed():
    """arm.py 里查过的姿态，软限位不能把它们挡掉。"""
    for name, pose in J.ARM_PY_POSES.items():
        for k, deg in J.arm_pose_to_joint_deg(*pose).items():
            J.deg_to_pos(J.find_joint(CONFIRMED, k), deg)
    stow = J.arm_pose_to_joint_deg(*J.ARM_PY_POSES["收起"])
    assert stow["肘"] == pytest.approx(-125.0)
    for k, deg in stow.items():                      # 收起姿态在方向没确认时也要能到
        J.deg_to_pos(J.find_joint(JS, k), deg)


def test_constants_still_match_arm_py():
    """抄过来的数和 cad/stage1/arm.py 对一下，那边改了这里会红。"""
    src = ROOT.parent.parent / "cad" / "stage1" / "arm.py"
    if not src.exists():
        pytest.skip("找不到 arm.py")
    t = src.read_text(encoding="utf-8")

    def num(pat):
        return float(re.search(pat, t).group(1))

    assert num(r"ELBOW_MAX = ([\d.]+)") == J.ELBOW_MAX
    assert num(r"link_len: float = ([\d.]+)") == J.GRIP_LINK
    assert num(r"grip_open_max: float = ([\d.]+)") == J.GRIP_MAX_MM
    assert num(r"\ba_x: float = ([\d.]+)") == J.GRIP_A_X
    assert num(r"jaw_c: float = ([\d.]+)") == J.GRIP_JAW_C
    stow = tuple(float(x) for x in re.search(r"STOW = \(([^)]*)\)", t).group(1).split(","))
    assert stow == J.ARM_PY_POSES["收起"]


def test_find_joint():
    assert J.find_joint(JS, "肩") is SHOULDER
    assert J.find_joint(JS, "Elbow") is ELBOW
    assert J.find_joint(JS, "13") is WRIST
    assert J.find_joint(JS, "脚") is None
    assert [j.id for j in JS] == [11, 12, 13, 14]


def test_model_from_bytes():
    assert J.model_from_bytes(9, 3) is J.STS3215
    assert J.model_from_bytes(5, 4) is J.SCS0009
    assert J.model_from_bytes(0, 0) is None


# ---------------------------------------------------------------- 姿态文件
def test_pose_file_round_trip(tmp_path):
    f = tmp_path / "糖.json"
    poses = [J.make_pose(JS, "抓", {"肩": 2100, "肘": 1500, "手腕": 511, "夹爪": 480}),
             J.make_pose(JS, "2", {"肩": 2300, "肘": 1800, "手腕": 600, "夹爪": 560})]
    J.save_poses(f, JS, poses)
    doc = json.loads(f.read_text(encoding="utf-8"))
    assert doc["version"] == 1 and doc["joints"]["夹爪"] == {"id": 14, "model": "SCS0009"}
    assert "抓" in f.read_text(encoding="utf-8")     # 中文原样存，不转义
    back = J.load_poses(f, JS)
    assert [p["name"] for p in back] == ["抓", "2"]
    assert back[0]["pos"] == poses[0]["pos"] and back[1]["pos"] == poses[1]["pos"]


def _write(tmp_path, doc):
    f = tmp_path / "x.json"
    f.write_text(doc if isinstance(doc, str) else json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return f


@pytest.mark.parametrize("doc", [
    "这不是 JSON",
    {"version": 2, "poses": [{"pos": {"肩": 2048}}]},
    {"version": 1, "poses": []},
    {"version": 1, "poses": [{"pos": {"肩": 5000}}]},            # 超出 0–4095
    {"version": 1, "poses": [{"pos": {"手腕": 1024}}]},          # 超出 0–1023
    {"version": 1, "poses": [{"pos": {"肩": 2048.5}}]},
    {"version": 1, "poses": [{"pos": {"脚": 100}}]},
    {"version": 1, "joints": {"肩": {"id": 1, "model": "STS3215"}}, "poses": [{"pos": {"肩": 2048}}]},   # 编号对不上
])
def test_bad_pose_files_refused(tmp_path, doc):
    with pytest.raises(J.PoseFileError):
        J.load_poses(_write(tmp_path, doc), JS)


def test_missing_pose_file(tmp_path):
    with pytest.raises(J.PoseFileError):
        J.load_poses(tmp_path / "没有.json", JS)


def test_pose_limit_problems():
    ok = {"name": "a", "pos": {"肩": 2048, "肘": 2048}}
    bad = {"name": "b", "pos": {"肘": 2048 + 1600}}             # 约 140 度
    assert J.pose_limit_problems(JS, ok) == []
    assert len(J.pose_limit_problems(JS, bad)) == 1


# ---------------------------------------------------------------- 校准文件
def test_calib_round_trip(tmp_path):
    f = tmp_path / "calib.json"
    assert J.load_calib(f) == JS                                # 没有文件就是默认值
    J.save_calib_sign(f, "手腕", -1)
    J.save_calib_sign(f, "肩", 1)
    js = J.load_calib(f)
    w = J.find_joint(js, "手腕")
    assert w.sign == -1 and w.sign_confirmed and J.limits(w) == (-80.0, 110.0)
    assert J.find_joint(js, "肩").sign_confirmed and not J.find_joint(js, "肘").sign_confirmed
    assert J.deg_to_pos(w, 30.0) == 511 - 102


def test_calib_bad_values(tmp_path):
    f = tmp_path / "calib.json"
    f.write_text('{"肩": {"sign": 2}}', encoding="utf-8")
    with pytest.raises(J.PoseFileError):
        J.load_calib(f)
    f.write_text('{"手腕": {"center": 2048}}', encoding="utf-8")
    with pytest.raises(J.PoseFileError):
        J.load_calib(f)
