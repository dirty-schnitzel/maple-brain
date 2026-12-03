"""The facts registry (PLAN-tracker.md design 9, step 6; docs/state_model.md sections 5-6): ONE table,
`name -> value, unit, source, since when`, that every reader asks - nobody keeps a copy. A value's change is a
`fact` event in the stream ({"ev": "fact", "t", "name", "old", "new", "source"}), so a recording replays the same
values at the same frames. What is computed from facts (the graph's edges and seconds table) is rebuilt when one
of its values moved (`bind_graph`: on the graph's worker thread). No restart, no code edit.

OBSERVED BEATS THE RULES (the user, 2026-11-24, question 3): where a measured value and the rule's number clash,
the measured one is the fact's `value`; the rule's number stays beside it (`rule`, `rule_source`). `measured()`
does that: the first measurement of a fact moves its old value to `rule`.

Where the facts come from:
  `base(cfg)`             ours (walk / jump / climb and the rope numbers: config.Nav, replaced live by
                          track/measure.py), the game's physics (Physics.img), the measured game rules the tracker
                          runs on (the mob speed factor 2.0, the drop's life, the bob, the fade-in ...)
  `add_profile(...)`      the character: keys -> skills / actions / items, each skill's level and its numbers at
                          that level (assets/mcw/skills.json), the weapon by its name (assets/mcw/weapons.json:
                          id, class, attackSpeed; a running Booster's change) and its swing by the rule
                          (attacks.json; step 6b: not measured live), our Speed / Jump = the base + the skills' bonuses
  `add_map(...)`          the map (bounds, spawn points, portals, town, the cloud flag) - the graph is built from the
                          same map.json
  track/kinds.kinds()     every mob kind of the map: speed (the files' x the measured factor), jump, fly, HP, level,
                          EXP, touch damage, the knockback threshold, the body box, the animation lengths, its
                          look-alike poses
  `hud(facts, hp, mp, t)` HP / MP max as the HUD shows them
Nothing reads the registry but the tracker's kinds until PLAN-tracker step 9 (the brain still reads config).
"""
import dataclasses
from dataclasses import dataclass

from ..config import Config, Nav

MOB_SPEED_X = 2.0       # Classic World's mobs move at this many times the v83 rule's top speed: measured on 8 kinds
                        # (tools/perc/track/proto_feet.py: the seven walkers 1.97-1.99 x at the median; PLAN-tracker
                        # measurement 4), checked live by track/measure.MobSpeed. THE one place it lives.
MOB_SPEED_SOURCE = "measured: PLAN-tracker measurement 4 (proto_feet.py, 8 kinds, 1.97-1.99 x the rule)"
V83 = "v83 (docs/game_rules.md)"
NAV_FACTS = {"us.walk_speed": "walk_speed", "us.jump_speed": "jump_speed", "us.jump_height": "jump_height",
             "us.jump_vx": "jump_vx", "us.jump_reach": "jump_reach", "us.climb_speed": "climb_speed",
             "us.rope_grab": "rope_grab", "us.grab_body": "grab_body", "us.rope_leap": "rope_leap",
             "us.leap_drop": "leap_drop", "us.leap_land": "leap_land", "game.gravity": "gravity"}


@dataclass
class Fact:
    name: str
    value: object
    unit: str = ""
    source: str = ""
    since: float | None = None          # the time (the frame's t) it got this value; None: from the start
    rule: object = None                 # the rule's number, kept beside a measured value
    rule_source: str = ""
    n: int | None = None                # a measured value: on how many cases


