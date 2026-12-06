"""The dynamic values measured live (PLAN-tracker.md design 9, step 6; docs/state_model.md section 6): our walk,
climb and jump from our own motion, what a potion gives from the HUD's steps, each mob kind's speed against the
files', hits per kill. NOT the swing length: since step 6b it is the rule's (the weapon's attack speed from the
files, track/facts.py `us.swing_s` / `us.stance_ms`), checked once on a held-key recording
(tools/perc/track/replay_swing.py); the gaps between casts are still kept here (`gaps`), for the tools only. Every estimate goes into the facts registry
(track/facts.py `measured`: the rule's number stays beside it) once it has enough cases, and again when it moved by
more than 1 % - each time a `fact` event. The reference: tools/model/self_measure.py and PLAN-tracker measurements
4 and 6; graded on a capture by tools/perc/track/replay_facts.py.

`SelfMeasure.update(t, us, keys)` per frame: `us` = track/us.Us after its own update (our place, the keys held,
the HUD's numbers), `keys` = our key events since the last frame. It needs our keys: live they arrive with
PLAN-tracker step 9.
  walk     |dx| / dt over WINDOW_S while we stand on ONE node, seen on every frame, with exactly one walk key
           held throughout. The value = the TOP PLATEAU: the median of the windows at least PLATEAU x their 90th
           percentile (a window that holds a start, a stop or a swing is slower and is left out by that).
  climb    |dy| / dt over WINDOW_S on a rope with up or down held throughout; the plateau alike.
  jump     from a jump key-down while standing to the next stand at the take-off height (a level hop): the apex
           above the take-off (the median), the sideways speed (the plateau).
  casts    a CAST = a skill key's key-down with no swing running, confirmed by the MP step of that skill's cost
           (PLAN-tracker measurement 6); `gaps` = the gaps between two casts' key-downs of the attack skill (not a
           fact). Step 5's `cast` events replace this module's own cast finder (`on_cast`).
  potions  the largest step of HP (an `hp` item) or MP (`mp`) POTION_S after the item key's key-down; the value
           = the most frequent one.
`MobSpeed.update(t, mobs)` per frame with the tracker's mob records: per kind the median speed over WINDOW_S of
seen frames in a move (fly) pose on one node, against the files' rule -> `mob.<id>.speed_x`.
`Hits`: hits per kill by kind and skill, from step 5's events (`mob_hit` / `mob_died` by us).
"""
from collections import Counter, deque

import numpy as np

from .graph import PLACES

STAND, ROPE = PLACES.index("stand"), PLACES.index("rope")
WINDOW_S = 0.25                 # one speed sample (tools/model/self_measure.py: 15 frames at 60 a second)
PLATEAU = 0.9                   # the plateau: samples at least this x their 90th percentile
KEEP = 2000                     # samples kept per value (the newest: a value that changes is followed)
MIN_N = {"walk": 20, "climb": 10, "jump": 5, "potion": 3, "mob": 100, "hits": 5}
MOVED = 0.01                    # a new estimate is a fact when it differs from the last by more than this share
MOVED_MOB = 0.03                # ... a mob kind's speed factor (its median wanders 1.98-2.02 on 30 windows)
MOVED_HITS = 0.1                # ... hits per kill (a mean of small counts)
CAST_STEP_S = 0.30              # the MP step shows at most this long after the cast's key-down (seen 0.04-0.26)
BUSY = 0.995                    # x the rule's shortest swing stance (the prototype's BUSY: 0.84 of a stab's 0.844 s)
SWING_GAP_MAX = 1.3             # a longer gap between two casts is a pause, not a swing
POTION_S = (0.25, 0.75)         # a potion's step after its key-down (seen 0.46-0.51 s)
LEVEL_HOP = 3.0                 # px: landed at the take-off height
HOP_MIN = 20.0                  # px: an apex under this is not a jump
HOP_MAX_S = 1.5


def plateau(v) -> float | None:
    """The top plateau of speed samples: the median of those at least PLATEAU x the 90th percentile."""
    if not len(v):
        return None
    a = np.asarray(v, float)
    return float(np.median(a[a >= PLATEAU * np.percentile(a, 90)]))


