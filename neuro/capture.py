"""Game window capture, normalized to the game's native 1366x768.

Classic World renders 1366x768 and scales it to fill the screen (pillarboxed on wide monitors), so every frame
is cropped to the game picture and scaled back to 1366x768: one set of coordinates on any monitor.
The standard setup (PLAN-perception.md, 2026-11-16) is the game WINDOWED with a client area of exactly 1366x768:
then the picture is the game's own pixels and nothing is resized (`Screen.describe()` says which it is).

Several monitors (2026-12-04): dxcam duplicates ONE output (a monitor) and takes a region in that output's own
coordinates, so the camera is made on the output that holds the whole game picture (`pick_output`, `region_on`) and
follows the window when it is moved to another one (`calibrate()`, called by runtime/window.py's re-aim). A picture
that is not whole on one monitor is grabbed by mss, and the start-up line says why.
"""
import atexit
import ctypes
import time
from ctypes import wintypes

import cv2
import mss
import numpy as np

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SetProcessDPIAware()
W, H = 1366, 768


def find_window(title: str = "MapleStory"):
    return user32.FindWindowW(None, title)


def client_box(hwnd) -> dict:
    r = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    p = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(p))
    return {"left": p.x, "top": p.y, "width": r.right, "height": r.bottom}


def game_columns(raw: np.ndarray) -> tuple[int, int]:
    """x-range of the game picture inside the black pillarbox bars.
    pkg_sight6: 'any lit pixel in the column' let something small in a bar at startup (cursor, popup) widen the
    crop by ~34 px -> the whole frame squeezed 1.3 %, quickslots 13 px off, potions read as gone, bot stopped.
    Now a column belongs to the game only if a good share of its rows is lit, and the width is the game's
    1366:768 shape at this height; if the lit columns don't match that width, the game is centred (pillarboxing
    is symmetric).
    No bars at all (the client area has the game's shape: the native 1366x768 window) -> the whole width, never
    measured: 2026-11-16 a dark left edge column (Ant Tunnel IV, Dangerous Steam) read as 'bar' moved the crop to
    (1, 1367) - every pixel 1 px left of its place, the last column from outside the window (the EXP text '1 px
    left', the backgrounds' offset fitted as 682 instead of 683)."""
    h, w = raw.shape[:2]
    want = min(w, round(h * W / H))
    centred = ((w - want) // 2, (w - want) // 2 + want)
    if want == w:
        return centred
    lit = np.where((raw.max(axis=2) > 12).mean(axis=0) > 0.3)[0]
    if len(lit) == 0 or abs((int(lit[-1]) + 1 - int(lit[0])) - want) > 2:
        return centred                      # (a dark game edge, or something tall lit in a bar)
    return int(lit[0]), int(lit[0]) + want


def normalize(raw: np.ndarray) -> np.ndarray:
    """The game picture as 1366x768. Already that size (the native window): the same pixels, untouched - only made
    contiguous (dxcam's frame is: no copy; an mss crop is a view into the grab: copied)."""
    if raw.shape[:2] == (H, W):
        return np.ascontiguousarray(raw)
    return cv2.resize(raw, (W, H), interpolation=cv2.INTER_AREA)


def picture(cols: tuple, height: int | None, kind: str) -> str:
    """The run log's line about the captured picture: where it is, its size, and whether it gets resized."""
    if height is None:
        return f"game picture at x {cols} ({kind})"
    w = cols[1] - cols[0]
    how = "native (no resize)" if (w, height) == (W, H) else f"-> resized to {W}x{H}"
    return f"game picture at x {cols}, {w}x{height} {how} ({kind})"


def pick_output(pic: tuple, monitors: list) -> int | None:
    """Which monitor holds the WHOLE picture? `pic` and each monitor are (left, top, right, bottom) on the desktop
    (a monitor left of or above the primary has negative coordinates). None: it spans two, or hangs off all."""
    for i, (left, top, right, bottom) in enumerate(monitors):
        if left <= pic[0] and top <= pic[1] and pic[2] <= right and pic[3] <= bottom:
            return i
    return None


def region_on(pic: tuple, monitor: tuple) -> tuple:
    """The picture's rectangle relative to its monitor's own origin: what dxcam's `region` expects (it checks
    0 <= left < right <= the output's width, the same for the height)."""
    return (pic[0] - monitor[0], pic[1] - monitor[1], pic[2] - monitor[0], pic[3] - monitor[1])


def output_name(device: int, output: int, monitor: tuple) -> str:
    """The monitor in the start-up line: 'output 1, 1366x768 at 3440,0' (its dxcam index, size, desktop origin)."""
    which = f"output {output}" if device == 0 else f"device {device} output {output}"
    return f"{which}, {monitor[2] - monitor[0]}x{monitor[3] - monitor[1]} at {monitor[0]},{monitor[1]}"


def dxgi_outputs() -> list:
    """dxcam's outputs that are part of the desktop, as (device index, output index, desktop rectangle) - read
    again from DXGI at every call (dxcam lists them once, at import). The indices are `dxcam.create`'s."""
    import dxcam
    outs = []
    for d, row in enumerate(getattr(dxcam, "__factory").outputs):
        for o, out in enumerate(row):
            out.update_desc()
            if out.attached_to_desktop:
                r = out.desc.DesktopCoordinates
                outs.append((d, o, (r.left, r.top, r.right, r.bottom)))
    return outs


_cams: dict = {}        # (device, output) -> its dxcam camera, kept for the life of the process


def camera(device: int, output: int):
    """The one dxcam camera of an output: made at first use, then only stopped and started again, never released.
    dxcam 0.3.0's `release()` (also run when a camera is dropped: its `__del__`) calls Release() on its duplicator
    and its staging texture and then drops the comtypes pointers, which release them once more - measured
    2026-12-04: it owns 1 and 2 references, and gives back 2 and 3. That was the pair of 'Exception ignored in
    _compointer_base.__del__ ... access violation' tracebacks after a failed start."""
    cam = _cams.get((device, output))
    if cam is None:
        import dxcam
        if not _cams:
            atexit.register(_retire)
        cam = _cams[device, output] = dxcam.create(device_idx=device, output_idx=output, output_color="BGR")
    return cam


def _retire():
    """At exit: stop every camera and mark it released, so that dxcam's `__del__` does not run its `release()`
    (see `camera`); comtypes gives each COM object back once itself."""
    for cam in _cams.values():
        try:
            cam.stop()
            cam._is_released = True
        except Exception:                           # noqa: BLE001
            pass


class Screen:
    """Latest game frame as BGR 1366x768. Uses DXGI desktop duplication (dxcam) of the monitor the game is on
    when it can, else mss. `kind` is which; `note` is the monitor (dxcam) or why not dxcam (mss)."""

    def __init__(self, hwnd, dxcam: bool = True):
        """`dxcam` False: mss only (`watch`: a hunt's dxcam in another process stays untouched)."""
        self.hwnd = hwnd
        self.use_dxcam = dxcam
        self._mss = mss.MSS()
        self.cam, self.kind, self.note = None, "mss", ""
        self.calibrate()

    def check(self) -> tuple[str, dict | None]:
        """Is the capture still aimed at the game? -> (state, the client box now):
        'ok' the box is the one calibrate() aimed at; 'moved' same size, another place (calibrate() re-aims);
        'size' the client area is not 1366x768 (resized, minimized = 0x0); 'gone' no such window any more.
        ~1 microsecond: the loops ask around every grab (runtime/window.py). 2026-11-16, Dark Cave recording
        084719_1: the window was dragged 30 px left / 22 px up over 1.15 s and the capture kept the old place for
        the remaining 60 s - nothing looked."""
        if not user32.IsWindow(self.hwnd):
            return "gone", None
        box = client_box(self.hwnd)
        if (box["width"], box["height"]) != (W, H):
            return "size", box
        return ("ok" if box == self.box else "moved"), box

    def calibrate(self):
        """Find the game picture (inside the pillarbox bars) and capture just that. Must run while the game is in
        front: measured with another window on top, the bars aren't black and the whole desktop gets squeezed
        into the frame (manual serve 2026-11-01: HP/EXP misread, no name tag, nothing found)."""
        self.box = client_box(self.hwnd)
        raw = np.asarray(self._mss.grab(self.box))[:, :, :3]
        self.cols = game_columns(raw)
        self.close()
        self.cam, self.kind, self.note = None, "mss", ""
        if not self.use_dxcam:
            return self.cols
        pic = (self.box["left"] + self.cols[0], self.box["top"],
               self.box["left"] + self.cols[1], self.box["top"] + self.box["height"])
        try:
            outs = dxgi_outputs()
            monitors = [m for _, _, m in outs]
            i = pick_output(pic, monitors)
            if i is None:                           # no camera is made: nothing to clean up
                on = sum(1 for m in monitors if pic[0] < m[2] and m[0] < pic[2] and pic[1] < m[3] and m[1] < pic[3])
                where = f"spans {on} monitors" if on > 1 else "is not whole on a monitor"
                self.note = (f"the game picture at ({pic[0]}, {pic[1]}) {where}: dxcam grabs one monitor - move "
                             f"the window fully onto one")
                return self.cols
            device, output, monitor = outs[i]
            self.cam = camera(device, output)
            self.cam.start(region=region_on(pic, monitor), target_fps=60, video_mode=True)
            time.sleep(0.3)
            f = self.cam.get_latest_frame()
            if f is None or f.max() < 10:
                raise RuntimeError("dxcam returned an empty frame")
            self.kind, self.note = "dxcam", output_name(device, output, monitor)
        except Exception as e:                      # noqa: BLE001 - any failure: fall back to mss
            self.close()                            # stopped and kept (`camera`): dropping it is what crashed
            self.cam, self.kind, self.note = None, "mss", str(e)
        return self.cols

    def grab(self) -> np.ndarray:
        if self.cam is not None:
            return normalize(self.cam.get_latest_frame())
        raw = np.asarray(self._mss.grab(self.box))[:, :, :3]
        return normalize(raw[:, self.cols[0]:self.cols[1]])

    def describe(self) -> str:
        return picture(self.cols, self.box["height"], self.kind)

    def source(self) -> str:
        """'dxcam (output 1, 1366x768 at 3440,0)' / 'mss (why not dxcam)': the start-up line and the re-aim's."""
        return f"{self.kind} ({self.note})" if self.note else self.kind

    def cursor(self):
        """Mouse position in frame coordinates, or None when outside the game picture."""
        p = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(p))
        s = self.box["height"] / H
        x, y = (p.x - self.box["left"] - self.cols[0]) / s, (p.y - self.box["top"]) / s
        return (x, y) if 0 <= x < W and 0 <= y < H else None

    def close(self):
        if self.cam is not None:
            try:
                self.cam.stop()
            except Exception:                       # noqa: BLE001
                pass
