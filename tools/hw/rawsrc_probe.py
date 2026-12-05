"""Which keyboard did a key come from, known inside the low-level keyboard hook? (key forwarding, measurement)

    .venv\\Scripts\\python tools\\hw\\rawsrc_probe.py COM8 [--pairs 300] [--listen 0]

A low-level hook sees every key but not its device; Raw Input (WM_INPUT) names the device but cannot swallow.
The forwarder must swallow the user's keyboard and let the board's keys through, so it needs both for the same
event. This measures whether the WM_INPUT of a key is already in our queue when the hook is called for it:
the hook's thread owns a message-only window registered for keyboard raw input (RIDEV_INPUTSINK), and the
hook drains WM_INPUT before it looks for its own event.

The board types F15 (a key no program reacts to) `--pairs` times; one F15 is injected with keybd_event; with
`--listen S` it then listens S seconds more for keys typed by hand (counted per device, the keys themselves are
not printed or stored). Nothing is swallowed.
"""
from __future__ import annotations

import argparse
import ctypes
import random
import sys
import threading
import time
from collections import Counter, deque
from ctypes import wintypes as w
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
from link import KEY_F15, VK_F15, Link  # noqa: E402

WH_KEYBOARD_LL, WM_QUIT, WM_INPUT, PM_REMOVE = 13, 0x12, 0xFF, 1
LLKHF_EXTENDED, LLKHF_INJECTED, LLKHF_UP = 0x01, 0x10, 0x80
RIDEV_INPUTSINK, RID_INPUT, RIDI_DEVICENAME, RIM_TYPEKEYBOARD = 0x100, 0x10000003, 0x20000007, 1
HWND_MESSAGE = w.HWND(-3)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, w.WPARAM, w.LPARAM)
user32.SetWindowsHookExW.restype = w.HHOOK
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, w.HINSTANCE, w.DWORD]
user32.CallNextHookEx.restype = LRESULT
user32.CallNextHookEx.argtypes = [w.HHOOK, ctypes.c_int, w.WPARAM, w.LPARAM]
user32.UnhookWindowsHookEx.argtypes = [w.HHOOK]
user32.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
user32.PeekMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
user32.PostThreadMessageW.argtypes = [w.DWORD, w.UINT, w.WPARAM, w.LPARAM]
user32.CreateWindowExW.restype = w.HWND
user32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
user32.GetRawInputData.restype = w.UINT
user32.GetRawInputData.argtypes = [w.HANDLE, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT), w.UINT]
user32.GetRawInputDeviceInfoW.restype = w.UINT
user32.GetRawInputDeviceInfoW.argtypes = [w.HANDLE, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT)]
kernel32.GetModuleHandleW.restype = w.HMODULE
kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]


class KBD(ctypes.Structure):
    _fields_ = [("vk", w.DWORD), ("scan", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD),
                ("extra", ctypes.c_size_t)]


class RID(ctypes.Structure):
    _fields_ = [("page", w.USHORT), ("usage", w.USHORT), ("flags", w.DWORD), ("target", w.HWND)]


class RAWKB(ctypes.Structure):                      # RAWINPUTHEADER + RAWKEYBOARD
    _fields_ = [("type", w.DWORD), ("size", w.DWORD), ("device", w.HANDLE), ("wparam", w.WPARAM),
                ("make", w.USHORT), ("flags", w.USHORT), ("reserved", w.USHORT), ("vkey", w.USHORT),
                ("message", w.UINT), ("extra", w.ULONG)]


HEADER = RAWKB.make.offset


def device_name(h) -> str:
    if not h:
        return "(none: injected)"
    n = w.UINT(0)
    user32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, None, ctypes.byref(n))
    buf = ctypes.create_unicode_buffer(n.value + 1)
    user32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, buf, ctypes.byref(n))
    return buf.value


