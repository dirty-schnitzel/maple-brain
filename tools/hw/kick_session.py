"""PLAN-arduino-kick step 1: one session = one start of the client, one dose of the board's keys, a hands-off wait.

    .venv\\Scripts\\python tools\\hw\\kick_session.py start --arm A --character NAME [--hunt-spot TEXT --wait-spot TEXT]
    .venv\\Scripts\\python tools\\hw\\kick_session.py report

`start` (an elevated console, the client started and logged in, the character at its hunt spot):
  1. refuses unless the plugs are the arm's (the board = 046D:C52B with bMaxPacketSize0 64, the old dongle = the same
     ids with 32, the adapter = 0403:6001: usb_dump.py's hub walk) and the game window exists;
  2. writes the "before" files (pnp_before.txt, usb_dump.txt, hid_caps.txt; services, processes and the game folder
     are snapshotted for the "after" difference);
  3. starts the watcher, then the dose (the arm's command, from the hunt worktree, its console teed with the wall
     time of every line into console.txt);
  4. waits until a kick or the cap (15 minutes after the dose's last key), then 60 s more for the logs, and writes
     events.txt, pnp_after.txt, services.txt, processes.txt, game_files.txt (+ game_files\\ copies), session.json.
`report`: every session's row, the gate and the numbers of PLAN-arduino-kick step 1 -> step1\\report.md.

The watcher (`Watcher`) uses only the window list, as the bot's focus guard does: no handle on the game's process,
no screen grab while the game runs. Every 0.5 s: the top-level windows. The game window gone, or a new visible
window of the game's process = the kick: its time, the phase (`dose` / `wait`), the dialog's text (its child
controls, WM_GETTEXT), one full-screen PNG. It keeps listing new windows of any process for 10 s after.

The board's first key: the dose's first tick (ticks.jsonl `obs.t`, in the hunt's own clock) moved to the wall clock
by the console lines ("  3.72s ...": the smallest wall - t over them). Its last key: the console line "keys: N key
events sent" (the hunt has released every key by then). An arm is a named recipe (`ARMS`): its dose command and
the plugs it needs; later steps add arms here.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import re
import statistics
import struct
import subprocess
import sys
import threading
import time
from ctypes import wintypes as w
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAIN = ROOT if (ROOT / ".venv").exists() else ROOT.parents[2]       # a worktree's main folder holds .venv
HUNT_TREE = MAIN / ".claude" / "worktrees" / "kick-hunt"      # tmp-assassin-brain + Keen Eyes 6 ([no-merge])
OUT_ROOT = Path(r"F:\dev\maple-corpus\work\arduino-kick\step1")
GAME_DIR = Path(r"C:\Nexon\Library\maplestorycw")
GAME_TITLE = "MapleStory"
CAP_S = 60 * 60                 # the wait: a kick or 60 minutes after the dose's last key (the user, 2026-12-06,
                                # during the pilot: "increase to 1h wait"; the plan's 15 minutes before)
AFTER_S = 60                    # the logs are read up to the end + 60 s
WATCH_PERIOD = 0.5
WATCH_AFTER = 10.0              # new windows listed for 10 s after the kick
GAMEISH = re.compile(r"(?i)maple|nexon|crash|ngs|grap|dwarf|werfault")   # the game's and its guards' processes
PNP_CLASSES =("HIDClass", "Keyboard", "Mouse", "USB", "Ports")
EVENT_LOGS = ("Application", "System", "Microsoft-Windows-Kernel-PnP/Configuration",
              "Microsoft-Windows-Kernel-PnP/Device Management", "Microsoft-Windows-UserPnp/DeviceInstall")


@dataclass
class Arm:
    name: str
    what: str
    dose: list                  # the command after the python executable; {out} = the hunt's output folder
    plugs: dict                 # board / dongle / adapter / arduino -> the count present


ARMS = {
    # The pilot (20261206_152739) ran 120 s with the Sword's reach from tmp-assassin-brain. The user, after it: a 3-minute
    # hunt with Beginner's Garnier and Keen Eyes 6 (meowdb's 200 px + 100 = 5..300 px; branch kick-hunt).
    "A": Arm("A", "a 180 s hunt through the board (JenkinsJob profile, Beginner's Garnier, Keen Eyes 6), then the wait",
             ["-u", "-m", "neuro", "run", "{out}", "--seconds", "180", "--character", "JenkinsJob",
              "--weapon", "claw", "--attack-speed", "5", "--arduino", "COM8"],
             {"board": 1, "dongle": 0, "adapter": 1, "arduino": 0}),
}


# ---------------------------------------------------------------- plugs
def classify(devices: list) -> dict:
    """[(vid, pid, bMaxPacketSize0)] of the plugged USB devices -> counts of the board, the old dongle, the adapter
    and a stock Arduino (vendor 2341)."""
    n = {"board": 0, "dongle": 0, "adapter": 0, "arduino": 0}
    for vid, pid, mps in devices:
        if (vid, pid) == (0x046D, 0xC52B):
            n["board" if mps == 64 else "dongle"] += 1
        elif (vid, pid) == (0x0403, 0x6001):
            n["adapter"] += 1
        elif vid == 0x2341:
            n["arduino"] += 1
    return n


def check_plugs(counts: dict, arm: Arm) -> list:
    """What is wrong with the plug state for this arm (empty = right)."""
    names = {"board": "the board (046D:C52B, packet 64)", "dongle": "the old dongle (046D:C52B, packet 32)",
             "adapter": "the adapter (0403:6001)", "arduino": "a stock Arduino (2341:*)"}
    return [f"{names[k]}: {counts.get(k, 0)} plugged, the arm needs {v}"
            for k, v in arm.plugs.items() if counts.get(k, 0) != v]


def usb_devices() -> list:
    """[(vid, pid, bMaxPacketSize0)] of every plugged USB device, from the hubs (usb_dump.py's walk)."""
    import usb_dump as u
    out = []
    for path in u.hubs():
        h = u.k32.CreateFileW(path, 0x40000000, 0x3, None, 3, 0, None)
        if h in (None, w.HANDLE(-1).value):
            continue
        try:
            info = bytearray(76)
            if u.ioctl(h, u.IOCTL_NODE_INFO, info) < 0:
                continue
            for port in range(1, info[6] + 1):
                c = bytearray(35 + 30 * 11)
                struct.pack_into("<I", c, 0, port)
                if u.ioctl(h, u.IOCTL_CONN_INFO_EX, c) < 0 or not struct.unpack_from("<I", c, 31)[0]:
                    continue
                dev = bytes(c[4:22])
                out.append((struct.unpack_from("<H", dev, 8)[0], struct.unpack_from("<H", dev, 10)[0], dev[7]))
        finally:
            u.k32.CloseHandle(h)
    return out


# ---------------------------------------------------------------- windows and processes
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
user32.FindWindowW.argtypes = [w.LPCWSTR, w.LPCWSTR]
user32.FindWindowW.restype = w.HWND
user32.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, ctypes.POINTER(ctypes.c_size_t)]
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
    """A control's text: WM_GETTEXT (GetWindowText gives only a caption across processes). 200 ms at most."""
    n = ctypes.c_size_t()
    if not user32.SendMessageTimeoutW(h, 0x0E, 0, 0, 0x2, 200, ctypes.byref(n)) or not n.value:
        return ""
    b = ctypes.create_unicode_buffer(n.value + 1)
    got = ctypes.c_size_t()
    user32.SendMessageTimeoutW(h, 0x0D, n.value + 1, ctypes.addressof(b), 0x2, 200, ctypes.byref(got))
    return b.value


