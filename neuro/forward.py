"""The user's own keys through the Arduino Leonardo (`serve --arduino PORT --forward-keys`).

Every key the user presses on their keyboard is swallowed by a low-level keyboard hook and typed again by the
board (leonardo.py), so the game gets the user's play from the same USB device as the bot's. The mouse is left
alone. Measured first (2026-12-06, tools/hw/swallow_test.py, rawsrc_probe.py): the game does not see a key the
hook swallowed; and the hook cannot learn which keyboard a key came from - its Raw Input message, which names
the device, reaches our queue only after the hook was called. So the board's own keys are recognised by what
the board was told to do.

THE RULE, for one key event the hook sees (`Forwarder.event`; True = swallow it):
  - flagged injected, a key not in `KEYS`, or the link to the board is gone      -> let it through, untouched
    (gone = a write failed, or the board answered nothing for `Leonardo.answer_s`: a silent board never
    leaves the user's keyboard dead for longer than that)
  - the board was just told to make exactly this event (`echo`, 0.3 s; the first of its direction in that
    key's queue - the older ones are dropped; one the firmware refused is taken back, and a dead-man
    forgets them all and what the user held)                                    -> the board's: through
  - a key-down:
      the board was told to let go of this key and its key-up has not come back yet: the board's last
        auto-repeat, made by Windows in the ~5 ms the key-up needs to arrive     -> through
        (taken for a press of the user's it was typed again and stayed down: the stuck "right" of 2026-12-06)
      the user holds this key (`phys`): auto-repeat. Windows repeats a held key per keyboard, so the user's
        keyboard and the board both repeat, a few ms apart, in pairs: the first of a pair is swallowed, the
        second let through (one repeat reaches the game per pair; which keyboard made it cannot be told)
      the board holds it for the bot: the board's auto-repeat                    -> through
      else: the user pressed it                                                  -> swallow, the board types it
  - a key-up:
      the user holds this key: the user let go                                   -> swallow, the board lets go
      else (the board's dead-man, the bot's release)                             -> through

The rule is decided under the board's own lock (`Leonardo.keys`): who holds a key and what the board was told
change in one step, as the hook sees it.

Limits: a key the user presses while the bot holds the same key (or in the ~5 ms after it let go, or after the
user's own key-up) goes to the game from the user's keyboard;
Pause and Print Screen are not forwarded (they go through as they are); the board holds six keys at once.
If this process dies the hook dies with it and the keyboard is normal again; the board's dead-man lets go.
"""
from __future__ import annotations

import ctypes
import threading
import time
from collections import deque

from .keyboard import EXTENDED, SCAN
from .leonardo import CODES

# (scan code, extended flag) as a low-level hook reports it -> the key's HID usage (keyboard page)
USAGE = {(0x01, False): 0x29, (0x0C, False): 0x2D, (0x0D, False): 0x2E, (0x0E, False): 0x2A, (0x0F, False): 0x2B,
         (0x1A, False): 0x2F, (0x1B, False): 0x30, (0x1C, False): 0x28, (0x1D, False): 0xE0, (0x27, False): 0x33,
         (0x28, False): 0x34, (0x29, False): 0x35, (0x2A, False): 0xE1, (0x2B, False): 0x31, (0x33, False): 0x36,
         (0x34, False): 0x37, (0x35, False): 0x38, (0x36, False): 0xE5, (0x36, True): 0xE5, (0x37, False): 0x55,
         (0x38, False): 0xE2, (0x39, False): 0x2C, (0x3A, False): 0x39, (0x45, True): 0x53, (0x46, False): 0x47,
         (0x47, False): 0x5F, (0x48, False): 0x60, (0x49, False): 0x61, (0x4A, False): 0x56, (0x4B, False): 0x5C,
         (0x4C, False): 0x5D, (0x4D, False): 0x5E, (0x4E, False): 0x57, (0x4F, False): 0x59, (0x50, False): 0x5A,
         (0x51, False): 0x5B, (0x52, False): 0x62, (0x53, False): 0x63, (0x56, False): 0x64, (0x57, False): 0x44,
         (0x58, False): 0x45,
         (0x1C, True): 0x58, (0x1D, True): 0xE4, (0x35, True): 0x54, (0x38, True): 0xE6, (0x47, True): 0x4A,
         (0x48, True): 0x52, (0x49, True): 0x4B, (0x4B, True): 0x50, (0x4D, True): 0x4F, (0x4F, True): 0x4D,
         (0x50, True): 0x51, (0x51, True): 0x4E, (0x52, True): 0x49, (0x53, True): 0x4C, (0x5B, True): 0xE3,
         (0x5C, True): 0xE7, (0x5D, True): 0x65}
USAGE.update({(0x02 + i, False): 0x1E + i for i in range(10)})                    # 1 .. 9, 0
USAGE.update({(0x3B + i, False): 0x3A + i for i in range(10)})                    # F1 .. F10
for _row, _start in (("qwertyuiop", 0x10), ("asdfghjkl", 0x1E), ("zxcvbnm", 0x2C)):
    for _i, _c in enumerate(_row):
        USAGE[(_start + _i, False)] = 0x04 + ord(_c) - ord("a")


