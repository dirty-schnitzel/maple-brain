"""`python -m maplebrain record` (runtime/record.py) with a fake screen, keyboard and video writer: the start key
starts a recording, the stop key ends it, every grabbed frame is handed to the video with its number / time, never
a key sent; paused while the game is not focused; not started on a window that is not native or a full drive; the
Lie Detector watched on its own thread."""
import threading
import time
from pathlib import Path

import cv2
import pytest

import maplebrain.runtime.record as record
import maplebrain.runtime.runner as runner
from maplebrain.config import Config

from test_runner import FX, START, STOP, FakeKeyboard, FakeScreen, ScriptedKeys


class FakeVideo:
    """VideoWriter stand-in: remembers what it was handed."""
    last = None

    def __init__(self, out, note=None):
        self.out, self.note, self.frames, self.buttons, self.cuts, self.darks = Path(out), note, [], [], [], []
        self.written = self.dropped = self.queue_max = 0
        self.error, self.closed = None, False
        FakeVideo.last = self

    def put(self, frame, n, t, cursor=None, wait=False, buttons=0, cut=False, dark=False):
        self.frames.append((n, t, cursor, frame))
        self.buttons.append(buttons)
        self.cuts += [n] if cut else []
        self.darks += [n] if dark else []
        self.written += 1
        return True

    def close(self):
        self.closed = True
        return {}

    def summary(self, seconds=None):
        return f"video: {self.written} frames"


class Keys(ScriptedKeys):
    """Scripted hotkeys; Ctrl+C in the console after `quit_after` polls (a session where nothing gets recorded)."""

    def __init__(self, script, quit_after=None):
        super().__init__(script)
        self.quit_after = quit_after

    def __call__(self, vk):
        if self.quit_after is not None and sum(self.n.values()) >= self.quit_after:
            raise KeyboardInterrupt
        return super().__call__(vk)


def _record(tmp_path, monkeypatch, script, focus_script=None, screen=None, max_recordings=1, free=500.0,
            quit_after=None, labels=()):
    holder = {}

    def make_kb(hwnd, *_):
        holder["kb"] = FakeKeyboard(hwnd, focus_script)
        return holder["kb"]

    monkeypatch.setattr(record, "find_window", lambda: 1)
    monkeypatch.setattr(record, "Keyboard", make_kb)
    monkeypatch.setattr(record, "Screen", screen or FakeScreen)
    monkeypatch.setattr(record, "VideoWriter", FakeVideo)
    monkeypatch.setattr(record, "chirp", lambda up: None)
    monkeypatch.setattr(record, "free_gb", lambda path: free)
    monkeypatch.setattr(record.time, "sleep", lambda s: None)
    monkeypatch.setattr(record, "ASSETS", FX)
    filed = []
    monkeypatch.setattr(record, "file_later", lambda out, say=print: filed.append(Path(out)))
    FakeVideo.last, FakeVideo.filed = None, filed
    hk = runner.Hotkeys([START, STOP], key_down=Keys(script, quit_after))
    code = record.record(tmp_path / "incoming", Config(), hotkeys=hk, max_recordings=max_recordings, labels=labels)
    return code, holder["kb"], tmp_path / "incoming"


def test_start_key_records_every_frame_until_the_stop_key_and_sends_no_key(tmp_path, monkeypatch):
    script = lambda name, n: (name == START and 3 <= n <= 4) or (name == STOP and 20 <= n <= 21)  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script)
    assert code == 0 and kb.events == []                                 # never a key, not even a release
    (rec,) = list(out.iterdir())
    v = FakeVideo.last
    assert v.out == rec and v.closed and v.note == {"by": "record", "pieces": True} and v.cuts == v.darks == []
    assert len(v.frames) > 10 and [n for n, *_ in v.frames] == list(range(len(v.frames)))      # from 0, in order
    assert all(b[1] > a[1] for a, b in zip(v.frames, v.frames[1:]))      # each with its time
    assert all(f[3].shape == (768, 1366, 3) for f in v.frames)
    log = (rec / "log.txt").read_text(encoding="utf-8")
    assert f"stopped by {STOP.upper()}" in log and f"frames: {len(v.frames)} grabbed" in log and "0 dropped" in log
    assert "time between frames p50" in log and (rec / "keys.jsonl").exists()
    assert not (rec / "ticks.jsonl").exists()                            # no perception ran