class Facts:
    def __init__(self):
        self._f: dict[str, Fact] = {}
        self._events: list = []
        self._watch: list = []

    # ------------------------------------------------------------------ reading
    def __contains__(self, name) -> bool:
        return name in self._f

    def __getitem__(self, name):
        return self._f[name].value

    def get(self, name, default=None):
        f = self._f.get(name)
        return default if f is None else f.value

    def fact(self, name) -> Fact:
        return self._f[name]

    def names(self, prefix: str = "") -> list:
        return [n for n in self._f if n.startswith(prefix)]

    def table(self) -> list:
        """Every fact as a row: name, value, unit, source, since, rule, rule_source, n."""
        return [dataclasses.asdict(f) for f in self._f.values()]

    # ------------------------------------------------------------------ writing
    def put(self, name, value, unit: str = "", source: str = "", t: float | None = None, rule=None,
            rule_source: str = "", n: int | None = None) -> bool:
        """Define a fact or give it a new value. A changed value of a fact that was there is a `fact` event and
        wakes what was built from it; -> whether the value changed. A source is required."""
        if not source:
            raise ValueError(f"the fact {name!r} has no source")
        old = self._f.get(name)
        if old is None:
            self._f[name] = Fact(name, value, unit, source, t, rule, rule_source, n)
            return False
        if rule is None:
            rule, rule_source = old.rule, old.rule_source
        changed = old.value != value
        self._f[name] = Fact(name, value, unit or old.unit, source, t if changed else old.since, rule, rule_source, n)
        if changed:
            self._events.append({"ev": "fact", "t": t, "name": name, "old": old.value, "new": value,
                                 "source": source})
            for names, fn in self._watch:
                if name in names:
                    fn(name, old.value, value)
        return changed

    def measured(self, name, value, source: str, t: float | None = None, n: int | None = None,
                 unit: str = "") -> bool:
        """A value measured live. The value it replaces, when that one was not itself measured, is kept as the
        rule's number beside it."""
        old = self._f.get(name)
        if old is not None and old.rule is None and not old.source.startswith("measured"):
            return self.put(name, value, unit, source, t, old.value, old.source, n)
        return self.put(name, value, unit, source, t, n=n)

    def watch(self, names, fn) -> None:
        """`fn(name, old, new)` whenever one of `names` changes (what is built from them rebuilds itself)."""
        self._watch.append((frozenset(names), fn))

    def drain(self) -> list:
        """The `fact` events since the last call."""
        ev, self._events = self._events, []
        return ev


# ---------------------------------------------------------------------- builders
def base(cfg: Config | None = None) -> Facts:
    """Ours, the game's and the tracker's measured rules, from config (each with where config got it)."""
    from ..brain import moves
    from ..nav import sim
    cfg = cfg or Config()
    nav, tr = cfg.nav, cfg.track
    f = Facts()
    fitted = "config.Nav: fitted on runs/jump/20261101_234718_2 (the user jumping around Perion)"
    f.put("us.walk_speed", nav.walk_speed, "px/s", "config.Nav: Physics.img walkSpeed",
          rule=150.0, rule_source="meowdb: 150 px/s at Speed 100 (docs/game_rules.md A1)")
    f.put("us.jump_speed", nav.jump_speed, "px/s", "config.Nav: Physics.img jumpSpeed")
    f.put("us.jump_height", nav.jump_height, "px", fitted)
    f.put("us.jump_vx", nav.jump_vx, "px/s", fitted)
    f.put("us.jump_reach", nav.jump_reach, "px", fitted)
    f.put("us.climb_speed", nav.climb_speed, "px/s", "config.Nav: rope 1808, 160 px in 1.25 s")
    for name in ("rope_grab", "grab_body", "rope_leap", "leap_drop", "leap_land"):
        f.put(f"us.{name}", getattr(nav, name), "px", "config.Nav: seen on the Perion ropes (stays config until the "
                                                      "brain rework)")
    f.put("game.gravity", nav.gravity, "px/s^2", "Physics.img gravityAcc (config.Nav)")
    f.put("game.fall_cap", sim.FALL_SPEED, "px/s", "Physics.img fallSpeed (nav/sim.py)")
    f.put("game.drag", moves.DRAG, "px/s^2", "Physics.img walkDrag (brain/moves.py)")
    f.put("mob.speed_x", MOB_SPEED_X, "x the files' speed", MOB_SPEED_SOURCE, rule=1.0,
          rule_source=V83 + " C1: (speed + 100) x 0.625 px/s; a flyer (flySpeed + 100) x 1.25")
    f.put("mob.knock_v", tr.knock_v, "px/s", "config.Track: the frame-to-frame bound of any mob, x mob.speed_x")
    f.put("mob.knockback", 19.0, "px", "measured: PLAN-tracker measurement 6 (19 px after 0.3 s)", rule=27.0,
          rule_source=V83 + " D1")
    f.put("mob.hit_pose_s", 0.55, "s", "measured: PLAN-tracker measurement 6 (the file's hit1 length)", rule=0.248,
          rule_source="v83 HeavenClient")
    f.put("mob.hop_speed", 555.0, "px/s", "measured: PLAN-tracker question 3 (a mob's hop takes off like ours)",
          rule=625.0, rule_source=V83)
    f.put("mob.fade_in_s", tr.spawn_fade_s, "s", "measured: PLAN-tracker step 3b try 2 (13 captures, p90; config."
          "Track.spawn_fade_s)", rule=0.32, rule_source=V83 + " E3")
    f.put("drop.life_s", tr.drop_life_s, "s", "the user, 2026-11-21: 2 min + the server's 10 s rounds (config.Track; "
          "docs/game_rules.md, PLAN-loot.md)")
    f.put("drop.bob_period_s", tr.bob_t, "s", "measured: PLAN-tracker measurement 5 (147 drops fitted; PLAN-loot.md)")
    f.put("drop.bob_amp_px", 5.0, "px", "measured: PLAN-tracker measurement 5 (a cosine of 5 px)")
    return f


