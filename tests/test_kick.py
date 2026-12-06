"""neuro/runtime/kick.py: the kick watch (on fakes and on a real stand-in window that vanishes or opens a message
box), the kick bank, serve's console file, and run / serve ending on a kick. No game, no board."""
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

import neuro.keyboard as keyboard
import neuro.runtime.kick as kick
import neuro.runtime.runner as runner
from neuro.config import Config

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "hw"))
from test_runner import START, STOP, _quit_at, _run, _serve, hunting  # noqa: E402,F401  (hunting: a fixture)


# ---------------------------------------------------------------- the watch on fakes
def _watch(wins, alive, clock, phase=("dose",), procs=None):
    return kick.KickWatch(1, lambda: phase[0], enum=lambda: list(wins), alive=lambda h: alive[h],
                          texts=lambda h: [["caption", "box"], ["Static", f"text of {h}"]],
                          procs=lambda: procs or {}, shot=lambda: b"png", say=lambda s: None,
                          clock=lambda: clock[0])


def test_the_kick_is_set_once_and_later_boxes_are_listed():
    wins = [kick.Win(1, 100, "MapleStoryClass", "MapleStory", True), kick.Win(2, 200, "Chrome", "x", True)]
    alive, clock, phase = {1: True}, [0.0], ["hunt #1"]
    wt = _watch(wins, alive, clock, phase)
    assert wt.poll() is None
    phase[0], clock[0] = "idle after hunt #1", 5.0
    wins.append(kick.Win(3, 100, "#32770", "MapleStory", True))
    k = wt.poll()
    assert k["how"] == "dialog" and k["phase"] == "idle after hunt #1" and wt.png == b"png"
    assert k["dialogs"][0]["texts"][1] == ["Static", "text of 3"]
    alive[1], clock[0] = False, 6.0
    wins.append(kick.Win(4, 300, "#32770", "Crash", True))
    wins.append(kick.Win(5, 400, "Chrome_WidgetWin_1", "the user's own tab", True))   # the PC in use: not listed
    assert wt.poll()["t"] == 5.0 and wt.gone_at == 6.0 and len(wt.seen) == 2
    assert kick.text(k, wt.seen) == "box / text of 3 || box / text of 4"
    assert not wt.done()
    clock[0] = 15.0
    assert wt.done()


def test_a_window_of_another_program_is_no_kick_and_is_not_listed():
    wins = [kick.Win(1, 100, "MapleStoryClass", "MapleStory", True)]
    wt = _watch(wins, {1: True}, [0.0], procs={400: ["chrome.exe", 1]})
    wins.append(kick.Win(5, 400, "Chrome_WidgetWin_1", "the user's own tab", True))
    assert wt.poll() is None and wt.seen == []


def test_the_window_gone_is_a_kick_without_a_box():
    wt = _watch([kick.Win(1, 100, "MapleStoryClass", "MapleStory", True)], {1: False}, [3.0])
    k = wt.poll()
    assert k["how"] == "window gone" and wt.gone_at == 3.0
    assert kick.text(k) == "(no box: the window went away)"


def test_watch_needs_a_real_window():
    assert kick.watch(1) is None                    # the tests' stand-in handle: run / serve start no watch


# ---------------------------------------------------------------- the watch on a real stand-in process
STAND_IN = r"""
import ctypes, sys, time
from ctypes import wintypes as w
u = ctypes.WinDLL("user32")
u.CreateWindowExW.restype = w.HWND
u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                              ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
u.DestroyWindow.argtypes = [w.HWND]
u.MessageBoxW.argtypes = [w.HWND, w.LPCWSTR, w.LPCWSTR, w.UINT]
title, mode, delay = sys.argv[1], sys.argv[2], float(sys.argv[3])
h = u.CreateWindowExW(0, "STATIC", title, 0x10CF0000, 0, 0, 200, 100, None, None, None, None)
print("ready", flush=True)
time.sleep(delay)
print(f"now {time.time()!r}", flush=True)
if mode == "dialog":
    u.MessageBoxW(None, "You got kicked (stand-in text)", title + " error", 0)
else:
    u.DestroyWindow(h)
    time.sleep(10)
"""


