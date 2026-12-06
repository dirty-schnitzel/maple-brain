"""brain-v2 WHEN TO HIT: where our swing reaches, per weapon type (client data) and per mob (its body box), plus what
the live swings teach (learned reach).

Client data (assets/mcw/attacks.json, from Character Afterimage): each attack stance's box relative to our feet,
facing left. A swing picks one of the weapon's stances at random (spear / polearm: stabT1/T2, swingT2, swingP1/P2 -
the same boxes for both, checked 2026-11-05), so a mob is SURELY hit only where every stance's box overlaps its body,
and MAYBE hit where any one does. The mob's body box (mob.json lt/rb, median over stand/move frames) widens both.
Spear vs Bubbling: sure 27..137 px in front (dx = mob feet - our feet, in front > 0), maybe -2..159.
The user's farming recording agrees: swings hit 70-90 % of the mobs 0..140 px in front, ~30 % past 160
(tools/combat/reach.py).

Swing length (`swing_s`, the Weapon's clock): the longest of the weapon's swing stances (the body's frame delays,
attacks.json stance_ms: swings 800 ms, stabs 750) x (10 + attackSpeed) / 16. The weapon and its attackSpeed are the
CHARACTER'S (its profile names the weapon; assets/mcw/weapons.json gives the type and attackSpeed: Mithril Pole Arm
8); config Combat.weapon / attack_speed (--weapon / --attack-speed) override them for one run. No guess: another
weapon type than the profile's needs its attack speed given. Polearm: 0.90 s; live 0.89-0.92 s (runs/probe/sauna1).
THE RULE per frame (`stance_ms`; docs/game_rules.md F1, meowdb section 4): each frame lasts trunc(its delay x (10 +
tier) / 16), the tier = attackSpeed + a matching Booster's change (profile.attack_speed_now), held to 0..10; the time
MW shows players = that rounded up to 30 ms. A polearm at 8: stab 842 (870), swing 898 (900) ms.

Learned: every swing logs (dx, dy) of the mobs in front and whether each reacted (hit / dying) 0.25..1.0 s later;
`learned()` = the hit-rate by distance band. Disagreement with the data is reported (`check()`), not acted on yet.
"""
import json
from dataclasses import dataclass
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2] / "assets" / "mcw"
FINISHERS = ("F",)                   # stances ending in F (swingPF, stabTF): skill finishers, not a plain swing
SWING_LAND_S = 0.45                  # press -> the hit lands (the tracker shows it ~0.6 s after the press, farming)

# [no-merge] TEMP (branch lie-record, 2026-11-29): a claw throwing stars, which attacks.json does not have (it files
# claws under swordOL = the swing without stars). The range (the user, 2026-12-04: meowdb, not v83's 400): stars
# reach 200 px (docs/meowdb.md section 5), Keen Eyes level 1 adds 50 (assets/mcw/skills.json 4000001,
# levels.1.range) = 5..250 px in front. Our footage agrees with meowdb's base: at Keen Eyes 15 (+200) the mobs hit
# stood 5-430 px in front (docs/game_rules.md, "Observed, a throw"). +-50 px of our feet and the stances swingO1 /
# swingO2 (800 ms each at speed factor 1) are v83's (HeavenClient CharStats.cpp:52, :248, CharLook.cpp:487-493).
# [no-merge] kick-hunt (the user, 2026-12-06, PLAN-arduino-kick step 1): JenkinsJob2 / 4 have Keen Eyes level 6 =
# +100 (skills.json 4000001 levels.6.range) -> 5..300 px in front.
STAR_RANGE, KEEN_EYES = 200, 100
RANGED = {"claw": {st: [-STAR_RANGE - KEEN_EYES, -50, -5, 50] for st in ("swingO1", "swingO2")}}


