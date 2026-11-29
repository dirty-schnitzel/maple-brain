"""maplebrain/track/events.py (PLAN-tracker step 5): casts confirmed by the MP step (holds, two in one repaint, the
server's show-back), hits by us / another from the HP meter and the hit pose against our windows and reach, the
death's credit and our share of the damage, the HUD steps' causes, the other trackers' events passed through.
JenkinsJob's real profile and Skill.img (q Power Strike MP 12, w Slash Blast MP 13 HP 15, e Rush MP 35); a Bubbling
(kind 14: 28 EXP, die1 180 / 180 / 180 / 300 ms)."""
from types import SimpleNamespace

import pytest

from maplebrain import profile
from maplebrain.config import Config
from maplebrain.gamedata import load_skills
from maplebrain.track import facts as registry
from maplebrain.track.events import Events

DT = 1 / 60
BUB = 14
INFO = {BUB: {"info": {"exp": 28}, "frames": {"stand": [{"lt": [-27, -43], "rb": [24, 0]}],
                                               "move": [{"lt": [-27, -43], "rb": [24, 0]}],
                                               "die1": [{"delay": 180}, {"delay": 180}, {"delay": 180}, {"delay": 300}]}}}


@pytest.fixture(scope="module")
def made():
    p = profile.load("JenkinsJob")
    sk = load_skills()
    f = registry.base(Config())
    registry.add_profile(f, p, sk)
    return p, sk, f.get("us.stance_ms")


def new(made):
    p, sk, st = made
    return Events(p, sk, INFO, st, Config().events)


def mob(tid=1, x=560.0, y=300.0, pose="move_0", seen=True, hp=None, hp_t=None, state="live", facing=-1):
    return SimpleNamespace(id=tid, kind=BUB, confirmed=True, state=state, x=x, y=y, seen=seen, pose=pose,
                           facing=facing, hp=hp, hp_t=hp_t, hits=0, last_hit_t=None, last_hit_by=None)


class World:
    """Frames at 60 a second: our feet at (500, 300) facing right, the HUD as set, the mobs as a function of t."""

    def __init__(self, ev, mp=100, hp=500):
        self.ev, self.t, self.hud = ev, 0.0, {"hp": [hp, 1000], "mp": [mp, 200], "exp": 0}
        self.keys, self.out, self.mobs = [{"t": 0.001, "key": "right", "down": True},
                                          {"t": 0.002, "key": "right", "down": False}], [], lambda t: []
        self.tev = []

    def press(self, key, t=None, up=0.08):
        t = self.t + 0.002 if t is None else t
        self.keys += [{"t": t, "key": key, "down": True}] + ([{"t": t + up, "key": key, "down": False}] if up else [])

    def run(self, until, **steps):
        """Run frames to `until`; `steps` = {"mp_at": [(t, delta)], "hp_at": ..., "exp_at": ...} applied on the
        first frame at or after each t."""
        todo = {k[:-3]: sorted(v) for k, v in steps.items()}
        while self.t < until:
            self.t = round(self.t + DT, 6)
            for stat, lst in todo.items():
                while lst and lst[0][0] <= self.t:
                    _, d = lst.pop(0)
                    if stat == "exp":
                        self.hud["exp"] += d
                    else:
                        self.hud[stat] = [self.hud[stat][0] + d, self.hud[stat][1]]
            ks = [k for k in self.keys if k["t"] <= self.t]
            self.keys = [k for k in self.keys if k["t"] > self.t]
            ms = self.mobs(self.t)
            evs = [e for e in self.tev if e["t"] <= self.t]
            self.tev = [e for e in self.tev if e["t"] > self.t]
            self.out += self.ev.update(self.t, ks, {"hp": list(self.hud["hp"]), "mp": list(self.hud["mp"]),
                                                    "exp": self.hud["exp"]}, (500.0, 300.0), "stand", ms, evs)
        return self.out

    def of(self, kind):
        return [e for e in self.out if e["ev"] == kind]


