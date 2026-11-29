"""The events (docs/state_model.md section 4; PLAN-tracker design 8, step 5): what happened since the last frame, so a
reader never compares two frames to find it - `cast`, `mob_hit` (by us / another / unknown), `mob_died` with its
CREDIT and our share of the damage, each HUD step (`hp`, `mp`, `exp`) with its cause; the other trackers' events
(mob_new / mob_gone / mob_left / spawn_seen, player_new / player_left, drop_new / drop_gone, slot, fact) pass through.
Nothing here knows the brain. The reference is the prototype tools/perc/track/proto_events.py (measurement 6): its rules
and constants (config.Events) are ported, made to run frame by frame; the HP meter (step 5a) is the hit's first witness.

Per frame, after the mob tracker: `update(t, keys, hud, me, place, mobs, events)` - our key events since the last frame
({"t", "key", "down"}), the HUD's numbers (hp, mp: [cur, max]; exp points; None = not read), our feet on the map and
our place (track/us.py), the mob records (track/state.Mob, tentative ones included) and this frame's events of the other
trackers -> this frame's events. A cast is known at its MP step (<= server_by after the key-down); a hit, a death and a
HUD step's cause are decided `settle_s` after they happened (every cast that can own them is confirmed by then). Every
event carries `t`, when it happened (a cast: its key-down; a hit: its first witness; a death: its die pose's begin).

THE SKILLS (`skill_rules`): every skill of the profile on a key that costs MP (a cast is confirmed by its MP step; a
skill with no MP cost cannot be - the plain attack is not cast-counted), its numbers from Skill.img at the profile's
level (MP, HP, mobs, box / range, cooltime, a buff's time), its swing from THE RULE (the registry's `us.stance_ms`: the
weapon's stances at the attack speed now; step 6b) - a skill with its own measured action (Rush) from `own_swing`, a
skill whose Skill.img `action` is a body action (a buff's alert2: attacks.json `action_frames`) from that action's
frames by the same rule at the weapon's attack speed - and its windows (config.Events: per skill name; a skill not
measured takes the defaults). A BOOSTER (a buff of the weapon's class: Skill.img `weapon`, its `x`): from its cast to
its `time` later, every weapon-stance swing is the rule's at the boosted attack speed; a buff's own action stays at the
weapon's (step 5b: a press 0.472 s after Haste with the Booster running did not cast - the boosted alert2 ends at 0.411).
A THROW (config `flight`, `reach`: Lucky Seven, step 5b): its hit / die pose begins a + b x the mob's distance in front
at the key-down (the star's flight) + flight_tol; its box is the measured one (the mob's feet at the key-down: no
reach_pad, the walk until the hit is in the measurement).

CAST (`Casts`, the prototype's `casts`, walked in time order): a skill key's key-down is a MAYBE unless a swing is
running (inside `busy` = busy_share x the shortest stance of the cast before), the HUD's MP is under the cost, or the
skill's cooltime runs (a key-down on a rope stays a MAYBE: our place's rope is a belief, the MP step decides). The
recovery tick and the MP potions are LEARNED (a rise up to recovery_share of the max, or after an mp item's key-down,
that no cast explains); a cast's cost + up to that share is its cost shown back. An MP step's readings are tried in
order until one is confirmed: exactly one skill's -cost, one -cost + a recovery tick / an MP potion shown in the same
repaint, -2 x one skill's cost (two casts in one repaint, counted as two) - step 5b: Claw Booster's -30 is no two
Hastes of 15. A reading confirms: 1. the server's own subtraction of a cast whose cost a server value showed back (a
recovery tick may come in the same repaint); 2. else the first MAYBE of that key within mp_shown before the step - or,
up to server_by back, the first MAYBE with a server value shown between it and the step (the client's step painted
over), or the ONLY MAYBE of that key there (its step late, "late"); 3. else THE HOLD (the user, 2026-11-28: a held key
casts again with no key-down; any skill key, the MP step confirms): the key down when the last cast's swing ended -
held since before it, or pressed inside it and still down at its end (the game casts then, step 5b) - a cast at
max(its key-down, last + the stance), its step from the shortest stance - hold_early_s to the longest + server_by. The
MP step says THAT a cast happened and which skill, never WHEN: a cast's time is its key-down (or the hold's rhythm);
`t_hi` = the last MAYBE that fits as well when the first one came inside the longest stance of the cast before (it may
have been ignored).

MOB_HIT. The witnesses, from the mob records frame by frame: the HP METER appearing (`hp` read for the first time) or its
green share FALLING by more than meter_fall; a HIT POSE beginning (a hit1 sighting after a living pose: its begin
exact when the mob was seen on the frame before, else between); a DIE POSE beginning (at the death, below). Each is
judged against our casts: one whose WINDOW (key-down + land for a pose - a throw's flight line at the mob's distance -,
+ meter_win for a meter) meets the witness's time, the mob in that skill's reach (its box against the mob's body, + reach_pad; the side we face = the last left /
right key-down; a box mirrored behind us = "unknown") -> BY US; the time fits but the reach does not -> UNKNOWN; no
window -> BY ANOTHER (on a mob with a meter: its green share falling outside our windows; on a mob with no meter: a hit
pose with no hit of ours - step 5a's clarifications). A meter FALL the meter takes back (a rise to its level before
within meter_misread_s: a meter never rises) is a misread - no witness, no damage in the credit. A NEW meter needs no reach (only a mob we hit shows one: step 5a,
0 of 187 otherwise); a new meter in no window of ours is a continuation (a track that took over a meter) -> unknown. One
blow = one `mob_hit`: our witnesses of one cast on one mob together, another's within merge_s on one mob together; a
hit pose that turns into the die pose within same_blow_s is the killing blow's own (the death's); another's hit pose
seen for under pose_noise_s with a living pose right after is the fit's pose noise (no blow). The mob's place at a cast
(the reach): between its sightings within 0.25 s, else the tracker's record within 0.05 s (its remembered place while
unseen), else its first sighting within first_seen_s after the key-down (out from under our skill's effect); our place:
the nearest sighting within 1 s (a swing holds us still).
CORPSE TRACKS: a new track (not faded in) first seen on a DYING mob's body (corpse_dx / corpse_dy of where its die pose
was first seen, until its die1 ends + corpse_s) is the dead body read as a live pose - its mob_new is not passed on, its
witnesses and its death are not events.

MOB_DIED (the user's answers 2026-11-26: question 8 = (a); `.claude/rules/perception.md`): the mob tracker's death (a die
pose under the fade rule, its die1 animation over; a death a living pose takes back is no death) at the die pose's
BEGIN - seen (a living sighting on the frame before), counted back from the first die-frame change seen (the kind's
die1 delays), else its first sighting (t_lo = the last living one). The begin judged like a hit = the killing blow.
Its CREDIT: our share of the HP the meter saw lost - every drop owned by its witness's verdict (the first reading's
lost part ours when our window caused it and no blow of another's came before it, else unknown: the user's change 3,
2026-11-28), the last reading (the meter goes at the killing hit) the killing blow's; no meter: the blows' owners ->
`ours` (only us), `shared` (us and another), `theirs` (only another), `unknown` (else); `share` = ours / all seen
(None: not known). EXP is not in this rule (solo captures grade it offline: tools/perc/track/replay_events.py).

THE HUD's STEPS (`hud_cause`, the prototype's `step_causes`): MP - a cast (its own step, the server's step, a cost shown
back by a server value and subtracted again), a potion (an mp item's key-down potion_lag before), the recovery tick (a
rise up to recovery_share of the max that nothing else explains); HP - a cast's HP cost (the same repaint as its MP
step, or a step of exactly that cost between its key-down and server_by after it that no other step paid), a potion, the recovery, a HURT (with the mobs whose body was over ours touch_s before); EXP - "a kill we damaged"
(with the mobs whose die pose began exp_die around it). A step nothing explains is "other".
"""
from collections import Counter, deque
from dataclasses import dataclass, field

