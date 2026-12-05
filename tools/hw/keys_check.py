"""Every key name the bot can send, typed through the Leonardo and read back from Windows: the right key or not.

    .venv\\Scripts\\python tools\\hw\\keys_check.py COM8 [--out NAME]

For each name of `leonardo.CODES` it sends key-down, then key-up through the board and reads what Windows got
with a low-level keyboard hook: the scan code must be the one `keyboard.py` sends for that name with SendInput
(`SCAN`, or `EXTENDED` with the extended flag), one down and one up, and not flagged as injected. Then the
mouse: a move in each direction (the sign of the pointer's shift) and the left / right / middle buttons.
While it runs the hook swallows every key and mouse event, so nothing reaches the window in front (F1, Alt,
a click): keep the hands off the keyboard and the mouse - their events are swallowed and counted as strays.
At the end it lets go of everything and listens 1.5 s for a key that repeats (a key left held).
The Leonardo's USB plug must be in THIS PC. Output: F:\\dev\\maple-corpus\\work\\second-pc\\<NAME>.json.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import sys
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent.parent))
from link import Link  # noqa: E402
from maplebrain.keyboard import EXTENDED, SCAN  # noqa: E402
from maplebrain.leonardo import CODES  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\second-pc")
WH_KEYBOARD_LL, WH_MOUSE_LL, WM_QUIT = 13, 14, 0x12
LLKHF_EXTENDED, LLKHF_INJECTED, LLKHF_UP = 0x01, 0x10, 0x80
WM_MOUSEMOVE = 0x200
BUTTONS = {"left": (1, 0x201, 0x202), "right": (2, 0x204, 0x205), "middle": (4, 0x207, 0x208)}
MOVES = {"right": (20, 0), "left": (-20, 0), "down": (0, 20), "up": (0, -20)}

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
user32.PostThreadMessageW.argtypes = [w.DWORD, w.UINT, w.WPARAM, w.LPARAM]
kernel32.GetModuleHandleW.restype = w.HMODULE
kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]


class KBD(ctypes.Structure):
    _fields_ = [("vk", w.DWORD), ("scan", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD),
                ("extra", ctypes.c_size_t)]


class MSL(ctypes.Structure):
    _fields_ = [("pt", w.POINT), ("data", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD),
                ("extra", ctypes.c_size_t)]


class Hooks:
    """Both low-level hooks on a thread of their own; `keys` / `mouse` fill always, and while `swallow` is on
    no event goes further (the mouse's only with `swallow_mouse`)."""

    def __init__(self, swallow_mouse: bool = True):
        self.swallow_mouse = swallow_mouse
        self.keys: list = []
        self.mouse: list = []
        self.swallow = False
        self._ready = threading.Event()
        self._tid = 0
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        self._ready.wait(2.0)

    def _run(self):
        def on_key(code, wp, lp):
            if code == 0:
                k = ctypes.cast(lp, ctypes.POINTER(KBD)).contents
                self.keys.append((time.perf_counter(), k.vk, k.scan, k.flags))
                if self.swallow:
                    return 1
            return user32.CallNextHookEx(None, code, wp, lp)

        def on_mouse(code, wp, lp):
            if code == 0:
                m = ctypes.cast(lp, ctypes.POINTER(MSL)).contents
                self.mouse.append((time.perf_counter(), int(wp), m.pt.x, m.pt.y, m.flags))
                if self.swallow and self.swallow_mouse:
                    return 1
            return user32.CallNextHookEx(None, code, wp, lp)

        self._cbs = (HOOKPROC(on_key), HOOKPROC(on_mouse))
        mod = kernel32.GetModuleHandleW(None)
        hk = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._cbs[0], mod, 0)
        hm = user32.SetWindowsHookExW(WH_MOUSE_LL, self._cbs[1], mod, 0)
        if not hk or not hm:
            raise ctypes.WinError(ctypes.get_last_error())
        self._tid = kernel32.GetCurrentThreadId()
        self._ready.set()
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        user32.UnhookWindowsHookEx(hk)
        user32.UnhookWindowsHookEx(hm)

    def close(self):
        self.swallow = False
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        self._t.join(1.0)


def wait_for(events: list, n: int, timeout: float = 0.1) -> None:
    end = time.perf_counter() + timeout
    while len(events) < n and time.perf_counter() < end:
        time.sleep(0.0005)


