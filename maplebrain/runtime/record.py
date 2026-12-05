"""`python -m maplebrain record [OUT]`: the user plays, everything the game shows is recorded (PLAN-data.md
sections 4-5). Nothing is pressed, and **no perception runs**: the bot's perception is tied to one map, a walk
crosses many, and the corpus replays perception offline anyway.

**A walk is cut into its maps while it is recorded** (the user, 2026-11-19): the game shows a black loading
screen between two maps, always, and a black frame costs nothing to notice (video.is_dark, every frame). At the
DARK_RUN-th black frame in a row the video starts a new piece (video.py), so no video file holds two maps.
**The stop key files the recording**: tools/data/corpus.py add runs in its own process (below normal priority,
its words in CORPUS/work/filing/RECORDING.log and, once it is done, here) - it names every piece's map with a few
looks at the minimap and MOVES the files into their maps' folders; the next recording can start at once.

Stays loaded like `serve`: the start key (F7) starts a recording, the stop key (F8) ends it, Ctrl+C in the console
quits. Each recording is its own folder OUT/<date_time>_<k>:
  frames_0000.mkv ...   every frame the capture hands out, lossless (runtime/video.py): a new file at every
                        loading screen and after 5 minutes
  frames.jsonl          per frame: its number (from 0), its time, the mouse (where it is in the frame, which
                        buttons are held), "d" on a loading screen's dark frames, "cut" where a piece begins;
                        "drop" when it is not in the video
  session.json          the facts of the day, written by the recorder (runtime/session.py): the config (which key
                        does what, the weapon), the code's commit, the client data's build, the wall clock at t = 0
  keys.jsonl            the player's keys with their times (runtime/keylog.py, the same clock) - whatever is typed
                        while the game is focused, chat included: start a recording only after logging in
  log.txt               what happened, and the numbers at the end (frames a second, dropped frames, GB a minute)
  notes.txt             optional, written by the user afterwards: one line per press of the marker key (Keys.note),
                        "2:10 kill-stolen by a mage, moved to the bottom" (the key itself is in keys.jsonl)

Only while the game window is focused, at its native 1366x768 and where the capture is aimed (runtime/window.py):
otherwise the recording pauses (said in the log, a gap in the times) - another window's picture never gets in.
The Lie Detector is looked for once a second on its own thread (the siren, as `watch`), between recordings too; a
frame of it is saved. The loop itself only grabs and queues: it never waits for the encoder, the disk or a look.

**`serve` records too** (`Tape`, the user 2026-12-03): Keys.rec_start (F5) starts and Keys.rec_stop (F6) ends a
recording at any moment of a normal serve - in a hunt, between hunts, over several. The same folder, files and
filing; the frames are the ones serve's own loops grab (a hunt's ticks, every frame between hunts), the keys are
the player's and the bot's (keys.jsonl marks the bot's "inj"), and session.json lists the hunts that ran in it.
"""
import shutil
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from ..capture import H, W, Screen, find_window
from ..config import Config
from ..humanize import Humanizer
from ..keyboard import FocusLost, Keyboard, foreground_title
from . import session, window
from .runner import ASSETS, Hotkeys, _picture, blip, chirp, lie_alarm
from .video import DARK_RUN, VideoWriter, is_dark

MIN_FREE_GB = 30            # no recording starts on a drive with less room than this (an hour is 20-40 GB)
STOP_FREE_GB = 5            # ... and a running one ends before the drive is full
QUIT = "stopped by Ctrl+C"
PAUSE_S = 0.5               # Tape: no frame for this long = a pause (focus lost, a map loading), not a frame gap


def free_gb(path: Path) -> float:
    """Free room on the drive holding `path` (its nearest existing parent), GB."""
    p = Path(path).resolve()
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