def test_a_recording_carries_the_facts_of_the_day_and_the_mouse_buttons(tmp_path, monkeypatch):
    """session.json is written by the recorder itself: the config as it was (which key is the attack, the weapon),
    the code's commit, the wall clock at t = 0 - and each frame is handed over with the mouse buttons held."""
    import json
    held = iter([0, 0, 1, 1, 0, 2] + [0] * 1000)
    monkeypatch.setattr(record.session, "buttons", lambda: next(held))
    script = lambda name, n: (name == START and 3 <= n <= 4) or (name == STOP and 20 <= n <= 21)  # noqa: E731
    before = time.time()
    code, _, out = _record(tmp_path, monkeypatch, script, labels=["expiry", "exploration"])
    (rec,) = list(out.iterdir())
    s = json.loads((rec / "session.json").read_text(encoding="utf-8"))
    cfg = Config()
    assert code == 0 and s["by"] == "record" and s["labels"] == ["expiry", "exploration"]
    assert s["config"]["keys"]["attack"] == cfg.keys.attack and s["config"]["combat"]["weapon"] == cfg.combat.weapon
    assert before - 1 <= s["epoch"] <= time.time() + 1 and s["started_utc"].endswith("+00:00")
    assert set(s["code"]) == {"commit", "branch", "dirty"} and s["capture"]["kind"] == "fake"
    assert "picture" in s["capture"] and "frames.jsonl" in s["inputs"]
    assert FakeVideo.last.buttons[:6] == [0, 0, 1, 1, 0, 2]


def test_start_key_is_ignored_while_the_game_is_not_focused(tmp_path, monkeypatch, capsys):
    script = lambda name, n: (name == START and n in (3, 9)) or (name == STOP and n >= 5)  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script, focus_script=lambda n: n > 1)
    assert f"{START.upper()} ignored: the game isn't the focused window" in capsys.readouterr().out
    assert len(list(out.iterdir())) == 1                                 # the second press started one


class ScaledScreen(FakeScreen):
    box, cols = {"left": 0, "top": 0, "width": 1920, "height": 1080}, (0, 1920)


def test_no_recording_of_a_window_that_is_not_native(tmp_path, monkeypatch, capsys):
    """The video is the game's own 1366x768 pixels: a scaled picture is useless to the scene model."""
    script = lambda name, n: name == START and n in (3, 6)  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script, screen=ScaledScreen, quit_after=40)
    said = capsys.readouterr().out
    assert said.count("not started: the game picture is 1920x1080, not the native 1366x768") == 2
    assert code == 0 and FakeVideo.last is None and list(out.iterdir()) == []


def test_no_recording_on_a_nearly_full_drive(tmp_path, monkeypatch, capsys):
    script = lambda name, n: name == START and n == 3  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script, free=12.0, quit_after=30)
    assert "not started: only 12 GB free" in capsys.readouterr().out and FakeVideo.last is None


def test_recording_pauses_while_the_game_is_not_focused(tmp_path, monkeypatch):
    """Another window in front: its picture never gets into the video; the recording goes on when the game is back."""
    away = lambda n: not 12 <= n <= 16                                   # noqa: E731 - focus checks 12-16 say no
    script = lambda name, n: (name == START and n == 3) or (name == STOP and n == 30)  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script, focus_script=away)
    (rec,) = list(out.iterdir())
    log = (rec / "log.txt").read_text(encoding="utf-8")
    assert "PAUSED: game not focused" in log and "recording paused" in log and "resumed" in log
    assert "keys released" not in log and kb.events == []
    v = FakeVideo.last
    assert len(v.frames) > 5 and [n for n, *_ in v.frames] == list(range(len(v.frames)))