def _attacks(root) -> dict:
    import json
    from ..gamedata import ROOT
    p = (root or ROOT) / "attacks.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def swing_rule(attacks: dict, weapon: str, attack_speed: int) -> float | None:
    """The rule's swing length in s for a weapon type at a tier: the longest plain stance's ms x (10 + attackSpeed) /
    16 (brain/reach.py swing_s); None for a type attacks.json does not have."""
    from ..brain.reach import Reach
    if weapon not in (attacks.get("weapons") or {}):
        return None
    return round(Reach(weapon, attacks=attacks, attack_speed=attack_speed).swing_s, 4)


def swing_min_rule(attacks: dict, weapon: str, attack_speed: int) -> float:
    """The rule's SHORTEST swing stance of a weapon type (a polearm's stab: 750 ms x 18 / 16 = 0.844 s)."""
    from ..brain.reach import plain_stances
    ms = attacks.get("stance_ms") or {}
    return round(min(ms.get(st, 800) for st in plain_stances(attacks, weapon)) * (10 + attack_speed) / 16 / 1000, 4)


def stance_rule(attacks: dict, weapon: str, tier: int) -> dict:
    """{stance: [ms frame-exact, ms rounded up to 30]} of a weapon type's plain stances at a tier (brain/reach.py
    stance_ms: the rule per frame, docs/game_rules.md F1)."""
    from ..brain.reach import plain_stances, stance_ms
    fr = attacks.get("stance_frames") or {}
    return {st: [stance_ms(fr[st], tier), stance_ms(fr[st], tier, rounded=True)]
            for st in plain_stances(attacks, weapon) if st in fr}


