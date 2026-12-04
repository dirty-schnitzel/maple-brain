"""The serial link to firmware/leonardo_hid (PLAN-second-pc.md, test P2). The protocol is in the sketch's header.

    link = Link("COM5")            # the Leonardo's own USB serial port, or the USB-to-TTL adapter's port
    ans = link.cmd("D", KEY_F15)   # -> Answer(seq, status, micros, t_send, t_recv)   (perf_counter seconds)
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import serial

SOF_CMD, SOF_ANS = 0xA5, 0x5A
DEADMAN = 0xDD
KEY_F15 = 0xF2          # Arduino Keyboard code; Windows VK_F15 = 0x7E. A key no program reacts to.
VK_F15 = 0x7E
BAUDS = {0: 115200, 1: 500000, 2: 1000000}


@dataclass
class Answer:
    seq: int
    status: int
    micros: int
    t_send: float
    t_recv: float


class Link:
    def __init__(self, port: str, baud: int = 115200, timeout: float = 0.5):
        self.ser = serial.Serial(port, baud, timeout=timeout, write_timeout=timeout)
        self.seq = 0
        time.sleep(0.05)
        self.ser.reset_input_buffer()

    def close(self):
        self.ser.close()

    def send(self, op: str, a: int = 0, b: int = 0) -> tuple[int, float]:
        self.seq = self.seq % 255 + 1                     # 1..255: 0 is the firmware's own
        f = bytes([SOF_CMD, ord(op), a & 0xFF, b & 0xFF, self.seq])
        x = 0
        for v in f:
            x ^= v
        t = time.perf_counter()
        self.ser.write(f + bytes([x]))
        return self.seq, t

    def read(self, t_send: float = 0.0) -> Answer | None:
        """The next whole answer, or None on a timeout."""
        buf = b""
        while True:
            need = 8 - len(buf)
            got = self.ser.read(need)
            t = time.perf_counter()
            if len(got) < need:
                return None
            buf += got
            i = buf.find(bytes([SOF_ANS]))
            if i < 0:
                buf = b""
                continue
            if i:
                buf = buf[i:]
                continue
            x = 0
            for v in buf[:7]:
                x ^= v
            if x != buf[7]:
                buf = buf[1:]
                continue
            return Answer(buf[1], buf[2], int.from_bytes(buf[3:7], "little"), t_send, t)

    def cmd(self, op: str, a: int = 0, b: int = 0) -> Answer:
        seq, t = self.send(op, a, b)
        while True:
            ans = self.read(t)
            if ans is None:
                raise TimeoutError(f"no answer to {op!r} seq {seq}")
            if ans.seq == seq:
                return ans
            if ans.status == DEADMAN:
                continue
