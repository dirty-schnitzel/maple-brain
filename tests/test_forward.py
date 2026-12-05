"""The user's keys through the board (maplebrain/forward.py): the rule on hook events, no hook and no board."""
from maplebrain.forward import BACK, KEYS, USAGE, Forwarder
from maplebrain.keyboard import EXTENDED, SCAN
from maplebrain.leonardo import CODES, DEADMAN
from test_leonardo import link

Q, LEFT, TAB = (SCAN["q"], False), (EXTENDED["left"], True), (0x0F, False)


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def rig():
    leo, ser, _ = link()
    clock = Clock()
    return Forwarder(leo, clock=clock), leo, ser, clock


def firmware_usage(k: int):
    """leonardo_hid.ino `usageOf`: a key code -> (usage, modifier bit)."""
    if k >= 136:
        return k - 136, 0
    if k >= 128:
        return 0, 1 << (k - 128)
    c = chr(k)
    if "a" <= c <= "z":
        return 4 + k - ord("a"), 0
    if "1" <= c <= "9":
        return 30 + k - ord("1"), 0
    return {"0": 39, " ": 44}.get(c, 0), 0


def test_every_key_reaches_the_firmware_as_its_own_usage():
    """The table and the firmware agree, also for the keys the bot knows by name (they keep the bot's code)."""
    for key, code in KEYS.items():
        usage, mod = firmware_usage(code)
        want = USAGE[key]
        assert (usage, mod) == ((0, 1 << (want - 0xE0)) if want >= 0xE0 else (want, 0)), key
    for name, code in CODES.items():
        key = (SCAN[name], False) if name in SCAN else (EXTENDED[name], True)
        assert KEYS[key] == code and key in BACK[code]
    assert len(set(USAGE.values())) == len(USAGE) - 1          # right shift is reported two ways, nothing else twice


def test_a_press_is_swallowed_and_typed_by_the_board_whose_key_comes_through():
    fwd, leo, ser, clock = rig()
    assert fwd.event(*Q, up=False) is True                     # the user's key-down: swallowed
    assert ser.frames() == [("D", ord("q"), 0)]
    clock.t += 0.005
    assert fwd.event(*Q, up=False) is False                    # the board's: through
    clock.t += 0.08
    assert fwd.event(*Q, up=True) is True                      # the user let go
    clock.t += 0.005
    assert fwd.event(*Q, up=True) is False                     # the board's key-up
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)]
    assert fwd.n["forwarded"] == 2 and fwd.n["echo"] == 2 and not fwd.phys and not leo.user


def test_a_key_outside_the_bots_names_goes_by_usage():
    fwd, leo, ser, _ = rig()
    assert fwd.event(*TAB, up=False) is True
    assert ser.frames() == [("D", 0x2B + 136, 0)]


def test_a_quick_tap_released_before_the_boards_key_came_back():
    fwd, leo, ser, clock = rig()
    assert fwd.event(*Q, up=False) is True
    clock.t += 0.002
    assert fwd.event(*Q, up=True) is True                      # the user's key-up, before any echo
    assert fwd.event(*Q, up=False) is False                    # the board's down
    assert fwd.event(*Q, up=True) is False                     # the board's up
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)]


def test_auto_repeat_comes_in_pairs_and_one_of_each_pair_goes_through():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    clock.t += 0.005
    fwd.event(*Q, up=False)                                    # the echo
    ser.out.clear()
    got = []
    for _ in range(5):                                         # both keyboards repeat, 5 ms apart, every 33 ms
        clock.t += 0.028
        got.append(fwd.event(*Q, up=False))
        clock.t += 0.005
        got.append(fwd.event(*Q, up=False))
    assert got == [True, False] * 5
    assert ser.frames() == []                                  # a repeat is never typed again
    assert fwd.n["repeat_through"] == 5 and fwd.n["repeat_swallowed"] == 5


def test_a_lone_repeat_stays_swallowed():
    """One keyboard's repeat without its partner (the board does not hold the key, or lost its repeat)."""
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    fwd.event(*Q, up=False)
    for _ in range(3):
        clock.t += 0.033
        assert fwd.event(*Q, up=False) is True


def test_the_bots_keys_and_their_repeats_go_through():
    fwd, leo, ser, clock = rig()
    leo.send("left", False)                                    # the bot
    clock.t += 0.005
    assert fwd.event(*LEFT, up=False) is False                 # its echo
    clock.t += 0.5
    assert fwd.event(*LEFT, up=False) is False                 # the board's auto-repeat of a key the bot holds
    leo.send("left", True)
    assert fwd.event(*LEFT, up=True) is False
    assert fwd.n["forwarded"] == 0 and not fwd.phys


def test_the_bots_release_all_leaves_the_users_keys_down():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)                                    # the user holds q
    fwd.event(*Q, up=False)
    leo.send("left", False)
    fwd.event(*LEFT, up=False)
    ser.out.clear()
    leo.release_all()
    assert ser.frames() == [("U", CODES["left"], 0)]           # not 'R': q stays down
    assert fwd.event(*LEFT, up=True) is False                  # the board's key-up comes through
    assert leo.user == {ord("q")} and leo.down == set()
    leo.send_code(ord("q"), True)
    ser.out.clear()
    leo.release_all()
    assert ser.frames() == [("R", 0, 0)]                       # nobody else holds a key: the firmware's release-all


def test_one_key_held_by_both_is_released_by_the_last_one():
    fwd, leo, ser, clock = rig()
    leo.send("left", False)
    fwd.event(*LEFT, up=False)                                 # echo
    assert fwd.event(*LEFT, up=False) is False                 # the user presses it too: taken for the board's repeat
    leo.send_code(CODES["left"], False)                        # (if the user's press were known: no second key-down)
    leo.send("left", True)                                     # the bot lets go: the user still holds it
    assert ser.frames() == [("D", CODES["left"], 0)]
    leo.send_code(CODES["left"], True)
    assert ser.frames()[-1] == ("U", CODES["left"], 0)


def test_the_dead_mans_key_ups_go_through():
    fwd, leo, ser, clock = rig()
    leo.send("left", False)
    fwd.event(*LEFT, up=False)
    clock.t += 1.1
    assert fwd.event(*LEFT, up=True) is False                  # the board let go by itself: not the user's
    leo.on_answer(0, DEADMAN)
    assert leo.held() == set()


def test_an_echo_that_never_came_is_forgotten():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)                                    # typed by the board, but the key never comes back
    clock.t += 0.5
    assert fwd.event(*Q, up=True) is True                      # the user's key-up is still the user's
    clock.t += 0.5
    assert fwd.event(*Q, up=False) is True                     # and a new press is a new press, not an old echo
    assert fwd.n["echo_expired"] == 2


def test_injected_and_unknown_keys_and_a_dead_link_pass_untouched():
    fwd, leo, ser, clock = rig()
    assert fwd.event(*Q, up=False, injected=True) is False
    assert fwd.event(0x45, False, up=False) is False           # Pause: not forwarded
    assert ser.frames() == []
    fwd.event(*Q, up=False)
    ser.fail = True
    leo.send("left", False)                                    # the cable is out
    assert leo.ok is False
    assert fwd.event(*TAB, up=False) is False and fwd.event(*Q, up=True) is False
    assert not fwd.phys


def test_stop_lets_go_of_what_the_user_holds():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    ser.out.clear()
    fwd.stop()
    assert ser.frames() == [("U", ord("q"), 0)] and not leo.user