def dialog_texts(hwnd) -> list:
    """The window's caption and every child control's [class, text] that has a text."""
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


def screenshot(path: Path) -> bool:
    try:
        import mss
        import mss.tools
        with mss.mss() as m:
            shot = m.grab(m.monitors[0])
            mss.tools.to_png(shot.rgb, shot.size, output=str(path))
        return True
    except Exception as e:                                  # noqa: BLE001 - a missing PNG is said, not fatal
        print(f"kick.png not written: {e}")
        return False


# ---------------------------------------------------------------- the watcher
class Watcher:
    """Polls the window list (`poll`, every `period` s on its thread). `kick` is set once: the game window gone, or a
    new visible window of the game's process. `seen` lists every new visible top-level window of any process."""

    def __init__(self, hwnd, phase, *, enum=top_windows, alive=None, texts=dialog_texts, procs=processes,
                 shot=None, say=print, period=WATCH_PERIOD, after=WATCH_AFTER, clock=time.time):
        self.hwnd, self.phase, self.enum, self.texts, self.procs = hwnd, phase, enum, texts, procs
        self.alive = alive or (lambda h: bool(user32.IsWindow(h)))
        self.shot, self.say, self.period, self.after, self.clock = shot, say, period, after, clock
        wins = enum()
        self.pid = next((x.pid for x in wins if x.hwnd == hwnd), None)
        if self.pid is None:
            self.pid = pid_of(hwnd)
        self.known = {x.hwnd for x in wins if x.visible}
        self.kick: dict | None = None
        self.gone_at: float | None = None
        self.seen: list = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def poll(self) -> dict | None:
        now = self.clock()
        wins = self.enum()
        new = [x for x in wins if x.visible and x.hwnd not in self.known]
        names = self.procs() if new else {}
        dialogs = []
        for x in new:
            self.known.add(x.hwnd)
            exe = (names.get(x.pid) or ["?"])[0]
            if not (x.pid == self.pid or x.cls == "#32770" or GAMEISH.search(exe)):
                continue                # the user's own windows: the PC stays in use during the wait
            row = {"t": now, "wall": _iso(now), "phase": self.phase(), "pid": x.pid, "exe": exe,
                   "game": x.pid == self.pid, "class": x.cls, "title": x.title, "texts": self.texts(x.hwnd)}
            self.seen.append(row)
            if x.pid == self.pid:
                dialogs.append(row)
        gone = not self.alive(self.hwnd)
        if gone and self.gone_at is None:
            self.gone_at = now
        if self.kick is None and (gone or dialogs):
            self.kick = {"t": now, "wall": _iso(now), "phase": self.phase(),
                         "how": "dialog" if dialogs else "window gone", "dialogs": dialogs, "png": None}
            if self.shot:
                self.kick["png"] = self.shot()
            self.say(f"KICK seen at {self.kick['wall']} ({self.kick['how']}, phase {self.kick['phase']})"
                     + "".join(f"\n   {d['exe']} {d['class']} '{d['title']}': "
                               + " | ".join(t for _, t in d['texts'] if t) for d in dialogs))
        return self.kick

    def done(self) -> bool:
        """True once the kick is in and its 10 s of after-looks are over."""
        return self.kick is not None and self.clock() - self.kick["t"] >= self.after

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.poll()
            except Exception as e:                          # noqa: BLE001 - the watcher must outlive one bad look
                self.say(f"watcher: {type(e).__name__}: {e}")
            if self.done():
                return
            self._stop.wait(self.period)

    def start(self):
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(2)


