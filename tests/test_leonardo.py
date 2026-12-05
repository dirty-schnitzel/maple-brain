"""Keys through the Arduino Leonardo (maplebrain/leonardo.py): the frames on the wire, no board needed."""
import pytest

from maplebrain import keyboard
from maplebrain.leonardo import CODES, DEADMAN, Leonardo, frame


class FakeSerial:
    def __init__(self):
        self.out = bytearray()
        self.fail = False
        self.closed = False

    def write(self, b):
        if self.fail:
            raise OSError("the cable is out")
        self.out += b

    def read(self, n):
        return b""

    def close(self):
        self.closed = True

    def frames(self):
        """[(op, a, b)] of everything written, each frame's start byte and checksum checked."""
        got = []
        for i in range(0, len(self.out), 6):
            f = self.out[i:i + 6]
            assert f[0] == 0xA5
            assert f[0] ^ f[1] ^ f[2] ^ f[3] ^ f[4] == f[5]
            got.append((chr(f[1]), f[2], f[3]))
        return got


def link(tick_ms=0.0):
    ser = FakeSerial()
    leo = Leonardo("COMx", tick_ms=tick_ms, serial_port=ser, threads=False, say=lambda s: None)
    start = ser.frames()
    ser.out.clear()
    return leo, ser, start


def test_every_key_the_bot_knows_has_a_code():
    for name in list(keyboard.SCAN) + list(keyboard.EXTENDED):
        assert name in CODES, name
    assert CODES["left"] == 0xD8 and CODES["right"] == 0xD7 and CODES["up"] == 0xDA and CODES["down"] == 0xD9
    assert CODES["q"] == ord("q") and CODES["1"] == ord("1") and CODES["space"] == 0x20
    assert CODES["shift"] == 0x81 and CODES["ctrl"] == 0x80 and CODES["alt"] == 0x82
    assert CODES["f1"] == 0xC2 and CODES["f10"] == 0xCB and CODES["pagedown"] == 0xD6


def test_frame_layout():
    f = frame("D", 0x71, 0, 7)
    assert f[:5] == bytes([0xA5, ord("D"), 0x71, 0, 7]) and f[5] == 0xA5 ^ ord("D") ^ 0x71 ^ 7


def test_start_releases_everything_then_sets_the_mode():
    _, _, start = link()
    assert start == [("R", 0, 0), ("T", 0, 15)]
    _, _, start = link(tick_ms=7.5)
    assert start == [("R", 0, 0), ("T", 1, 15)]
    _, _, start = link(tick_ms=4.0)
    assert start == [("R", 0, 0), ("T", 1, 8)]


def test_down_and_up_go_out_once():
    leo, ser, _ = link()
    leo.send("q", False)
    leo.send("q", False)          # the KeyDriver's repeat of a held key: Windows repeats a real keyboard itself
    leo.send("left", False)
    leo.send("q", True)
    leo.send("q", True)
    assert ser.frames() == [("D", ord("q"), 0), ("D", 0xD8, 0), ("U", ord("q"), 0)]
    assert leo.down == {"left"}


def test_the_dead_man_forgets_what_was_down():
    leo, ser, _ = link()
    leo.send("q", False)
    ser.out.clear()
    leo.on_answer(0, DEADMAN)     # the firmware let go of everything
    assert leo.down == set() and leo.deadman == 1
    leo.send("q", False)
    assert ser.frames() == [("D", ord("q"), 0)]


def test_release_all_and_close():
    leo, ser, _ = link(tick_ms=7.5)
    leo.send("q", False)
    ser.out.clear()
    leo.release_all()
    assert ser.frames() == [("R", 0, 0)] and leo.down == set()
    ser.out.clear()
    leo.close()
    assert ser.frames()[0] == ("R", 0, 0) and ser.closed


def test_a_dead_link_does_not_raise_and_is_not_ok():
    leo, ser, _ = link()
    assert leo.ok
    ser.fail = True
    leo.send("q", False)
    assert not leo.ok and "cable" in leo.error


def test_an_unknown_key_is_refused():
    leo, _, _ = link()
    with pytest.raises(KeyError):
        leo.send("f13", False)


def test_keyboard_sends_through_the_sender():
    leo, ser, _ = link()
    keyboard.use_sender(leo)
    try:
        keyboard._send("right", False)
        keyboard._send("right", True)
    finally:
        keyboard.use_sender(None)
    assert ser.frames() == [("D", 0xD7, 0), ("U", 0xD7, 0)]


def test_stats_of_one_hunt_count_from_its_mark():
    """serve stays loaded over many hunts: a hunt's log line counts only what happened since its own mark."""
    leo, ser, _ = link()
    leo.send("q", False)                       # an earlier hunt
    leo.on_answer(1, 0)
    mark = leo.mark()
    leo.send("left", False)
    leo.send("left", True)
    leo.on_answer(2, 0)
    leo.on_answer(3, 2)                        # refused
    leo.on_answer(0, DEADMAN)
    assert leo.stats(mark) == "arduino COMx: 2 commands, 1 answered, 1 refused, dead-man 1"
    assert leo.stats().startswith(f"arduino COMx: {leo.sent} commands, 2 answered, 1 refused, dead-man 1")


def test_keyboard_sender_stats():
    assert keyboard.sender_mark() is None and keyboard.sender_stats(None) == ""      # SendInput: no line
    leo, ser, _ = link()
    keyboard.use_sender(leo)
    try:
        mark = keyboard.sender_mark()
        keyboard._send("right", False)
        assert keyboard.sender_stats(mark) == "arduino COMx: 1 commands, 0 answered, 0 refused, dead-man 0"
        ser.fail = True
        keyboard._send("right", True)
        assert "LINK LOST" in keyboard.sender_stats(mark)
    finally:
        keyboard.use_sender(None)


def test_stats_name_the_tick_mode():
    """A hunt's log must say how its keys were sent: at once, or on the firmware's own clock."""
    leo, _, _ = link(tick_ms=7.5)
    assert leo.stats(leo.mark()) == "arduino COMx, 7.5 ms tick: 0 commands, 0 answered, 0 refused, dead-man 0"