import numpy as np

from ..config import Events as EventsCfg

PASS = ("mob_new", "mob_gone", "mob_left", "spawn_seen", "player_new", "player_left", "drop_new", "drop_gone", "slot",
        "fact")
LIVING = ("stand", "move", "fly", "jump", "hit1")
KEEP_S = 6.0                        # s of history kept (positions, sightings, casts)


@dataclass
class SkillRule:
    key: str
    name: str
    use: str
    mp: int
    hp: int
    mobs: int
    cooltime: float
    box: tuple | None               # (ltx, lty, rbx, rby) facing left from Skill.img, None: the weapon's stances
    range_pct: int
    busy_s: float                   # a key-down this soon after this skill's cast is inside its swing
    swing: tuple                    # (shortest, longest) stance s: a held key's next cast
    land: tuple                     # key-down -> a hit / die pose begins
    mwin: tuple                     # key-down -> its HP meter appears / falls
    flight: dict | None = None      # a throw: {pose: (a, b)} - key-down -> the pose begins = a + b x the distance
    reach: tuple | None = None      # a throw's measured box (front lo, hi, dy lo, hi): config.Events.reach
    boost: tuple | None = None      # a Booster: (its attack speed change, its time s) - the swing rule while it runs
    src: str = "stance"             # where its swing comes from: stance (the weapon's) / action (its own) / own_swing


def skill_rules(profile, skills: dict, stance_ms: dict | None, cfg: EventsCfg, attacks: dict | None = None,
                tier: int | None = None) -> dict:
    """key -> SkillRule for the profile's skills on a key with an MP cost at their level (Skill.img). The swing: the
    rule's weapon stances (`stance_ms`), a skill with its own measured action (config own_swing), or a skill whose
    Skill.img `action` is a body action of attacks.json `action_frames` (a buff's alert2) at the attack speed `tier`
    (the swing rule paces it too: v83 HeavenClient's Char::attack(action))."""
    from ..brain.reach import stance_ms as rule_ms
    lo_hi = None
    if stance_ms:
        ex = [v[0] for v in stance_ms.values()]
        lo_hi = (min(ex) / 1000, max(ex) / 1000)
    af = (attacks or {}).get("action_frames") or {}
    out = {}
    for s in profile.skills:
        if not s.key or s.level is None:
            continue
        d = profile.skill_data(s.name, skills)
        if d is None:
            continue
        row = dict(d.get("common") or {})
        row.update(d["levels"].get(str(s.level)) or {})
        if not row.get("mpCon"):
            continue
        acts = [a for a in (d.get("action") or []) if a in af]
        if s.name in cfg.own_swing:
            busy, sw = cfg.own_swing[s.name]
            swing = (sw, sw)
        elif acts and tier is not None:
            ms = [rule_ms(af[a], tier) / 1000 for a in acts]
            swing = (min(ms), max(ms))
            busy = cfg.busy_share * swing[0]
        elif lo_hi is not None:
            swing = lo_hi
            busy = cfg.busy_share * lo_hi[0]
        else:
            continue                                    # no rule for its swing: not cast-counted
        boost = None
        if s.use == "buff" and profile.attack_speed is not None:
            _, parts, _ = profile.attack_speed_now(skills, (s.name,))
            if parts and row.get("time"):
                boost = (parts[0][2], float(row["time"]))
        box = (*row["lt"], *row["rb"]) if "lt" in row and "rb" in row and s.use != "buff" else None
        out[s.key] = SkillRule(s.key, s.name, s.use, int(row["mpCon"]), int(row.get("hpCon", 0)),
                               int(row.get("mobCount", 1)), float(row.get("cooltime", 0) or 0), box,
                               int(row.get("range", 100)) if box is None and s.name != "Lucky Seven" else 100,
                               busy, swing, tuple(cfg.land.get(s.name, cfg.land_default)),
                               tuple(cfg.meter_win.get(s.name, cfg.meter_default)),
                               cfg.flight.get(s.name), cfg.reach.get(s.name), boost,
                               "own_swing" if s.name in cfg.own_swing else "action" if acts and tier is not None
                               else "stance")
    return out


@dataclass
class Cast:
    key: str
    skill: str
    t: float                        # the swing's start: the key-down (or the hold's rhythm)
    how: str                        # key / server (the client's step painted over) / held
    t_mp: float                     # the MP step that confirmed it
    t_hi: float = 0.0               # the latest key-down that may have started it instead
    me: tuple | None = None         # our feet at t
    facing: int = 0                 # the belief at t
    shown_back: float | None = None
    again: float | None = None
    n: int = 0                      # its number in the stay


