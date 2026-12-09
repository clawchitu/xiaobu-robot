"""和舵机说话的那一层。底下用飞特的 SDK（pip 包 feetech-servo-sdk，import scservo_sdk）。

两种协议在 SDK 里怎么选（看的是 feetech-servo-sdk 1.0.0 的源码）：
- packet_handler.py：PacketHandler(protocol_end) 先调 SCS_SETEND(protocol_end)，再返回同一个类 protocol_packet_handler。
- scservo_def.py：SCS_END 是一个全局变量。SCS_MAKEWORD / SCS_LOBYTE / SCS_HIBYTE 看它决定两个字节谁在前。
  0 = 低字节在前（STS3215），1 = 高字节在前（SCS0009）。
- 所以两种协议的包头、校验、ping 都一样，差别只在“两个字节的数怎么拆”。
- 坑：SCS_END 是全局的，建两个 PacketHandler 也是共用一个。两种舵机挂在一条线上时，
  每次收发两个字节的数之前都要重新 SCS_SETEND，这里统一在 _end() 里做。

未实测：整个文件都没接过真舵机。发出去的字节在 tests/ 里对过格式，回来的数据没见过。
"""
from __future__ import annotations

import glob
import time
from dataclasses import dataclass

from .joints import STS3215, Model, model_from_bytes

BAUD = 1000000          # 出厂波特率
BROADCAST = 0xFE        # 广播编号，所有舵机都听，不回话

# 寄存器地址。两种舵机这些地址相同（SMS_STS.h / SCSCL.h）。
ADDR_MODEL = 3          # 2 个字节，认型号用
ADDR_ID = 5
ADDR_TORQUE = 40        # 1 = 上力，0 = 卸力
ADDR_ACC = 41           # 只有 STS 有
ADDR_GOAL = 42          # 目标位置(2) 时间(2) 速度(2)
ADDR_POS = 56           # 当前位置(2) 速度(2) 负载(2) 电压(1) 温度(1)

ADDR_NAMES = {3: "型号", 5: "编号", 40: "上力开关", 41: "加速度+目标位置+速度", 42: "目标位置+速度",
              48: "扭矩上限 / SCS 的锁", 55: "STS 的锁", 56: "当前状态"}

STS_ACC = 20            # STS 的加速度，单位 100 格/秒²。未实测：20 是偏软的起步值


class BusError(Exception):
    """串口或舵机没按预期回话。"""


@dataclass
class Status:
    pos: int            # 位置数字
    load: float         # 负载，百分比，带正负
    volt: float         # 伏
    temp: int           # 摄氏度


def list_ports() -> list:
    """Mac 上转接板可能出现的串口。"""
    return sorted(set(glob.glob("/dev/tty.usbserial-*") + glob.glob("/dev/tty.usbmodem*")))


def _sdk():
    try:
        import scservo_sdk
        return scservo_sdk
    except ImportError:
        raise BusError("没装舵机 SDK。先按 README 第一步装好，再用 .venv 里的 python 运行。")


class _FakePort:
    """演习用：不开串口，只把要发的字节记下来。"""

    def __init__(self):
        self.is_using = False
        self.sent = []

    def clearPort(self):
        pass

    def writePort(self, packet):
        self.sent.append(bytes(packet))
        return len(packet)

    def closePort(self):
        pass

    def setPacketTimeout(self, n):
        pass


class _Sim:
    """演习用的假舵机：记住写进去的东西，读的时候还回来。"""

    def __init__(self, servos: dict):
        self.mem = {}
        for sid, model in servos.items():
            self.add(sid, model)

    def add(self, sid: int, model: Model):
        m = bytearray(128)
        m[ADDR_MODEL], m[ADDR_MODEL + 1] = model.id_bytes[0]
        m[ADDR_ID] = sid
        c = model.center
        m[ADDR_POS:ADDR_POS + 2] = bytes([c & 0xFF, c >> 8] if model.end == 0 else [c >> 8, c & 0xFF])
        m[62] = 60      # 6.0 V
        m[63] = 25      # 25 ℃
        self.mem[sid] = m

    def write(self, sid: int, addr: int, data):
        for m in (self.mem.values() if sid == BROADCAST else [self.mem[sid]] if sid in self.mem else []):
            m[addr:addr + len(data)] = bytes(data)
            if addr <= ADDR_GOAL and addr + len(data) >= ADDR_GOAL + 2:
                m[ADDR_POS:ADDR_POS + 2] = m[ADDR_GOAL:ADDR_GOAL + 2]     # 假装立刻到位
        if addr == ADDR_ID and sid in self.mem:
            self.mem[data[0]] = self.mem.pop(sid)


