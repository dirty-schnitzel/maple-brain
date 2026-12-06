"""A kick: the client closes with an error box ("you got kicked"). Watched, recorded, kept in one bank.

`watch(hwnd, ...)` starts a `KickWatch` on the game window (run / serve start one at their setup): every 0.5 s it
reads the list of top-level windows - the same Windows call the focus guard makes; it opens no handle on the
game's process and grabs no screen while the game runs. The game window gone, or a new visible window of the game's
process (its error box) = the kick: the time, the phase the bot was in, the text of the box (its caption and every
child control's, WM_GETTEXT) and one full-screen picture taken at that moment. For 10 s after it, new windows of
the game, any dialog box (#32770) and the game's own helper programs (`GAMEISH`: the crash reporter, the guard
service) are listed too - never the user's own windows (the PC may be in use meanwhile).

`record(watch, context)` writes the kick into the kick bank, `<corpus>/kicks/` (config.corpus_root()): a folder per
kick (`kick.json`, `kick.png`) and one line per kick in `kicks.jsonl`, with the context the bot knows - the
command line, the key path (SendInput or the board, --forward-keys) and the last key's time, the phase, the hunt,
the character, the map, the console file. `tools/hw/kicks.py` lists the bank and groups the kicks by the box's text.

PLAN-arduino-kick: the user was kicked minutes after the board's keys in `serve --arduino` and never with
SendInput; serve's console was not saved, so no kick was on record (the plan's survey, 2026-12-06). serve now tees
its console into a file (`Tee`) and records every kick by itself (the user, 2026-12-06: "logging and analyzing kick
messages should be part of the main project").
"""
from __future__ import annotations

import ctypes
import json
import re
import threading
import time
from ctypes import wintypes as w
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

PERIOD_S = 0.5                  # a look at the window list
AFTER_S = 10.0                  # new windows are still listed this long after the kick
GAMEISH = re.compile(r"(?i)maple|nexon|crash|ngs|grap|dwarf|werfault")   # the game's and its guards' programs

user32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
ENUM = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
user32.EnumWindows.argtypes = [ENUM, w.LPARAM]
user32.EnumChildWindows.argtypes = [w.HWND, ENUM, w.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
user32.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.IsWindowVisible.argtypes = [w.HWND]
user32.IsWindow.argtypes = [w.HWND]
user32.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT,
                                       ctypes.POINTER(ctypes.c_size_t)]
user32.SendMessageTimeoutW.restype = w.LPARAM


@dataclass(frozen=True)
class Win:
    hwnd: int
    pid: int
    cls: str
    title: str
    visible: bool


def _cls(h) -> str:
    b = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(h, b, 256)
    return b.value


def _title(h) -> str:
    b = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(h, b, 512)
    return b.value


def is_window(hwnd) -> bool:
    return bool(hwnd) and bool(user32.IsWindow(hwnd))


def pid_of(hwnd) -> int:
    pid = w.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def top_windows() -> list:
    out = []

    def cb(h, _):
        out.append(Win(h or 0, pid_of(h), _cls(h), _title(h), bool(user32.IsWindowVisible(h))))
        return True
    user32.EnumWindows(ENUM(cb), 0)
    return out


def window_text(h) -> str:
    """A control's text: WM_GETTEXT, 200 ms at most (GetWindowText gives only a caption across processes; the
    game runs elevated, so this needs an elevated bot - CLAUDE.md asks for one anyway)."""
    n = ctypes.c_size_t()
    if not user32.SendMessageTimeoutW(h, 0x0E, 0, 0, 0x2, 200, ctypes.byref(n)) or not n.value:
        return ""
    b = ctypes.create_unicode_buffer(n.value + 1)
    got = ctypes.c_size_t()
    user32.SendMessageTimeoutW(h, 0x0D, n.value + 1, ctypes.addressof(b), 0x2, 200, ctypes.byref(got))
    return b.value


def dialog_texts(hwnd) -> list:
    """[[class, text]]: the window's caption, then every child control that has a text."""
    out = [["caption", _title(hwnd)]]

    def cb(h, _):
        t = window_text(h)
        if t.strip():
            out.append([_cls(h), t])
        return True
    user32.EnumChildWindows(hwnd, ENUM(cb), 0)
    return out


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", w.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


k32.CreateToolhelp32Snapshot.restype = w.HANDLE
k32.Process32FirstW.argtypes = k32.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.CloseHandle.argtypes = [w.HANDLE]


def processes() -> dict:
    """pid -> [exe name, parent pid], from a system snapshot (no handle on any process)."""
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    out = {}
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        out[e.th32ProcessID] = [e.szExeFile, e.th32ParentProcessID]
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return out


def screenshot() -> bytes | None:
    """The whole desktop as PNG bytes (taken at the kick, when the game is closing or gone)."""
    try:
        import mss
        import mss.tools
        with mss.mss() as m:
            shot = m.grab(m.monitors[0])
            return mss.tools.to_png(shot.rgb, shot.size)
    except Exception:                                       # noqa: BLE001 - a missing picture is said in kick.json
        return None


def iso(t: float | None) -> str | None:
    return None if t is None else datetime.fromtimestamp(t).isoformat(timespec="milliseconds")