class Casts:
    """The prototype's `casts`, frame by frame. `rules`: skill_rules()."""

    def __init__(self, rules: dict, cfg: EventsCfg):
        self.rules, self.cfg = rules, cfg
        self.down = {k: None for k in rules}
        self.spans = {k: deque(maxlen=8) for k in rules}  # [t down, t up or None, index in presses]: the key's presses
        self.maybe = []                                  # [t, key, index in presses, weak]
        self.marks = deque(maxlen=12)                    # times a server value was shown
        self.last, self.busy, self.soft = None, -1e9, -1e9
        self.last_of = {}
        self.presses = []                                # [t, key, what]: every key-down of a skill key
        self.rises = {0}                                 # MP rises a cast's step can carry in the same repaint
        self.new = []                                    # casts confirmed since the caller took them
        self.n = 0

    def key(self, t: float, key: str, down: bool, mp: int | None, place: str | None) -> None:
        if key not in self.rules:
            return
        if not down:
            self.down[key] = None
            if self.spans[key] and self.spans[key][-1][1] is None:
                self.spans[key][-1][1] = t
            return
        self.down[key] = t
        self.spans[key].append([t, None, len(self.presses)])
        s, lk = self.rules[key], self.last_of.get(key)
        if t < self.busy:
            what = "in swing"
        elif mp is not None and mp < s.mp:
            what = "no mp"
        elif lk is not None and s.cooltime and t - lk.t < s.cooltime - 0.06:
            what = "cooldown"
        else:                                           # (on a rope - no attack there, game_rules F1 - it stays a
            what = "rope" if place == "rope" else "none"    # MAYBE: our place's rope is a belief, the MP step decides)
        self.presses.append([t, key, what])
        if what in ("none", "rope"):
            self.maybe.append([t, key, len(self.presses) - 1, t < self.soft])

    def _confirm(self, m, key, how, ts, t=None) -> Cast:
        s = self.rules[key]
        c = Cast(key, s.name, m[0] if m else t, how, ts)
        c.t_hi = c.t
        if m and m[3]:
            c.t_hi = max([x[0] for x in self.maybe if x[1] == key and c.t <= x[0] <= ts - 0.02] or [c.t])
        self.n += 1
        c.n = self.n
        self.last, self.busy, self.soft = c, c.t + s.busy_s, c.t + s.swing[1] + 0.02
        self.last_of[key] = c
        keep = []
        for x in self.maybe:
            if m is not None and x[2] == m[2]:
                self.presses[x[2]][2] = "cast"
            elif x[0] < c.t:
                self.presses[x[2]][2] = "none"
            elif x[0] < self.busy or x[0] <= ts:
                self.presses[x[2]][2] = "in swing"
            else:
                x[3] = x[0] < self.soft
                keep.append(x)
        self.maybe = keep
        self.new.append(c)
        return c

    def _one(self, key: str, ts: float, back: float) -> str | None:
        """One cast of `key` confirmed by a step at ts: its key-down (a painted-over one up to `back` s before), or
        the hold."""
        mp0 = self.cfg.mp_shown[1]
        new = [m for m in self.maybe if m[1] == key and m[0] >= ts - mp0]
        old = [m for m in self.maybe if m[1] == key and ts - back <= m[0] < ts - mp0 and
               (back > self.cfg.server_by or any(m[0] < s < ts for s in self.marks))]
        if old or new:
            self._confirm((old or new)[0], key, "server" if old else "key", ts)
            return f"cast {key}" + (" (the server's step: the client's was painted over)" if old else "")
        late = [m for m in self.maybe if m[1] == key and ts - self.cfg.server_by <= m[0] < ts - mp0]
        if len(late) == 1 and not any(m[1] != key for m in self.maybe if late[0][0] < m[0] < ts):
            self._confirm(late[0], key, "late", ts)     # the only key-down that can have cast it: its step came late
            return f"cast {key} (its step late: {ts - late[0][0]:.2f} s, no server value between)"
        # THE HOLD: the key down when the last cast's swing ended (held since before it, or pressed inside it and still
        # down at its end - the game casts again then: step 5b, a press 0.637 s after a cast, let go 0.12 s later)
        last = self.last
        if last is None:
            return None
        sl = self.rules[last.key]
        e0, e1 = last.t + sl.swing[0] - self.cfg.hold_early_s, last.t + sl.swing[1]
        sp = next((x for x in reversed(self.spans[key]) if x[0] < self.busy and x[0] <= e1 and
                   (x[1] is None or x[1] >= e0)), None)
        if sp is not None and e0 <= ts <= e1 + self.cfg.server_by:
            if 0 <= sp[2] < len(self.presses) and self.presses[sp[2]][2] == "in swing":
                self.presses[sp[2]][2] = "cast (held to the swing's end)"
            self._confirm(None, key, "held", ts, max(sp[0], last.t + sum(sl.swing) / 2))
            return f"cast {key} (held key)"
        return None

    def step(self, ts: float, stat: str, d: int, learn: bool = False, cap: float = 0.0) -> str | None:
        """One HUD step (in time order with the keys) -> its cause when it is a cast's (MP; None: not one). `learn`:
        an MP rise no cast explains that is a recovery tick or an MP potion (the caller's rule): its size is one a
        cast's step can carry in the same repaint (the prototype knew +3 and +150 from the start); `cap` = the
        recovery tick's bound (recovery_share x the max): a rise of a cast's cost + up to it is that cost shown back
        before any tick was seen."""
        why = self._step(ts, stat, d, cap)
        if why is None and learn and stat == "mp" and d > 0:   # (a rise a cast explains - a cost shown back -
            self.rises.add(d)                                   # is no tick: +15 would make every +3 a cast)
        return why

    def _step(self, ts: float, stat: str, d: int, cap: float = 0.0) -> str | None:
        sb, mp0 = self.cfg.server_by, self.cfg.mp_shown[1]
        two = sb + max([s.swing[1] for s in self.rules.values()] or [0])
        self.maybe = [m for m in self.maybe if ts - m[0] <= two]    # (sb: one cast; + a stance: two in a repaint)
        last = self.last
        if stat != "mp":
            if not (stat == "hp" and d < 0 and last is not None and -d == self.rules[last.key].hp and ts == last.t_mp):
                self.marks.append(ts)               # (a cast's own HP cost is the client's, not a server value)
            return None
        # every reading of the step, tried in this order until one is confirmed: one cast of exactly a skill's cost,
        # one cast + a server's rise in the same repaint, two casts of one skill in one repaint (step 5b: Claw Booster's
        # -30 was read as two Hastes of 15 and never confirmed)
        combos = [(k, 0, 1) for k, s in self.rules.items() if d == -s.mp]
        combos += [(k, r, 1) for k, s in self.rules.items() for r in sorted(self.rises, reverse=True)
                   if r and d == r - s.mp]
        combos += [(k, 0, 2) for k, s in self.rules.items() if d == -2 * s.mp]
        again = last is not None and last.shown_back is not None and last.again is None and ts - last.t <= sb + 0.15
        combos = [c for c in combos if not c[1] or (again and c[2] == 1 and c[0] == last.key) or
                  any(m[1] == c[0] and m[0] >= ts - mp0 for m in self.maybe)]
        #   (cost + a server's rise in one repaint needs a fresh MAYBE - or it is a cost shown back, taken again with a
        #    recovery tick in the same repaint: step 5b, -13 = -16 + 3)
        if not combos:
            x = d - self.rules[last.key].mp if last is not None else None
            if d > 0 and last is not None and last.shown_back is None and ts - last.t <= sb \
                    and (x in self.rises or 0 < x <= cap):
                last.shown_back = ts
                self.marks.append(ts)
                return f"cast {last.key} shown back by a server value" + (f" (+{x})" if x else "")
            self.marks.append(ts)
            return None
        for key, extra, k in combos:
            if k == 1 and again and last.key == key:
                last.again = ts
                self.marks.append(ts)
                return f"cast {key} subtracted again by the server" + (f" {extra:+d} in the same repaint" if extra else "")
            got = [self._one(key, ts, sb + self.rules[key].swing[1] if k == 2 and not i else sb) for i in range(k)]
            if all(g is None for g in got):
                continue
            if extra:
                self.marks.append(ts)
            why = got[0] or got[-1]
            if k == 2:
                why = f"{sum(g is not None for g in got)} casts {key} in one repaint"
            return why + (f" {extra:+d} of the server's in the same repaint" if extra else "")
        self.marks.append(ts)
        return None