@dataclass
class Box:
    """Reach against one mob type, in front-positive px: a mob whose feet are at dx (in front > 0), dy (y down,
    mob feet - our feet) is hit if lo <= dx <= hi and ylo <= dy <= yhi."""
    lo: float
    hi: float
    ylo: float
    yhi: float

    def has(self, dx: float, dy: float, margin: float = 0.0) -> bool:
        return self.lo + margin <= dx <= self.hi - margin and self.ylo <= dy <= self.yhi


def _stances(boxes: dict) -> list:
    return [b for st, b in boxes.items() if not st.endswith(FINISHERS) and not st.startswith("prone")]


def body(mob: dict) -> tuple:
    """A mob's body box (lt x, lt y, rb x, rb y), facing left, median over its stand / move frames."""
    fr = [f for a in ("stand", "move") for f in (mob.get("frames") or {}).get(a, []) if f.get("lt") and f.get("rb")]
    if not fr:
        return (-25, -40, 25, 0)
    return tuple(median(f[k][i] for f in fr) for k, i in (("lt", 0), ("lt", 1), ("rb", 0), ("rb", 1)))


def boxes_vs(stances: list, mob_box: tuple) -> tuple:
    """(sure, maybe) Box of these stance boxes against a mob body. The attack box (facing left) [ltx, rbx] becomes
    [-rbx, -ltx] in front; the mob's body (symmetric enough: we use its half-widths) widens it on both sides."""
    hw_l, hw_r = -mob_box[0], mob_box[2]               # the mob's half-widths (facing left); either side may face us
    hw = (hw_l + hw_r) / 2
    h = -mob_box[1]                                     # body height above its feet
    los, his, ylos, yhis = [], [], [], []
    for ltx, lty, rbx, rby in stances:
        los.append(-rbx - hw)
        his.append(-ltx + hw)
        ylos.append(lty)                                # mob feet above the box top: its body hangs into the box
        yhis.append(rby + h)                            # mob feet below: its top must still reach the box bottom
    sure = Box(max(los), min(his), max(ylos), min(yhis))
    maybe = Box(min(los), max(his), min(ylos), max(yhis))
    return sure, maybe