class _Value:
    """One measured value: its samples, the estimate, and the registry's fact kept in step with it."""

    def __init__(self, facts, name, unit, how, min_n, est=plateau, nd=1, moved=MOVED):
        self.facts, self.name, self.unit, self.how, self.min_n, self.est, self.nd = facts, name, unit, how, min_n, est, nd
        self.moved = moved
        self.v = deque(maxlen=KEEP)
        self.n = 0
        self.last = None

    def add(self, x, t):
        self.v.append(x)
        self.n += 1
        if self.n < self.min_n or (self.n % 5 and self.last is not None):
            return
        e = self.est(self.v)
        if e is None:
            return
        e = round(e, self.nd)
        if self.last is None or abs(e - self.last) > self.moved * abs(self.last):
            self.last = e
            self.facts.measured(self.name, e, f"measured live: {self.how}", t, self.n, self.unit)

    def value(self):
        e = self.est(self.v)
        return None if e is None else round(e, self.nd)


def _median(v):
    return float(np.median(np.asarray(v, float))) if len(v) else None


def _mode(v):
    return float(Counter(v).most_common(1)[0][0]) if len(v) else None


class SelfMeasure:
    def __init__(self, facts, profile, skills: dict | None = None):
        """`facts`: track/facts.Facts; `profile`: maplebrain/profile.Profile (the keys: jump, the skills, the
        items); `skills`: assets/mcw/skills.json (None: read) - each skill's MP cost at the profile's level."""
        if skills is None:
            from ..gamedata import load_skills
            skills = load_skills()
        self.facts, self.profile = facts, profile
        V = lambda *a, **k: _Value(facts, *a, **k)      # noqa: E731
        self.walk = V("us.walk_speed", "px/s", f"the top plateau of {WINDOW_S} s windows, one walk key held on one "
                      "node (track/measure.py)", MIN_N["walk"])
        self.climb = V("us.climb_speed", "px/s", f"the top plateau of {WINDOW_S} s windows on a rope, up / down held "
                       "(track/measure.py)", MIN_N["climb"])
        self.apex = V("us.jump_apex", "px", "the median apex of level hops (track/measure.py)", MIN_N["jump"], _median)
        self.jump_vx = V("us.jump_vx", "px/s", "the top plateau of level hops' sideways speed (track/measure.py)",
                         MIN_N["jump"])
        roles = profile.roles()
        self.jump_key = roles.get("jump")
        self.attack_key = roles.get("attack")
        self.cost = {}                                  # skill key -> its MP cost at the profile's level
        for s in profile.skills:
            d = profile.skill_data(s.name, skills) if s.key else None
            row = None if d is None or s.level is None else d["levels"].get(str(s.level))
            if row and row.get("mpCon"):
                self.cost[s.key] = int(row["mpCon"])
        self.items = {i.key: i for i in profile.items if i.use in ("hp", "mp")}
        self.potion = {k: V(f"item.{k}.gives", "points", f"the most frequent {i.use.upper()} step "
                            f"{POTION_S[0]}-{POTION_S[1]} s after the key (track/measure.py)", MIN_N["potion"], _mode, 0)
                       for k, i in self.items.items()}
        rule = facts.get("us.swing_min_s")
        self.busy = BUSY * rule if rule else None       # a key-down this soon after an attack cast is inside its swing
        self._attack_t = None                           # the last attack cast's key-down
        self.gaps = []                                  # (gap, sure) between two attack casts: for the tools, no fact
        self.swing_sure = []                            # the gaps between two casts of ONE key-down each
        self.casts = []                                 # (key-down t, key) of the casts found, for the tool
        self._run = None                                # walk: (t0, x0, node, key)
        self._crun = None                               # climb: (t0, y0, x0, key)
        self._hop = None                                # a jump under way: [t0, x0, y0, min y, the t we left the ground]
        self._downs = {}                                # skill key -> its recent key-down times
        self._last_cast = {}                            # skill key -> its last cast's key-down
        self._prev = (0.0, 0.0)                         # the last frame's (t, x)
        self._waiting = []                              # potions: (t of the key-down, key)
        self._hp = self._mp = None
        self._steps = deque(maxlen=64)                  # (t, stat, the step)

    # ------------------------------------------------------------------ casts (until step 5's `cast` events)
    def on_cast(self, t: float, key: str, sure: bool = True) -> None:
        """A cast of the skill on `key` whose key-down was at t (`sure`: that key-down is known exactly)."""
        last = self._last_cast.get(key)
        self._last_cast[key] = (t, sure)
        self.casts.append((t, key))
        if key != self.attack_key:
            return
        self._attack_t = t
        if last is not None and t - last[0] <= SWING_GAP_MAX:
            if sure and last[1]:
                self.swing_sure.append(t - last[0])
            if self.busy is not None or (sure and last[1]):
                self.gaps.append(t - last[0])

    def _mp_step(self, t, d):
        """An MP step of exactly a skill's cost = a cast of it. Its key-down (the prototype's rule, proto_events.py
        `casts`, without its server-echo cases): that key's first key-down in the CAST_STEP_S before the step
        that is not inside the swing of the attack cast before it - `busy` = BUSY x the RULE's shortest swing
        stance (a stab: 0.844 s for a polearm), so the measured swing length cannot come out under the rule's by
        more than that slack. A weapon with no rule (a claw): the key's first key-down in the window, sure only
        when it is the one key-down there. `swing_sure` keeps the gaps between two such one-key-down casts: the
        swing length with nothing taken from the rule."""
        if d >= 0:
            return
        for key, cost in self.cost.items():
            if cost != -d:
                continue
            c = [x for x in self._downs.get(key, ()) if t - CAST_STEP_S <= x <= t]
            if self.busy is not None and self._attack_t is not None:
                free = [x for x in c if x >= self._attack_t + self.busy]
                if c and not free:
                    return                              # every key-down inside that swing: the server's echo
                c2 = free
            else:
                c2 = c
            if c2:
                self.on_cast(c2[0], key, len(c) == 1)
                self._downs[key].clear()
                return

    # ------------------------------------------------------------------ one frame
    def update(self, t: float, us, keys=()) -> None:
        p = us.place
        for k in keys or ():
            if not k["down"]:
                continue
            kt = k.get("t", t)
            if k["key"] in self.cost:
                self._downs.setdefault(k["key"], deque(maxlen=16)).append(kt)
            if k["key"] in self.items:
                self._waiting.append((kt, k["key"]))
            if k["key"] == self.jump_key and p is not None and p.x is not None and p.place == STAND and us.seen:
                self._hop = [kt, p.x, p.y, p.y, None]
        for stat, now in (("hp", us.hp), ("mp", us.mp)):
            was = self._hp if stat == "hp" else self._mp
            if now is not None:
                if was is not None and now[0] != was:
                    self._steps.append((t, stat, now[0] - was))
                    if stat == "mp":
                        self._mp_step(t, now[0] - was)
                if stat == "hp":
                    self._hp = now[0]
                else:
                    self._mp = now[0]
        while self._waiting and t - self._waiting[0][0] > POTION_S[1]:
            t0, key = self._waiting.pop(0)
            use = self.items[key].use
            got = [d for ts, st, d in self._steps if st == use and d > 0 and POTION_S[0] <= ts - t0 <= POTION_S[1]]
            if got:
                self.potion[key].add(max(got), t)
        if p is None or p.x is None:
            return
        held = us.held
        ok = us.seen
        # walk
        key = "left" if "left" in held else "right"
        one = ("left" in held) != ("right" in held)
        r = self._run
        if ok and one and p.place == STAND and r is not None and r[2] == p.node and r[3] == key:
            if t - r[0] >= WINDOW_S:
                self.walk.add(abs(p.x - r[1]) / (t - r[0]), t)
                self._run = (t, p.x, p.node, key)
        else:
            self._run = (t, p.x, p.node, key) if ok and one and p.place == STAND else None
        # climb
        ckey = "up" if "up" in held else "down"
        cone = ("up" in held) != ("down" in held)
        c = self._crun
        if ok and cone and p.place == ROPE and c is not None and c[3] == ckey and abs(p.x - c[2]) <= 1:
            if t - c[0] >= WINDOW_S:
                self.climb.add(abs(p.y - c[1]) / (t - c[0]), t)
                self._crun = (t, p.y, p.x, ckey)
        else:
            self._crun = (t, p.y, p.x, ckey) if ok and cone and p.place == ROPE else None
        # jump
        h = self._hop
        if h is not None:
            if not ok or t - h[0] > HOP_MAX_S or p.place == ROPE:
                self._hop = None
            elif p.place != STAND:
                if h[4] is None:                        # the first frame in the air: the take-off was the frame before
                    h[4] = self._prev[0]
                    h[1] = self._prev[1]
                h[3] = min(h[3], p.y)
            elif h[4] is not None:                      # landed
                up = h[2] - h[3]
                if up >= HOP_MIN and abs(p.y - h[2]) <= LEVEL_HOP:
                    self.apex.add(up, t)
                    if t - h[4] > 0.2:
                        self.jump_vx.add(abs(p.x - h[1]) / (t - h[4]), t)
                self._hop = None
        self._prev = (t, p.x)

    def report(self) -> dict:
        out = {v.name: (v.value(), v.n) for v in (self.walk, self.climb, self.apex, self.jump_vx)}
        out.update({v.name: (v.value(), v.n) for v in self.potion.values()})
        return out