class Probe:
    def __init__(self):
        self.raw = deque()            # (device, vkey, up) of WM_INPUT not yet claimed by a hook event
        self.rows = []                # per hook event: (t, vk, up, injected, device or None, how, raws waiting)
        self.late = 0                 # WM_INPUT that reached the message loop, not the hook's drain
        self._ready = threading.Event()
        self._tid = 0
        self.error = ""
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        self._ready.wait(3.0)

    def _take(self, msg) -> None:
        r = RAWKB()
        n = w.UINT(ctypes.sizeof(r))
        got = user32.GetRawInputData(w.HANDLE(msg.lParam), RID_INPUT, ctypes.byref(r), ctypes.byref(n), HEADER)
        if got in (0, 0xFFFFFFFF) or r.type != RIM_TYPEKEYBOARD:
            return
        self.raw.append((r.device or 0, r.vkey, bool(r.flags & 1)))

    def _drain(self) -> None:
        msg = w.MSG()
        while user32.PeekMessageW(ctypes.byref(msg), self.hwnd, WM_INPUT, WM_INPUT, PM_REMOVE):
            self._take(msg)

    def _run(self):
        self.hwnd = user32.CreateWindowExW(0, "STATIC", "rawsrc", 0, 0, 0, 0, 0, HWND_MESSAGE, None, None, None)
        rid = RID(1, 6, RIDEV_INPUTSINK, self.hwnd)
        if not self.hwnd or not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(rid)):
            self.error = f"raw input registration failed ({ctypes.get_last_error()})"
            self._ready.set()
            return

        def on_key(code, wp, lp):
            if code == 0:
                k = ctypes.cast(lp, ctypes.POINTER(KBD)).contents
                up, vk = bool(k.flags & LLKHF_UP), k.vk
                waiting = len(self.raw)
                self._drain()
                dev, how = None, "not there"
                for i, (d, v, u) in enumerate(self.raw):
                    if v == vk and u == up:
                        dev, how = d, ("head" if i == 0 else f"behind {i}")
                        del self.raw[i]
                        break
                self.rows.append((time.perf_counter(), vk, up, bool(k.flags & LLKHF_INJECTED), dev, how, waiting))
            return user32.CallNextHookEx(None, code, wp, lp)

        self._cb = HOOKPROC(on_key)
        hk = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._cb, kernel32.GetModuleHandleW(None), 0)
        self._tid = kernel32.GetCurrentThreadId()
        self._ready.set()
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_INPUT:
                self.late += 1
                self._take(msg)
        user32.UnhookWindowsHookEx(hk)

    def close(self):
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        self._t.join(1.0)


class RawLog:
    """Every keyboard Raw Input event with its device, on a thread of its own, no hook: `rows` =
    (when, device handle or 0, make code, up). For an audit after the fact (forward_bench.py)."""

    def __init__(self):
        self.rows = []
        self.error = ""
        self._ready = threading.Event()
        self._tid = 0
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        self._ready.wait(3.0)

    def _run(self):
        hwnd = user32.CreateWindowExW(0, "STATIC", "rawlog", 0, 0, 0, 0, 0, HWND_MESSAGE, None, None, None)
        rid = RID(1, 6, RIDEV_INPUTSINK, hwnd)
        if not hwnd or not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(rid)):
            self.error = f"raw input registration failed ({ctypes.get_last_error()})"
            self._ready.set()
            return
        self._tid = kernel32.GetCurrentThreadId()
        self._ready.set()
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message != WM_INPUT:
                continue
            r = RAWKB()
            n = w.UINT(ctypes.sizeof(r))
            got = user32.GetRawInputData(w.HANDLE(msg.lParam), RID_INPUT, ctypes.byref(r), ctypes.byref(n), HEADER)
            if got not in (0, 0xFFFFFFFF) and r.type == RIM_TYPEKEYBOARD:
                self.rows.append((time.perf_counter(), r.device or 0, r.make, bool(r.flags & 1)))

    def close(self):
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        self._t.join(1.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--pairs", type=int, default=300)
    ap.add_argument("--listen", type=float, default=0.0)
    args = ap.parse_args()
    probe = Probe()
    if probe.error:
        print(probe.error)
        return 1
    link = Link(args.port) if args.port != "-" else None       # "-": no board, the pairs are injected instead
    try:
        if link:
            link.cmd("R")
            link.cmd("T", 0)
        for _ in range(args.pairs):
            link.cmd("D", KEY_F15) if link else user32.keybd_event(VK_F15, 0, 0, 0)
            time.sleep(random.uniform(0.012, 0.03))
            link.cmd("U", KEY_F15) if link else user32.keybd_event(VK_F15, 0, 2, 0)
            time.sleep(random.uniform(0.012, 0.03))
        if link:
            link.cmd("R")
        time.sleep(0.1)
        n_board = len(probe.rows)
        user32.keybd_event(VK_F15, 0, 0, 0)
        user32.keybd_event(VK_F15, 0, 2, 0)
        time.sleep(0.1)
        if args.listen:
            print(f"listening {args.listen:g} s for keys typed by hand", flush=True)
            time.sleep(args.listen)
    finally:
        if link:
            link.close()
        time.sleep(0.1)
        probe.close()
    rows = probe.rows
    print(f"hook events {len(rows)} (the first {n_board} while the board typed {args.pairs} F15 pairs)")
    print(f"WM_INPUT that came to the message loop instead of the hook's drain: {probe.late}; "
          f"left unclaimed at the end: {len(probe.raw)}")
    groups = Counter()
    for _, vk, up, inj, dev, how, waiting in rows:
        kind = "F15" if vk == VK_F15 else "other key"
        groups[(kind, "injected" if inj else "hardware", device_name(dev) if dev is not None else "?", how)] += 1
    for (kind, inj, name, how), n in sorted(groups.items(), key=lambda kv: -kv[1]):
        print(f"  {n:5d}  {kind:9s} {inj:8s} raw input: {how:10s} device {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
