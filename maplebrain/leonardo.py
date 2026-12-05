"""Key output through an Arduino Leonardo: the board is a real USB keyboard for the PC its USB plug is in.

`--arduino PORT` (run / serve / goto) puts a `Leonardo` behind `keyboard._send`: every key the bot sends leaves
through the board instead of SendInput; nothing else changes. The firmware is `firmware/leonardo_hid` (branch
`second-pc`, PLAN-second-pc.md); its protocol:

    command, 6 bytes:  0xA5  op  a  b  seq  xor        answer, 8 bytes:  0x5A  seq  status  micros (4)  xor
    'D' / 'U' a = key code   'R' release everything   'H' heartbeat   'T' a = 0 at once / 1 on a tick of b x 0.5 ms

What differs from SendInput, and why:
- a key-down for a key that is already down is not sent: the KeyDriver repeats a held key itself, a real
  keyboard is repeated by Windows (its own delay and rate);
- the firmware lets go of everything when no command came for 1 s (its dead-man), so a heartbeat is sent while
  the bot is quiet; when the dead-man fires all the same, what we believed down is forgotten;
- a link that fails (the cable out) never raises into the key thread: `ok` turns False, and `Keyboard.focused`
  then says "not focused", which pauses the hunt and releases everything, as a lost window does.

Two owners of keys: the bot (`send`, by name, `down`) and the user's own keyboard forwarded through the board
(`send_code`, by code, `user`; forward.py). Neither releases a key the other holds, and the bot's `release_all`
leaves the user's keys down. Three threads change who holds what (the bot's key thread, the forwarder's hook, the
reader on a dead-man): each change, with its `on_key` and its write, is one step under `keys`, the lock the
forwarder decides under too - so the hook never sees a key that left `down` but is not yet announced.
"""
from __future__ import annotations

import threading
import time

SOF_CMD, SOF_ANS, DEADMAN = 0xA5, 0x5A, 0xDD

# the bot's key names (keyboard.SCAN / EXTENDED) -> the Arduino Keyboard library's codes
CODES = {"shift": 0x81, "ctrl": 0x80, "alt": 0x82, "space": 0x20, "enter": 0xB0, "esc": 0xB1,
         "left": 0xD8, "right": 0xD7, "up": 0xDA, "down": 0xD9, "home": 0xD2, "end": 0xD5,
         "pageup": 0xD3, "pagedown": 0xD6, "insert": 0xD1, "delete": 0xD4}
CODES.update({c: ord(c) for c in "1234567890qwertyuiopasdfghjklzxcvbnm"})
CODES.update({f"f{i + 1}": 0xC2 + i for i in range(10)})


def frame(op: str, a: int = 0, b: int = 0, seq: int = 0) -> bytes:
    f = bytes([SOF_CMD, ord(op), a & 0xFF, b & 0xFF, seq & 0xFF])
    x = 0
    for v in f:
        x ^= v
    return f + bytes([x])


