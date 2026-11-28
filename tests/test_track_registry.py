"""maplebrain/track/facts.py and measure.py (PLAN-tracker.md step 6): the facts registry - every fact of
docs/state_model.md section 5 with its source, observed beats the rules, a change is a `fact` event, the graph's
edges follow a changed value on the worker - and the live measurers on synthetic play."""
import json
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from maplebrain import profile
from maplebrain.config import Config, Nav, Track
from maplebrain.gamedata import load_skills
from maplebrain.track import facts as F
from maplebrain.track.graph import PLACES, Graph
from maplebrain.track.kinds import kinds
from maplebrain.track.measure import Hits, MobSpeed, SelfMeasure, plateau

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "mcw"
LINE1 = 10003061
STAND, AIR, ROPE = PLACES.index("stand"), PLACES.index("air"), PLACES.index("rope")


def load(map_id):
    return json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))


def registry(map_id=LINE1, character="JenkinsJob"):
    m = load(map_id)
    g = Graph(m, edges=False)
    f = F.base(Config())
    F.add_profile(f, profile.load(character))
    F.add_map(f, g.map_facts)
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in m["mobs"]}
    kd = kinds(mobs, [], f)
    return f, kd, g


# state_model.md section 5, row by row: the registry's names for it
SECTION_5 = {
    "us: walk speed": ["us.walk_speed"],
    "us: jump take-off speed, height, sideways speed": ["us.jump_speed", "us.jump_height", "us.jump_vx", "us.jump_reach"],
    "us: climb speed; rope grab, leap and landing numbers": ["us.climb_speed", "us.rope_grab", "us.grab_body",
                                                              "us.rope_leap", "us.leap_drop", "us.leap_land"],
    "us: weapon type, its attack speed": ["us.weapon", "us.attack_speed"],
    "us: reach per stance": ["us.reach"],
    "us: swing length": ["us.swing_s"],
    "us: skills on keys, their numbers": ["key.q", "key.w", "key.e", "skill.Power Strike.numbers", "skill.Rush.numbers",
                                          "profile.skill.Power Strike.level", "key.role.attack"],
    "us: HP / MP max, level, job": ["us.job", "us.level"],
    "us: what a potion gives": ["item.delete.gives", "item.end.gives"],
    "a mob kind": ["mob.{k}.speed", "mob.{k}.jump", "mob.{k}.fly", "mob.{k}.hp", "mob.{k}.level", "mob.{k}.exp",
                   "mob.{k}.touch_damage", "mob.{k}.knockback_at", "mob.{k}.body_box", "mob.{k}.anim_s", "mob.speed_x"],
    "a mob kind: its look-alike poses": ["mob.{k}.alike"],
    "the map": ["map.bounds", "map.spawn_points", "map.portals", "map.town", "map.cloud"],
    "the game": ["game.gravity", "game.fall_cap", "game.drag"],
    "a drop's life, the bob, the fade-in, die1": ["drop.life_s", "drop.bob_period_s", "mob.fade_in_s", "mob.{k}.die_s"],
}


def test_every_fact_of_the_state_model_is_in_the_registry_with_its_source():
    f, kd, _ = registry()
    assert kd, "Line 1 has mob kinds"
    for row, names in SECTION_5.items():
        for name in names:
            for k in kd:
                n = name.format(k=k)
                assert n in f, f"{row}: {n} is not in the registry"
                assert f.fact(n).source.strip(), f"{n} has no source"
    assert all(r["source"].strip() for r in f.table())
    with pytest.raises(ValueError, match="no source"):
        f.put("x", 1)