class _Mh:
    """One track's history for the events."""
    __slots__ = ("id", "kind", "conf", "seen", "pos", "last_n", "living", "readings", "blows", "first_by", "died",
                 "gone_t", "hits", "read_t", "corpse_of", "die_at")

    def __init__(self, tid, kind):
        self.id, self.kind, self.conf = tid, kind, False
        self.seen = deque()                         # (t, anim, frame no, n): its sightings, KEEP_S
        self.pos = deque()                          # (t, x, y): seen positions, KEEP_S
        self.last_n = None                          # the frame it was last seen on
        self.living = None                          # the last living anim seen
        self.readings = []                          # [t, hp, verdict]: its meter's changes (verdict once judged)
        self.read_t = None                          # the last frame its meter was read (changed or not)
        self.corpse_of = None                       # a track begun on this dying mob's body (its id): no mob
        self.die_at = None                          # (t, x, y): its die pose first seen in its last dying stretch
        self.blows = []                             # its mob_hit events
        self.first_by = None
        self.died = False
        self.gone_t = None
        self.hits = Counter()


@dataclass
class _R:
    """A witness to judge: kind hit / die / mnew / mfall."""
    t: float
    t_lo: float
    kind: str
    id: int
    reading: list | None = None
    x: float = 0.0
    y: float = 0.0