class Leonardo:
    def __init__(self, port: str, tick_ms: float = 0.0, baud: int = 115200, serial_port=None, threads: bool = True,
                 heartbeat_s: float = 0.25, say=print):
        """`tick_ms` 0 = the firmware sends each key at once; else on its own clock of that period (7.5 = the
        user's keyboard). `serial_port` / `threads=False`: tests."""
        if serial_port is None:
            import serial
            serial_port = serial.Serial(port, baud, timeout=0.1, write_timeout=0.5)
        self.ser, self.port, self.say, self.tick_ms = serial_port, port, say, tick_ms
        self.lock = threading.Lock()           # the serial line: one frame at a time
        self.keys = threading.RLock()          # who holds which key (`down`, `user`); taken before `lock`, never after
        self.down: set = set()                 # the bot's keys, by name
        self.user: set = set()                 # the user's own keys, by code (forward.py)
        self.on_key = None                     # called (code, up) for every key event the board is told to make
        self.seq = 0
        self.ok, self.error = True, ""
        self.sent = self.answered = self.refused = self.deadman = 0
        self.last_write = 0.0
        self.heartbeat_s = heartbeat_s
        self._stop = threading.Event()
        self._threads = []
        self._write("R")
        self._write("T", 1 if tick_ms else 0, round(tick_ms * 2) if tick_ms else 15)
        if threads:
            for fn in (self._read_loop, self._beat_loop):
                t = threading.Thread(target=fn, name=f"leonardo-{fn.__name__}", daemon=True)
                t.start()
                self._threads.append(t)

    # ---- out ---------------------------------------------------------------------------------------------
    def _write(self, op: str, a: int = 0, b: int = 0) -> None:
        with self.lock:
            if not self.ok:
                return
            self.seq = self.seq % 255 + 1
            try:
                self.ser.write(frame(op, a, b, self.seq))
            except Exception as e:                     # the port is gone: no key can leave any more
                self.ok, self.error = False, f"{type(e).__name__}: {e}"
                self.say(f"arduino: the link on {self.port} failed ({self.error}) - no keys are sent")
                return
            self.sent += 1
            self.last_write = time.perf_counter()

    def send(self, key: str, up: bool) -> None:
        """The bot's key. A key the user holds through the forwarder (`user`) is left as it is."""
        code = CODES[key]
        with self.keys:
            if up:
                if key not in self.down:
                    return
                self.down.discard(key)
            else:
                if key in self.down:
                    return
                self.down.add(key)
            if code not in self.user:
                self._key(code, up)

    def send_code(self, code: int, up: bool) -> None:
        """The user's own key, by the firmware's key code (forward.py). A key the bot holds is left as it is."""
        with self.keys:
            if up:
                if code not in self.user:
                    return
                self.user.discard(code)
            else:
                if code in self.user:
                    return
                self.user.add(code)
            if code not in self._bot_codes():
                self._key(code, up)

    def _bot_codes(self) -> set:
        return {CODES[k] for k in tuple(self.down)}

    def held(self) -> set:
        """The key codes the board holds down now, as commanded: the bot's and the user's."""
        with self.keys:
            return self._bot_codes() | set(self.user)

    def _key(self, code: int, up: bool) -> None:
        if self.on_key is not None:
            self.on_key(code, up)                      # before the write: the key comes back within milliseconds
        self._write("U" if up else "D", code)

    def release_all(self) -> None:
        """The bot lets go of everything. While the user holds keys through the forwarder only the bot's own
        keys go up, one by one; else the firmware's release-everything."""
        with self.keys:
            mine = self._bot_codes() - self.user
            self.down.clear()
            if self.user:
                for code in sorted(mine):
                    self._key(code, True)
                return
            if self.on_key is not None:
                for code in sorted(mine):
                    self.on_key(code, True)
            self._write("R")

    def close(self) -> None:
        self._stop.set()
        with self.keys:
            self.user.clear()
            self.release_all()
        self._write("T", 0, 15)
        for t in self._threads:
            t.join(0.5)
        try:
            self.ser.close()
        except Exception:
            pass

    # ---- in ----------------------------------------------------------------------------------------------
    def on_answer(self, seq: int, status: int) -> None:
        if status == DEADMAN:
            self.deadman += 1
            with self.keys:
                self.down.clear()
                self.user.clear()
            self.say("arduino: its dead-man released every key (no command for 1 s)")
        elif status:
            self.refused += 1
        else:
            self.answered += 1

    def _read_loop(self) -> None:
        buf = b""
        while not self._stop.is_set():
            try:
                got = self.ser.read(8 - len(buf) if len(buf) < 8 else 8)
            except Exception:
                return
            buf += got
            while len(buf) >= 8:
                i = buf.find(bytes([SOF_ANS]))
                if i < 0:
                    buf = b""
                    break
                if i:
                    buf = buf[i:]
                    continue
                x = 0
                for v in buf[:7]:
                    x ^= v
                if x != buf[7]:
                    buf = buf[1:]
                    continue
                self.on_answer(buf[1], buf[2])
                buf = buf[8:]

    def _beat_loop(self) -> None:
        while not self._stop.wait(self.heartbeat_s / 2):
            if time.perf_counter() - self.last_write >= self.heartbeat_s:
                self._write("H")

    def mark(self) -> tuple:
        """The counters now: `stats(mark)` then counts from here (one hunt of a serve that stays loaded)."""
        return self.sent, self.answered, self.refused, self.deadman

    def stats(self, since: tuple | None = None) -> str:
        """Commands count the heartbeats too; an answer still on the wire is not counted yet."""
        s, a, r, d = since or (0, 0, 0, 0)
        mode = f", {self.tick_ms:g} ms tick" if self.tick_ms else ""
        return (f"arduino {self.port}{mode}: {self.sent - s} commands, {self.answered - a} answered, "
                f"{self.refused - r} refused, dead-man {self.deadman - d}"
                + ("" if self.ok else f", LINK LOST ({self.error})"))