def test_the_speed_factor_lives_in_the_registry_and_kinds_reads_it():
    f, kd, _ = registry()
    fact = f.fact("mob.speed_x")
    assert fact.value == 2.0 and fact.source.startswith("measured") and fact.rule == 1.0 and "v83" in fact.rule_source
    assert not hasattr(Track(), "mob_speed_x")                          # not in config any more
    for i, k in kd.items():
        assert k.v == pytest.approx(2.0 * k.v_file)
        s = f.fact(f"mob.{i}.speed")
        assert s.value == k.v and s.rule == k.v_file                    # the rule's number beside the used one
    f2 = F.base()
    f2.put("mob.speed_x", 1.5, source="a test")
    m = load(LINE1)
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in m["mobs"]}
    for i, k in kinds(mobs, [], f2).items():
        assert k.v == pytest.approx(1.5 * k.v_file)


def test_observed_beats_the_rule_and_the_rules_number_stays_beside_it():
    f = F.base()
    assert f["us.climb_speed"] == 125
    assert f.measured("us.climb_speed", 123.9, "measured live: a test", t=5.0, n=40) is True
    c = f.fact("us.climb_speed")
    assert (c.value, c.rule, c.since, c.n) == (123.9, 125, 5.0, 40) and "config" in c.rule_source
    f.measured("us.climb_speed", 124.4, "measured live: a test", t=9.0, n=80)
    c = f.fact("us.climb_speed")
    assert (c.value, c.rule) == (124.4, 125)                            # the rule, not the older measurement
    ev = f.drain()
    assert [(e["ev"], e["name"], e["old"], e["new"], e["t"]) for e in ev] == \
        [("fact", "us.climb_speed", 125, 123.9, 5.0), ("fact", "us.climb_speed", 123.9, 124.4, 9.0)]
    assert f.drain() == []
    assert f.measured("us.climb_speed", 124.4, "measured live: a test", t=12.0) is False and f.drain() == []
    assert f.fact("us.climb_speed").since == 9.0


def test_a_changed_jump_height_rebuilds_the_edges_on_the_worker():
    """Step 6's gate: the value changes in the registry -> the graph's edges and seconds table are built again from
    it on the worker thread; the call returns at once (the frame is not blocked), the old set answers meanwhile."""
    g = Graph(load(LINE1))
    f = F.base()
    F.bind_graph(f, g, Nav())
    old = g.edges
    t0 = time.perf_counter()
    f.put("us.jump_height", 90.0, source="a test", t=1.0)
    took = time.perf_counter() - t0
    assert g.rebuilding and g.edges is old                              # on the worker; the old edges still serve
    g._thread.join()
    built = time.perf_counter() - t0
    assert g.edges is not old and g.edges.cfg.jump_height == 90.0
    assert g.edges.cfg.walk_speed == Nav().walk_speed                   # the other values as they were
    assert took < 0.02 and took < built / 4
    f.put("mob.speed_x", 2.1, source="a test")                         # not an edge value: no rebuild
    assert not g.rebuilding
    f.measured("us.walk_speed", 153.5, "measured live: a test", t=2.0)
    g._thread.join()
    assert g.edges.cfg.walk_speed == 153.5 and g.edges.cfg.jump_height == 90.0


def test_the_weapon_from_its_name_and_a_thrown_weapon_has_no_swing_box():
    g = F.base()
    F.add_profile(g, profile.load("JenkinsJob"))
    assert (g["us.weapon"], g["us.weapon_id"], g["us.weapon_class"], g["us.attack_speed"]) == \
        ("Mithril Pole Arm", 1442004, "polearm", 8)
    assert g["us.swing_s"] == 0.9 and g["us.swing_min_s"] == 0.8438 and g["us.reach"] == "attacks.json weapons.poleArm"
    assert g["us.stance_ms"]["stabT1"] == [842, 870] and g["us.stance_ms"]["swingP1"] == [898, 900]
    assert "weapons.json 1442004" in g.fact("us.attack_speed").source
    f = F.base()
    F.add_profile(f, profile.load("Beeperz"))
    assert (f["us.weapon"], f["us.weapon_class"], f["us.attack_speed"], f["us.reach"]) == ("Meba", "claw", 3, None)
    assert "throws or shoots" in f.fact("us.reach").source
    assert f["us.stance_ms"]["swingO1"] == [648, 660]
    assert f["skill.Haste.numbers"]["indieSpeed"] == 10 and f["skill.Lucky Seven.numbers"]["mpCon"] == 16