class Events:
    """`profile`: maplebrain/profile.Profile; `skills`: assets/mcw/skills.json's; `mobs`: the map's mob.json dicts
    {id: dict}; `stance_ms`: the registry's `us.stance_ms` (the rule); `hits`: track/measure.Hits to feed (or None)."""

    def __init__(self, profile, skills: dict, mobs: dict, stance_ms: dict | None, cfg: EventsCfg | None = None,
                 attacks: dict | None = None, hits=None):
        from ..gamedata import RANGED
        from .facts import _attacks
        self.cfg = cfg or EventsCfg()
        self.profile, self.mobs_info, self.hits_measure = profile, mobs, hits
        self._skills = skills
        self._attacks = attacks if attacks is not None else _attacks(None)
        self.tier0 = profile.attack_speed_now(skills, ())[0] if profile.attack_speed is not None else None
        self.tier, self.boost_until = self.tier0, None
        self.rules = skill_rules(profile, skills, stance_ms, self.cfg, self._attacks, self.tier0)
        self.casts = Casts(self.rules, self.cfg)
        self.ranged = profile.weapon_class in RANGED
        self.weapon_type, self.attack_speed = profile.weapon_type, profile.attack_speed
        self.items = {i.key: i.use for i in profile.items if i.use in ("hp", "mp")}
        self.facing = 0
        self.face_t = deque()                       # (t, facing after it)
        self.item_t = deque()                       # (t, key): item key-downs
        self.me = deque()                           # (t, x, y)
        self.touch = deque()                        # (t, [mob ids whose body is over ours])
        self.mh = {}                                # track id -> _Mh
        self.recent = deque()                       # confirmed casts, KEEP_S
        self.pending = []                           # witnesses to judge
        self.deaths = []                            # [die begin, track id, how, t_lo, the tracker's event]
        self.steps = deque()                        # [t, stat, d, cause or None, hp max / mp max, extra]
        self.hud = {"hp": None, "mp": None, "exp": None}
        self.mx = {"hp": None, "mp": None}
        self.out = []
        self.t = None
        self.n = 0
        self.prev_n = None
        self._box = {}
        self.rise = {"hp": Counter(), "mp": Counter()}  # recovery-sized rises seen
        self.stats = Counter()
        self._hp_paid = set()                       # casts (their n) whose HP cost an HP step has paid
        self.all_casts = []                         # every cast (for the tools)
        self.witnesses = []                         # every witness judged: (r, by, cast or None) - for the tools

    # ------------------------------------------------------------------ one frame
    def update(self, t: float, keys=(), hud=None, me=None, place=None, mobs=(), events=()) -> list:
        self.t, self.n = t, self.n + 1
        self.out = []
        if self.boost_until is not None and t >= self.boost_until:
            self._set_tier(self.tier0)                  # the Booster ran out (its Skill.img time)
            self.boost_until = None
        mp_now = self.hud["mp"]
        for k in sorted(keys or (), key=lambda k: k["t"]):
            kt, key, down = k["t"], k["key"], k["down"]
            if down and key in ("left", "right"):
                self.facing = -1 if key == "left" else 1
                self.face_t.append((kt, self.facing))
            if down and key in self.items:
                self.item_t.append((kt, key))
            self.casts.key(kt, key, down, mp_now, place)
        if hud is not None:
            for stat in ("exp", "hp", "mp"):                 # the prototype's order within one frame
                v = hud.get(stat)
                if v is None:
                    continue
                cur = v if stat == "exp" else v[0]
                if stat != "exp":
                    self.mx[stat] = v[1]
                was = self.hud[stat]
                self.hud[stat] = cur
                if was is None or cur == was:
                    continue
                d = int(cur - was)
                cause = self.casts.step(t, stat, d, learn=stat == "mp" and d > 0 and self._rise_known(t, d),
                                        cap=self.cfg.recovery_share * (self.mx.get("mp") or 0))
                self.steps.append([t, stat, d, cause, self.mx.get(stat), None])
                if stat == "hp" and cur == 0:
                    self.out.append({"ev": "we_died", "t": t})
        for c in self.casts.new:
            c.me = self._me_at(c.t)
            c.facing = self._facing_at(c.t)
            self.recent.append(c)
            self.all_casts.append(c)
            s = self.rules[c.key]
            self.out.append({"ev": "cast", "t": round(c.t, 4), "key": c.key, "skill": c.skill, "how": c.how,
                             "t_mp": round(c.t_mp, 4), "until": round(c.t + s.swing[1], 4)})
            if s.boost is not None and self.tier0 is not None:  # a Booster: the swing rule at its tier while it runs
                self._set_tier(max(0, min(10, self.tier0 + s.boost[0])))
                self.boost_until = c.t + s.boost[1]
        self.casts.new = []
        if me is not None:
            self.me.append((t, float(me[0]), float(me[1])))
        self._mobs(t, mobs, me)
        for e in events or ():
            if e.get("ev") == "mob_new" and self._corpse(e):
                continue                            # a dead body read as a live pose: no new mob
            if e.get("ev") == "mob_died":
                h = self.mh.get(e["id"])
                if h is not None and h.corpse_of is not None:
                    self.stats["corpse track: no second death"] += 1
                    continue
                self._death_seen(e)
            elif e.get("ev") in PASS:
                self.out.append(e)
                if e["ev"] in ("mob_gone", "mob_left") and e["id"] in self.mh:
                    self.mh[e["id"]].gone_t = t
        self._settle(t)
        self._annotate(mobs)
        self._prune(t)
        self.prev_n = self.n
        return self.out

    def finish(self) -> list:
        """The end of a stay: everything waiting is decided now -> its events."""
        self.out = []
        self._settle(float("inf"))
        return self.out

    def _set_tier(self, tier):
        """Every attack's swing by the rule at this attack speed tier (a Booster's cast or its end): the weapon's stances
        (track/facts.stance_rule). A skill's own action (a buff's alert2) stays at the weapon's own tier (step 5b: with
        Claw Booster running, a press 0.472 s after Haste did not cast - the boosted rule would end it at 0.411 s, the
        weapon's tier at 0.486; every buff case fits 0.486); a measured own_swing stays."""
        if tier is None or tier == self.tier:
            return
        from .facts import stance_rule
        st = stance_rule(self._attacks, self.weapon_type, tier) if self.weapon_type else None
        new = skill_rules(self.profile, self._skills, st, self.cfg, self._attacks, tier)
        for k, s in self.rules.items():
            if k in new and s.src == "stance":
                s.busy_s, s.swing = new[k].busy_s, new[k].swing
        self.tier = tier
        self.stats[f"the swing at attack speed {tier}"] += 1

    def _rise_known(self, t, d) -> bool:
        """An MP rise that is a recovery tick (up to recovery_share of the max) or follows an mp item's key-down."""
        mx = self.mx.get("mp")
        if mx and d <= self.cfg.recovery_share * mx:
            return True
        lo, hi = self.cfg.potion_lag
        return any(t - hi <= tt <= t - lo and self.items.get(k) == "mp" for tt, k in self.item_t)

    # ------------------------------------------------------------------ our place, facing
    def _me_at(self, t, slack=0.25, hold=1.0):
        """Our feet at t: the sighting nearest t within `slack`; else the nearest within `hold` (a swing holds us
        still ~0.85 s; our tag is often under the skill's effect then)."""
        best = None
        for tt, x, y in reversed(self.me):
            if tt < t - hold:
                break
            if abs(tt - t) <= hold and (best is None or abs(tt - t) < abs(best[0] - t)):
                best = (tt, x, y)
        return None if best is None else (best[1], best[2])

    def _facing_at(self, t) -> int:
        f = 0
        for tt, v in self.face_t:
            if tt > t:
                break
            f = v
        return f if f or not self.face_t else (self.face_t[0][1] if self.face_t[0][0] <= t else 0)

    # ------------------------------------------------------------------ the mobs' witnesses
    def _body(self, kind):
        """(lt, rb) of the kind's first stand frame, facing left."""
        if kind not in self._box:
            fr = (self.mobs_info.get(kind) or {}).get("frames") or {}
            f0 = (fr.get("stand") or fr.get("move") or fr.get("fly") or [{}])[0]
            self._box[kind] = (tuple(f0.get("lt") or (-30, -50)), tuple(f0.get("rb") or (30, 0)))
        return self._box[kind]

    def _mobs(self, t, mobs, me):
        touching = []
        tol = self.cfg.touch_tol
        for m in mobs:
            h = self.mh.get(m.id)
            if h is None:
                h = self.mh[m.id] = _Mh(m.id, m.kind)
            h.kind = m.kind
            if m.confirmed:
                h.conf = True
            if not m.seen:
                if m.confirmed and m.state != "dying":   # remembered: where the tracker holds it (its set's
                    h.pos.append((t, float(m.x), float(m.y), False))     # middle), for the reach at a cast
                continue
            anim, _, fno = m.pose.rpartition("_")
            fno = int(fno) if fno.isdigit() else 0
            exact = h.last_n is not None and h.last_n == self.prev_n
            prev = h.seen[-1] if h.seen else None
            if anim == "hit1" and h.living != "hit1" and m.state != "dying":
                t_lo = t if exact else (prev[0] if prev else t - 1.0)
                self.pending.append(_R(t, t_lo, "hit", m.id, None, m.x, m.y))
            if anim in LIVING:
                h.living = anim
            if m.state == "dying":
                if h.die_at is None:
                    h.die_at = (t, float(m.x), float(m.y))
            elif h.die_at is not None and anim in LIVING:
                h.die_at = None                     # a death taken back
            h.seen.append((t, anim, fno, self.n))
            h.pos.append((t, float(m.x), float(m.y), True))
            h.last_n = self.n
            if m.hp is not None and m.hp_t is not None and abs(m.hp_t - t) < 1e-6:
                rd = h.readings[-1] if h.readings else None
                if rd is None:
                    r = [t, float(m.hp), None]
                    h.readings.append(r)
                    self.pending.append(_R(t, t if exact else (prev[0] if prev else t - 1.0), "mnew", m.id, r, m.x, m.y))
                elif rd[1] - m.hp > self.cfg.meter_fall:
                    r = [t, float(m.hp), None]
                    h.readings.append(r)
                    self.pending.append(_R(t, h.read_t, "mfall", m.id, r, m.x, m.y))
                elif m.hp - rd[1] > self.cfg.meter_fall:
                    h.readings.append([t, float(m.hp), "rise"])  # a rise: a new level (step 5a: an id error)
                h.read_t = t
            if me is not None and m.state != "dying":
                lt, rb = self._body(m.kind)
                x0, x1 = (lt[0], rb[0]) if m.facing < 0 else (-rb[0], -lt[0])
                if m.x + x0 - tol <= me[0] <= m.x + x1 + tol and m.y + lt[1] - tol <= me[1] and \
                        m.y + rb[1] + tol >= me[1] - 50:
                    touching.append(m.id)
        self.touch.append((t, touching))

    def _death_seen(self, e):
        """The tracker's mob_died (its die1 over): the die pose's begin from the track's sightings (the prototype's
        `_events`)."""
        h = self.mh.get(e["id"])
        if h is None or not h.seen:
            self.deaths.append([e["t"], e["id"], "not seen", e["t"] - 1.0, e])
            return
        s = list(h.seen)
        k0 = len(s) - 1
        if s[k0][1] != "die1":                      # the last sightings are not of the die pose
            k0 = max((k for k in range(len(s)) if s[k][1] == "die1"), default=None)
            if k0 is None:
                self.deaths.append([s[-1][0], e["id"], "no die pose seen", s[-1][0] - 1.0, e])
                return
        while k0 > 0 and s[k0 - 1][1] == "die1":
            k0 -= 1
        t_lo = s[k0 - 1][0] if k0 else s[k0][0] - 1.0
        t0, how = s[k0][0], "first sighting"
        if k0 > 0 and s[k0 - 1][3] == s[k0][3] - 1 and s[k0][2] == 0:
            how, t_lo = "seen", t0
        else:
            cum = self._die_cum(h.kind)
            for k in range(k0 + 1, len(s)):
                if s[k][1] != "die1":
                    break
                if s[k][3] == s[k - 1][3] + 1 and s[k][2] == s[k - 1][2] + 1 and s[k][2] < len(cum):
                    t0 = max(t_lo, s[k][0] - cum[s[k][2]])
                    how, t_lo = "counted back", t0
                    break
        self.deaths.append([t0, e["id"], how, t_lo, e])

    def _die_cum(self, kind) -> list:
        fr = ((self.mobs_info.get(kind) or {}).get("frames") or {}).get("die1") or []
        c, out = 0.0, []
        for f in fr:
            out.append(c)
            c += (f.get("delay") or 100) / 1000
        return out or [0.0]

    # ------------------------------------------------------------------ judging
    def reach_box(self, key, kind):
        """The skill's reach against a mob kind (brain/reach.py's boxes: the weapon's stances, a skill's `range`
        stretching the far edge, a skill's own box replacing them) -> Box (lo, hi in front, ylo, yhi), or None (a throw
        with no box: config ranged_reach)."""
        if (key, kind) not in self._box:
            from ..brain.reach import Box, Reach, body, boxes_vs
            s = self.rules[key]
            if s.reach is not None:                     # a throw's measured box (the mob's feet: config reach)
                self._box[(key, kind)] = Box(*s.reach)
            elif s.box is None and self.ranged:
                self._box[(key, kind)] = None
            else:
                st = [s.box] if s.box else Reach(self.weapon_type, attacks=self._attacks,
                                                 attack_speed=self.attack_speed).stances
                st = [(ltx * s.range_pct / 100, lty, rbx, rby) for ltx, lty, rbx, rby in st]
                self._box[(key, kind)] = boxes_vs(st, body(self.mobs_info.get(kind) or {}))[1]
        return self._box[(key, kind)]

    def _mob_at(self, h, t, slack=0.25):
        """The mob's feet at t (the prototype's Life.at on the tracker's own records): between two sightings within
        `slack` of t, else the nearest sighting within 0.05 s, else the record nearest t within 0.05 s while the
        tracker held it unseen (its remembered place); None: not known."""
        p = list(h.pos)
        if not p:
            return None
        ts = [q[0] for q in p]
        k = int(np.searchsorted(ts, t))
        if k < len(p) and abs(ts[k] - t) < 1e-6 and p[k][3]:
            return p[k][1], p[k][2]
        a = next((j for j in range(k - 1, -1, -1) if p[j][3]), None)
        b = next((j for j in range(k, len(p)) if p[j][3]), None)
        if a is not None and b is not None and t - ts[a] <= slack and ts[b] - t <= slack and ts[b] > ts[a]:
            w = (t - ts[a]) / (ts[b] - ts[a])
            return p[a][1] + w * (p[b][1] - p[a][1]), p[a][2] + w * (p[b][2] - p[a][2])
        for j in (b, a):
            if j is not None and abs(ts[j] - t) <= 0.05:
                return p[j][1], p[j][2]
        near = [j for j in (k - 1, k) if 0 <= j < len(p) and abs(ts[j] - t) <= 0.05]
        if near:
            j = min(near, key=lambda j: abs(ts[j] - t))
            return p[j][1], p[j][2]
        if k == 0 and b is not None and ts[b] - t <= self.cfg.first_seen_s:
            return p[b][1], p[b][2]                 # first seen just after it (out from under our skill's effect)
        return None

    def box_of(self, key, kind) -> tuple:
        """(front lo, hi, dy lo, hi) of a skill against a mob kind (reach_box; a throw with none: ranged_reach)."""
        b = self.reach_box(key, kind)
        return self.cfg.ranged_reach if b is None else (b.lo, b.hi, b.ylo, b.yhi)

    def where(self, key, kind, dx, dy, facing) -> tuple:
        """(where, dist) of a mob at dx, dy (map px from our feet) for a cast facing `facing`: 'front' / 'back' (in the
        box mirrored: the facing belief may be wrong) / None (out of reach); dist = how far in front on that side.
        The box + reach_pad on every side, but a `reach` box as measured (the mob's place at the key-down: its walk
        until the hit is in the measurement)."""
        pad = 0.0 if self.rules[key].reach is not None else self.cfg.reach_pad
        lo, hi, ylo, yhi = self.box_of(key, kind)
        if not ylo - pad <= dy <= yhi + pad:
            return None, None
        if facing == 0:
            return ("front", abs(dx)) if lo - pad <= abs(dx) <= hi + pad else (None, None)
        if lo - pad <= dx * facing <= hi + pad:
            return "front", dx * facing
        return ("back", -dx * facing) if lo - pad <= -dx * facing <= hi + pad else (None, None)

    def _where(self, c: Cast, h) -> tuple:
        """(where, dist) of a track at a cast: where() at the mob's place then; ('?', None): a place not known."""
        if c.me is None:
            return "?", None
        p = self._mob_at(h, c.t)
        if p is None:
            return "?", None
        return self.where(c.key, h.kind, p[0] - c.me[0], p[1] - c.me[1], c.facing)

    def in_reach(self, c: Cast, h) -> str | None:
        """'front' / 'back' (in the box mirrored: the facing belief may be wrong) / '?' (a place not known) / None."""
        return self._where(c, h)[0]

    def window(self, key, kind, dist=None) -> tuple:
        """(lo, hi) s after a cast's key-down in which a witness of this kind may begin: a meter's (mwin), a pose's
        (land) - for a throw with a flight line, the line at the mob's distance in front + flight_tol (dist None: not
        known - the line over the box's whole range)."""
        s = self.rules[key]
        if kind in ("mnew", "mfall"):
            return s.mwin
        fl = (s.flight or {}).get(kind)
        if fl is None:
            return s.land
        a, b = fl
        t0, t1 = self.cfg.flight_tol
        if dist is None:
            lo, hi = self.box_of(key, None)[:2]
            pad = 0.0 if s.reach is not None else self.cfg.reach_pad
            return a + b * max(0.0, lo - pad) + t0, a + b * (hi + pad) + t1
        return a + b * max(0.0, dist) + t0, a + b * max(0.0, dist) + t1

    def judge(self, r: _R, casts) -> tuple:
        """(by, cast) of one witness against our casts (in time order)."""
        h = self.mh[r.id]
        maybe = None
        meter = r.kind in ("mnew", "mfall")
        for c in casts:
            if c.t > r.t:
                break
            if c.t < r.t_lo - 1.5:
                continue
            if not meter and self.rules[c.key].flight and r.kind in self.rules[c.key].flight:
                rr, dist = self._where(c, h)            # a throw: the window follows the star's flight
                if rr is None:
                    continue
                lo, hi = self.window(c.key, r.kind, dist)
                if not (r.t_lo <= c.t_hi + hi and r.t >= c.t + lo):
                    continue
            else:
                lo, hi = self.window(c.key, r.kind)
                if not (r.t_lo <= c.t_hi + hi and r.t >= c.t + lo):
                    continue
                if r.kind == "mnew":
                    return "us", c
                rr = self.in_reach(c, h)
            if rr == "front":
                return "us", c
            if rr in ("back", "?"):
                maybe = c
        if maybe is not None:
            return "unknown", maybe
        if r.kind == "mnew":
            return "unknown", None                  # a meter we did not see caused: a continuation (step 5a)
        return "another", None

    def _settle(self, now):
        """Every witness, death and HUD step older than settle_s: decided, in time order."""
        lim = now - self.cfg.settle_s
        todo = [(r.t, 0, r) for r in self.pending if r.t <= lim] + \
               [(d[0], 1, d) for d in self.deaths if d[0] <= lim and d[4]["t"] <= now]
        if not todo and not (self.steps and self.steps[0][0] <= lim):
            return
        self.pending = [r for r in self.pending if r.t > lim]
        ids = {id(d) for _, k, d in todo if k == 1}
        self.deaths = [d for d in self.deaths if id(d) not in ids]
        todo.sort(key=lambda x: (x[0], x[1]))
        casts = list(self.recent)
        for _, k, x in todo:
            if k == 0:
                self._witness(x, casts)
            else:
                self._died(x, casts)
        while self.steps and self.steps[0][0] <= lim:
            self._hud_cause(self.steps.popleft())

    def _corpse(self, e) -> bool:
        """A new track whose first sighting lies on a DYING mob's body (corpse_dx / corpse_dy of the place its die
        pose was first seen, from that moment to its die1 animation's end + corpse_s): a dead body read as a live
        pose (PLAN-tracker step 5's check) - its mob_new, its witnesses and its death are not events."""
        h = self.mh.get(e["id"])
        if h is None or not h.seen or e.get("how") == "faded in":
            return False
        t0 = h.seen[0][0]
        p0 = h.pos[0] if h.pos else None
        if p0 is None:
            return False
        c = self.cfg
        for d in self.mh.values():
            if d.id == h.id or d.die_at is None:
                continue
            td, xd, yd = d.die_at
            die_s = sum(self._die_cum(d.kind)[-1:]) + 0.3
            if td - 0.05 <= t0 <= td + die_s + c.corpse_s and abs(p0[1] - xd) <= c.corpse_dx and                     abs(p0[2] - yd) <= c.corpse_dy:
                h.corpse_of = d.id
                self.stats["corpse track: no new mob"] += 1
                return True
        return False

    def _misread(self, h, r) -> bool:
        """A meter fall the meter takes back - a rise to at least its level before the fall (- meter_fall) within
        meter_misread_s - was read wrong (something over the bar): a meter never rises."""
        rd = h.readings
        k = next((i for i, x in enumerate(rd) if x is r.reading), None)
        if k is None:
            return False
        before = next((x[1] for x in reversed(rd[:k]) if x[2] != "misread"), 1.0)
        return any(x[2] == "rise" and r.t < x[0] <= r.t + self.cfg.meter_misread_s and
                   x[1] >= before - self.cfg.meter_fall for x in rd[k + 1:])

    def _noise(self, h, r) -> bool:
        """A hit pose seen for under pose_noise_s with a living pose right after it: the fit's pose noise (the
        prototype counted another's hit poses only from 0.1 s: measurement 6 block 4)."""
        run = [s for s in h.seen if s[0] >= r.t]
        k = 0
        while k < len(run) and run[k][1] == "hit1":
            k += 1
        if k == 0 or k >= len(run):
            return False
        return run[k - 1][0] - r.t < self.cfg.pose_noise_s and run[k][1] in LIVING and             run[k][0] - r.t <= self.cfg.pose_noise_s + 0.1

    def _witness(self, r: _R, casts):
        h = self.mh.get(r.id)
        if h is None or not h.conf or h.corpse_of is not None:
            return
        if r.kind == "mfall" and self._misread(h, r):
            r.reading[2] = "misread"                # no blow, and no damage in the death's credit
            self.stats["meter fall taken back: a misread"] += 1
            return
        if r.kind == "hit":                         # the killing blow's own first frames?
            nxt = [s for s in h.seen if r.t < s[0] <= r.t + self.cfg.same_blow_s]
            dies = [s for s in nxt if s[1] == "die1"]
            if dies and not any(s[1] in LIVING and s[0] > dies[0][0] for s in h.seen):
                self.stats["hit pose = the killing blow's own"] += 1
                return
        by, c = self.judge(r, casts)
        if r.kind == "hit" and by != "us" and self._noise(h, r):
            self.stats["hit pose noise (not ours): no blow"] += 1
            return
        self.witnesses.append((r, by, c))
        if r.reading is not None:
            if r.kind == "mnew" and by == "us" and any(b["by"] == "another" for b in h.blows):
                r.reading[2] = "unknown"            # damage before our first hit: not known whose (change 3)
            else:
                r.reading[2] = by
        self._blow(h, r, by, c)

    def _blow(self, h, r, by, c, kill=False):
        """One witness into the track's blows: with the blow it belongs to, or a new `mob_hit`."""
        last = h.blows[-1] if h.blows else None
        if last is not None and last["by"] == by and (
                (by == "us" and c is not None and last.get("cast") == c.n) or
                (by != "us" and r.t - last["t_last"] <= self.cfg.merge_s and last.get("cast") == (c.n if c else None))):
            if r.kind not in last["how"]:
                last["how"].append(r.kind)
            last["t_last"] = r.t
            last["kill"] = last["kill"] or kill
            return last
        e = {"ev": "mob_hit", "t": round(r.t, 4), "id": h.id, "kind": h.kind, "by": by,
             "key": c.key if c is not None else None, "skill": c.skill if c is not None else None,
             "cast": c.n if c is not None else None, "how": [r.kind], "kill": kill, "t_last": r.t,
             "hp": None if r.reading is None else round(r.reading[1], 3)}
        h.blows.append(e)
        h.hits[by] += 1
        self.out.append(e)
        if self.hits_measure is not None and by == "us" and not kill:
            self.hits_measure.on_hit(r.t, h.id, h.kind, c.skill)
        return e

    def _died(self, d, casts):
        t0, tid, how, t_lo, raw = d
        h = self.mh.get(tid)
        if h is None or h.corpse_of is not None:
            return
        h.died, h.gone_t = True, self.t
        r = _R(t0, t_lo, "die", tid)
        by, c = self.judge(r, casts) if how != "not seen" else ("unknown", None)
        self.witnesses.append((r, by, c))
        blow = self._blow(h, r, by, c, kill=True)
        sh = Counter()
        level, seen = 1.0, False
        for rt, hp, v in h.readings:
            if v == "misread":
                continue
            if v == "rise":
                level = hp
                continue
            seen = True
            if level - hp > 0:
                sh[v or "unknown"] += level - hp
            level = hp
        if seen:
            sh[by] += level
        else:
            for b in h.blows:
                sh[b["by"]] += 1.0
        owners = {k for k, v in sh.items() if v > 1e-9}
        if owners == {"us"}:
            credit = "ours"
        elif {"us", "another"} <= owners:
            credit = "shared"
        elif owners == {"another"}:
            credit = "theirs"
        else:
            credit = "unknown"
        tot = sum(sh.values())
        share = None
        if seen and tot > 0 and "unknown" not in owners:
            share = round(sh["us"] / tot, 3)
        elif not seen and credit in ("ours", "theirs"):
            share = 1.0 if credit == "ours" else 0.0
        e = {"ev": "mob_died", "t": round(t0, 4), "id": tid, "kind": h.kind, "by": by, "key": blow["key"],
             "credit": credit, "share": share, "how": how, "t_lo": round(t_lo, 4),
             "hits": {k: int(v) for k, v in h.hits.items()}, "meter": seen, "known_t": self.t, "end": raw.get("how")}
        self.out.append(e)
        if self.hits_measure is not None:
            if by == "us":
                self.hits_measure.on_died(t0, tid, h.kind, c.skill if c is not None else None)
            else:
                self.hits_measure.gone(tid)

    # ------------------------------------------------------------------ the HUD's causes
    def _hud_cause(self, st):
        t, stat, d, cause, mx, _ = st
        if stat == "exp":
            of = [x[1] for x in self._die_begins(t)]
            why = ("a kill we damaged" if of else "a kill we damaged (no death seen)") if d > 0 else "other"
            self.out.append({"ev": "exp", "t": round(t, 4), "d": d, "cause": why, "of": of})
            return
        real = d
        if cause is None:
            cause, real = self._plain(stat, t, d, mx, st)
        e = {"ev": stat, "t": round(t, 4), "d": d, "cause": cause, "real": real}
        if cause.startswith("hurt"):
            e["by"] = self._touching(t)
        self.out.append(e)

    def _plain(self, stat, t, d, mx, st):
        last = self._cast_hp(t, d) if stat == "hp" else None
        if last is not None:
            if d == -self.rules[last.key].hp:
                self._hp_paid.add(last.n)
                return f"cast {last.key}", d
        if stat == "hp" and d < 0:
            c = self._shown_back_hp(t, d, st)
            if c is not None:
                return c
        cap = self.cfg.recovery_share * mx if mx else 0
        if 0 < d <= cap:
            self.rise[stat][d] += 1
            return "recovery", d
        lo, hi = self.cfg.potion_lag
        keys = [k for tt, k in self.item_t if t - hi <= tt <= t - lo and self.items.get(k) == stat]
        if d > 0 and keys:
            return f"potion {keys[-1]}", d
        if stat == "hp" and d < 0:
            return "hurt", d
        return "other", d

    def _cast_hp(self, t, d=None):
        """The cast whose HP cost this HP step is: in the same repaint as its MP step; else (d = -its cost) one whose
        cost no step has paid yet, the step between its key-down and server_by after it (step 5b: Claw Booster's -30 HP
        came 0.38 s before its -30 MP, painted in another repaint)."""
        for c in reversed(self.recent):
            if abs(c.t_mp - t) < 1e-6 and self.rules[c.key].hp and c.n not in self._hp_paid:
                return c
            if c.t_mp < t - 2.0:
                break
        if d is None:
            return None
        for c in reversed(self.recent):
            if c.t <= t <= c.t + self.cfg.server_by and self.rules[c.key].hp == -d and c.n not in self._hp_paid:
                return c
        return None

    def _shown_back_hp(self, t, d, st):
        """The prototype's HP show-back: a hurt shown with a cast's HP cost given back (the server's value lands
        between the cast and the server's knowing of it), the cost taken off again by the next HP step."""
        for c in reversed(self.recent):
            if t - c.t > self.cfg.server_by + 0.15:
                break
            cost = self.rules[c.key].hp
            if not cost or t <= c.t_mp:
                continue
            nxt = [s for s in self.steps if s[1] == "hp" and s[0] > t]
            if nxt and nxt[0][2] == -cost and nxt[0][0] - c.t <= self.cfg.server_by + 0.15 and nxt[0][3] is None:
                nxt[0][5] = f"cast {c.key} subtracted again by the server"
                nxt[0][3] = nxt[0][5]
                return f"hurt (cast {c.key} shown back)", d - cost
        return None

    def _touching(self, t) -> list:
        out = []
        for tt, ids in reversed(self.touch):
            if tt < t - self.cfg.touch_s:
                break
            if tt <= t:
                out += [i for i in ids if i not in out]
        return out

    def _die_begins(self, t) -> list:
        """(begin, id) of the deaths whose die pose began exp_die around an EXP step at t (from the sightings)."""
        lo, hi = self.cfg.exp_die
        out = []
        for h in self.mh.values():
            s = list(h.seen)
            for k, q in enumerate(s):
                if q[1] == "die1" and (k == 0 or s[k - 1][1] != "die1") and t - hi <= q[0] <= t - lo:
                    out.append((q[0], h.id))
        return sorted(out)

    # ------------------------------------------------------------------ the records, memory
    def _annotate(self, mobs):
        for m in mobs:
            h = self.mh.get(m.id)
            if h is None or not h.blows:
                continue
            m.hits = len(h.blows)
            m.last_hit_t = h.blows[-1]["t"]
            m.last_hit_by = h.blows[-1]["by"]

    def _prune(self, t):
        lim = t - KEEP_S
        for dq in (self.face_t, self.item_t, self.me, self.touch):
            while len(dq) > 1 and dq[0][0] < lim:
                dq.popleft()
        while self.recent and self.recent[0].t < lim:
            self.recent.popleft()
        busy = {d[1] for d in self.deaths} | {r.id for r in self.pending}
        for tid in list(self.mh):
            h = self.mh[tid]
            while h.seen and h.seen[0][0] < lim:
                h.seen.popleft()
            while h.pos and h.pos[0][0] < lim:
                h.pos.popleft()
            if tid not in busy and ((h.died and t - h.gone_t > 3.0) or (h.gone_t is not None and t - h.gone_t > KEEP_S)):
                del self.mh[tid]                    # (a dead one kept 3 s: a corpse track begun on it is found)