def check_key(link: Link, hooks: Hooks, name: str) -> dict:
    want_scan = EXTENDED[name] if name in EXTENDED else SCAN[name]
    want_ext = name in EXTENDED
    hooks.keys.clear()
    t0 = time.perf_counter()
    d = link.cmd("D", CODES[name])
    wait_for(hooks.keys, 1)
    t1 = time.perf_counter()
    u = link.cmd("U", CODES[name])
    wait_for(hooks.keys, 2)
    time.sleep(0.02)                                   # a stray third event would arrive here
    ev = list(hooks.keys)
    downs = [e for e in ev if not e[3] & LLKHF_UP]
    ups = [e for e in ev if e[3] & LLKHF_UP]
    ok = (d.status == 0 and u.status == 0 and len(downs) == 1 and len(ups) == 1 and len(ev) == 2
          and all(e[2] == want_scan and bool(e[3] & LLKHF_EXTENDED) == want_ext and not e[3] & LLKHF_INJECTED
                  for e in ev))
    return {"name": name, "code": CODES[name], "want_scan": want_scan, "want_extended": want_ext, "ok": ok,
            "status": [d.status, u.status],
            "events": [{"vk": e[1], "scan": e[2], "flags": e[3], "up": bool(e[3] & LLKHF_UP)} for e in ev],
            "down_ms": round((downs[0][0] - t0) * 1000, 2) if downs else None,
            "up_ms": round((ups[0][0] - t1) * 1000, 2) if ups else None}


def check_mouse(link: Link, hooks: Hooks) -> dict:
    out = {"moves": {}, "buttons": {}}
    pt = w.POINT()
    for name, (dx, dy) in MOVES.items():
        user32.GetCursorPos(ctypes.byref(pt))
        hooks.mouse.clear()
        a = link.cmd("M", dx, dy)
        wait_for(hooks.mouse, 1)
        time.sleep(0.02)
        ev = list(hooks.mouse)
        got = [(e[2] - pt.x, e[3] - pt.y) for e in ev if e[1] == WM_MOUSEMOVE]
        sx = sum(g[0] for g in got)
        sy = sum(g[1] for g in got)
        sign = lambda v: (v > 0) - (v < 0)  # noqa: E731
        ok = (a.status == 0 and len(ev) == len(got) >= 1 and sign(sx) == sign(dx) and sign(sy) == sign(dy)
              and not any(e[4] & 1 for e in ev))
        out["moves"][name] = {"sent": [dx, dy], "pointer_shift": got, "ok": ok, "status": a.status}
    for name, (mask, wm_down, wm_up) in BUTTONS.items():
        hooks.mouse.clear()
        a = link.cmd("B", mask)
        wait_for(hooks.mouse, 1)
        b = link.cmd("b", mask)
        wait_for(hooks.mouse, 2)
        time.sleep(0.02)
        msgs = [e[1] for e in hooks.mouse]
        ok = a.status == 0 and b.status == 0 and msgs == [wm_down, wm_up] and not any(e[4] & 1 for e in hooks.mouse)
        out["buttons"][name] = {"messages": [hex(m) for m in msgs], "want": [hex(wm_down), hex(wm_up)], "ok": ok}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", default="keys_check")
    args = ap.parse_args()
    link = Link(args.port, args.baud)
    hooks = Hooks()
    res = {"port": args.port, "keys": [], "mouse": {}, "stuck": None}
    try:
        link.cmd("R")
        link.cmd("T", 0)
        hooks.swallow = True
        for name in CODES:
            res["keys"].append(check_key(link, hooks, name))
        res["mouse"] = check_mouse(link, hooks)
    finally:
        try:
            link.cmd("R")
        except Exception as e:  # noqa: BLE001
            print(f"release-all failed: {e}")
        hooks.keys.clear()
        hooks.mouse.clear()
        time.sleep(1.5)                                # a key left held repeats here (still swallowed)
        res["stuck"] = [{"vk": e[1], "scan": e[2], "flags": e[3]} for e in hooks.keys]
        res["stuck_mouse"] = len([e for e in hooks.mouse if e[1] != WM_MOUSEMOVE])
        hooks.close()
        link.close()
    bad = [k for k in res["keys"] if not k["ok"]]
    for k in res["keys"]:
        ev = " ".join(f"{'up' if e['up'] else 'dn'}:vk{e['vk']:02X}/sc{e['scan']:02X}/f{e['flags']:02X}"
                      for e in k["events"])
        print(f"{'ok ' if k['ok'] else 'BAD'} {k['name']:9s} want sc{k['want_scan']:02X}"
              f"{'e' if k['want_extended'] else ' '}  got {ev or 'nothing'}  status {k['status']}"
              f"  down {k['down_ms']} ms  up {k['up_ms']} ms")
    for kind in ("moves", "buttons"):
        for name, m in res["mouse"].get(kind, {}).items():
            print(f"{'ok ' if m['ok'] else 'BAD'} mouse {kind[:-1]} {name}: {json.dumps(m)}")
    dn = sorted(k["down_ms"] for k in res["keys"] if k["down_ms"] is not None)
    print(f"keys {len(res['keys']) - len(bad)} of {len(res['keys'])} right; BAD: {[k['name'] for k in bad]}")
    if dn:
        print(f"command -> key-down seen: min {dn[0]} median {dn[len(dn) // 2]} max {dn[-1]} ms")
    print(f"after release-all, 1.5 s: {len(res['stuck'])} key events, {res['stuck_mouse']} button events "
          f"(0 / 0 = nothing left held)")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.out}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return 1 if bad or res["stuck"] or res["stuck_mouse"] else 0


if __name__ == "__main__":
    sys.exit(main())