def test_ctrl_c_ends_the_recording_with_its_numbers_and_quits(tmp_path, monkeypatch):
    script = lambda name, n: name == START and n == 3  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script, quit_after=25, max_recordings=5)
    (rec,) = list(out.iterdir())
    log = (rec / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and "stopped by Ctrl+C" in log and "frames: " in log and FakeVideo.last.closed


def test_lie_watch_sounds_the_siren_until_the_window_is_gone_and_saves_the_frame(tmp_path):
    from maplebrain.perception.liedetector import LieDetector
    lie = LieDetector.load(FX, background=False)
    game, none = cv2.imread(str(FX / "lie_detector_game.jpg")), cv2.imread(str(FX / "lie_detector_none.jpg"))
    said, sirens, done = [], [], threading.Event()

    def siren(still_there, max_s=120.0):
        while still_there():
            sirens.append(1)
            if len(sirens) == 2:
                watch.offer(none, now=100.0)                             # the user answered it: the next frame
        done.set()

    watch = record.LieWatch(lie, said.append, tmp_path, every_s=1.0, alarm=siren)
    watch.offer(none, now=0.0)
    watch.offer(game, now=0.5)                                           # under a second later: not looked at
    time.sleep(0.3)
    assert watch.seen == 0 and not sirens
    watch.offer(game, now=1.2)
    assert done.wait(10)
    time.sleep(0.05)
    watch.close()
    assert watch.seen == 1 and len(sirens) == 2 and len(list(tmp_path.glob("lie_*.png"))) == 1
    assert "LIE DETECTOR on screen" in said[0] and said[-1] == "lie detector window gone"


class AnsweredLieScreen(FakeScreen):
    """The Lie Detector's mini-game on every frame until `answered` is set (by the siren: the user answers it)."""
    answered = False

    def __init__(self, hwnd):
        super().__init__(hwnd)
        self.lie = cv2.imread(str(FX / "lie_detector_game.jpg"))
        self.none = cv2.imread(str(FX / "lie_detector_none.jpg"))

    def grab(self):
        time.sleep(0.005)                                    # (a frame takes a moment, as the capture's does)
        return self.none if self.answered else self.lie


def test_serve_records_a_lie_detector_until_it_has_been_gone_a_while_then_files_it_into_lie(tmp_path, monkeypatch):
    """record_lie: every frame from the sighting on into incoming/<date_time>_lie, the siren from its watch; once
    no look has seen it for lie_gone_s the clip ends by itself and is handed to `corpus.py lie-add`."""
    from maplebrain.humanize import Humanizer
    from maplebrain.perception.liedetector import LieDetector
    monkeypatch.setattr(record, "VideoWriter", FakeVideo)
    monkeypatch.setattr(record, "free_gb", lambda path: 500.0)
    filed, sirens = [], []
    monkeypatch.setattr(record, "file_later", lambda out, say=print, cmd="add": filed.append((Path(out), cmd)))
    screen = AnsweredLieScreen(1)

    def siren(still_there, max_s=120.0):
        while still_there():
            sirens.append(1)
            screen.answered = len(sirens) >= 2
            time.sleep(0.05)
    monkeypatch.setattr(record, "lie_alarm", siren)
    cfg = Config()
    cfg.perception.lie_gone_s = 1.5
    said = []
    out, status = record.record_lie(tmp_path / "incoming", cfg, FakeKeyboard(1), screen,
                                    LieDetector.load(FX, background=False), Humanizer(0.0), said.append)
    v = FakeVideo.last
    assert status == "the Lie Detector not seen for 1.5 s" and out.parent == tmp_path / "incoming"
    assert out.name.endswith("_lie") and v.note == {"by": "serve", "lie": True, "pieces": True}
    assert len(sirens) >= 2 and filed == [(out, "lie-add")]      # (it hears of the answer at the next look)
    lie_frames = sum(1 for *_, f in v.frames if f is screen.lie)
    assert lie_frames > 5 and len(v.frames) > lie_frames + 20     # the answered tail: lie_gone_s of frames
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert "LIE DETECTOR on screen" in log and "lie detector window gone" in log and (out / "session.json").exists()


def test_a_lie_detector_clip_ends_at_its_limit(tmp_path, monkeypatch):
    from maplebrain.humanize import Humanizer
    from maplebrain.perception.liedetector import LieDetector
    monkeypatch.setattr(record, "VideoWriter", FakeVideo)
    monkeypatch.setattr(record, "free_gb", lambda path: 500.0)
    monkeypatch.setattr(record, "file_later", lambda out, say=print, cmd="add": None)
    monkeypatch.setattr(record, "lie_alarm", lambda still_there, max_s=120.0: None)
    cfg = Config()
    cfg.perception.lie_clip_max_s = 0.5
    _, status = record.record_lie(tmp_path / "incoming", cfg, FakeKeyboard(1), AnsweredLieScreen(1),
                                  LieDetector.load(FX, background=False), Humanizer(0.0), lambda s: None)
    assert status == "the Lie Detector clip's limit (0.5 s)"
    monkeypatch.setattr(record, "free_gb", lambda path: 2.0)              # no room: nothing recorded, said why
    out, why = record.record_lie(tmp_path / "incoming", cfg, FakeKeyboard(1), AnsweredLieScreen(1), None, None, print)
    assert out is None and "only 2 GB free" in why


def test_gaps_line_counts_late_frames():
    line = record._gaps([1 / 60] * 98 + [0.034, 0.051])
    assert "p50 16.7" in line and "max 51.0 ms" in line and "2 over 25 ms" in line


class LoadingScreen(FakeScreen):
    """The game's picture with a loading screen: frames 6..11 of every recording are black."""

    def grab(self):
        f = super().grab()
        self.k = getattr(self, "k", -1) + 1
        return f * 0 if 6 <= self.k <= 11 else f


def test_a_loading_screen_starts_a_new_piece_and_the_stop_key_files_the_recording(tmp_path, monkeypatch):
    """Black frames are marked; at the 4th in a row the video is told to start a new piece (one cut for the whole
    loading screen). When the recording stops, it is handed to the filing - not when it was aborted."""
    script = lambda name, n: (name == START and 3 <= n <= 4) or (name == STOP and 30 <= n <= 31)  # noqa: E731
    code, kb, out = _record(tmp_path, monkeypatch, script, screen=LoadingScreen)
    v = FakeVideo.last
    assert code == 0 and v.note == {"by": "record", "pieces": True}
    d = v.darks
    assert len(d) == 6 and d == list(range(d[0], d[0] + 6)) and v.cuts == [d[3]]
    assert "loading screens: 1 " in (v.out / "log.txt").read_text()
    assert FakeVideo.filed == [v.out]


def test_a_recording_outside_a_corpus_is_not_filed_by_itself(tmp_path):
    said = []
    assert record.file_later(tmp_path / "elsewhere" / "20261119_101500_1", said.append) is None
    assert "not filed by itself" in said[0]


# ---------------------------------------------------------------- serve: F5 starts a recording, F6 ends it
from test_runner import hunting  # noqa: E402,F401 - the fixture: a clean map + a stand-in Perceiver
import maplebrain.runtime.hunt_v2 as hunt_v2  # noqa: E402

REC, REC_END = Config().keys.rec_start, Config().keys.rec_stop


def _serve_taping(tmp_path, monkeypatch, presses, quit_at=120, focus_script=None, free=500.0, screen=None,
                  quit_in_hunt=None, video=None):
    """serve with scripted hotkeys (`presses`: {key: [its poll numbers it is down at]}; the start key's poll
    `quit_at` = Ctrl+C between hunts, the stop key's poll `quit_in_hunt` = Ctrl+C in a hunt), a fake video and
    filing -> (the keyboard, the recordings' folder, what serve said)."""
    holder, said, beeps, filed = {}, [], [], []

    def make_kb(hwnd, *_):
        holder["kb"] = FakeKeyboard(hwnd, focus_script)
        return holder["kb"]

    def script(name, n):
        if (name == START and n >= quit_at) or (name == STOP and quit_in_hunt and n >= quit_in_hunt):
            raise KeyboardInterrupt
        return n in presses.get(name, ())

    monkeypatch.setattr(runner, "find_window", lambda: 1)
    monkeypatch.setattr(runner, "Keyboard", make_kb)
    monkeypatch.setattr(runner, "Screen", screen or FakeScreen)
    monkeypatch.setattr(runner, "alarm", lambda: None)
    monkeypatch.setattr(runner, "chirp", lambda up: None)
    monkeypatch.setattr(runner.time, "sleep", lambda s: None)
    monkeypatch.setattr(hunt_v2.time, "sleep", lambda s: None)
    monkeypatch.setattr(runner, "ASSETS", FX)
    monkeypatch.setattr(record, "VideoWriter", video or FakeVideo)
    monkeypatch.setattr(record, "blip", beeps.append)
    monkeypatch.setattr(record, "free_gb", lambda path: free)
    monkeypatch.setattr(record, "file_later", lambda out, say=print: filed.append(Path(out)))
    FakeVideo.last = None
    hk = runner.Hotkeys([START, STOP, REC, REC_END], key_down=ScriptedKeys(script))
    orig = print
    monkeypatch.setattr("builtins.print", lambda *a, **k: (said.append(" ".join(map(str, a))), orig(*a, **k)))
    code = runner.serve(tmp_path / "manual", Config(), hotkeys=hk, max_hunts=5, rec_root=tmp_path / "incoming")
    assert code == 0
    return holder["kb"], tmp_path / "incoming", SimpleNamespace(said=said, beeps=beeps, filed=filed)


from types import SimpleNamespace  # noqa: E402


def test_serve_f5_records_through_a_hunt_until_f6_and_files_it(tmp_path, monkeypatch, hunting):
    """F5 between hunts -> every frame the idle loop grabs; F7 -> the hunt's own frames go on into the same
    recording; F8 ends the hunt, not the recording; F6 ends it: closed, its hunts in session.json, filed."""
    import json
    presses = {REC: [4], START: [10], STOP: [30], REC_END: [60]}
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, presses)
    (rec,) = list(inc.iterdir())
    v = FakeVideo.last
    assert v.out == rec and v.closed and v.note == {"by": "serve", "pieces": True}
    assert [n for n, *_ in v.frames] == list(range(len(v.frames))) and len(v.frames) > 40
    assert all(b[1] > a[1] for a, b in zip(v.frames, v.frames[1:]))
    facts = json.loads((rec / "session.json").read_text(encoding="utf-8"))
    (h,) = facts["hunts"]
    assert facts["by"] == "serve" and h["n"] == 1 and h["bot"] is True and 0 <= h["t"][0] < h["t"][1]
    ticks = [json.loads(x) for x in open(next((tmp_path / "manual").glob("*_1")) / "ticks.jsonl", encoding="utf-8")]
    after = sum(t > h["t"][1] for _, t, *_ in v.frames)
    assert len(ticks) >= 15 and after >= 10                              # the hunt ran as ever; idle again after it
    assert len(v.frames) - len(ticks) - after >= 4                       # ... and idle before it (F5 came first)
    log = (rec / "log.txt").read_text(encoding="utf-8")
    assert f"stopped by {REC_END.upper()}" in log and "hunt #1 runs (the bot plays)" in log and "hunt #1 ended" in log
    assert f"frames: {len(v.frames)} grabbed" in log
    import re
    assert not re.search(r"map recognised: (\d+)|\bmap (\d+) ", log)     # (frames.map_of: this is no one-map hunt)
    assert s.filed == [rec] and s.beeps == [True, False]
    assert (rec / "keys.jsonl").exists()