def stance_ms(delays, tier: int, rounded: bool = False) -> int:
    """THE RULE: a stance's length in ms at an attack speed tier - each frame trunc(delay x (10 + tier) / 16), the
    tier held to 0..10, summed; `rounded`: up to a multiple of 30 ms (the time MW shows players, "a model")."""
    tier = min(10, max(0, int(tier)))
    ms = sum(int(d) * (10 + tier) // 16 for d in delays)
    return -(-ms // 30) * 30 if rounded else ms


def plain_stances(attacks: dict, weapon: str) -> list:
    """The stance names of a weapon type's plain attack (attacks.json: no finisher, not lying down)."""
    return [st for st in attacks["weapons"][weapon] if not st.endswith(FINISHERS) and not st.startswith("prone")]


def resolve(weapon: str | None, attack_speed: int | None) -> tuple:
    """(weapon type, attackSpeed): what is given, the rest from the active character's profile (its weapon). A type
    other than the profile's weapon's with no attack speed given is refused: no guess. So is a thrown or shot weapon
    (gamedata.RANGED): its afterImage names a swing box (a claw's is swordOL) its attacks never use - their reach is
    the skill's (track/events.py), which brain v2 does not have."""
    if weapon is not None and attack_speed is not None:
        return weapon, attack_speed
    from ..gamedata import RANGED
    from ..profile import active
    p = active()
    if weapon is None and p.weapon_class in RANGED:
        raise ValueError(f"{p.name}'s weapon {p.weapon!r} is a {p.weapon_class}: brain v2 knows only melee reach "
                         f"(a ranged attack's reach is its skill's) - a melee test needs --weapon and --attack-speed")
    if weapon is None or weapon == p.weapon_type:
        return p.weapon_type, p.attack_speed if attack_speed is None else attack_speed
    raise ValueError(f"weapon type {weapon!r} is not the weapon of {p.name}'s profile ({p.weapon!r}: "
                     f"{p.weapon_type}) - give its attack speed (--attack-speed)")


class Reach:
    def __init__(self, weapon: str | None = None, root: Path = ROOT, attacks: dict | None = None,
                 attack_speed: int | None = None):
        """`weapon`: attacks.json's weapon type, `attack_speed`: the weapon's attackSpeed (2 fastest .. 9; a Booster
        takes 2 off); None = the active character's weapon (its profile)."""
        self.root = Path(root)
        att = attacks if attacks is not None else json.loads((self.root / "attacks.json").read_text(encoding="utf-8"))
        weapon, attack_speed = resolve(weapon, attack_speed)
        weapons = {**att["weapons"], **RANGED}          # [no-merge] TEMP: + the claw (RANGED above)
        if weapon not in weapons:
            raise KeyError(f"weapon type {weapon!r} not in attacks.json ({', '.join(sorted(weapons))})")
        self.weapon = weapon
        self.stances = _stances(weapons[weapon])
        names = plain_stances({"weapons": weapons}, weapon)     # [no-merge] TEMP: `att` on dev (RANGED above)
        self.attack_speed = attack_speed
        stance_ms = att.get("stance_ms") or {}
        self.swing_s = max(stance_ms.get(st, 800) for st in names) * (10 + self.attack_speed) / 16 / 1000
        self.cache = {}
        self.swings = []                                # (t, [(track id, dx, dy)]) waiting for an outcome
        self.samples = []                               # (dx, dy, hit)

    def vs(self, mob_id: int | None, mob: dict | None = None) -> tuple:
        """(sure, maybe) Boxes against this mob type."""
        if mob_id not in self.cache:
            if mob is None and mob_id is not None:
                p = self.root / "mobs" / str(mob_id) / "mob.json"
                mob = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
            self.cache[mob_id] = boxes_vs(self.stances, body(mob or {}))
        return self.cache[mob_id]

    # -- learning from live swings
    def swing(self, t: float, near: list):
        """A swing at t; `near` = [(track id, dx, dy)] of the live mobs within ~200 px in front at the press."""
        self.swings.append((t, near))

    def outcome(self, t: float, state_of) -> list:
        """Settle swings older than 1 s: `state_of(id, t0, t1)` -> states the track had in [t0, t1]. Returns the new
        samples (dx, dy, hit)."""
        new = []
        while self.swings and t - self.swings[0][0] > 1.0:
            t0, near = self.swings.pop(0)
            for tid, dx, dy in near:
                hit = any(s in ("hit", "dying") for s in state_of(tid, t0 + 0.25, t0 + 1.0))
                new.append((round(dx), round(dy), hit))
        self.samples += new
        return new

    def learned(self, band: int = 30) -> dict:
        """Hit-rate per dx band (same level, |dy| <= 30): {band start: (hits, n)}."""
        out = {}
        for dx, dy, hit in self.samples:
            if abs(dy) <= 30:
                b = int(dx // band * band)
                h, n = out.get(b, (0, 0))
                out[b] = (h + hit, n + 1)
        return dict(sorted(out.items()))

    def check(self, mob_id: int | None) -> str:
        """One line: the data's sure range vs where live swings actually hit."""
        sure, maybe = self.vs(mob_id)
        hits = sorted(dx for dx, dy, h in self.samples if h and abs(dy) <= 30)
        if len(hits) < 10:
            return f"reach {self.weapon}: data sure {sure.lo:.0f}..{sure.hi:.0f} px; {len(hits)} live hits so far"
        p = lambda q: hits[min(len(hits) - 1, int(q * len(hits)))]
        flag = "  <- live hits reach past the data" if p(0.9) > maybe.hi else ""
        return (f"reach {self.weapon}: data sure {sure.lo:.0f}..{sure.hi:.0f} maybe {maybe.lo:.0f}..{maybe.hi:.0f}; "
                f"live hits p10 {p(0.1)} p50 {p(0.5)} p90 {p(0.9)} (n {len(hits)}){flag}")