class Bus:
    def __init__(self, port_name: str | None, dry: bool = False, sim_servos: dict | None = None, out=print):
        sdk = _sdk()
        self.sdk = sdk
        self.dry = dry
        self.out = out
        self._seen_reads = set()
        self.ph = sdk.PacketHandler(0)
        if dry:
            self.port = _FakePort()
            self.sim = _Sim(sim_servos or {})
        else:
            self.port = sdk.PortHandler(port_name)
            self.port.baudrate = BAUD
            try:
                ok = self.port.openPort()
            except Exception as e:      # pyserial 的各种打不开
                raise BusError("打不开串口 %s：%s\n检查：USB 线插好了吗？有没有别的程序占着这个串口？" % (port_name, e))
            if not ok:
                raise BusError("打不开串口 %s" % port_name)

    def close(self):
        try:
            self.port.closePort()
        except Exception:
            pass

    # -------------------------------------------------------------- 最底下的收发
    def _end(self, end: int):
        """每次用到两个字节的数之前都重新设一次，原因见文件开头。"""
        self.sdk.scservo_def.SCS_SETEND(end)
        self.port.is_using = False

    def _why(self, result: int, error: int) -> str:
        return self.ph.getTxRxResult(result) if result != self.sdk.COMM_SUCCESS else "舵机报错，错误字节 0x%02X" % error

    def write(self, sid: int, addr: int, data: list, note: str = ""):
        self.port.is_using = False
        data = [int(b) & 0xFF for b in data]
        if self.dry:
            self.ph.writeTxOnly(self.port, sid, addr, len(data), data)
            who = "全部舵机" if sid == BROADCAST else "ID %d" % sid
            self.out("【演习】写 %s 地址 %d（%s）：%s" % (who, addr, note or ADDR_NAMES.get(addr, ""), self.port.sent[-1].hex(" ").upper()))
            self.sim.write(sid, addr, data)
            return
        if sid == BROADCAST:
            result = self.ph.writeTxOnly(self.port, sid, addr, len(data), data)
            if result != self.sdk.COMM_SUCCESS:
                raise BusError("广播没发出去：%s" % self.ph.getTxRxResult(result))
            return
        result, error = self.ph.writeTxRx(self.port, sid, addr, len(data), data)
        if result != self.sdk.COMM_SUCCESS:
            raise BusError("给 ID %d 写地址 %d 没成功：%s" % (sid, addr, self._why(result, error)))
        # 错误字节不为 0 是舵机自己的报警（过压、过热、过载等），写入本身是成功的，这里不拦。

    def read(self, sid: int, addr: int, n: int) -> list:
        self.port.is_using = False
        if self.dry:
            key = (sid, addr, n)
            if key not in self._seen_reads:      # 同一条读指令只打印一次，不然刷屏
                self._seen_reads.add(key)
                self.ph.readTx(self.port, sid, addr, n)
                self.port.is_using = False
                self.out("【演习】读 ID %d 地址 %d 共 %d 字节（%s）：%s" % (sid, addr, n, ADDR_NAMES.get(addr, ""), self.port.sent[-1].hex(" ").upper()))
            if sid not in self.sim.mem:
                raise BusError("ID %d 没有回应" % sid)
            return list(self.sim.mem[sid][addr:addr + n])
        data, result, error = self.ph.readTxRx(self.port, sid, addr, n)
        if result != self.sdk.COMM_SUCCESS or len(data) != n:
            raise BusError("ID %d 没有回应（读地址 %d）：%s" % (sid, addr, self._why(result, error)))
        return list(data)

    def ping(self, sid: int) -> bool:
        """有没有这个编号的舵机。两种协议的 ping 是同一个包，不用分。"""
        self.port.is_using = False
        if self.dry:
            return sid in self.sim.mem
        _, result, _ = self.ph.ping(self.port, sid)
        return result == self.sdk.COMM_SUCCESS

    def _word(self, end: int, value: int) -> list:
        self._end(end)
        return [self.sdk.SCS_LOBYTE(value), self.sdk.SCS_HIBYTE(value)]

    def _unword(self, end: int, a: int, b: int) -> int:
        self._end(end)
        return self.sdk.SCS_MAKEWORD(a, b)

    # -------------------------------------------------------------- 舵机一级的动作
    def detect_model(self, sid: int) -> tuple:
        """读地址 3、4 认型号。返回 (型号或 None, 字节3, 字节4)。"""
        b3, b4 = self.read(sid, ADDR_MODEL, 2)
        return model_from_bytes(b3, b4), b3, b4

    def status(self, sid: int, model: Model) -> Status:
        # 未实测：单位照寄存器表写的（电压 0.1 V，温度 1 ℃，负载千分比、第 10 位是方向；速度是 格/秒）。
        d = self.read(sid, ADDR_POS, 8)
        pos = self._unword(model.end, d[0], d[1])
        if model is STS3215 and pos & 0x8000:        # STS 的最高位是负号（多圈时才会出现）
            pos = -(pos & 0x7FFF)
        load = self._unword(model.end, d[4], d[5])
        mag = (load & 0x3FF) / 10.0                  # 第 10 位是方向，其余是千分比
        return Status(pos=pos, load=-mag if load & 0x400 else mag, volt=d[6] / 10.0, temp=d[7])

    def torque(self, sid: int, on: bool):
        self.write(sid, ADDR_TORQUE, [1 if on else 0], "上力" if on else "卸力")

    def relax_all(self, ids=()):
        """全部卸力：先广播一遍，再对知道的编号各发一遍。尽力而为，不抛错。"""
        for sid in (BROADCAST,) + tuple(ids):
            for _ in range(2):
                try:
                    self.torque(sid, False)
                    break
                except BusError:
                    time.sleep(0.02)

    def set_torque_limit(self, sid: int, model: Model, permille: int) -> bool:
        """扭矩上限，千分比。只有 STS 有这一项（地址 48，断电后恢复）。SCS 的地址 48 是锁，不能写。"""
        if model.torque_limit_addr is None:
            return False
        permille = max(50, min(1000, int(permille)))
        self.write(sid, model.torque_limit_addr, self._word(model.end, permille), "扭矩上限 %d‰" % permille)
        return True

    def goto(self, sid: int, model: Model, pos: int, steps_per_s: int):
        """让舵机按给定速度走到 pos。会自动上力。"""
        if not 0 <= pos <= model.max_pos:
            raise BusError("位置 %d 不在 0–%d，不发" % (pos, model.max_pos))
        speed = max(1, int(steps_per_s))             # 0 = 最快，绝不能发
        p, t, s = self._word(model.end, pos), [0, 0], self._word(model.end, speed)
        note = "走到 %d，速度 %d 格/秒" % (pos, speed)
        if model.has_acc:
            self.write(sid, ADDR_ACC, [STS_ACC] + p + t + s, note)     # 同 SMS_STS::WritePosEx
        else:
            self.write(sid, ADDR_GOAL, p + t + s, note)                # 同 SCSCL::WritePos，时间填 0
        # 先给目标再上力：万一舵机里留着旧的目标，上力时不会先朝旧目标窜一下。
        # 未实测：写目标位置本身会不会自动上力没核到，所以这里再明确上一次力。
        self.torque(sid, True)

    def change_id(self, old: int, new: int, model: Model):
        """改编号：卸力 → 开锁 → 写新编号 → 用新编号上锁 → 读回来核对。"""
        self.torque(old, False)
        self.write(old, model.lock_addr, [0], "开锁")
        self.write(old, ADDR_ID, [new], "编号改成 %d" % new)
        time.sleep(0.05)
        self.write(new, model.lock_addr, [1], "上锁")
        time.sleep(0.05)
        got = self.read(new, ADDR_ID, 1)[0]
        if got != new:
            raise BusError("写完读回来的编号是 %d，不是 %d" % (got, new))
        if self.ping(old):
            raise BusError("编号 %d 还有回应。是不是线上不止一个舵机？" % old)