def test_serve_f5_in_a_hunt_and_serve_quitting_ends_and_files_the_recording(tmp_path, monkeypatch, hunting):
    import json
    presses = {START: [5], REC: [15]}        # F5 at a tick of the hunt; never F6 / F8: Ctrl+C at a later tick
    calls = []

    class Counting(FakeScreen):
        def calibrate(self):
            calls.append(1)
            return super().calibrate()

    kb, inc, s = _serve_taping(tmp_path, monkeypatch, presses, screen=Counting, quit_in_hunt=30)
    (rec,) = list(inc.iterdir())
    assert len(calls) == 1                                               # F7's only: none under the running hunt
    (h,) = json.loads((rec / "session.json").read_text(encoding="utf-8"))["hunts"]
    assert h["t"][0] == 0.0 or h["t"][0] < 0.5                           # the hunt was running when it began
    assert FakeVideo.last.closed and s.filed == [rec] and any("serve quit" in x for x in s.said)


def test_serve_f6_without_a_recording_and_f5_twice_are_said(tmp_path, monkeypatch):
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, {REC_END: [3], REC: [6, 9]}, quit_at=20)
    assert any(f"{REC_END.upper()} ignored: no recording is running" in x for x in s.said)
    assert any(f"{REC.upper()} ignored: a recording is running" in x for x in s.said)
    assert len(list(inc.iterdir())) == 1 and kb.events == [("release_all", None)]