class KickWatch:
    """Polls the window list (`poll`, every `period` s on its thread). `kick` is set once: the game window gone, or a
    new visible window of the game's process. `seen`: the new windows of the game, dialog boxes and the game's helper
    programs. `phase()` names what the bot was doing (serve: "hunt #3", "idle after hunt #3")."""

    def __init__(self, hwnd, phase=lambda: "", *, enum=top_windows, alive=is_window, texts=dialog_texts,
                 procs=processes, shot=screenshot, say=print, period=PERIOD_S, after=AFTER_S, clock=time.time):
        self.hwnd, self.phase, self.enum, self.alive, self.texts = hwnd, phase, enum, alive, texts
        self.procs, self.shot, self.say, self.period, self.after, self.clock = procs, shot, say, period, after, clock
        wins = enum()
        self.pid = next((x.pid for x in wins if x.hwnd == hwnd), None)
        if self.pid is None:
            self.pid = pid_of(hwnd)
        self.known = {x.hwnd for x in wins if x.visible}
        self.kick: dict | None = None
        self.png: bytes | None = None
        self.gone_at: float | None = None
        self.seen: list = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def poll(self) -> dict | None:
        now = self.clock()
        new = [x for x in self.enum() if x.visible and x.hwnd not in self.known]
        names = self.procs() if new else {}
        dialogs = []
        for x in new:
            self.known.add(x.hwnd)
            exe = (names.get(x.pid) or ["?"])[0]
            if not (x.pid == self.pid or x.cls == "#32770" or GAMEISH.search(exe)):
                continue                                    # the user's own windows
            row = {"t": now, "wall": iso(now), "phase": self.phase(), "pid": x.pid, "exe": exe,
                   "game": x.pid == self.pid, "class": x.cls, "title": x.title, "texts": self.texts(x.hwnd)}
            self.seen.append(row)
            if x.pid == self.pid:
                dialogs.append(row)
        gone = not self.alive(self.hwnd)
        if gone and self.gone_at is None:
            self.gone_at = now
        if self.kick is None and (gone or dialogs):
            self.kick = {"t": now, "wall": iso(now), "phase": self.phase(),
                         "how": "dialog" if dialogs else "window gone", "dialogs": dialogs}
            self.png = self.shot() if self.shot else None
            self.say(f"KICK seen ({self.kick['how']}, {self.kick['phase'] or 'no phase'}): " + text(self.kick))
        return self.kick

    def done(self) -> bool:
        """The kick is in and its 10 s of after-looks are over."""
        return self.kick is not None and self.clock() - self.kick["t"] >= self.after

    def wait_done(self, sleep=time.sleep) -> None:
        while self.kick is not None and not self.done() and self._thread is not None and self._thread.is_alive():
            sleep(0.1)

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.poll()
            except Exception as e:                          # noqa: BLE001 - the watch must outlive one bad look
                self.say(f"kick watch: {type(e).__name__}: {e}")
            if self.done():
                return
            self._stop.wait(self.period)

    def start(self) -> "KickWatch":
        self._thread = threading.Thread(target=self._loop, name="kick-watch", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(2)


def text(kick: dict | None, seen: list = ()) -> str:
    """The error boxes' words, one line: the kick's dialogs, then any other box seen after it."""
    if not kick:
        return ""
    rows = list(kick.get("dialogs") or []) + [r for r in seen if r not in (kick.get("dialogs") or [])]
    parts = [" / ".join(t for _, t in r.get("texts", []) if t and t.strip()) for r in rows]
    return " || ".join(p for p in parts if p) or "(no box: the window went away)"


def watch(hwnd, phase=lambda: "", say=print) -> KickWatch | None:
    """A started watch on the game window; None when `hwnd` is not a window (tests' stand-in handles)."""
    if not is_window(hwnd):
        return None
    return KickWatch(hwnd, phase, say=say).start()


def kicks_root() -> Path:
    from ..config import corpus_root
    return corpus_root() / "kicks"


def record(kw: KickWatch, context: dict, root: Path | None = None) -> Path:
    """The kick into the bank: `<root>/<date_time>/kick.json` + `kick.png`, a line in `<root>/kicks.jsonl`."""
    root = Path(root) if root is not None else kicks_root()
    k = kw.kick
    out = root / f"{datetime.fromtimestamp(k['t']):%Y%m%d_%H%M%S}"
    n = 1
    while out.exists():
        n += 1
        out = root / f"{datetime.fromtimestamp(k['t']):%Y%m%d_%H%M%S}_{n}"
    out.mkdir(parents=True)
    last = (context.get("keys") or {}).get("last_key")
    entry = {"kick": k["wall"], "how": k["how"], "phase": k["phase"], "text": text(k, kw.seen),
             "window_gone": iso(kw.gone_at),
             "last_key": iso(last), "s_since_last_key": round(k["t"] - last, 2) if last else None,
             **{key: v for key, v in context.items() if key != "keys"}, "keys": context.get("keys"),
             "folder": str(out)}
    if kw.png:
        (out / "kick.png").write_bytes(kw.png)
    (out / "kick.json").write_text(json.dumps({**entry, "dialogs": k["dialogs"], "seen": kw.seen}, indent=1,
                                              ensure_ascii=False), encoding="utf-8")
    with open(root / "kicks.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return out


class Tee:
    """A text stream that also writes every line into a file (serve's console -> serve_<date_time>.txt)."""

    def __init__(self, stream, path: Path):
        self.stream, self.path = stream, Path(path)
        self.file = open(self.path, "a", encoding="utf-8")
        self.lock = threading.Lock()

    def write(self, s: str) -> int:
        n = self.stream.write(s)
        with self.lock:
            try:
                self.file.write(s)
                self.file.flush()
            except ValueError:                              # closed: the console still gets it
                pass
        return n

    def flush(self) -> None:
        self.stream.flush()

    def close(self) -> None:
        with self.lock:
            self.file.close()

    def __getattr__(self, name):                            # encoding, isatty, ... of the real console
        return getattr(self.stream, name)