class LieWatch:
    """A look for the Lie Detector at most once every `every_s`, on its own thread: `offer` hands it the newest
    frame and returns at once. Seen -> the frame saved, the siren until its window is gone (judged on the frames
    still being offered)."""

    def __init__(self, lie, say, out: Path, every_s: float = 1.0, alarm=None):
        self.lie, self.say, self.out, self.every_s = lie, say, Path(out), every_s
        self.alarm = alarm or lie_alarm
        self.seen = 0
        self.last_seen = time.perf_counter()         # the last look that saw it (from the start: `serve`'s clip
                                                     # begins with it on screen)
        self._frame, self._next = None, 0.0
        self._wake, self._stop = threading.Event(), False
        self._thread = threading.Thread(target=self._run, name="lie-watch", daemon=True)
        self._thread.start()

    def offer(self, frame, now: float | None = None) -> None:
        now = time.perf_counter() if now is None else now
        if now >= self._next:
            self._next = now + self.every_s
            self._frame = frame
            self._wake.set()

    def _run(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            if self._stop:
                return
            frame = self._frame
            try:
                if frame is None or not self._there(frame):
                    continue
                self.seen += 1
                import cv2
                self.out.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(self.out / f"lie_{datetime.now():%H%M%S}_{self.seen}.png"), frame)
                self.say("LIE DETECTOR on screen -> siren until its window is gone (the recording goes on)")
                self.alarm(lambda: self._frame is not None and self._there(self._frame))
                self.say("lie detector window gone")
            except Exception as e:                           # noqa: BLE001 - a failed look must not end the watch
                self.say(f"lie detector look failed: {type(e).__name__}: {e}")

    def _there(self, frame) -> bool:
        hit = self.lie.seen(frame)
        if hit:
            self.last_seen = time.perf_counter()
        return hit

    def close(self) -> None:
        self._stop = True
        self._wake.set()
        self._thread.join(5.0)


