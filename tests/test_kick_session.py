"""tools/hw/kick_session.py (PLAN-arduino-kick step 1): the plug check, the dose's clock, and the watcher on a
stand-in process (a real window that vanishes, a real message box). No game, no board."""
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "hw"))

import kick_session as ks  # noqa: E402

ARM = ks.ARMS["A"]


# ---------------------------------------------------------------- the plug check
def test_the_arms_plugs_pass():
    devs = [(0x046D, 0xC52B, 64), (0x0403, 0x6001, 8), (0x1532, 0x0084, 64)]
    assert ks.check_plugs(ks.classify(devs), ARM) == []


@pytest.mark.parametrize("devs, word", [
    ([(0x0403, 0x6001, 8)], "the board"),                                           # no board
    ([(0x046D, 0xC52B, 64), (0x046D, 0xC52B, 32), (0x0403, 0x6001, 8)], "old dongle"),  # the dongle too
    ([(0x046D, 0xC52B, 32), (0x0403, 0x6001, 8)], "the board"),                     # the dongle in its place
    ([(0x046D, 0xC52B, 64)], "adapter"),                                            # no adapter
    ([(0x046D, 0xC52B, 64), (0x0403, 0x6001, 8), (0x2341, 0x8036, 64)], "stock Arduino"),
    ([(0x046D, 0xC52B, 64), (0x046D, 0xC52B, 64), (0x0403, 0x6001, 8)], "the board"),   # two boards
])
def test_each_wrong_plug_state_is_refused(devs, word):
    problems = ks.check_plugs(ks.classify(devs), ARM)
    assert problems and any(word in p for p in problems), problems


# ---------------------------------------------------------------- the dose's console
def test_parse_dose_puts_the_keys_on_the_wall_clock():
    t0 = 1_000_000.0
    lines = [(t0 + 0.5, "keys: Arduino Leonardo on COM8, each sent at once"),
             (t0 + 2.0, "   1.95s waiting up to 180s for MapleStory to be the foreground window..."),
             (t0 + 5.0, "map 10004040 Victoria Road / Perion Street Corner"),
             (t0 + 9.30, "   9.25s brain v2 (combat): weapon claw"),
             (t0 + 130.0, " 129.90s keys: 812 key events sent"),
             (t0 + 130.01, " 129.90s arduino COM8: 1700 commands, 1700 answered, 0 refused, dead-man 0"),
             (t0 + 130.02, " 129.90s stopped by time")]
    ticks = [{"obs": {"t": 9.20}, "timings": {"held": []}}, {"obs": {"t": 9.24}, "timings": {"held": ["left"]}}]
    d = ks.parse_dose(lines, ticks)
    assert d["keys_sent"] == 812 and d["map"].startswith("10004040") and not d["lie_detector"]
    assert d["arduino"].startswith("arduino COM8: 1700 commands")
    assert d["first_key"] == pytest.approx(t0 + 0.05 + 9.24)       # offset = min(wall - t) = 0.05
    assert d["last_key"] == pytest.approx(t0 + 130.0)


def test_hunt_folder_is_the_out_folder_itself_or_its_newest_run(tmp_path):
    assert ks.hunt_folder(tmp_path / "missing") is None
    flat = tmp_path / "flat"
    flat.mkdir()
    (flat / "ticks.jsonl").write_text("", encoding="utf-8")         # `run OUT` writes into OUT (the pilot)
    assert ks.hunt_folder(flat) == flat
    nest = tmp_path / "nest"
    for name in ("20261206_100000_1", "20261206_110000_2"):
        (nest / name).mkdir(parents=True)
        (nest / name / "log.txt").write_text("", encoding="utf-8")
    assert ks.hunt_folder(nest) == nest / "20261206_110000_2"