def code_of(usage: int) -> int:
    """A HID usage as the firmware's key code (leonardo_hid.ino `usageOf`): a modifier 0x80.., else usage + 136."""
    return 0x80 + usage - 0xE0 if usage >= 0xE0 else usage + 136


# (scan, extended) -> the firmware's key code. A key the bot knows by name keeps the bot's code, so the bot and
# the user never hold one key under two codes.
KEYS = {k: code_of(u) for k, u in USAGE.items()}
KEYS.update({(SCAN[n], False): c for n, c in CODES.items() if n in SCAN})
KEYS.update({(EXTENDED[n], True): c for n, c in CODES.items() if n in EXTENDED})
BACK: dict = {}                                    # the firmware's key code -> the (scan, extended) it comes back as
for _k, _c in KEYS.items():
    BACK.setdefault(_c, []).append(_k)


class Forwarder:
    """The rule above, without Windows: `event` for each key the hook sees, `sent` for each key event the board
    is told to make (it sets itself as the sender's `on_key`)."""

    def __init__(self, sender, clock=time.perf_counter, echo_s: float = 0.3, pair_s: float = 0.02):
        self.sender, self.clock, self.echo_s, self.pair_s = sender, clock, echo_s, pair_s
        self.lock = getattr(sender, "keys", None) or threading.RLock()     # one lock with the board's owners
        self.phys: dict = {}                       # (scan, ext) the user holds -> its key code
        self.echo: dict = {}                       # key code -> deque of (up, when) the board was told to make
        self.rep: dict = {}                        # (scan, ext) -> when the first repeat of a pair was swallowed
        self.n = {"forwarded": 0, "echo": 0, "repeat_swallowed": 0, "repeat_through": 0, "board": 0, "other": 0,
                  "echo_expired": 0, "late_repeat": 0, "echo_skipped": 0, "refused": 0, "deadman": 0}
        sender.on_key = self.sent
        sender.on_drop = self.dropped
        sender.on_reset = self.reset

    def sent(self, code: int, up: bool) -> None:
        with self.lock:
            self.echo.setdefault(code, deque()).append((up, self.clock()))

    def dropped(self, code: int, up: bool) -> None:
        """The firmware refused this key event (a seventh key, its queue full): it will not come back. Its echo
        is taken back - the last one of that direction, the refusal comes within milliseconds."""
        with self.lock:
            q = self.echo.get(code)
            for i in range(len(q or ()) - 1, -1, -1):
                if q[i][0] == up:
                    del q[i]
                    break
            self.n["refused"] += 1

    def reset(self) -> None:
        """The firmware's dead-man let go of every key: no echo is owed, and the user holds nothing on the board.
        (A key the user still holds comes back as a new press at its next auto-repeat.)"""
        with self.lock:
            self.echo.clear()
            self.phys.clear()
            self.rep.clear()
            self.n["deadman"] += 1

    def _is_echo(self, code: int, up: bool, now: float) -> bool:
        """The first echo of this direction in the key's queue; the ones before it were never made by the board
        (they would have come first) and are dropped."""
        q = self.echo.get(code)
        while q and now - q[0][1] > self.echo_s:
            q.popleft()
            self.n["echo_expired"] += 1
        for i, (u, _) in enumerate(q or ()):
            if u == up:
                for _ in range(i + 1):
                    q.popleft()
                self.n["echo_skipped"] += i
                return True
        return False

    def event(self, scan: int, extended: bool, up: bool, injected: bool = False) -> bool:
        key = (scan, extended)
        code = KEYS.get(key)
        with self.lock:
            if not self.sender.ok:
                self.phys.clear()                  # fail open: the keyboard is the user's again
                return False
            if injected or code is None:
                self.n["other"] += 1
                return False
            now = self.clock()
            if self._is_echo(code, up, now):
                self.n["echo"] += 1
                return False
            if up:
                if key not in self.phys:
                    self.n["board"] += 1
                    return False
                del self.phys[key]
                self.rep.pop(key, None)
                self.n["forwarded"] += 1
                self.sender.send_code(code, True)
                return True
            q = self.echo.get(code)
            if q and q[0][0]:                      # its key-up is on the way: the board's last auto-repeat
                self.n["late_repeat"] += 1
                return False
            if key in self.phys:                   # auto-repeat, of the user's keyboard or of the board
                if code in self.sender.held() and now - self.rep.get(key, -1e9) <= self.pair_s:
                    del self.rep[key]
                    self.n["repeat_through"] += 1
                    return False
                self.rep[key] = now
                self.n["repeat_swallowed"] += 1
                return True
            if code in self.sender.held():         # the bot holds it: the board's auto-repeat
                self.n["board"] += 1
                return False
            self.phys[key] = code
            self.n["forwarded"] += 1
            self.sender.send_code(code, False)
            return True

    def stop(self) -> None:
        """Every key the user still holds goes up on the board."""
        with self.lock:
            for code in list(self.phys.values()):
                self.sender.send_code(code, True)
            self.phys.clear()

    def stats(self) -> str:
        n = self.n
        return (f"forwarded keys: {n['forwarded']} key events typed by the board, {n['echo']} came back, "
                f"{n['echo_expired']} did not; auto-repeats {n['repeat_through']} through / "
                f"{n['repeat_swallowed']} swallowed; {n['board']} of the board's own, {n['late_repeat']} repeats "
                f"after a release, {n['other']} not forwarded; {n['refused']} refused by the board, "
                f"{n['echo_skipped']} echoes skipped, dead-man {n['deadman']}")