def test_no_serve_recording_unfocused_or_on_a_full_drive(tmp_path, monkeypatch):
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, {REC: [4]}, quit_at=20, focus_script=lambda n: False)
    assert any("ignored: the game isn't the focused window" in x for x in s.said) and not inc.exists()
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, {REC: [4]}, quit_at=20, free=3.0)
    assert any("recording not started: only 3 GB free" in x for x in s.said) and s.beeps == [False]
    assert not list(inc.iterdir()) and FakeVideo.last is None


def test_a_failing_video_ends_the_recording_not_the_hunt(tmp_path, monkeypatch, hunting):
    class Broken(FakeVideo):
        def put(self, *a, **k):
            raise OSError("the pipe is gone")

    presses = {START: [5], REC: [15], STOP: [40]}
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, presses, quit_at=80, video=Broken)
    assert any("aborted: OSError: the pipe is gone" in x for x in s.said) and s.filed == []
    assert any(f"hunt #1 ended: stopped by {STOP.upper()}" in x for x in s.said)


class LieAtGrab(FakeScreen):
    """The Lie Detector's window on the grabs 20..39 of the session."""

    def __init__(self, hwnd):
        super().__init__(hwnd)
        self.lie = cv2.imread(str(FX / "lie_detector_game.jpg"))

    def grab(self):
        f = super().grab()
        return self.lie if 20 <= self.i < 40 else f