def test_outcome_voids_a_lie_detector_no_keys_and_an_interrupt():
    ok = {"keys_sent": 10, "lie_detector": False}
    assert ks.outcome({"t": 1}, ok, False) == ("kicked", None)
    assert ks.outcome(None, ok, False) == ("survived", None)
    assert ks.outcome(None, {**ok, "lie_detector": True}, False)[0] == "void"
    assert ks.outcome({"t": 1}, {**ok, "keys_sent": 0}, False)[0] == "void"
    assert ks.outcome(None, ok, True)[0] == "void"


def test_report_gate():
    assert ks.gate(4, 6).startswith("MET")
    assert "1 or none" in ks.gate(1, 6)
    assert "2 or 3" in ks.gate(3, 6)
    assert ks.gate(4, 5).startswith("OPEN")


# ---------------------------------------------------------------- the watcher on fakes
def test_a_new_window_of_another_process_is_no_kick():
    wins = [ks.Win(1, 100, "MapleStoryClass", "MapleStory", True)]
    wt = ks.Watcher(1, lambda: "wait", enum=lambda: list(wins), alive=lambda h: True, texts=lambda h: [],
                    procs=lambda: {400: ["chrome.exe", 1]}, say=lambda s: None)
    wins.append(ks.Win(5, 400, "Chrome_WidgetWin_1", "the user's own tab", True))
    assert wt.poll() is None and wt.seen == []


def test_watcher_kick_is_set_once_and_lists_later_windows():
    wins = [ks.Win(1, 100, "MapleStoryClass", "MapleStory", True), ks.Win(2, 200, "Chrome", "x", True)]
    alive = {1: True}
    clock = [0.0]
    phase = ["dose"]
    wt = ks.Watcher(1, lambda: phase[0], enum=lambda: list(wins), alive=lambda h: alive[h],
                    texts=lambda h: [["caption", "box"], ["Static", f"text of {h}"]], procs=lambda: {},
                    say=lambda s: None, clock=lambda: clock[0])
    assert wt.poll() is None
    phase[0] = "wait"
    clock[0] = 5.0
    wins.append(ks.Win(3, 100, "#32770", "MapleStory", True))
    k = wt.poll()
    assert k["how"] == "dialog" and k["phase"] == "wait" and k["dialogs"][0]["texts"][1] == ["Static", "text of 3"]
    alive[1] = False
    clock[0] = 6.0
    wins.append(ks.Win(4, 300, "#32770", "Crash", True))
    wins.append(ks.Win(5, 400, "Chrome_WidgetWin_1", "the user's own tab", True))    # the PC in use: not listed
    assert wt.poll()["t"] == 5.0 and wt.gone_at == 6.0 and len(wt.seen) == 2
    assert not wt.done()
    clock[0] = 15.0
    assert wt.done()


# ---------------------------------------------------------------- the watcher on a real stand-in process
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
        hwnd = ks.user32.FindWindowW(None, title)
        if hwnd:
            break
        time.sleep(0.05)
    assert hwnd, "the stand-in window was not found"
    return p, hwnd


@pytest.mark.parametrize("mode", ["gone", "dialog"])
def test_watcher_sees_a_stand_in_kick_within_1s(mode):
    p, hwnd = _stand_in(mode)
    phase = ["wait"]
    shots = []
    wt = ks.Watcher(hwnd, lambda: phase[0], shot=lambda: shots.append(1) or "kick.png", say=lambda s: None).start()
    try:
        t_event = float(p.stdout.readline().split()[1])
        deadline = time.time() + 5
        while wt.kick is None and time.time() < deadline:
            time.sleep(0.02)
        k = wt.kick
        assert k is not None, "no kick seen"
        assert 0 <= k["t"] - t_event <= 1.0, k["t"] - t_event
        assert k["phase"] == "wait" and k["png"] == "kick.png" and shots == [1]
        if mode == "gone":
            assert k["how"] == "window gone"
        else:
            assert k["how"] == "dialog"
            texts = [t for _, t in k["dialogs"][0]["texts"]]
            assert "You got kicked (stand-in text)" in texts, texts
    finally:
        wt.stop()
        p.kill()
        p.wait()