# ---------------------------------------------------------------------------------------------------- Windows
WH_KEYBOARD_LL, WM_QUIT = 13, 0x12
LLKHF_EXTENDED, LLKHF_INJECTED, LLKHF_UP = 0x01, 0x10, 0x80


class _KBD(ctypes.Structure):
    _fields_ = [("vk", ctypes.c_uint32), ("scan", ctypes.c_uint32), ("flags", ctypes.c_uint32),
                ("time", ctypes.c_uint32), ("extra", ctypes.c_size_t)]


class KeyHook:
    """The low-level keyboard hook on a thread of its own: each key event -> `forwarder.event`, swallowed or not.
    `lag_max` (ms) = the longest a key waited for this thread (the GIL is shared with the bot). `rehook()` puts
    this hook in front of hooks installed since (the recorder's key log must see only what the game gets)."""

    def __init__(self, forwarder: Forwarder, say=print):
        self.fwd, self.say = forwarder, say
        self.lag_max, self.error = 0, ""
        self.log = None                            # a list: (when, vk, scan, flags, swallowed) per event (bench)
        self._ready = threading.Event()
        self._tid = 0
        self._thread = None
        self._again = False

    def start(self) -> "KeyHook":
        self._thread = threading.Thread(target=self._run, name="keyhook", daemon=True)
        self._thread.start()
        self._ready.wait(2.0)
        return self

    def _run(self) -> None:
        from ctypes import wintypes as w
        u = ctypes.WinDLL("user32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        lresult = ctypes.c_ssize_t
        hookproc = ctypes.WINFUNCTYPE(lresult, ctypes.c_int, w.WPARAM, w.LPARAM)
        u.SetWindowsHookExW.restype = w.HHOOK
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, hookproc, w.HINSTANCE, w.DWORD]
        u.CallNextHookEx.restype = lresult
        u.CallNextHookEx.argtypes = [w.HHOOK, ctypes.c_int, w.WPARAM, w.LPARAM]
        u.UnhookWindowsHookEx.argtypes = [w.HHOOK]
        u.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
        k32.GetModuleHandleW.restype = w.HMODULE
        k32.GetModuleHandleW.argtypes = [w.LPCWSTR]

        def proc(code, wparam, lparam):
            if code == 0:
                try:
                    k = ctypes.cast(lparam, ctypes.POINTER(_KBD)).contents
                    lag = (k32.GetTickCount() - k.time) & 0xFFFFFFFF
                    if lag < 60000:
                        self.lag_max = max(self.lag_max, lag)
                    swallow = self.fwd.event(k.scan, bool(k.flags & LLKHF_EXTENDED), bool(k.flags & LLKHF_UP),
                                             bool(k.flags & LLKHF_INJECTED))
                    if self.log is not None:
                        self.log.append((time.perf_counter(), k.vk, k.scan, k.flags, swallow))
                    if swallow:
                        return 1
                except Exception as e:             # noqa: BLE001 - never break the user's keyboard: fail open
                    self.error = repr(e)
            return u.CallNextHookEx(None, code, wparam, lparam)

        self._proc = hookproc(proc)                # keep a reference: the hook calls into it
        self._tid = k32.GetCurrentThreadId()
        msg = w.MSG()
        while True:
            hook = u.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, k32.GetModuleHandleW(None), 0)
            if not hook:
                self.error = f"SetWindowsHookEx failed ({ctypes.get_last_error()})"
                self._ready.set()
                return
            self._ready.set()
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
            u.UnhookWindowsHookEx(hook)
            if not self._again:
                return
            self._again = False

    def _quit_loop(self) -> None:
        if self._tid:
            ctypes.WinDLL("user32").PostThreadMessageW(self._tid, WM_QUIT, 0, 0)

    def rehook(self) -> None:
        """Take the hook off and put it on again: the last hook installed is the first one called."""
        if self._thread is not None and self._thread.is_alive():
            self._ready.clear()
            self._again = True
            self._quit_loop()
            self._ready.wait(2.0)

    def stop(self) -> None:
        self._again = False
        self._quit_loop()
        if self._thread is not None:
            self._thread.join(2.0)
        self.fwd.stop()