def add_profile(f: Facts, prof, skills: dict | None = None, attacks: dict | None = None, t: float | None = None,
                root=None, active: tuple = ()) -> list:
    """The character's facts from its profile (maplebrain/profile.py) and the client files; called again with a
    re-read profile, every changed value is a `fact` event. `active`: the buffs running now (their names).
    -> the skills the profile names that the files lack."""
    from ..gamedata import load_skills
    skills = load_skills(root) if skills is None else skills
    attacks = _attacks(root) if attacks is None else attacks
    src = f"profile {prof.path.name if prof.path else prof.name}"
    again = "profile.name" in f                         # a re-read: what is new or gone is an event too
    was = set(f.names("profile.")) | set(f.names("key."))
    now = dict(prof.flat())
    now.update({f"key.{k}": f"{what}:{name if name is not None else '?'}" for k, (what, name) in prof.key_map().items()})
    now.update({f"key.role.{role}": k for role, k in prof.roles().items()})
    for name, v in now.items():
        if again and name not in f:
            f.put(name, None, "", src, t)
        f.put(name, v, "", src, t)
    for name in was - set(now):
        f.put(name, None, "", src + ": no longer in the file", t)
    from ..gamedata import RANGED
    wsrc = f"assets/mcw/weapons.json {prof.weapon_id} (found by its name, String/Eqp.img)"
    f.put("us.weapon", prof.weapon, "", src, t)
    f.put("us.weapon_id", prof.weapon_id, "the client's item id", wsrc, t)
    f.put("us.weapon_class", prof.weapon_class, "", wsrc + "; the class = id // 10000 (v83's Weapon.h)", t)
    f.put("us.weapon_type", prof.weapon_type, "attacks.json weapon type", wsrc + " afterImage", t)
    aspd, boost, unknown = prof.attack_speed_now(skills, active)
    f.put("us.attack_speed", aspd, "attackSpeed tier", wsrc + f" attackSpeed {prof.attack_speed}"
          + "".join(f" + {n} lv {lv} ({x:+d}, Skill.img)" for n, lv, x in boost)
          + (f"; not added, level unknown: {', '.join(unknown)}" if unknown else ""), t)
    typed = prof.weapon_type in (attacks.get("weapons") or {})
    ranged = prof.weapon_class in RANGED
    f.put("us.reach", f"attacks.json weapons.{prof.weapon_type}" if typed and not ranged else None,
          "boxes per stance", "assets/mcw/attacks.json (Afterimage), read by brain/reach.py" if not ranged else
          f"a {prof.weapon_class} throws or shoots: its reach is the skill's, not a swing box", t)
    swing = swing_rule(attacks, prof.weapon_type, aspd) if typed else None
    f.put("us.job", prof.job, "the client's job id", src, t)
    if "us.level" not in f:
        f.put("us.level", None, "", "not read: perception's FrameFacts has no level (the HUD shows it)", t)
    for i in prof.items:                                # what each item gives: measured (track/measure.py)
        if f"item.{i.key}.gives" not in f:
            f.put(f"item.{i.key}.gives", None, "points", "not measured yet (track/measure.py: the HUD step after "
                                                         "the key)", t)
    f.put("us.swing_min_s", swing_min_rule(attacks, prof.weapon_type, aspd) if typed else None, "s",
          "the rule, the weapon's shortest stance: stance ms x (10 + attackSpeed) / 16 (brain/reach.py)", t)
    f.put("us.swing_s", swing, "s", "the rule: the longest stance's ms x (10 + attackSpeed) / 16 (brain/reach.py; "
          "game_rules.md F1; not measured live - PLAN-tracker step 6b)", t)
    f.put("us.stance_ms", stance_rule(attacks, prof.weapon_type, aspd) if typed else None,
          "ms [frame-exact, rounded up to 30]", "the rule per frame at us.attack_speed (brain/reach.py stance_ms; "
          "attacks.json stance_frames)", t)
    missing = prof.missing(skills)
    for s in prof.skills:
        d = prof.skill_data(s.name, skills)
        p = f"skill.{s.name}"
        f.put(p + ".id", None if d is None else d["id"], "", "assets/mcw/skills.json" if d else
              "NOT in assets/mcw/skills.json", t)
        row = None if d is None or s.level is None else d["levels"].get(str(s.level))
        f.put(p + ".numbers", None if row is None else {**(d.get("common") or {}), **row}, "as the client names them",
              f"assets/mcw/skills.json, level {s.level}" if row is not None else
              ("the level is not known" if d is not None else "NOT in assets/mcw/skills.json"), t)
    for name, fn in (("us.speed", prof.speed_now), ("us.jump", prof.jump_now)):
        v, parts, unknown = fn(skills, active)
        f.put(name, v, "the game's stat", src + ": the base" + "".join(f" + {n} lv {lv} ({b:+d})" for n, lv, b in parts)
              + (f"; not added, level unknown: {', '.join(unknown)}" if unknown else ""), t)
    return missing