# ------------------------------------------------------------------ cast
def test_a_key_down_confirmed_by_its_mp_step_is_one_cast_at_the_key_down(made):
    w = World(new(made))
    w.run(0.5)
    w.press("q", 0.6)
    w.run(2.0, mp_at=[(0.75, -12)])
    c = w.of("cast")
    assert len(c) == 1 and c[0]["key"] == "q" and c[0]["skill"] == "Power Strike" and c[0]["t"] == 0.6
    assert [e["cause"] for e in w.of("mp")] == ["cast q"]


def test_a_key_down_with_no_mp_step_is_no_cast(made):
    w = World(new(made))
    w.press("q", 0.6)
    w.run(2.0)
    assert w.of("cast") == []
    assert w.ev.casts.presses[0][2] == "none"


def test_a_key_down_inside_the_swing_is_not_a_cast(made):
    w = World(new(made))
    w.press("q", 0.6)
    w.press("q", 1.0)                           # 0.4 s later: inside the rule's stab (0.842 s)
    w.run(3.0, mp_at=[(0.75, -12)])
    assert [p[2] for p in w.ev.casts.presses] == ["cast", "in swing"]
    assert len(w.of("cast")) == 1


def test_a_held_key_casts_again_at_the_rule_s_rhythm(made):
    w = World(new(made))
    w.press("q", 0.6, up=None)                  # held down, never let go
    w.run(4.0, mp_at=[(0.78, -12), (1.65, -12), (2.52, -12)])
    c = w.of("cast")
    assert [x["how"] for x in c] == ["key", "held", "held"]
    s = w.ev.rules["q"]
    assert c[1]["t"] == pytest.approx(0.6 + sum(s.swing) / 2, abs=1e-3)


def test_a_held_key_let_go_casts_no_more(made):
    w = World(new(made))
    w.press("q", 0.6, up=0.2)
    w.run(4.0, mp_at=[(0.78, -12), (1.65, -12)])
    assert [x["how"] for x in w.of("cast")] == ["key"]
    assert w.of("mp")[1]["cause"] == "other"


def test_two_casts_in_one_repaint_are_two(made):
    w = World(new(made))
    w.press("q", 0.6, up=None)
    w.run(4.0, mp_at=[(1.70, -24)])             # the first cast's step painted over with the hold's next
    assert len(w.of("cast")) == 2
    assert "2 casts q in one repaint" in w.of("mp")[0]["cause"]


def test_a_cost_shown_back_by_a_server_value_and_taken_again(made):
    w = World(new(made))
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.75, -12), (0.85, 15), (1.10, -12)])    # +12 back with a +3 tick, then -12 again
    assert len(w.of("cast")) == 1
    assert [e["cause"] for e in w.of("mp")] == ["cast q", "cast q shown back by a server value (+3)",
                                                "cast q subtracted again by the server"]


def test_slash_blast_s_hp_cost_is_the_cast_s(made):
    w = World(new(made))
    w.press("w", 0.6)
    w.run(2.0, mp_at=[(0.8, -13)], hp_at=[(0.8, -15)])
    assert [e["cause"] for e in w.of("hp")] == ["cast w"]


# ------------------------------------------------------------------ mob_hit
def hit_mob(t0, x=560.0, kind_at=None):
    """A Bubbling at x: a hit pose from t0 for 0.5 s, else walking."""
    def f(t):
        return [mob(1, x, 300.0, "hit1_0" if t0 <= t < t0 + 0.5 else "move_0")]
    return f


def test_a_hit_pose_in_our_window_with_the_mob_in_front_is_ours(made):
    w = World(new(made))
    w.mobs = hit_mob(1.15)                       # 0.55 s after the key-down, 60 px in front
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.75, -12)])
    h = w.of("mob_hit")
    assert len(h) == 1 and h[0]["by"] == "us" and h[0]["key"] == "q" and "hit" in h[0]["how"]


