"""演习模式的测试：不开串口，看发出去的字节对不对。需要装了 scservo_sdk。"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

pytest.importorskip("scservo_sdk")

from walle_servo import cli  # noqa: E402
from walle_servo import joints as J  # noqa: E402
from walle_servo.bus import Bus, BusError  # noqa: E402


def frame(*body):
    """按飞特的格式拼一个包：FF FF + 内容 + 校验。"""
    return bytes([0xFF, 0xFF, *body, ~sum(body) & 0xFF])


@pytest.fixture
def bus():
    return Bus(None, dry=True, sim_servos={j.id: j.model for j in J.DEFAULT_JOINTS}, out=lambda *a: None)


def test_sts_goto_is_little_endian(bus):
    bus.goto(11, J.STS3215, 2162, 341)                 # 2162 = 0x0872，341 = 0x0155
    assert bus.port.sent[0] == frame(11, 10, 3, 41, 20, 0x72, 0x08, 0, 0, 0x55, 0x01)
    assert bus.port.sent[1] == frame(11, 4, 3, 40, 1)  # 然后上力


def test_scs_goto_is_big_endian(bus):
    bus.goto(13, J.SCS0009, 409, 102)                  # 409 = 0x0199
    assert bus.port.sent[0] == frame(13, 9, 3, 42, 0x01, 0x99, 0, 0, 0x00, 0x66)


def test_mixing_protocols_keeps_byte_order(bus):
    """SDK 的字节顺序是全局变量。两种舵机轮着发，谁也不能串。"""
    for _ in range(3):
        bus.port.sent.clear()
        bus.goto(14, J.SCS0009, 300, 50)               # 300 = 0x012C
        bus.goto(12, J.STS3215, 300, 50)
        assert bus.port.sent[0][6:8] == bytes([0x01, 0x2C])
        assert bus.port.sent[2][7:9] == bytes([0x2C, 0x01])
        assert bus.status(14, J.SCS0009).pos == 300
        assert bus.status(12, J.STS3215).pos == 300


def test_speed_zero_never_sent(bus):
    bus.goto(11, J.STS3215, 2048, 0)
    assert bus.port.sent[0][-3:-1] == bytes([1, 0])


def test_goto_out_of_range_refused(bus):
    with pytest.raises(BusError):
        bus.goto(13, J.SCS0009, 1024, 50)
    assert bus.port.sent == []


def test_status_decode(bus):
    m = bus.sim.mem[13]
    m[56:58] = bytes([0x01, 0x99])                     # 位置 409，大端
    m[60:62] = bytes([0x04 | 0x01, 0x2C])              # 负载：方向位 + 300 → -30.0%
    m[62], m[63] = 61, 33
    st = bus.status(13, J.SCS0009)
    assert (st.pos, st.load, st.volt, st.temp) == (409, -30.0, 6.1, 33)
    m = bus.sim.mem[11]
    m[60:62] = bytes([0xF4, 0x01])                     # 500 → 50.0%，小端
    assert bus.status(11, J.STS3215).load == 50.0


def test_torque_limit_only_for_sts(bus):
    assert bus.set_torque_limit(11, J.STS3215, 500) is True
    assert bus.port.sent[-1] == frame(11, 5, 3, 48, 0xF4, 0x01)
    n = len(bus.port.sent)
    assert bus.set_torque_limit(13, J.SCS0009, 500) is False     # SCS 的 48 是锁，绝不能当扭矩写
    assert len(bus.port.sent) == n


@pytest.mark.parametrize("model,lock", [(J.STS3215, 55), (J.SCS0009, 48)])
def test_change_id_sequence(model, lock):
    b = Bus(None, dry=True, sim_servos={1: model}, out=lambda *a: None)
    b.change_id(1, 12, model)
    writes = [p for p in b.port.sent if p[4] == 3]
    assert writes == [frame(1, 4, 3, 40, 0),           # 卸力
                      frame(1, 4, 3, lock, 0),         # 开锁
                      frame(1, 4, 3, 5, 12),           # 写编号
                      frame(12, 4, 3, lock, 1)]        # 用新编号上锁
    assert b.ping(12) and not b.ping(1)


def test_relax_all_broadcasts(bus):
    bus.relax_all([11])
    assert bus.port.sent[0] == frame(0xFE, 4, 3, 40, 0)
    assert bus.port.sent[1] == frame(11, 4, 3, 40, 0)


# ---------------------------------------------------------------- 命令行
@pytest.fixture(autouse=True)
def no_calib(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "CALIB_FILE", tmp_path / "calib.json")


def run(capsys, *argv):
    code = cli.main(["--dry-run", *argv])
    return code, capsys.readouterr().out


def test_cli_move_ok_and_relaxes(capsys):
    code, out = run(capsys, "move", "肩", "100")
    assert code == 0 and "走到 2162" in out
    assert out.rstrip().endswith("已卸力。")


def test_cli_move_beyond_limit_refused(capsys):
    code, out = run(capsys, "move", "肘", "200")
    assert code == 1 and "走到" not in out and "超出允许" in out


def test_cli_move_negative_angle_and_mm(capsys):
    assert run(capsys, "move", "手腕", "-30")[0] == 0
    code, out = run(capsys, "move", "夹爪", "--mm", "10")
    assert code == 0 and "走到 452" in out


def test_cli_set_id(capsys):
    code, out = run(capsys, "set-id", "14", "--model", "scs")
    assert code == 0 and "只能接这一个" in out and "编号 14（夹爪）" in out
    assert run(capsys, "set-id", "1")[0] == 1


def test_cli_teach_then_replay(capsys, tmp_path):
    f = str(tmp_path / "糖.json")
    assert run(capsys, "teach", f)[0] == 0
    assert len(J.load_poses(f, J.DEFAULT_JOINTS)) == 2
    assert run(capsys, "teach", f)[0] == 1                       # 不加 --overwrite 不覆盖
    code, out = run(capsys, "replay", f, "--pause", "0", "--loops", "2")
    assert code == 0 and "第 2 遍 第 2 个" in out and out.rstrip().endswith("已卸力。")


def test_cli_scan_read_relax_center(capsys):
    code, out = run(capsys, "scan")
    assert code == 0 and "一共 4 个" in out
    assert run(capsys, "read")[0] == 0
    assert run(capsys, "relax")[0] == 0
    code, out = run(capsys, "center", "1")
    assert code == 0 and "走到 2048" in out
    code, out = run(capsys, "center", "夹爪")
    assert code == 0 and "走到 511" in out


class _Ctx:
    def __init__(self, bus):
        self.bus = bus


@pytest.mark.parametrize("raw,ok", [(49, False), (50, True), (60, True), (84, True), (85, False)])
def test_voltage_gate(bus, raw, ok):
    bus.sim.mem[11][62] = raw
    if ok:
        cli.check_voltage(_Ctx(bus), [(11, J.STS3215)])
    else:
        with pytest.raises(cli.Refuse):
            cli.check_voltage(_Ctx(bus), [(11, J.STS3215)])


def test_guard_temperature_and_load(bus):
    g = cli.Guard(60, 80.0)
    st = bus.status(11, J.STS3215)
    g.check("肩", st)
    st.temp = 60
    with pytest.raises(cli.SafetyStop):
        g.check("肩", st)
    st.temp, st.load = 30, -85.0
    g.check("肩", st)
    g.check("肩", st)
    with pytest.raises(cli.SafetyStop):                          # 连续 3 次才停，免得起步那一下误报
        g.check("肩", st)


def test_overload_during_move_stops_and_relaxes(capsys, monkeypatch):
    """动的时候负载一直超：命令要报停，最后一条指令是卸力。"""
    real = Bus.status

    def hot(self, sid, model):
        st = real(self, sid, model)
        st.load = 95.0
        return st

    monkeypatch.setattr(Bus, "status", hot)
    monkeypatch.setattr(cli, "TOL_DEG", -1.0)                    # 让它永远“没到位”，一直在等
    code, out = run(capsys, "move", "肩", "100")
    assert code == 2 and "停下了" in out
    assert "FF FF FE 04 03 28 00 D2" in out                      # 广播卸力