def file_later(out: Path, say=print, cmd: str = "add"):
    """The recording `out` (CORPUS/incoming/NAME) files itself: `corpus.py add` (`cmd`: `lie-add` for `serve`'s
    Lie Detector clips) in its own process, below normal priority, out of reach of the console's Ctrl+C; what it
    says goes to CORPUS/work/filing/NAME.log and, when it is done, through `say`. -> the process (None: `out` is not
    in a corpus' incoming folder - said, not filed)."""
    out = Path(out)
    tool = Path(__file__).resolve().parents[2] / "tools" / "data" / "corpus.py"
    if out.parent.name != "incoming" or not tool.exists():
        say(f"not filed by itself (not in a corpus' incoming folder): python tools/data/corpus.py {cmd} {out}")
        return None
    root = out.parent.parent
    log = root / "work" / "filing" / f"{out.name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    flags = (getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
             | getattr(subprocess, "CREATE_NO_WINDOW", 0))
    with open(log, "w", encoding="utf-8") as f:
        proc = subprocess.Popen([sys.executable, "-u", str(tool), "--corpus", str(root), cmd, "--brief", str(out)],
                                stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, cwd=str(tool.parents[2]),
                                creationflags=flags)
    say(f"filing {out.name} in the background (its words: {log})")

    def report():
        code = proc.wait()
        try:
            said = [x.rstrip() for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
        except OSError:
            said = []
        keep = [x for x in said if "#" in x.split("frames")[0] or "filed" in x or "NOT" in x or "Lie Detector" in x]
        for x in keep or said[-5:]:
            say(f"filing {out.name}: {x.strip()}")
        if code != 0:
            say(f"filing {out.name}: NOT FILED - it stays in {out.parent}; tell Claude (the whole of it: {log})")

    threading.Thread(target=report, name="filing", daemon=True).start()
    return proc


def _native(screen) -> str | None:
    """Why the picture can't be recorded as it is, or None: the video is the game's own 1366x768 pixels."""
    box, cols = getattr(screen, "box", None), getattr(screen, "cols", None)
    if box and cols and (cols[1] - cols[0], box["height"]) != (W, H):
        return (f"the game picture is {cols[1] - cols[0]}x{box['height']}, not the native {W}x{H} window: set the "
                "game windowed at exactly 1366x768 (display scale 100 %)")
    return None


def _gaps(dt: list) -> str:
    """'frame gaps p50 16.7 / p99 17.4 / max 33.1 ms, 2 over 25 ms' from the times between grabbed frames."""
    if not dt:
        return "frame gaps: none"
    s = sorted(dt)
    late = sum(d > 0.025 for d in dt)
    return (f"time between frames p50 {1000 * s[len(s) // 2]:.1f} / p99 {1000 * s[int(0.99 * (len(s) - 1))]:.1f} / "
            f"max {1000 * s[-1]:.1f} ms; {late} over 25 ms (a frame and a half)")


def _numbers(say, status: str, cfg: Config, out: Path, keylog, vw, n: int, active: float, dt: list,
             loads: int) -> None:
    """A closed recording's last log lines: why it ended, its keys, frames, frame gaps, video, loading screens."""
    marks = 0
    try:
        import json
        with open(out / "keys.jsonl", encoding="utf-8") as f:
            marks = sum(1 for k in map(json.loads, f) if k.get("down") and k.get("key") == cfg.keys.note)
    except (OSError, ValueError):
        pass
    say(status)
    say(f"keys: {keylog.n} recorded, hook lag max {keylog.lag_max} ms; marks ({cfg.keys.note.upper()}): {marks}"
        + (f", error: {keylog.error}" if keylog.error else ""))
    say(f"frames: {n} grabbed in {active:.1f} s of recording = {n / max(active, 1e-6):.1f} a second; "
        f"{vw.written} in the video, {vw.dropped} dropped")
    say(_gaps(dt))
    say(vw.summary(active))
    say(f"loading screens: {loads} (the video starts a new file at each: {loads + 1} piece(s))")


def record_one(out: Path, cfg: Config, kb, screen, lie, hz, until, where: str = "", facts: dict | None = None,
               mouse=None, lie_clip: bool = False) -> str:
    """One recording into `out` until `until()` gives a reason. Returns the status (the reason / why it was
    aborted). `where`: the log's words about the captured picture. `facts`: session.json's content known before
    the start (session.facts). `mouse()`: the mouse buttons held, asked once per frame (session.buttons).
    `lie_clip` (`record_lie`): it began with the Lie Detector on screen and ends by itself once no look has seen it
    for cfg.perception.lie_gone_s, or after cfg.perception.lie_clip_max_s."""
    mouse = mouse or session.buttons
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log = open(out / "log.txt", "w", buffering=1, encoding="utf-8")
    t0, epoch = time.perf_counter(), time.time()             # the same moment on both clocks
    session.write(out, facts, epoch, capture={"picture": where})

    def say(msg):
        line = f"{time.perf_counter() - t0:7.2f}s {msg}"
        print(line.encode("ascii", "replace").decode(), flush=True)
        log.write(line + "\n")

    say(f"recording -> {out} ({where}); {free_gb(out):.0f} GB free on the drive")
    from .keylog import KeyLogger
    vw = VideoWriter(out, note={"by": "serve", "lie": True, "pieces": True} if lie_clip else {"by": "record", "pieces": True})
    keylog = KeyLogger(out / "keys.jsonl", t0, focused=kb.focused).start()        # the same clock as frames.jsonl
    say("recording your keys -> keys.jsonl" + (f" - FAILED: {keylog.error}" if keylog.error else "")
        + f"; marker key {cfg.keys.note.upper()} (optional: one line per press in notes.txt afterwards)")
    watch = LieWatch(lie, say, out)
    gone_s, end = cfg.perception.lie_gone_s, t0 + cfg.perception.lie_clip_max_s
    status, n, active, dt, last, next_room = "ok", 0, 0.0, [], None, 0.0
    black, loads = 0, 0                                      # dark frames in a row; loading screens so far
    try:
        while (reason := until()) is None:
            try:
                if not kb.focused():
                    raise FocusLost()
                window.guard(screen)
                frame = screen.grab()
                now = time.perf_counter()
                if not kb.focused():
                    raise FocusLost()
                window.guard(screen)                 # aimed before and after: the frame is the whole game picture
                dark = is_dark(frame)
                black = black + 1 if dark else 0
                cut = black == DARK_RUN                      # a loading screen: the next map's files begin here
                loads += cut
                vw.put(frame, n, now - t0, screen.cursor(), buttons=mouse(), cut=cut, dark=dark)
                n += 1
                if last is not None:
                    dt.append(now - last)
                    active += now - last
                last = now
                watch.offer(frame, now)
                if vw.error:
                    status = f"aborted: {vw.error}"
                    break
                if lie_clip and now - watch.last_seen > gone_s:
                    status = f"the Lie Detector not seen for {gone_s:g} s"
                    break
                if lie_clip and now >= end:
                    status = f"the Lie Detector clip's limit ({cfg.perception.lie_clip_max_s:g} s)"
                    break
                if now >= next_room:                 # (a cheap look every 10 s: never fill the drive)
                    next_room = now + 10.0
                    if free_gb(out) < STOP_FREE_GB:
                        status = f"stopped: under {STOP_FREE_GB} GB free on the drive"
                        break
            except FocusLost as e:
                say(window.pause_line(e, foreground_title).replace("; keys released", "; recording paused"))
                last, black = None, 0                # (the pause is not a frame gap)
                if window.wait_back(screen, kb.focused, hz, say, lambda: until() is None, e):
                    say("resumed")
        else:
            status = reason
    except KeyboardInterrupt:                        # Ctrl+C in the console: this recording ends like any other
        status = QUIT
    except Exception as e:                           # noqa: BLE001 - report anything; the video is closed below
        status = f"aborted: {type(e).__name__}: {e}"
        log.write(traceback.format_exc())
    finally:
        keylog.stop()
        watch.close()
        vw.close()
    _numbers(say, status, cfg, out, keylog, vw, n, active, dt, loads)
    if watch.seen:
        say(f"lie detector seen {watch.seen} time(s)")
    log.close()
    return status


def record_lie(root: Path, cfg: Config, kb, screen, lie, hz, say, facts: dict | None = None, file: bool = True):
    """A Lie Detector `serve` saw (between hunts, in a hunt or an observe run): every frame from now on, with the
    player's keys and mouse, into its own recording ROOT/<date_time>_lie (`record_one` with `lie_clip`: the siren
    from its LieWatch, the end once the window has been gone for a while), then filed in the background straight
    into the corpus' lie/ (`corpus.py lie-add`: no stay under maps/ - only the Lie Detector is kept). Nothing
    before the sighting: the warning panel stays up for seconds, the look comes every ~0.3 s. -> (the folder,
    its status); (None, why) when nothing could be recorded."""
    root = Path(root)
    try:
        root.mkdir(parents=True, exist_ok=True)
        room = free_gb(root)
    except OSError as e:
        return None, f"can't write {root}: {e}"
    if room < STOP_FREE_GB:
        return None, f"only {room:.0f} GB free on the drive of {root}"
    out = root / f"{datetime.now():%Y%m%d_%H%M%S}_lie"
    say(f"recording the Lie Detector -> {out}")
    where = _picture(screen) if getattr(screen, "cols", None) else ""
    status = record_one(out, cfg, kb, screen, lie, hz, lambda: None, where, facts, lie_clip=True)
    say(f"the Lie Detector clip ended: {status}")
    if file and not status.startswith("aborted"):
        file_later(out, say, "lie-add")
    else:
        say(f"not filed: python tools/data/corpus.py lie-add {out}")
    return out, status


class Tape:
    """`serve`'s own recording (the user, 2026-12-03: "F5 - starts recording, F6 - stops recording, then recording
    is filed into corpus"): `start` / `stop` at any moment of a normal serve, a short sound at each. It has no loop
    of its own: serve's loops hand it every frame they grab (`frame`: a hunt's ticks, an observe run's, every frame
    between hunts), so one recording runs through hunts and the time between them; where nothing is grabbed (the
    game not focused, a map loading at the start key, a siren) the times have a gap. The folder is `record`'s
    (ROOT/<date_time>_<k>: the video cut at loading screens, frames.jsonl with the mouse, keys.jsonl - the bot's
    keys marked "inj" -, session.json, log.txt) and is filed the same way when it stops.

    `frame` and `stop` never wait: a hunt's tick calls them. The encoder is closed, the numbers written and the
    filing started on a thread (`close` waits for it: serve quits). Nothing here may end a hunt: whatever fails
    ends the recording and is said. The hunts that ran meanwhile are listed in session.json (`hunts`: number,
    folder, `bot` = the bot played, t = [from, to] on the recording's clock) - the corpus labels a stay the bot
    played in "bot" (tools/data/corpus.py bot_played), never "farming": that word is the player's own play."""

    def __init__(self, root: Path, cfg: Config, kb, screen, say, facts: dict | None = None, file: bool = True,
                 beep=None, mouse=None):
        self.root, self.cfg, self.kb, self.screen, self.say = Path(root), cfg, kb, screen, say
        self.facts, self.file = facts, file
        self.beep, self.mouse = beep or blip, mouse or session.buttons
        self.on, self.done = False, 0
        self._r = None                   # the recording running now
        self._hunt = None                # the hunt running now, recording or not (serve says: hunt_began / _ended)
        self._closing = []               # threads closing earlier recordings

    # ------------------------------------------------------------------ the two hotkeys
    def start(self, calibrate: bool = False) -> bool:
        """The start key. `calibrate`: no hunt is running, so the game picture is measured first (as `record` does
        at its start key; a hunt measured it at its own start and its capture must not be re-made under it)."""
        key, end = self.cfg.keys.rec_start.upper(), self.cfg.keys.rec_stop.upper()
        if self.on:
            self.say(f"{key} ignored: a recording is running ({end} ends it)")
            return False
        if not self.kb.focused():
            self.say(f"{key} ignored: the game isn't the focused window")
            return False
        r = None
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            cols = self.screen.calibrate() if calibrate else getattr(self.screen, "cols", None)
            why, room = _native(self.screen), free_gb(self.root)
            if why is None and room < MIN_FREE_GB:
                why = f"only {room:.0f} GB free on the drive of {self.root} (a recording needs {MIN_FREE_GB}+)"
            if why is not None:
                self.beep(False)
                self.say(f"recording not started: {why}")
                return False
            out = self.root / f"{datetime.now():%Y%m%d_%H%M%S}_{self.done + 1}"
            out.mkdir(parents=True, exist_ok=True)
            where = _picture(self.screen, cols) if cols is not None else ""
            r = SimpleNamespace(out=out, k=self.done + 1, n=0, active=0.0, dt=[], last=None, black=0, loads=0,
                                pauses=0, next_room=0.0, hunts=[], vw=None, keylog=None,
                                log=open(out / "log.txt", "w", buffering=1, encoding="utf-8"))
            r.t0, epoch = time.perf_counter(), time.time()   # the same moment on both clocks
            session.write(out, self.facts, epoch, capture={"picture": where})
            from .keylog import KeyLogger
            r.vw = VideoWriter(out, note={"by": "serve", "pieces": True})
            r.keylog = KeyLogger(out / "keys.jsonl", r.t0, focused=self.kb.focused).start()
        except Exception as e:                               # noqa: BLE001 - no recording, and serve goes on
            self.beep(False)
            self.say(f"recording not started: {type(e).__name__}: {e}")
            if r is not None:
                self._abandon(r)
            return False
        self.done, self._r, self.on = r.k, r, True
        self.say(f"recording #{r.k} started -> {out} ({end} ends it and files it)")
        self._log(r, f"recording -> {out} ({where}); {room:.0f} GB free on the drive; by serve: the frames its "
                     "loops grab (a hunt's ticks, every frame between hunts)")
        self._log(r, "recording the keys -> keys.jsonl (the bot's are marked inj)"
                  + (f" - FAILED: {r.keylog.error}" if r.keylog.error else ""))
        self._note_hunt()
        self.beep(True)
        return True

    def stop(self, why: str, wait: bool = False) -> bool:
        """End the recording (False: none runs). Returns at once - the encoder is closed and the recording filed
        on a thread - unless `wait`."""
        r = self._r
        if r is None:
            return False
        self._r, self.on = None, False
        t = round(time.perf_counter() - r.t0, 2)
        for h in r.hunts:
            if h["t"][1] is None:                            # (the hunt goes on; the recording saw it until here)
                h["t"][1] = t
        self.beep(False)
        self.say(f"recording #{r.k} ended: {why} -> {r.out}")
        th = threading.Thread(target=self._finish, args=(r, why), name="tape-close", daemon=True)
        th.start()
        self._closing = [x for x in self._closing if x.is_alive()] + [th]
        if wait:
            th.join()
        return True

    def close(self) -> None:
        """serve quits: the running recording ends, every closing one is waited for (its filing runs on by itself)."""
        self.stop("serve quit")
        for th in self._closing:
            th.join()

    # ------------------------------------------------------------------ what serve's loops tell it
    def frame(self, frame, now: float | None = None) -> None:
        """A frame serve just grabbed (the whole game picture: focused and aimed before and after the grab)."""
        r = self._r
        if r is None:
            return
        try:
            now = time.perf_counter() if now is None else now
            dark = is_dark(frame)
            r.black = r.black + 1 if dark else 0
            cut = r.black == DARK_RUN                        # a loading screen: the next map's files begin here
            r.loads += cut
            r.vw.put(frame, r.n, now - r.t0, self.screen.cursor(), buttons=self.mouse(), cut=cut, dark=dark)
            r.n += 1
            if r.last is not None:
                gap = now - r.last
                if gap < PAUSE_S:
                    r.dt.append(gap)
                    r.active += gap
                else:
                    r.pauses += 1
            r.last = now
            if r.vw.error:
                self.stop(f"aborted: {r.vw.error}")
            elif now >= r.next_room:                         # (a cheap look every 10 s: never fill the drive)
                r.next_room = now + 10.0
                if free_gb(r.out) < STOP_FREE_GB:
                    self.stop(f"stopped: under {STOP_FREE_GB} GB free on the drive")
        except Exception as e:                               # noqa: BLE001 - the recording ends, the hunt goes on
            self.stop(f"aborted: {type(e).__name__}: {e}")

    def hunt_began(self, n: int, out: Path, bot: bool) -> None:
        self._hunt = {"n": n, "out": str(out), "bot": bool(bot)}
        self._note_hunt()

    def hunt_ended(self, status: str = "") -> None:
        r, self._hunt = self._r, None
        if r is not None and r.hunts and r.hunts[-1]["t"][1] is None:
            r.hunts[-1]["t"][1] = round(time.perf_counter() - r.t0, 2)
            self._log(r, f"hunt #{r.hunts[-1]['n']} ended: {status}")

    # ------------------------------------------------------------------ inside
    def _log(self, r, msg: str) -> None:
        try:
            r.log.write(f"{time.perf_counter() - r.t0:7.2f}s {msg}\n")
        except (OSError, ValueError):
            pass

    def _note_hunt(self) -> None:
        r, h = self._r, self._hunt
        if r is None or h is None:
            return
        r.hunts.append({**h, "t": [round(time.perf_counter() - r.t0, 2), None]})
        self._log(r, f"hunt #{h['n']} runs ({'the bot plays' if h['bot'] else 'observe: the player plays'}): "
                     f"{h['out']}")

    def _abandon(self, r) -> None:
        for close in (getattr(r.keylog, "stop", None), getattr(r.vw, "close", None), r.log.close):
            try:
                if close is not None:
                    close()
            except Exception:                                # noqa: BLE001
                pass

    def _finish(self, r, status: str) -> None:
        """On its own thread: the key hook off, the video closed, the numbers, session.json's hunts, the filing."""
        name = f"recording #{r.k}"
        try:
            r.keylog.stop()
            r.vw.close()
            _numbers(lambda m: self._log(r, m), status, self.cfg, r.out, r.keylog, r.vw, r.n, r.active, r.dt,
                     r.loads)
            self._log(r, f"pauses (no frame for {PAUSE_S:g} s or more: focus lost, a map loading, a siren): "
                         f"{r.pauses}; hunts: {len(r.hunts)}, the bot played in {sum(h['bot'] for h in r.hunts)}")
            import json
            path = r.out / "session.json"
            d = json.loads(path.read_text(encoding="utf-8"))
            d["hunts"] = r.hunts
            path.write_text(json.dumps(d, indent=1), encoding="utf-8")
            r.log.close()
            bad = (f"{status}" if status.startswith("aborted") else "no frame in it" if not r.vw.written else None)
            if self.file and bad is None:
                file_later(r.out, lambda m: self.say(f"{name}: {m}"))
            else:
                self.say(f"{name} not filed{': ' + bad if bad else ''} (python tools/data/corpus.py add {r.out})")
        except Exception as e:                               # noqa: BLE001 - said; serve goes on
            self.say(f"{name}: closing it FAILED ({type(e).__name__}: {e}) - it stays in {r.out}")
            self._abandon(r)


def record(out_root: Path, cfg: Config, hotkeys: Hotkeys | None = None, poll_s: float = 0.03,
           max_recordings: int | None = None, labels=(), file: bool = True) -> int:
    """Stay loaded: cfg.keys.start starts a recording, cfg.keys.stop ends it; Ctrl+C in the console quits.
    `labels`: the words the player gave these recordings (`--label exploration`: what they set out to do), kept
    in each recording's session.json and, once it is filed, in the names of its captures. `max_recordings`: for
    tests."""
    out_root = Path(out_root)
    t0 = time.perf_counter()

    def say(msg):
        print(f"{time.perf_counter() - t0:7.2f}s {msg}".encode("ascii", "replace").decode(), flush=True)

    hwnd = find_window()
    if not hwnd:
        say("MapleStory window not found")
        return 1
    try:
        out_root.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        say(f"can't make {out_root}: {e}")
        return 1
    hz = Humanizer(cfg.humanize.jitter, cfg.humanize.seed, cfg.humanize.drift)
    kb = Keyboard(hwnd, hz, cfg.humanize, cfg.keys)          # only asked "is the game focused?": no key is ever sent
    screen = Screen(hwnd)
    say(f"capture: {screen.kind}{' (' + screen.note + ')' if screen.note else ''}")
    facts = session.facts(cfg, "record", ASSETS, labels, {"kind": screen.kind, "note": screen.note})
    from ..perception.liedetector import LieDetector
    lie = LieDetector.load(ASSETS, background=False)
    start_key, stop_key = cfg.keys.start, cfg.keys.stop
    hk = hotkeys or Hotkeys([start_key, stop_key])
    say(f"ready: {start_key.upper()} = start recording (you play, nothing is pressed; your keys are recorded), "
        f"{stop_key.upper()} = stop, Ctrl+C here = quit. Recordings -> {out_root} ({free_gb(out_root):.0f} GB free). "
        "The minimap open in its usual place; the Lie Detector is watched between recordings too"
        + (f". Labels: {', '.join(labels)}" if labels else ""))
    idle = LieWatch(lie, say, out_root)
    aim = window.Aim(screen, say)
    done, next_look = 0, 0.0

    def until():
        return f"stopped by {stop_key.upper()}" if hk.pressed(stop_key) else None

    try:
        while max_recordings is None or done < max_recordings:
            if not hk.pressed(start_key):
                if time.perf_counter() >= next_look:          # idle: only the Lie Detector look, once a second
                    next_look = time.perf_counter() + idle.every_s
                    frame = screen.grab() if aim.ok() else None      # (window moved: re-aimed once it rests)
                    if frame is not None and aim.ok():
                        idle.offer(frame)
                time.sleep(poll_s)
                continue
            if not kb.focused():
                say(f"{start_key.upper()} ignored: the game isn't the focused window")
                continue
            cols = screen.calibrate()                         # the game is in front now: measure where it is
            why = _native(screen)
            room = free_gb(out_root)
            if why is None and room < MIN_FREE_GB:
                why = f"only {room:.0f} GB free on the drive of {out_root} (a recording needs {MIN_FREE_GB}+)"
            if why is not None:
                chirp(False)
                say(f"not started: {why}")
                continue
            done += 1
            out = out_root / f"{datetime.now():%Y%m%d_%H%M%S}_{done}"
            chirp(True)
            status = record_one(out, cfg, kb, screen, lie, hz, until, _picture(screen, cols), facts)
            chirp(False)
            say(f"recording #{done} ended: {status} -> {out}; {start_key.upper()} to start another")
            if file and not status.startswith("aborted"):
                file_later(out, say)
            else:
                say(f"not filed: python tools/data/corpus.py add {out}")
            if status == QUIT:
                break
    except KeyboardInterrupt:
        say("quit")
    finally:
        idle.close()
        screen.close()
    return 0