def test_a_hit_pose_in_no_window_is_another_s(made):
    w = World(new(made))
    w.mobs = hit_mob(2.5)
    w.press("q", 0.6)
    w.run(4.5, mp_at=[(0.75, -12)])
    assert [e["by"] for e in w.of("mob_hit")] == ["another"]


def test_a_hit_pose_in_our_window_behind_us_is_unknown(made):
    w = World(new(made))
    w.mobs = hit_mob(1.15, x=440.0)              # 60 px BEHIND us (we face right)
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.75, -12)])
    assert [e["by"] for e in w.of("mob_hit")] == ["unknown"]


def test_a_new_meter_in_our_window_is_our_hit_and_one_blow_with_its_pose(made):
    w = World(new(made))

    def f(t):
        m = mob(1, 560.0, 300.0, "hit1_0" if 1.15 <= t < 1.65 else "move_0")
        if t >= 1.0:
            m.hp, m.hp_t = 0.6, t
        return [m]
    w.mobs = f
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.75, -12)])
    h = w.of("mob_hit")
    assert len(h) == 1 and h[0]["by"] == "us" and sorted(h[0]["how"]) == ["hit", "mnew"]


def test_the_meter_falling_outside_our_windows_is_another_s(made):
    w = World(new(made))

    def f(t):
        m = mob(1, 560.0, 300.0)
        if t >= 1.0:
            m.hp, m.hp_t = (0.6 if t < 2.5 else 0.3), t
        return [m]
    w.mobs = f
    w.press("q", 0.6)
    w.run(4.0, mp_at=[(0.75, -12)])
    assert [(e["by"], e["how"]) for e in w.of("mob_hit")] == [("us", ["mnew"]), ("another", ["mfall"])]


# ------------------------------------------------------------------ mob_died and its credit
def dying(t_hit, t_die, x=560.0, readings=()):
    """A Bubbling: its meter readings [(t, hp)], a hit pose from t_hit, the die pose from t_die (die1 frames by
    their delays), gone 0.84 s later."""
    def f(t):
        if t >= t_die + 0.84:
            return []
        if t >= t_die:
            k = min(3, int((t - t_die) / 0.18))
            m = mob(1, x, 300.0, f"die1_{k}", state="dying")
        else:
            m = mob(1, x, 300.0, "hit1_0" if t_hit is not None and t_hit <= t < t_die else "move_0")
            for rt, hp in readings:
                if t >= rt:
                    m.hp, m.hp_t = hp, t
        return [m]
    return f


def died(w, t_die):
    w.tev.append({"ev": "mob_died", "t": t_die + 0.94, "id": 1, "kind": BUB, "how": "died (seen)"})


def test_a_one_hit_kill_in_our_window_is_ours_with_the_whole_share(made):
    w = World(new(made))
    w.mobs = dying(None, 1.15)
    died(w, 1.15)
    w.press("q", 0.6)
    w.run(4.0, mp_at=[(0.75, -12)])
    d = w.of("mob_died")
    assert len(d) == 1 and d[0]["credit"] == "ours" and d[0]["share"] == 1.0 and d[0]["by"] == "us"
    assert d[0]["t"] == pytest.approx(1.15, abs=DT) and d[0]["how"] == "seen"
    assert [e for e in w.out if e["ev"] == "mob_died" and "credit" not in e] == []    # the tracker's: replaced


def test_a_kill_by_another_after_our_hit_is_shared_with_our_share_from_the_meter(made):
    w = World(new(made))
    w.mobs = dying(None, 3.0, readings=[(1.0, 0.6)])     # our q left 0.6; another's blow killed it at 3.0
    died(w, 3.0)
    w.press("q", 0.6)
    w.run(5.5, mp_at=[(0.75, -12)])
    d = w.of("mob_died")[0]
    assert d["credit"] == "shared" and d["by"] == "another" and d["share"] == pytest.approx(0.4, abs=1e-3)