def add_map(f: Facts, m: dict, t: float | None = None) -> None:
    """The map's fixed facts (`m`: track/graph.map_facts of its map.json, kept by the Graph as `map_facts` - the
    graph itself is the map in the model: nodes, floors, edges)."""
    src = f"assets/mcw/maps/{m['id']}/map.json"
    f.put("map.id", m["id"], "", src, t)
    f.put("map.name", m["name"], "", src, t)
    f.put("map.bounds", m["bounds"], "map px", src + " vrBounds", t)
    f.put("map.spawn_points", m["spawn_points"], "points", src + " mobs, the hidden ones left out (track/spawns.py)", t)
    f.put("map.portals", m["portals"], "portals", src, t)
    f.put("map.town", m["town"], "", src + " isTown", t)
    f.put("map.cloud", m["cloud"], "", src + " info.cloud", t)


def add_kind(f: Facts, k, info: dict, t: float | None = None) -> None:
    """One mob kind's facts (track/kinds.py calls it for every kind it builds)."""
    inf, fr = info.get("info") or {}, info.get("frames") or {}
    src = f"assets/mcw/mobs/{k.id}/mob.json"
    p = f"mob.{k.id}"
    f.put(p + ".name", k.name, "", src, t)
    f.put(p + ".speed", k.v, "px/s", f"{src} x mob.speed_x ({f['mob.speed_x']})", t, rule=k.v_file,
          rule_source=f"{src} info.{'flySpeed' if k.fly else 'speed'} by the v83 rule")
    f.put(p + ".jump", k.jump, "", src + " (a jump animation)", t)
    f.put(p + ".fly", k.fly, "", src + " (a fly animation)", t)
    for name, key in (("hp", "maxHP"), ("level", "level"), ("exp", "exp"), ("touch_damage", "PADamage"),
                      ("knockback_at", "pushed")):
        f.put(f"{p}.{name}", inf.get(key), "", f"{src} info.{key}", t)
    f.put(p + ".body_box", [*k.lt, *k.rb], "px around the feet", src + " lt / rb of the first stand frame", t)
    f.put(p + ".anim_s", {a: round(sum(int(x.get("delay") or 100) for x in v) / 1000, 3)
                          for a, v in fr.items() if isinstance(v, list)}, "s per animation", src + " delays", t)
    f.put(p + ".die_s", k.die_s, "s", src + " die1's delays", t)
    f.put(p + ".alike", sum(len(v) for v in k.alike.values()), "pose pairs",
          "computed from the kind's pictures (track/kinds.py: one picture, two feet points)", t)


def hud(f: Facts, hp, mp, t: float | None = None) -> None:
    """HP / MP max as the HUD shows them: a level-up is a `fact` event. `hp`, `mp`: the Perceiver's accepted
    [cur, max] (hp_pair / mp_pair: a new max only when read twice in a row), never one frame's raw reading - one
    misread would make two false events."""
    for name, v in (("us.hp_max", hp), ("us.mp_max", mp)):
        if v is not None and f.get(name) != v[1]:
            f.put(name, v[1], "points", "the HUD", t)


def nav_of(f: Facts, nav: Nav | None = None) -> Nav:
    """config.Nav with the registry's values in it: what the graph's edges are built from."""
    return dataclasses.replace(nav or Nav(), **{field: f[name] for name, field in NAV_FACTS.items() if name in f})


def bind_graph(f: Facts, graph, nav: Nav | None = None) -> None:
    """The graph's edges and seconds table follow the registry: a changed walk / jump / climb value rebuilds them
    on the graph's worker thread (track/graph.Graph.rebuild: the frame is not blocked, the newest request wins)."""
    def on_change(name, old, new):
        graph.rebuild(nav_of(f, nav))
    f.watch(NAV_FACTS, on_change)