@pytest.fixture
def look_always(monkeypatch):
    """A Lie Detector look at every frame (the fake loop runs thousands of frames inside the real 0.3 s)."""
    real = runner._setup

    def setup(cfg, say, focus):
        rig = real(cfg, say, focus)
        rig.lie.every_s = 0.0
        return rig

    monkeypatch.setattr(runner, "_setup", setup)


def test_a_lie_detector_during_the_f5_recording_gets_no_clip_of_its_own(tmp_path, monkeypatch, look_always):
    """One recording at a time: the F5 recording goes on through the Lie Detector (its frames are in it), the
    siren sounds, and no Lie Detector clip is started beside it."""
    monkeypatch.setattr(runner, "_lie_clip", lambda *a, **k: pytest.fail("a clip beside the running recording"))
    sirens = []

    def siren(still_there, max_s=120.0):
        sirens.append(1)
        while still_there():
            time.sleep(0.005)

    monkeypatch.setattr(runner, "lie_alarm", siren)
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, {REC: [4], REC_END: [60]}, quit_at=90, screen=LieAtGrab)
    (rec,) = list(inc.iterdir())
    v = FakeVideo.last
    lie = cv2.imread(str(FX / "lie_detector_game.jpg"))
    assert sirens == [1] and sum(f[3] is not None and f[3].shape == lie.shape and (f[3] == lie).all()
                                 for f in v.frames) >= 10
    assert s.filed == [rec] and any("lie detector window gone" in x for x in s.said)


def test_a_lie_detector_with_no_f5_recording_gets_its_clip(tmp_path, monkeypatch, look_always):
    clips = []
    monkeypatch.setattr(runner, "_lie_clip", lambda rig, root, facts, say: clips.append(root))
    kb, inc, s = _serve_taping(tmp_path, monkeypatch, {}, quit_at=60, screen=LieAtGrab)
    assert len(clips) >= 1 and FakeVideo.last is None