def test_a_running_booster_is_a_fact_event():
    f = F.base()
    b = profile.load("Beeperz")
    F.add_profile(f, b, t=1.0)
    f.drain()
    F.add_profile(f, b, t=2.0, active=("Claw Booster",))
    ev = {e["name"]: (e["old"], e["new"]) for e in f.drain()}
    assert ev["us.attack_speed"] == (3, 1) and ev["us.stance_ms"][1]["swingO1"] == [549, 570]
    assert "Claw Booster lv 1 (-2, Skill.img)" in f.fact("us.attack_speed").source


def test_the_hud_max_is_a_fact():
    f = F.base()
    F.hud(f, SimpleNamespace(hp=(300, 812), mp=(50, 240)), 1.0)
    assert f["us.hp_max"] == 812 and f.drain() == []
    F.hud(f, SimpleNamespace(hp=(300, 840), mp=None), 2.0)
    assert [(e["name"], e["old"], e["new"]) for e in f.drain()] == [("us.hp_max", 812, 840)]


# ---------------------------------------------------------------------------------------------------- the measurers
class FakeUs:
    def __init__(self):
        self.place = SimpleNamespace(x=0.0, y=100.0, place=STAND, node=1)
        self.held, self.seen, self.hp, self.mp = set(), True, [500, 800], [200, 240]


def play(sm, us, t, dt, n, vx=0.0, vy=0.0, keys=()):
    for i in range(n):
        t += dt
        us.place.x += vx * dt
        us.place.y += vy * dt
        sm.update(t, us, keys if i == 0 else ())
    return t


def measure(character="JenkinsJob"):
    f = F.base()
    prof = profile.load(character)
    F.add_profile(f, prof)
    return f, SelfMeasure(f, prof, load_skills())


def test_plateau_leaves_the_starts_and_stops_out():
    v = [0, 10, 60, 120] * 5 + [152, 153, 154, 155, 156] * 20
    assert plateau(v) == 154 and plateau([]) is None


def test_walk_is_the_top_plateau_of_windows_with_one_walk_key_held():
    f, sm = measure()
    us, t = FakeUs(), 0.0
    us.held = {"right"}
    for k in range(40):                                 # a slow start, then the plateau, again and again
        t = play(sm, us, t, 1 / 60, 16, vx=60.0)
        t = play(sm, us, t, 1 / 60, 64, vx=154.0)
        us.held = set()
        t = play(sm, us, t, 1 / 60, 30)                 # standing still with no key: no window
        us.held = {"right"}
    assert f["us.walk_speed"] == pytest.approx(154.0, abs=0.2)
    w = f.fact("us.walk_speed")
    assert w.rule == 150 and "meowdb" in w.rule_source              # the rule beside it: 150 px/s at Speed 100
    assert w.source.startswith("measured live") and w.n >= 20
    us.held = {"left", "right"}                         # both keys: nothing is measured
    n = sm.walk.n
    play(sm, us, t, 1 / 60, 120, vx=10.0)
    assert sm.walk.n == n


def test_climb_and_a_level_hop():
    f, sm = measure()
    us, t = FakeUs(), 0.0
    us.place.place, us.held = ROPE, {"up"}
    t = play(sm, us, t, 1 / 60, 400, vy=-124.0)
    assert f["us.climb_speed"] == pytest.approx(124.0, abs=0.2)
    us.place.place, us.held = STAND, {"right"}
    for _ in range(8):
        y0 = us.place.y
        t = play(sm, us, t, 1 / 60, 1, vx=150.0, keys=[{"t": t, "key": "shift", "down": True}])
        us.place.place = AIR
        for i in range(36):                             # 0.6 s in the air, 78 px up and back
            t += 1 / 60
            us.place.x += 150.0 / 60
            us.place.y = y0 - 78.0 * (1 - ((i + 1 - 18) / 18) ** 2)
            sm.update(t, us, ())
        us.place.place, us.place.y = STAND, y0
        t = play(sm, us, t, 1 / 60, 10, vx=150.0)
    assert f["us.jump_apex"] == pytest.approx(78.0, abs=0.5)
    assert f["us.jump_vx"] == pytest.approx(150.0, abs=3.0)