def _stand_in(mode: str):
    title = f"KickStandIn-{mode}-{time.time_ns()}"
    p = subprocess.Popen([sys.executable, "-c", STAND_IN, title, mode, "2.0"], stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "ready"
    hwnd = None
    for _ in range(50):
        hwnd = kick.user32.FindWindowW(None, title)
        if hwnd:
            break
        time.sleep(0.05)
    assert hwnd, "the stand-in window was not found"
    return p, hwnd


kick.user32.FindWindowW.argtypes = [kick.w.LPCWSTR, kick.w.LPCWSTR]
kick.user32.FindWindowW.restype = kick.w.HWND


@pytest.mark.parametrize("mode", ["gone", "dialog"])
def test_the_watch_sees_a_stand_in_kick_within_1s(mode):
    p, hwnd = _stand_in(mode)
    wt = kick.watch(hwnd, lambda: "idle after hunt #2", say=lambda s: None)
    wt.shot = lambda: b"png"
    try:
        t_event = float(p.stdout.readline().split()[1])
        deadline = time.time() + 5
        while wt.kick is None and time.time() < deadline:
            time.sleep(0.02)
        k = wt.kick
        assert k is not None, "no kick seen"
        assert 0 <= k["t"] - t_event <= 1.0, k["t"] - t_event
        assert k["phase"] == "idle after hunt #2" and wt.png == b"png"
        if mode == "gone":
            assert k["how"] == "window gone"
        else:
            assert k["how"] == "dialog"
            assert "You got kicked (stand-in text)" in kick.text(k), k
    finally:
        wt.stop()
        p.kill()
        p.wait()


# ---------------------------------------------------------------- the bank, the console, the key path
def test_record_writes_the_kick_folder_and_one_line_in_the_bank(tmp_path):
    wins = [kick.Win(1, 100, "MapleStoryClass", "MapleStory", True)]
    wt = _watch(wins, {1: True}, [1_000_000.0])
    wins.append(kick.Win(3, 100, "#32770", "MapleStory", True))
    wt.poll()
    ctx = {"command": "serve", "keys": {"path": "arduino COM8", "forward_keys": False, "last_key": 1_000_000.0 - 42.5},
           "character": "JenkinsJob2", "map": 10004040, "console": "serve_x.txt"}
    a = kick.record(wt, ctx, root=tmp_path)
    b = kick.record(wt, ctx, root=tmp_path)                  # the same second twice: two folders
    assert a != b and (a / "kick.png").read_bytes() == b"png"
    rows = [json.loads(s) for s in (tmp_path / "kicks.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2 and rows[0]["s_since_last_key"] == 42.5 and rows[0]["character"] == "JenkinsJob2"
    assert rows[0]["text"] == "box / text of 3" and rows[0]["keys"]["path"] == "arduino COM8"
    full = json.loads((a / "kick.json").read_text(encoding="utf-8"))
    assert full["dialogs"][0]["texts"][1] == ["Static", "text of 3"]
    from kicks import table
    assert "JenkinsJob2" in table(rows) and "2  box / text of 3" in table(rows)


def test_tee_writes_the_console_into_a_file(tmp_path, capsys):
    t = kick.Tee(sys.stdout, tmp_path / "c.txt")
    print("one line", file=t)
    t.close()
    print("after close", file=t)                             # still on the console, not an error
    assert (tmp_path / "c.txt").read_text(encoding="utf-8") == "one line\n"
    assert "after close" in capsys.readouterr().out


def test_key_info_keeps_the_last_key_of_either_path(monkeypatch):
    sent = []
    board = type("B", (), {"port": "COM8", "last_key": None, "send": lambda self, k, up: sent.append(k),
                           "stats": lambda self, since=None: "arduino COM8: 2 commands"})()
    monkeypatch.setattr(keyboard, "_sender", board)
    monkeypatch.setattr(keyboard, "_last_key", None)
    t = time.time()
    keyboard._send("left", False)
    info = keyboard.key_info()
    assert info["path"] == "arduino COM8" and info["last_key"] >= t and sent == ["left"]
    board.last_key = info["last_key"] + 5                    # the user's own key forwarded later
    assert keyboard.key_info()["last_key"] == board.last_key


# ---------------------------------------------------------------- run / serve end on a kick
class FakeWatch:
    """A KickWatch whose kick comes at its `after`-th look from the loop."""

    def __init__(self, phase, after):
        self.phase, self.after, self.n = phase, after, 0
        self.seen, self.png, self.gone_at, self._kick = [], b"png", None, None
        self.stopped = False

    @property
    def kick(self):
        self.n += 1
        if self._kick is None and self.n >= self.after:
            now = time.time()
            self._kick = {"t": now, "wall": kick.iso(now), "phase": self.phase(), "how": "dialog",
                          "dialogs": [{"texts": [["caption", "MapleStory"], ["Static", "You have been kicked"]]}]}
        return self._kick

    def wait_done(self):
        pass

    def stop(self):
        self.stopped = True


@pytest.fixture
def kicked_at(monkeypatch):
    made = []

    def at(n):
        def watch(hwnd, phase, say=print):
            made.append(FakeWatch(phase, n))
            return made[-1]
        monkeypatch.setattr(runner.kick, "watch", watch)
        return made
    return at


def test_serve_kicked_between_hunts_records_it_and_quits(tmp_path, monkeypatch, capsys, kicked_at):
    made = kicked_at(5)
    code, kb, out = _serve(tmp_path, monkeypatch, _quit_at(200, {}), max_hunts=None)
    said = capsys.readouterr().out
    assert code == 3 and made[0].stopped
    assert "KICKED at" in said and "You have been kicked" in said
    (row,) = [json.loads(s) for s in (tmp_path / "corpus" / "kicks" / "kicks.jsonl").read_text(encoding="utf-8")
              .splitlines()]
    assert row["phase"] == "idle, no hunt yet" and row["command"] == "serve" and row["text"].endswith("been kicked")
    (console,) = out.glob("serve_*.txt")
    text = console.read_text(encoding="utf-8")
    assert "command:" in text and "keys through SendInput" in text and "the kick is in the bank" in text
    assert row["console"] == str(console)


def test_serve_kicked_in_a_hunt_ends_the_hunt_releases_the_keys_and_quits(tmp_path, monkeypatch, capsys, hunting,
                                                                       kicked_at):
    kicked_at(40)
    code, kb, out = _serve(tmp_path, monkeypatch, _quit_at(400, {START: [3], STOP: [300]}), max_hunts=None)
    assert code == 3 and kb.events[-1] == ("release_all", None) and not kb.held
    (row,) = [json.loads(s) for s in (tmp_path / "corpus" / "kicks" / "kicks.jsonl").read_text(encoding="utf-8")
              .splitlines()]
    assert row["phase"] == "hunt #1" and Path(row["hunt"]).parent == out
    log = (Path(row["hunt"]) / "log.txt").read_text(encoding="utf-8")
    assert "keys through SendInput" in log and "KICKED" in log


def test_run_kicked_ends_the_hunt_and_records_it(tmp_path, monkeypatch, hunting, kicked_at):
    monkeypatch.setenv("MAPLE_CORPUS", str(tmp_path / "corpus"))
    kicked_at(30)
    code, kb, out = _run(tmp_path, monkeypatch, seconds=10.0)
    assert code == 2 and not kb.held
    (row,) = [json.loads(s) for s in (tmp_path / "corpus" / "kicks" / "kicks.jsonl").read_text(encoding="utf-8")
              .splitlines()]
    assert row["phase"] == "run" and row["command"] == "run" and row["hunt"] == str(out)