def test_a_death_with_no_blow_of_ours_is_theirs(made):
    w = World(new(made))
    w.mobs = dying(2.5, 2.7)
    died(w, 2.7)
    w.run(5.0)
    d = w.of("mob_died")[0]
    assert d["credit"] == "theirs" and d["share"] == 0.0


def test_a_death_counted_back_from_its_first_die_frame_change(made):
    """The mob covered on the frames the die pose began: first seen at die1_1, die1_2 on the next frame -> the begin
    = that frame - 0.36 s (die1's delays)."""
    w = World(new(made))
    base = dying(None, 1.15)

    def f(t):
        if 1.10 <= t < 1.50:
            return [mob(1, 560.0, 300.0, "move_0", seen=False)]
        return base(t)
    w.mobs = f
    died(w, 1.15)
    w.press("q", 0.6)
    w.run(4.0, mp_at=[(0.75, -12)])
    d = w.of("mob_died")[0]
    assert d["how"] == "counted back" and d["t"] == pytest.approx(1.15, abs=0.04) and d["credit"] == "ours"


def test_a_hit_pose_turning_into_the_die_pose_is_one_blow(made):
    w = World(new(made))
    w.mobs = dying(1.10, 1.20)
    died(w, 1.20)
    w.press("q", 0.6)
    w.run(4.0, mp_at=[(0.75, -12)])
    h = w.of("mob_hit")
    assert len(h) == 1 and h[0]["kill"] and h[0]["by"] == "us"


def test_the_mob_record_carries_its_hits(made):
    w = World(new(made))
    recs = []

    def f(t):
        r = hit_mob(1.15)(t)
        recs[:] = r
        return r
    w.mobs = f
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.75, -12)])
    assert recs[0].hits == 1 and recs[0].last_hit_by == "us"


# ------------------------------------------------------------------ the HUD's causes, the other events
def test_recovery_potion_and_a_hurt_by_the_mob_on_us(made):
    w = World(new(made))
    w.mobs = lambda t: [mob(1, 505.0, 300.0)] if 2.0 <= t < 2.4 else []
    w.press("end", 0.9)
    w.run(4.0, mp_at=[(0.5, 3), (1.35, 150)], hp_at=[(0.5, 10), (2.5, -38)])
    assert [e["cause"] for e in w.of("mp")] == ["recovery", "potion end"]
    hp = w.of("hp")
    assert [e["cause"] for e in hp] == ["recovery", "hurt"] and hp[1]["by"] == [1]


def test_the_other_trackers_events_pass_through(made):
    w = World(new(made))
    w.tev += [{"ev": "drop_new", "t": 0.5, "id": 7, "item": 2000000, "from_mob": None},
              {"ev": "player_new", "t": 0.6, "id": 3, "w": 60}]
    w.run(1.0)
    assert [e["ev"] for e in w.out] == ["drop_new", "player_new"]


# ------------------------------------------------------------------ rules found while porting (PLAN-tracker step 5)
def test_a_tick_after_a_shown_back_cost_is_not_taken_for_a_cast(made):
    """A +15 (a cost of 12 shown back with a +3 tick) is no recovery size: the next +3 tick must not read as "a -12
    cast with +15 in the same repaint" (it used up the key-down: 7 MP steps of the 30-minute capture had no cause)."""
    w = World(new(made))
    w.hud["mp"] = [100, 400]                        # +15 is recovery-sized here (5 % of the max): the trap
    w.press("q", 0.6)
    w.press("q", 3.0)
    w.run(5.0, mp_at=[(0.75, -12), (0.85, 15), (1.10, -12), (3.05, 3), (3.20, -12)])
    assert [c["t"] for c in w.of("cast")] == [0.6, 3.0]
    assert [e["cause"] for e in w.of("mp")][-2:] == ["recovery", "cast q"]