def _iso(t: float | None) -> str | None:
    return None if t is None else datetime.fromtimestamp(t).isoformat(timespec="milliseconds")


# ---------------------------------------------------------------- the dose's console and hunt folder
REL = re.compile(r"^\s*(\d+\.\d+)s ")


def parse_dose(lines: list, ticks_first: list) -> dict:
    """`lines` = [(wall, text)] of the dose's console; `ticks_first` = the hunt's first ticks (dicts). The board's
    first and last key on the wall clock, the keys sent, the board's counters, a Lie Detector, the map."""
    offs = [t - float(m.group(1)) for t, s in lines if (m := REL.match(s))]
    off = min(offs) if offs else None
    out = {"keys_sent": None, "arduino": None, "lie_detector": False, "map": None, "stopped": None,
           "first_key": None, "last_key": None, "clock_offset_spread_s": None}
    if offs:
        out["clock_offset_spread_s"] = round(statistics.median(offs) - off, 3)
    for t, s in lines:
        body = REL.sub("", s).strip()
        if (m := re.match(r"keys: (\d+) key events sent", body)):
            out["keys_sent"], out["last_key"] = int(m.group(1)), t
        elif body.startswith("arduino ") and " commands, " in body:
            out["arduino"] = body
        elif "LIE DETECTOR" in body:
            out["lie_detector"] = True
        elif body.startswith("map ") and out["map"] is None:
            out["map"] = body[4:]
        elif body.startswith("stopped") or body.startswith("STOPPED"):
            out["stopped"] = body
    if off is not None and ticks_first:
        first = next((r for r in ticks_first if (r.get("timings") or {}).get("held")), ticks_first[0])
        t = (first.get("obs") or {}).get("t")
        if t is not None:
            out["first_key"] = off + float(t)
    return out