class MobSpeed:
    """Each kind's speed as seen against the files' rule. `kinds`: track/kinds.kinds() of the map."""

    def __init__(self, facts, kinds: dict):
        self.facts, self.kinds = facts, kinds
        self.val = {i: _Value(facts, f"mob.{i}.speed_x", "x the files' speed", f"the median speed over {WINDOW_S} s "
                              "in a move pose / the files' rule (track/measure.py)", MIN_N["mob"], _median, 2,
                              MOVED_MOB)
                    for i in kinds}
        self._run = {}                                  # mob id -> (t0, x0, y0, node, the last t)

    def sample(self, t: float, mid: int, kind: int, x: float, y: float, pose: str, node=None) -> None:
        """One seen mob on one frame."""
        k = self.kinds.get(kind)
        if k is None:
            return
        moving = pose.rsplit("_", 1)[0] == ("fly" if k.fly else "move")
        r = self._run.get(mid)
        if not moving or r is None or r[3] != node or t - r[4] > 0.05:
            self._run[mid] = (t, x, y, node, t) if moving else None
            return
        if t - r[0] >= WINDOW_S:
            d = abs(x - r[1]) if not k.fly else float(np.hypot(x - r[1], y - r[2]))
            self.val[kind].add(d / (t - r[0]) / k.v_file, t)
            self._run[mid] = (t, x, y, node, t)
        else:
            self._run[mid] = (*r[:4], t)

    def update(self, t: float, mobs) -> None:
        """Per frame with the tracker's records (track/state.Mob)."""
        for m in mobs:
            if m.seen and m.confirmed:
                self.sample(t, m.id, m.kind, m.x, m.y, m.pose, m.node if m.place == "stand" else None)

    def report(self) -> dict:
        return {i: (v.value(), v.n) for i, v in self.val.items() if v.n}