def test_a_dead_body_read_as_a_live_pose_is_no_new_mob_and_no_second_death(made):
    w = World(new(made))
    first = dying(None, 1.15)

    def f(t):
        out = first(t)
        if 1.30 <= t < 2.2:                         # a second track on the body, a live pose, then "dying" too
            out.append(mob(2, 562.0, 300.0, "move_0" if t < 1.6 else "die1_2", state="live" if t < 1.6 else "dying"))
        return out
    w.mobs = f
    died(w, 1.15)
    w.tev += [{"ev": "mob_new", "t": 1.5, "id": 2, "kind": BUB, "how": "uncovered"},
              {"ev": "mob_died", "t": 2.3, "id": 2, "kind": BUB, "how": "died (seen)"}]
    w.press("q", 0.6)
    w.run(4.0, mp_at=[(0.75, -12)])
    assert [e["id"] for e in w.of("mob_died")] == [1]
    assert w.of("mob_new") == []


def test_another_s_one_frame_hit_pose_is_pose_noise(made):
    w = World(new(made))
    w.mobs = lambda t: [mob(1, 560.0, 300.0, "hit1_0" if 2.5 <= t < 2.52 else "move_0")]
    w.run(4.5)
    assert w.of("mob_hit") == []


def test_a_mob_remembered_at_the_key_down_is_in_reach(made):
    """Not seen at the key-down (under an effect): its record's remembered place there decides the reach."""
    w = World(new(made))
    w.mobs = lambda t: [mob(1, 560.0, 300.0, "hit1_0" if 1.15 <= t < 1.65 else "move_0", seen=not 0.4 <= t < 0.9)]
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.75, -12)])
    assert [e["by"] for e in w.of("mob_hit")] == ["us"]


# ------------------------------------------------------------------ the assassin (PLAN-tracker step 5b)
@pytest.fixture(scope="module")
def made_b():
    """Beeperz: space Lucky Seven MP 16 (the claw's stances 648 / 649 ms at attack speed 3), 1 Haste MP 15, 2 Claw
    Booster MP 30 HP 30 (both alert2: 3 x 200 ms -> 486 at 3); the Booster: attack speed -2 for 100 s."""
    p = profile.load("Beeperz")
    sk = load_skills()
    f = registry.base(Config())
    registry.add_profile(f, p, sk)
    return p, sk, f.get("us.stance_ms")


def test_a_booster_s_cost_is_its_cast_not_two_casts_of_a_skill_of_half_its_cost(made_b):
    w = World(new(made_b))
    w.press("2", 0.6)
    w.run(2.0, mp_at=[(0.8, -30)], hp_at=[(0.8, -30)])
    assert [c["skill"] for c in w.of("cast")] == ["Claw Booster"]
    assert [e["cause"] for e in w.of("mp")] == ["cast 2"] and [e["cause"] for e in w.of("hp")] == ["cast 2"]


def test_a_buff_s_hp_cost_painted_before_its_mp_step_is_the_cast_s(made_b):
    w = World(new(made_b))
    w.press("2", 0.6)
    w.run(2.0, hp_at=[(0.68, -30)], mp_at=[(1.05, -30)])      # the HP 0.08 s after the key-down, the MP 0.45 s
    assert [c["how"] for c in w.of("cast")] == ["server"]
    assert [e["cause"] for e in w.of("hp")] == ["cast 2"]


def test_a_key_pressed_inside_the_swing_and_held_past_its_end_casts_at_the_end(made_b):
    w = World(new(made_b))
    w.press("space", 0.6)
    w.press("space", 1.237, up=0.12)                # 0.637 s on: inside the rule's 0.648, let go after its end
    w.run(3.0, mp_at=[(0.75, -16), (1.40, -16)])
    c = w.of("cast")
    assert [x["how"] for x in c] == ["key", "held"]
    assert c[1]["t"] == pytest.approx(0.6 + sum(w.ev.rules["space"].swing) / 2, abs=1e-3)