def hunt_folder(out: Path) -> Path | None:
    """Where `run OUT` wrote its hunt: OUT itself (log.txt, ticks.jsonl), or its newest sub-folder."""
    if (out / "ticks.jsonl").exists() or (out / "log.txt").exists():
        return out
    subs = sorted(p for p in out.glob("*") if p.is_dir() and (p / "log.txt").exists()) if out.exists() else []
    return subs[-1] if subs else None


def first_ticks(hunt: Path | None, n: int = 200) -> list:
    if hunt is None or not (hunt / "ticks.jsonl").exists():
        return []
    rows = []
    with open(hunt / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            rows.append(json.loads(line))
            if len(rows) >= n:
                break
    return rows


def outcome(kick: dict | None, dose: dict, interrupted: bool) -> tuple:
    """(outcome, why void)."""
    if interrupted:
        return "void", "the wait was interrupted (Ctrl+C)"
    if dose.get("lie_detector"):
        return "void", "a Lie Detector in the dose"
    if not dose.get("keys_sent"):
        return "void", "the dose sent no key"
    return ("kicked" if kick else "survived"), None


# ---------------------------------------------------------------- snapshots
def ps(cmd: str, timeout: float = 180) -> str:
    r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return r.stdout + (("\n[stderr]\n" + r.stderr) if r.stderr.strip() else "")


def pnp() -> str:
    return ps("Get-PnpDevice -PresentOnly -Class " + ",".join(PNP_CLASSES)
              + " | Sort-Object Class, InstanceId | Format-Table -AutoSize Status, Class, InstanceId, FriendlyName"
              + " | Out-String -Width 300")


def running_services() -> list:
    txt = ps("Get-CimInstance Win32_Service -Filter \"State='Running'\" | ForEach-Object { 'service ' + $_.Name };"
             "Get-CimInstance Win32_SystemDriver -Filter \"State='Running'\" | ForEach-Object { 'driver ' + $_.Name }")
    return sorted(s.strip() for s in txt.splitlines() if s.startswith(("service ", "driver ")))


def events(t0: float, t1: float) -> str:
    a, b = datetime.fromtimestamp(t0).isoformat(), datetime.fromtimestamp(t1).isoformat()
    parts = []
    for log in EVENT_LOGS:
        parts.append(f"=== {log}\n" + ps(
            f"Get-WinEvent -FilterHashtable @{{LogName='{log}'; StartTime=[datetime]'{a}'; EndTime=[datetime]'{b}'}}"
            " -ErrorAction SilentlyContinue | Sort-Object TimeCreated | ForEach-Object { $_.TimeCreated.ToString("
            "'yyyy-MM-dd HH:mm:ss.fff') + ' | ' + $_.LevelDisplayName + ' | ' + $_.ProviderName + ' | ' + $_.Id + "
            "' | ' + (($_.Message -replace '\\s+', ' ') -replace '^(.{0,600}).*$', '$1') }"))
    return "\n".join(parts)


def files_of(root: Path) -> dict:
    out = {}
    if root.exists():
        for p in root.rglob("*"):
            try:
                if p.is_file():
                    st = p.stat()
                    out[str(p)] = (st.st_size, st.st_mtime_ns)
            except OSError:
                pass
    return out


def is_text(p: Path) -> bool:
    try:
        head = p.read_bytes()[:4096]
    except OSError:
        return False
    if b"\0" in head:
        return head[:2] in (b"\xff\xfe", b"\xfe\xff")      # UTF-16 text has zeros
    try:
        head.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def game_files_diff(before: dict, after: dict, copy_to: Path) -> str:
    lines = []
    for path in sorted(set(before) | set(after)):
        b, a = before.get(path), after.get(path)
        if b == a:
            continue
        how = "new" if b is None else "deleted" if a is None else "changed"
        lines.append(f"{how:8} {path}  size {b and b[0]} -> {a and a[0]}")
        p = Path(path)
        if a is not None and a[0] < 1_000_000 and is_text(p):
            copy_to.mkdir(exist_ok=True)
            try:
                (copy_to / p.name).write_bytes(p.read_bytes())
                lines.append(f"         copied to game_files\\{p.name}")
            except OSError as e:
                lines.append(f"         not copied: {e}")
    return "\n".join(lines) or "(no file under the game's folder changed)"


# ---------------------------------------------------------------- one session
def sessions(root: Path = OUT_ROOT) -> list:
    out = []
    for p in sorted(root.glob("*/session.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return out


def previous(character: str, root: Path = OUT_ROOT) -> dict | None:
    mine = [s for s in sessions(root) if s.get("character") == character]
    return mine[-1] if mine else None


def extend(a) -> int:
    """Keep watching the last session (or `--session`) whose client is still open, to `--cap-min` minutes after
    its dose's last key (the user, 2026-12-06: the wait raised from 15 minutes to 1 hour during the pilot)."""
    rows = [s for s in sessions() if not a.session or s["session"] == a.session]
    if not rows:
        print("REFUSED: no such session")
        return 2
    S = rows[-1]
    out = OUT_ROOT / S["session"]
    hwnd = user32.FindWindowW(None, GAME_TITLE)
    problems = []
    if S.get("outcome") != "survived":
        problems.append(f"{S['session']} is {S.get('outcome')}: only a survived session is extended")
    if not hwnd:
        problems.append("no game window: the client was closed, the session cannot go on")
    if not S.get("last_key"):
        problems.append("the session has no last key")
    if problems:
        print("REFUSED:\n  " + "\n  ".join(problems))
        return 2
    last_key = datetime.fromisoformat(S["last_key"]).timestamp()
    cap = last_key + a.cap_min * 60
    t_from = time.time()
    proc0 = processes()
    con = open(out / "console.txt", "a", encoding="utf-8")

    def say(s: str):
        print(s, flush=True)
        con.write(f"{_iso(time.time())} | [kick_session extend] {s}\n")
        con.flush()

    phase = ["wait"]
    watcher = Watcher(hwnd, lambda: phase[0], shot=lambda: screenshot(out / "kick.png") and "kick.png",
                      say=say).start()
    say(f"extending {S['session']}: the wait goes on to {datetime.fromtimestamp(cap):%H:%M:%S} "
        f"({a.cap_min} min after the last key); leave the game alone, the PC is yours")
    interrupted = False
    try:
        next_note = time.time() + 60
        while watcher.kick is None and time.time() < cap:
            time.sleep(0.25)
            if time.time() >= next_note:
                say(f"    still in game, {(cap - time.time()) / 60:.1f} min to the cap")
                next_note += 60
    except KeyboardInterrupt:
        interrupted = True
    kick = watcher.kick
    t_end = kick["t"] if kick else time.time()
    phase[0] = "after"
    if kick:
        say(f">>> KICKED at {kick['wall']}: note your own time of it. Leave the error box as it is for 10 s.")
        while not watcher.done():
            time.sleep(0.25)
    else:
        say(">>> " + ("interrupted" if interrupted else "the cap: close the client by its own menu now."))
    watcher.stop()
    say(f"reading the logs up to the end + {AFTER_S} s ...")
    while time.time() < t_end + AFTER_S:
        time.sleep(0.5)
    t_start = datetime.fromisoformat(S["start"]).timestamp()
    first = datetime.fromisoformat(S["first_key"]).timestamp() if S.get("first_key") else None
    res = "void" if interrupted else ("kicked" if kick else "survived")
    S.setdefault("extended", []).append({"from": _iso(t_from), "old_cap_s": S["cap_s"], "cap_s": a.cap_min * 60})
    S.update({"cap_s": a.cap_min * 60, "end": _iso(t_end), "outcome": res,
              "void_why": "the wait was interrupted (Ctrl+C)" if interrupted else S.get("void_why"),
              "kicked": kick is not None, "phase": kick["phase"] if kick else None,
              "first_key_to_kick_s": round(kick["t"] - first, 2) if kick and first else None,
              "last_key_to_kick_s": round(kick["t"] - last_key, 2) if kick else None,
              "kick": kick, "window_gone_at": _iso(watcher.gone_at),
              "new_windows": S.get("new_windows", []) + watcher.seen})
    (out / "pnp_after.txt").write_text(pnp(), encoding="utf-8")
    (out / "events.txt").write_text(events(t_start, t_end + AFTER_S), encoding="utf-8")
    (out / "services_extended.txt").write_text("running at the end:\n  " + "\n  ".join(running_services()) + "\n",
                                               encoding="utf-8")
    proc1 = processes()
    (out / "processes_extended.txt").write_text("started during the extension:\n  " + "\n  ".join(sorted(
        f"{v[0]} (pid {k}, parent {v[1]} {(proc0.get(v[1]) or proc1.get(v[1]) or ['?'])[0]})"
        for k, v in proc1.items() if k not in proc0) or ["(none)"]) + "\n", encoding="utf-8")
    since = int(t_start * 1e9)
    changed = {p: v for p, v in files_of(GAME_DIR).items() if v[1] >= since}
    (out / "game_files.txt").write_text(
        "(extended session: every file under the game's folder written since the session's start)\n"
        + game_files_diff({}, changed, out / "game_files") + "\n", encoding="utf-8")
    (out / "session.json").write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding="utf-8")
    con.close()
    print(f"\n{row(S)}\nwritten: {out}")
    return 0


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def start(a) -> int:
    arm = ARMS[a.arm]
    problems = []
    if not is_admin():
        problems.append("this console is not elevated (the game runs elevated)")
    found = usb_devices()
    counts = classify(found)
    problems += check_plugs(counts, arm)
    hwnd = user32.FindWindowW(None, GAME_TITLE)
    if not hwnd:
        problems.append(f"no '{GAME_TITLE}' window: start the client and log in first")
    prev = previous(a.character)
    hunt_spot = a.hunt_spot or (prev or {}).get("hunt_spot")
    wait_spot = a.wait_spot or (prev or {}).get("wait_spot")
    if not hunt_spot or not wait_spot:
        problems.append(f"{a.character}'s first session: give --hunt-spot and --wait-spot")
    if problems:
        print("REFUSED:\n  " + "\n  ".join(problems))
        return 2

    t_start = time.time()
    out = OUT_ROOT / f"{datetime.fromtimestamp(t_start):%Y%m%d_%H%M%S}_{arm.name}_{a.character}"
    out.mkdir(parents=True)
    print(f"session {out}")
    S = {"arm": arm.name, "arm_what": arm.what, "character": a.character, "hunt_spot": hunt_spot,
         "wait_spot": wait_spot, "plugs": counts,
         "usb_devices": [f"{v:04X}:{p:04X} packet {m}" for v, p, m in found],
         "previous": None if prev is None else {"session": prev.get("session"), "outcome": prev.get("outcome")},
         "session": out.name, "start": _iso(t_start), "cap_s": CAP_S, "hunt_tree": str(HUNT_TREE),
         "dose_cmd": " ".join(arm.dose)}
    (out / "pnp_before.txt").write_text(pnp(), encoding="utf-8")
    for script, args, name in (("usb_dump.py", ["046d", "0403", "2341"], "usb_dump.txt"),
                               ("hid_caps.py", ["046d:c52b"], "hid_caps.txt")):
        subprocess.run([sys.executable, str(HERE / script), *args, "--out", str(out / name)],
                       capture_output=True, timeout=60)
    svc0, proc0, files0 = running_services(), processes(), files_of(GAME_DIR)

    phase = ["dose"]
    lines: list = []
    con = open(out / "console.txt", "w", encoding="utf-8")

    def say(s: str):
        t = time.time()
        print(s, flush=True)
        con.write(f"{_iso(t)} | [kick_session] {s}\n")
        con.flush()

    watcher = Watcher(hwnd, lambda: phase[0], shot=lambda: screenshot(out / "kick.png") and "kick.png",
                      say=say).start()
    hunt_out = out / "hunt"
    cmd = [sys.executable] + [s.replace("{out}", str(hunt_out)) for s in arm.dose]
    say(f"dose: {' '.join(cmd)}   (in {HUNT_TREE})")
    say(">>> click the game window now: the hunt starts when the game is in front")
    proc = subprocess.Popen(cmd, cwd=HUNT_TREE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", env={**__import__("os").environ,
                                                                     "PYTHONUNBUFFERED": "1"})
    interrupted = False
    try:
        for line in proc.stdout:
            t = time.time()
            line = line.rstrip("\n")
            lines.append((t, line))
            print(line, flush=True)
            con.write(f"{_iso(t)} | {line}\n")
            con.flush()
        proc.wait()
    except KeyboardInterrupt:
        interrupted = True
        proc.terminate()
    t_dose_end = time.time()
    hunt = hunt_folder(hunt_out)
    dose = parse_dose(lines, first_ticks(hunt))
    last_key = dose["last_key"] or t_dose_end
    cap = last_key + CAP_S
    phase[0] = "wait"
    if watcher.kick is None and not interrupted:
        say(f">>> the dose is over ({dose['keys_sent']} key events). Walk {a.character} to its wait spot "
            f"({wait_spot}) with your own keyboard, then click OUT of the game and leave it alone (not minimized); "
            "the PC is yours.")
        say(f"    waiting for a kick or the cap at {datetime.fromtimestamp(cap):%H:%M:%S}")
    try:
        next_note = time.time() + 60
        while watcher.kick is None and time.time() < cap and not interrupted:
            time.sleep(0.25)
            if time.time() >= next_note:
                say(f"    still in game, {(cap - time.time()) / 60:.1f} min to the cap")
                next_note += 60
    except KeyboardInterrupt:
        interrupted = True
    kick = watcher.kick
    t_end = kick["t"] if kick else time.time()
    phase[0] = "after"
    if kick:
        say(f">>> KICKED at {kick['wall']}: note your own time of it. Leave the error box as it is for 10 s.")
        while not watcher.done():
            time.sleep(0.25)
    else:
        say(">>> " + ("interrupted" if interrupted else "the cap: close the client by its own menu now."))
    watcher.stop()
    say(f"reading the logs up to the end + {AFTER_S} s ...")
    while time.time() < t_end + AFTER_S:
        time.sleep(0.5)

    res, why = outcome(kick, dose, interrupted)
    first = dose["first_key"]
    S.update({
        "map": dose["map"], "hunt_dir": str(hunt) if hunt else None, "dose_exit": proc.returncode,
        "keys_sent": dose["keys_sent"], "arduino": dose["arduino"], "dose_stopped": dose["stopped"],
        "lie_detector_in_dose": dose["lie_detector"], "clock_offset_spread_s": dose["clock_offset_spread_s"],
        "first_key": _iso(first), "last_key": _iso(dose["last_key"]), "dose_end": _iso(t_dose_end),
        "end": _iso(t_end), "outcome": res, "void_why": why, "kicked": kick is not None,
        "phase": kick["phase"] if kick else None,
        "first_key_to_kick_s": round(kick["t"] - first, 2) if kick and first else None,
        "last_key_to_kick_s": (round(kick["t"] - dose["last_key"], 2)
                               if kick and dose["last_key"] and kick["phase"] == "wait" else None),
        "kick": kick, "window_gone_at": _iso(watcher.gone_at), "new_windows": watcher.seen,
    })
    (out / "pnp_after.txt").write_text(pnp(), encoding="utf-8")
    (out / "events.txt").write_text(events(t_start, t_end + AFTER_S), encoding="utf-8")
    svc1 = running_services()
    (out / "services.txt").write_text(
        "started during the session:\n  " + "\n  ".join(sorted(set(svc1) - set(svc0)) or ["(none)"])
        + "\nstopped during the session:\n  " + "\n  ".join(sorted(set(svc0) - set(svc1)) or ["(none)"])
        + "\n\nrunning before:\n  " + "\n  ".join(svc0) + "\n\nrunning after:\n  " + "\n  ".join(svc1) + "\n",
        encoding="utf-8")
    proc1 = processes()
    new_p = sorted(f"{v[0]} (pid {k}, parent {v[1]} {(proc0.get(v[1]) or proc1.get(v[1]) or ['?'])[0]})"
                   for k, v in proc1.items() if k not in proc0)
    gone_p = sorted(f"{v[0]} (pid {k})" for k, v in proc0.items() if k not in proc1)
    (out / "processes.txt").write_text("started:\n  " + "\n  ".join(new_p or ["(none)"])
                                       + "\nended:\n  " + "\n  ".join(gone_p or ["(none)"]) + "\n", encoding="utf-8")
    (out / "game_files.txt").write_text(game_files_diff(files0, files_of(GAME_DIR), out / "game_files") + "\n",
                                        encoding="utf-8")
    (out / "session.json").write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding="utf-8")
    con.close()
    print(f"\n{row(S)}\nwritten: {out}")
    return 0


