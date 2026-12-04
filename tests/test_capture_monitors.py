"""dxcam on whichever monitor holds the game (capture.py: pick_output, region_on, Screen.calibrate).

2026-12-04: the game on the second monitor (1366x768, right of the 3440x1440 primary) -> dxcam was created on the
primary, refused the region ("Invalid Region: Region should be in 3440x1440") and every hunt ran on mss at 31-33 ms
a tick; the camera dropped after the failure left two comtypes access-violation tracebacks."""
from types import SimpleNamespace

import numpy as np
import pytest

import maplebrain.capture as capture
from maplebrain.capture import output_name, pick_output, region_on

BIG = (0, 0, 3440, 1440)                                 # the primary
RIGHT = (3440, 0, 4806, 768)                             # the second monitor, set to 1366x768, right of it
LEFT = (-1366, 200, 0, 968)                              # the same monitor placed left: negative coordinates
OUTS_RIGHT = [(0, 0, BIG), (0, 1, RIGHT)]
OUTS_LEFT = [(0, 0, BIG), (0, 1, LEFT)]


def rects(outs):
    return [r for _, _, r in outs]


# ---------------------------------------------------------------- which monitor, and the region on it
def test_game_window_on_the_primary():
    pic = (1037, 336, 2403, 1104)                        # a 1366x768 window somewhere on the big monitor
    assert pick_output(pic, rects(OUTS_RIGHT)) == 0
    assert region_on(pic, BIG) == (1037, 336, 2403, 1104)


def test_game_filling_the_second_monitor_to_the_right():
    assert pick_output(RIGHT, rects(OUTS_RIGHT)) == 1
    assert region_on(RIGHT, RIGHT) == (0, 0, 1366, 768)   # relative to that monitor's own origin


def test_game_on_a_monitor_to_the_left_with_negative_coordinates():
    assert pick_output(LEFT, rects(OUTS_LEFT)) == 1
    assert region_on(LEFT, LEFT) == (0, 0, 1366, 768)
    big_left = [(-3440, 0, 0, 1440), (0, 0, 1366, 768)]  # the big one left of a primary 1366x768
    pic = (-2400, 300, -1034, 1068)
    assert pick_output(pic, big_left) == 0
    assert region_on(pic, big_left[0]) == (1040, 300, 2406, 1068)


def test_a_picture_spanning_two_monitors_has_no_output():
    assert pick_output((3000, 100, 4366, 868), rects(OUTS_RIGHT)) is None      # across the shared edge
    assert pick_output((-600, 300, 766, 1068), rects(OUTS_LEFT)) is None
    assert pick_output((3439, 0, 4805, 768), rects(OUTS_RIGHT)) is None        # one column on the other monitor


def test_a_picture_partly_off_every_monitor_has_no_output():
    assert pick_output((3440, 100, 4806, 868), rects(OUTS_RIGHT)) is None      # 100 px below the second monitor
    assert pick_output((0, 0, 1366, 768), []) is None


def test_the_region_is_inside_the_output_dxcam_validates_against():
    """dxcam: `width >= right > left >= 0 and height >= bottom > top >= 0`, in the output's own coordinates."""
    for pic, outs in [((1037, 336, 2403, 1104), OUTS_RIGHT), (RIGHT, OUTS_RIGHT), (LEFT, OUTS_LEFT)]:
        mon = rects(outs)[pick_output(pic, rects(outs))]
        left, top, right, bottom = region_on(pic, mon)
        assert mon[2] - mon[0] >= right > left >= 0 and mon[3] - mon[1] >= bottom > top >= 0
        assert (right - left, bottom - top) == (1366, 768)


def test_the_start_up_line_names_the_monitor():
    assert output_name(0, 1, RIGHT) == "output 1, 1366x768 at 3440,0"
    assert output_name(0, 0, BIG) == "output 0, 3440x1440 at 0,0"
    assert output_name(0, 1, LEFT) == "output 1, 1366x768 at -1366,200"
    assert output_name(1, 0, RIGHT) == "device 1 output 0, 1366x768 at 3440,0"  # a monitor on a second adapter


# ---------------------------------------------------------------- Screen.calibrate with fake monitors and cameras
class Cam:
    def __init__(self, key, fail=None):
        self.key, self.fail, self.calls, self.running = key, fail, [], False

    def start(self, region, target_fps, video_mode):
        self.calls.append(("start", region))
        if self.fail == "start":
            raise ValueError("Invalid Region: Region should be in 3440x1440")
        self.running = True

    def get_latest_frame(self):
        return np.zeros((768, 1366, 3), np.uint8) if self.fail == "black" else np.full((768, 1366, 3), 90, np.uint8)

    def stop(self):
        self.calls.append(("stop",))
        self.running = False

    def release(self):                                   # dxcam 0.3.0's release() is what crashes: never called
        raise AssertionError("release() called")