class Hits:
    """Hits per kill by mob kind and skill, from the events (`on_hit` / `on_died`: a mob_hit / mob_died BY US of
    PLAN-tracker step 5). The fact `hits.<kind>.<skill>` = the mean hits of the mobs we killed with that skill
    alone, seen from their first hit."""

    def __init__(self, facts):
        self.facts = facts
        self.open = {}                                  # mob id -> [kind, {skill: hits}]
        self.kills = {}                                 # (kind, skill) -> Counter of hits
        self.val = {}

    def on_hit(self, t: float, mid: int, kind: int, skill: str) -> None:
        h = self.open.setdefault(mid, [kind, Counter()])
        h[1][skill] += 1

    def on_died(self, t: float, mid: int, kind: int, skill: str | None = None) -> None:
        """The mob died; `skill`: the killing blow's, when the death itself is the first sign of that hit."""
        h = self.open.pop(mid, [kind, Counter()])
        if skill is not None:
            h[1][skill] += 1
        if len(h[1]) != 1:
            return
        (sk, n), = h[1].items()
        self.kills.setdefault((kind, sk), Counter())[n] += 1
        v = self.val.get((kind, sk))
        if v is None:
            v = self.val[(kind, sk)] = _Value(self.facts, f"hits.{kind}.{sk}", "hits per kill", "the mean hits of the "
                                              "mobs killed with that skill alone (track/measure.py)", MIN_N["hits"],
                                              lambda s: float(np.mean(s)) if len(s) else None, 2, MOVED_HITS)
        v.add(n, t)

    def gone(self, mid: int) -> None:
        self.open.pop(mid, None)

    def report(self) -> dict:
        return {k: dict(sorted(c.items())) for k, c in self.kills.items()}