# ---------------------------------------------------------------- the report
def row(s: dict) -> str:
    return (f"{s['session']:34} {s['character']:12} {s['outcome']:8} phase {s.get('phase') or '-':5} "
            f"first->kick {_s(s.get('first_key_to_kick_s'))}  last->kick {_s(s.get('last_key_to_kick_s'))}  "
            f"keys {s.get('keys_sent')}" + (f"  void: {s['void_why']}" if s.get("void_why") else ""))


def _s(v) -> str:
    return "-" if v is None else f"{v:.1f} s"


def spread(vals: list) -> str:
    if not vals:
        return "n 0"
    return (f"n {len(vals)}, min {min(vals):.1f}, median {statistics.median(vals):.1f}, max {max(vals):.1f} s; "
            "each: " + ", ".join(f"{v:.1f}" for v in vals))


def gate(n_kicked: int, n_valid: int) -> str:
    if n_valid < 6:
        return f"OPEN: {n_valid} of 6 sessions run"
    if n_kicked >= 4:
        return "MET (4 or more of 6 kicked)"
    if n_kicked <= 1:
        return "MISSED: kicked in 1 or none of 6 - the plan stops (stop rule)"
    return "MISSED: kicked in 2 or 3 of 6 - stop; the user decides on a second block of 6"