@pytest.fixture
def rig(monkeypatch):
    r = SimpleNamespace(box={"left": 3440, "top": 0, "width": 1366, "height": 768}, outs=list(OUTS_RIGHT),
                        cams={}, fail=None, made=[])
    grab = lambda box: np.full((box["height"], box["width"], 4), 90, np.uint8)  # noqa: E731

    def camera(d, o):
        if (d, o) not in r.cams:
            r.cams[d, o] = Cam((d, o), r.fail)
            r.made.append((d, o))
        return r.cams[d, o]

    monkeypatch.setattr(capture, "mss", SimpleNamespace(MSS=lambda: SimpleNamespace(grab=grab)))
    monkeypatch.setattr(capture, "client_box", lambda hwnd: dict(r.box))
    monkeypatch.setattr(capture, "dxgi_outputs", lambda: list(r.outs))
    monkeypatch.setattr(capture, "camera", camera)
    monkeypatch.setattr(capture.time, "sleep", lambda s: None)
    return r


def test_dxcam_is_started_on_the_second_monitor_with_a_region_of_its_own(rig):
    s = capture.Screen(1)
    assert rig.made == [(0, 1)] and rig.cams[0, 1].calls == [("start", (0, 0, 1366, 768))]
    assert (s.kind, s.note) == ("dxcam", "output 1, 1366x768 at 3440,0")
    assert s.source() == "dxcam (output 1, 1366x768 at 3440,0)"
    assert s.describe() == "game picture at x (0, 1366), 1366x768 native (no resize) (dxcam)"
    assert s.grab().shape == (768, 1366, 3)


def test_dxcam_on_the_big_monitor_as_a_window(rig):
    rig.box.update(left=1037, top=336)
    s = capture.Screen(1)
    assert rig.cams[0, 0].calls == [("start", (1037, 336, 2403, 1104))]
    assert s.source() == "dxcam (output 0, 3440x1440 at 0,0)"
    assert "1366x768 native (no resize)" in s.describe()


def test_the_camera_follows_the_window_to_the_other_monitor_and_back(rig):
    s = capture.Screen(1)
    rig.box.update(left=1037, top=336)                   # dragged onto the big monitor; Aim.ok() calls calibrate()
    s.calibrate()
    assert rig.cams[0, 1].calls == [("start", (0, 0, 1366, 768)), ("stop",)] and not rig.cams[0, 1].running
    assert rig.cams[0, 0].calls == [("start", (1037, 336, 2403, 1104))] and s.cam is rig.cams[0, 0]
    assert s.source() == "dxcam (output 0, 3440x1440 at 0,0)"
    rig.box.update(left=3440, top=0)                     # and back: the same camera object again, none made
    s.calibrate()
    assert rig.made == [(0, 1), (0, 0)] and s.cam is rig.cams[0, 1] and rig.cams[0, 1].running
    assert not rig.cams[0, 0].running
    assert s.source() == "dxcam (output 1, 1366x768 at 3440,0)"


def test_a_move_on_the_same_monitor_restarts_the_same_camera(rig):
    rig.box.update(left=1037, top=336)
    s = capture.Screen(1)
    rig.box.update(left=1007, top=314)
    s.calibrate()
    assert rig.made == [(0, 0)]
    assert rig.cams[0, 0].calls == [("start", (1037, 336, 2403, 1104)), ("stop",), ("start", (1007, 314, 2373, 1082))]


def test_a_window_spanning_two_monitors_falls_back_to_mss_and_says_so(rig):
    rig.box.update(left=3000, top=100)
    s = capture.Screen(1)
    assert rig.made == [] and s.cam is None              # no camera is even created
    assert s.kind == "mss" and "spans 2 monitors" in s.note and "(3000, 100)" in s.note
    assert s.grab().shape == (768, 1366, 3)
    rig.box.update(left=3440, top=0)                     # moved fully onto the second monitor: dxcam again
    s.calibrate()
    assert s.source() == "dxcam (output 1, 1366x768 at 3440,0)"


def test_a_window_partly_off_the_desktop_falls_back_to_mss(rig):
    rig.box.update(left=3440, top=100)
    s = capture.Screen(1)
    assert rig.made == [] and s.kind == "mss" and "not whole on a monitor" in s.note


@pytest.mark.parametrize("fail, why", [("start", "Invalid Region"), ("black", "empty frame")])
def test_a_failed_camera_is_stopped_and_kept_never_released(rig, fail, why):
    rig.fail = fail
    s = capture.Screen(1)
    cam = rig.cams[0, 1]
    assert s.cam is None and s.kind == "mss" and why in s.note
    assert cam.calls[-1] == ("stop",) and not cam.running   # and Cam.release() raises: it was not called
    assert s.grab().shape == (768, 1366, 3)


def test_mss_only_never_asks_for_the_outputs(rig, monkeypatch):
    monkeypatch.setattr(capture, "dxgi_outputs", lambda: pytest.fail("dxgi_outputs() called"))
    s = capture.Screen(1, dxcam=False)
    assert rig.made == [] and (s.kind, s.note) == ("mss", "")


def test_close_stops_the_camera(rig):
    s = capture.Screen(1)
    s.close()
    assert rig.cams[0, 1].calls[-1] == ("stop",)