def test_a_held_cast_s_step_may_come_as_late_as_a_server_step(made_b):
    w = World(new(made_b))
    w.press("space", 0.6, up=None)
    w.run(4.0, mp_at=[(0.75, -16), (1.78, -16)])    # the held cast at ~1.25 s, its step 0.53 s later
    assert [x["how"] for x in w.of("cast")] == ["key", "held"]


def test_claw_booster_shortens_the_attack_swing_for_its_time_not_the_buffs_action(made_b):
    w = World(new(made_b))
    w.press("2", 0.3)
    w.run(1.0, mp_at=[(0.5, -30)], hp_at=[(0.5, -30)])
    assert w.ev.rules["space"].swing[0] == pytest.approx(0.549, abs=1e-3)     # attack speed 3 - 2: the rule's 549 ms
    assert w.ev.rules["1"].swing[0] == pytest.approx(0.486, abs=1e-3)         # alert2 stays at the weapon's 3
    w.press("space", 1.0)
    w.press("space", 1.58, up=0.01)                 # 0.58 s on: past the boosted 0.549, inside the unboosted 0.648
    w.run(2.5, mp_at=[(1.15, -16), (1.75, -16)])
    assert [x["skill"] for x in w.of("cast")] == ["Claw Booster", "Lucky Seven", "Lucky Seven"]
    w.run(100.5)                                    # its 100 s (Skill.img, level 1) over
    assert w.ev.rules["space"].swing[0] == pytest.approx(0.648, abs=1e-3)


def test_lucky_seven_s_pose_window_follows_the_star_s_flight(made_b):
    """A hit pose 0.353 s + 1.305 ms a px after the key-down: in time for a mob 300 px in front, not for one 60 px."""
    for x, by in ((800.0, "us"), (560.0, "another")):
        w = World(new(made_b))
        w.mobs = hit_mob(1.0 + 0.353 + 0.3915, x=x)
        w.press("space", 1.0)
        w.run(4.0, mp_at=[(1.15, -16)])
        assert [e["by"] for e in w.of("mob_hit")] == [by], x


def test_the_throw_s_measured_box_has_no_pad(made_b):
    """430 px in front at the key-down is its far edge (measured there: the walk is in it) - 445 px is out."""
    w = World(new(made_b))
    w.mobs = hit_mob(1.0 + 0.353 + 1.305e-3 * 445, x=945.0)
    w.press("space", 1.0)
    w.run(4.0, mp_at=[(1.15, -16)])
    assert [e["by"] for e in w.of("mob_hit")] == ["another"]


def test_a_lone_key_down_whose_step_comes_late_is_a_cast(made_b):
    w = World(new(made_b))
    w.press("space", 0.6)
    w.run(2.0, mp_at=[(1.06, -16)])                 # 0.46 s after, no server value between
    assert [x["how"] for x in w.of("cast")] == ["late"]


def test_a_cost_shown_back_then_taken_again_with_a_tick_in_the_same_repaint(made):
    w = World(new(made))
    w.press("q", 0.6)
    w.run(3.0, mp_at=[(0.3, 3), (0.75, -12), (0.85, 12), (1.10, -9)])     # a +3 tick learned; -12 + 3 in one repaint
    assert len(w.of("cast")) == 1
    assert w.of("mp")[-1]["cause"] == "cast q subtracted again by the server +3 in the same repaint"


def test_a_meter_fall_taken_back_at_once_is_a_misread(made):
    """0.9 -> 0.3 for 4 frames -> 0.9: a meter never rises - no blow of another's (step 5b: something over the bar)."""
    w = World(new(made))
    w.mobs = lambda t: [mob(1, 560.0, 300.0, hp=0.3 if 2.0 <= t < 2.07 else 0.9, hp_t=t)]
    w.run(4.0)
    assert [e["by"] for e in w.of("mob_hit")] == ["unknown"]      # the first reading: a meter we did not see caused
    assert w.ev.stats["meter fall taken back: a misread"] >= 1