def report(rows: list) -> str:
    valid = [s for s in rows if s.get("outcome") in ("kicked", "survived")]
    kicked = [s for s in valid if s["outcome"] == "kicked"]
    out = ["# PLAN-arduino-kick step 1: the sessions", "",
           f"Sessions: {len(rows)} ({len(valid)} counted, {len(rows) - len(valid)} void). "
           f"**Kicked before the cap: {len(kicked)} of {len(valid)}.** Gate: {gate(len(kicked), len(valid))}.", "",
           "```"] + [row(s) for s in rows] + ["```", "",
           f"- first key -> kick: {spread([s['first_key_to_kick_s'] for s in kicked if s.get('first_key_to_kick_s') is not None])}",
           f"- last key -> kick (kicks in the wait): {spread([s['last_key_to_kick_s'] for s in kicked if s.get('last_key_to_kick_s') is not None])}",
           "- phases: " + (", ".join(f"{p} {sum(1 for s in kicked if s.get('phase') == p)}"
                                     for p in ("dose", "wait")) if kicked else "-"), "", "Per character:"]
    for c in sorted({s["character"] for s in rows}):
        mine = [s for s in valid if s["character"] == c]
        out.append(f"- {c}: kicked {sum(s['outcome'] == 'kicked' for s in mine)} of {len(mine)}"
                   f" (void {sum(1 for s in rows if s['character'] == c and s['outcome'] == 'void')})")
    texts = {" | ".join(t for _, t in d["texts"] if t) for s in kicked for d in (s.get("kick") or {}).get("dialogs", [])}
    texts |= {" | ".join(t for _, t in r["texts"] if t) for s in kicked for r in s.get("new_windows", [])
              if r.get("game") or r.get("class") == "#32770"}
    out += ["", "Dialog texts at the kicks:"] + [f"- `{t}`" for t in sorted(texts) if t] + ([] if texts else ["- (none read)"])
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--arm", default="A", choices=sorted(ARMS))
    s.add_argument("--character", required=True)
    s.add_argument("--hunt-spot", default=None, help="where the dose hunts (asked at a character's first session)")
    s.add_argument("--wait-spot", default=None, help="where the character stands for the wait")
    e = sub.add_parser("extend", help="keep watching a survived session whose client is still open")
    e.add_argument("--session", default=None, help="the session folder's name (default: the last one)")
    e.add_argument("--cap-min", type=float, default=CAP_S / 60)
    sub.add_parser("report")
    a = ap.parse_args()
    if a.cmd == "start":
        return start(a)
    if a.cmd == "extend":
        return extend(a)
    text = report(sessions())
    print(text)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "report.md").write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