def test_swing_length_from_casts_and_a_press_inside_the_swing_is_no_cast():
    """A cast = the key-down confirmed by the MP step of the skill's cost (Power Strike lv 20: 12). The player
    mashes: a press 0.7 s into the swing does nothing; the cast is the first press after the swing's end."""
    f, sm = measure()
    us, t, dt = FakeUs(), 0.0, 1 / 120
    us.mp = [2400, 2400]
    rng = np.random.default_rng(3)
    t_cast = 1.0
    downs, steps = [], []
    for k in range(40):
        downs += [t_cast, t_cast + 0.70]                # the cast, then a press inside its swing
        steps.append(t_cast + 0.15)
        t_cast += 0.86 + float(rng.uniform(0.0, 0.2))   # the next press that casts: at the swing's end or later
    for i in range(int((t_cast + 1) / dt)):
        t = i * dt
        keys = [{"t": d, "key": "q", "down": True} for d in downs if t - dt < d <= t]
        if any(t - dt < s <= t for s in steps):
            us.mp = [us.mp[0] - 12, 2400]
        elif i % 1200 == 0:
            us.mp = [us.mp[0] + 3, 2400]                # recovery: not a cast
        sm.update(t, us, keys)
    assert len(sm.casts) == 40 and all(k == "q" for _, k in sm.casts)
    assert min(sm.gaps) == pytest.approx(0.86, abs=0.02)
    # step 6b: the swing is the rule's, never measured into the registry
    assert f["us.swing_s"] == 0.9 and not f.fact("us.swing_s").source.startswith("measured")


def test_a_potion_gives_its_most_frequent_step():
    f, sm = measure()
    us, t = FakeUs(), 0.0
    for k in range(5):
        t = play(sm, us, t, 1 / 60, 30, keys=[{"t": t, "key": "delete", "down": True}])
        us.hp = [us.hp[0] + (198 if k != 1 else 208), 800]      # once with a recovery tick in the same repaint
        t = play(sm, us, t, 1 / 60, 60)
        us.hp = [us.hp[0] - 150, 800]
        t = play(sm, us, t, 1 / 60, 60, keys=[{"t": t, "key": "end", "down": True}])
    assert f["item.delete.gives"] == 198 and f["item.end.gives"] is None        # no MP step followed `end`


def test_a_mob_kinds_speed_against_the_files():
    f, kd, _ = registry()
    i, k = next(iter(kd.items()))
    ms = MobSpeed(f, kd)
    t, x = 0.0, 0.0
    for n in range(4000):
        t += 1 / 60
        moving = n % 200 > 20
        x += (1.98 * k.v_file / 60) if moving else 0.0
        ms.sample(t, 7, i, x, 50.0, "move_1" if moving else "stand_0", node=3)
    assert f[f"mob.{i}.speed_x"] == pytest.approx(1.98, abs=0.01)
    assert f["mob.speed_x"] == 2.0                      # the tracker's factor is not moved by one kind's reading


def test_hits_per_kill_from_the_events():
    f = F.base()
    h = Hits(f)
    for mid in range(10):
        if mid % 5 == 0:
            h.on_hit(1.0, mid, 14, "q")
        h.on_died(2.0, mid, 14, "q")
    h.on_hit(3.0, 99, 14, "q")
    h.on_hit(3.5, 99, 14, "w")
    h.on_died(4.0, 99, 14, "w")                         # two skills: not a "kills with q" case
    assert h.report() == {(14, "q"): {1: 8, 2: 2}}
    assert f["hits.14.q"] == pytest.approx(1.2)
