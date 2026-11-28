"""maplebrain/profile.py (PLAN-tracker.md step 6, design 9): one TOML file per character; config.Keys' game keys
come from the active one; a changed file is read again while running."""
import dataclasses
import os
import re
import shutil
import time
from pathlib import Path

import numpy as np
import pytest

from maplebrain import profile
from maplebrain.config import Config, Keys
from maplebrain.gamedata import load_skills
from maplebrain.profile import ProfileError, Watcher

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _default_character(monkeypatch):
    monkeypatch.delenv("MAPLE_CHARACTER", raising=False)
    monkeypatch.setitem(profile._active, "name", None)
    monkeypatch.setitem(profile._active, "key", None)
    yield


def test_jenkinsjobs_profile_gives_exactly_todays_keys():
    """The keys config.Keys held before step 6 (q, c, shift, z, delete, end), now from the default character's
    profile - but the plain attack: the user moved it from c to space (2026-11-28); the bot's own keys stay in
    config; c stays a swing key for the older recordings."""
    k = Keys()
    assert (k.attack, k.basic_attack, k.jump, k.pickup, k.hp_potion, k.mp_potion) == \
        ("q", "space", "shift", "z", "delete", "end")
    assert (k.start, k.stop, k.mark, k.mode, k.note) == ("f7", "f8", "f9", "f10", "f12")
    assert k.swing_keys == ("q", "space", "c")
    assert Config().keys == k
    assert profile.active().name == "JenkinsJob"


def test_config_py_names_no_game_key():
    """config.py keeps only the bot's own keys: a game key is no class default there."""
    for role in ("attack", "basic_attack", "jump", "pickup", "hp_potion", "mp_potion"):
        assert not hasattr(Keys, role)
    assert Keys.start == "f7"


def test_another_character_gives_its_own_keys_and_tag(monkeypatch):
    profile.set_active("Beeperz")
    k = Keys()
    assert (k.attack, k.basic_attack, k.jump, k.pickup, k.hp_potion, k.mp_potion) == \
        ("space", "c", "shift", "z", "delete", "end")
    p = profile.active()
    assert p.key_map()["1"] == ("skill", "Haste") and p.key_map()["2"] == ("skill", "Claw Booster")
    assert p.key_map()["home"] == ("item", None)
    assert p.self_tag().shape == (17, 56)
    monkeypatch.setitem(profile._active, "name", None)
    monkeypatch.setenv("MAPLE_CHARACTER", "Beeperz")
    assert Keys().attack == "space"


def test_the_command_line_picks_the_character(monkeypatch, capsys):
    from maplebrain import __main__ as M
    seen = {}

    def fake_run(out, seconds, cfg, **kw):
        seen["keys"] = cfg.keys
        return 0
    import maplebrain.runtime.runner as R
    monkeypatch.setattr(R, "run", fake_run)
    monkeypatch.setattr("maplebrain.procperf.prefer_performance", lambda: "")
    assert M.main(["run", "x", "--character", "Beeperz"]) == 0
    assert seen["keys"].attack == "space"
    monkeypatch.setitem(profile._active, "name", None)
    assert M.main(["run", "x"]) == 0 and seen["keys"].attack == "q"
    assert M.main(["run", "x", "--attack", "a", "--jump", "alt"]) == 0
    assert (seen["keys"].attack, seen["keys"].jump, seen["keys"].basic_attack) == ("a", "alt", "space")
    with pytest.raises(SystemExit):
        M.main(["run", "x", "--character", "Nobody"])
    assert "no profile" in capsys.readouterr().err


def test_jenkinsjobs_tag_is_todays_picture_byte_for_byte():
    p = profile.load("JenkinsJob")
    assert p.tag_path() == (ROOT / "assets" / "self_tag_gray.npy").resolve()
    assert p.tag_path().read_bytes() == (ROOT / "assets" / "self_tag_gray.npy").read_bytes()
    assert np.array_equal(p.self_tag(), np.load(ROOT / "assets" / "self_tag_gray.npy"))
    assert profile.load("Beeperz").tag_path().parent == ROOT / "profiles"


def _jenkins(tmp_path, polearm='"?"', slash='"?"') -> Path:
    """The real JenkinsJob.toml with the levels these tests rest on set here: the user edits the levels in the real
    file (2026-11-28: Polearm Mastery 3, Slash Blast 19), and a test must not break on that."""
    text = (ROOT / "profiles" / "JenkinsJob.toml").read_text(encoding="utf-8")
    text = re.sub(r'(name = "Polearm Mastery"[^\n]*\n)level = [^\n]*', rf"\g<1>level = {polearm}", text)
    text = re.sub(r'(name = "Slash Blast"\nkey = "w"\n)level = [^\n]*', rf"\g<1>level = {slash}", text)
    p = tmp_path / "JenkinsJob.toml"
    p.write_text(text.replace("../assets/", (ROOT / "assets").as_posix() + "/"), encoding="utf-8")
    return p


def test_the_profiles_fields(tmp_path):
    real = profile.load("JenkinsJob")
    assert all(s.level is None or isinstance(s.level, int) for s in real.skills)    # the user's levels: any
    p = profile.load(_jenkins(tmp_path))
    assert (p.name, p.job, p.speed, p.jump, p.weapon) == ("JenkinsJob", 130, 100, 100, "Mithril Pole Arm")
    # the weapon by its Classic World name -> the id (v83's names give 1442001; CW's 1442001 is "Iron Ball")
    assert (p.weapon_id, p.weapon_class, p.weapon_type, p.attack_speed) == (1442004, "polearm", "poleArm", 8)
    b = profile.load("Beeperz")
    assert (b.weapon, b.weapon_id, b.weapon_class, b.weapon_type, b.attack_speed) == \
        ("Meba", 1472007, "claw", "swordOL", 3)
    assert [(s.name, s.key, s.level, s.use, s.hold) for s in p.skills[:3]] == \
        [("Power Strike", "q", 20, "single", True), ("Slash Blast", "w", None, "area", False),
         ("Rush", "e", 1, "mobility", False)]
    pm = p.skill("Polearm Mastery")
    assert (pm.key, pm.level, pm.use) == (None, None, "passive")
    assert p.job_tree() == (0, 100, 130) and profile.load("Beeperz").job_tree() == (0, 400, 410)
    assert [(i.name, i.key, i.use) for i in p.items[:2]] == [("Meat", "delete", "hp"), ("Lemon", "end", "mp")]


def test_every_skill_the_profiles_name_is_in_the_client_files():
    skills = load_skills()
    for name in ("JenkinsJob", "Beeperz"):
        assert profile.load(name).missing(skills) == []
    d = profile.load("JenkinsJob").skill_data("Rush", skills)
    assert d["id"] == 1301005 and d["levels"]["1"]["mpCon"] == 35


def test_speed_and_jump_are_the_base_plus_the_skills_bonus_from_the_files(tmp_path):
    skills = load_skills()
    b = profile.load("Beeperz")
    assert b.speed_now(skills)[0] == 100 and b.jump_now(skills)[0] == 100          # Haste not running
    v, parts, unknown = b.speed_now(skills, active=("Haste",))
    assert (v, parts) == (110, [("Haste", 1, 10)]) and b.jump_now(skills, ("Haste",))[0] == 101
    j = profile.load(_jenkins(tmp_path))
    v, parts, unknown = j.speed_now(skills)
    assert v == 100 and unknown == ["Polearm Mastery"]                             # its level not known
    v, parts, unknown = profile.load(_jenkins(tmp_path, polearm=7)).speed_now(skills)
    assert (v, parts, unknown) == (107, [("Polearm Mastery", 7, 7)], [])


def test_a_matching_booster_running_is_two_tiers_faster():
    """The tier = the weapon's attackSpeed + a running Booster's `x` (Skill.img: -2 = "2 stages") when the Booster
    is for this weapon's class; Lucky Seven names the claw too but is no buff."""
    skills = load_skills()
    b = profile.load("Beeperz")
    assert b.attack_speed_now(skills) == (3, [], [])
    assert b.attack_speed_now(skills, ("Claw Booster",)) == (1, [("Claw Booster", 1, -2)], [])
    assert b.attack_speed_now(skills, ("Haste", "Lucky Seven"))[0] == 3
    j = profile.load("JenkinsJob")
    assert j.attack_speed_now(skills, ("Claw Booster",))[0] == 8            # not his: no such skill in his profile
    jb = dataclasses.replace(j, skills=j.skills + (profile.Skill("Polearm Booster", "4", 1, "buff"),))
    assert jb.attack_speed_now(skills, ("Polearm Booster",))[0] == 6
    sb = dataclasses.replace(j, skills=j.skills + (profile.Skill("Spear Booster", "4", 1, "buff"),))
    assert sb.attack_speed_now(skills, ("Spear Booster",))[0] == 8          # a spear's Booster on a polearm


@pytest.mark.parametrize("name, says", [
    ("poleArm", "not a Classic World weapon name"),                         # the old type field
    ("Mithril Polearm", "the nearest: 'Mithril Pole Arm'"),
])
def test_a_wrong_weapon_name_is_refused_by_name(tmp_path, name, says):
    p = tmp_path / "X.toml"
    p.write_text(BASE.replace('"Mithril Pole Arm"', f'"{name}"'), encoding="utf-8")
    with pytest.raises(ProfileError, match=says):
        profile.load(p)
    with pytest.raises(ProfileError, match="2 weapons have that name"):
        profile.find_weapon("Twin", {"1": {"name": "Twin"}, "2": {"name": "Twin"}})


BASE = '[character]\nname = "X"\njob = 130\nspeed = 100\njump = 100\ntag = "x.npy"\nweapon = "Mithril Pole Arm"\n'


@pytest.mark.parametrize("more, says", [
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "single"\n[[basic_action]]\nname = "jump"\nkey = "q"\n', "bound twice"),
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "smash"\n', "`use`"),
    ('[[skill]]\nname = "A"\nuse = "single"\n', "`use`"),
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "single"\nlevel = "high"\n', "`level`"),
    ('[[item]]\nname = "?"\nkey = "end"\n', "`use` is missing"),
])
def test_a_profile_that_does_not_read_is_refused_by_name(tmp_path, more, says):
    p = tmp_path / "X.toml"
    p.write_text(BASE + more, encoding="utf-8")
    with pytest.raises(ProfileError, match=says):
        profile.load(p)


def test_a_role_the_profile_lacks_is_named(tmp_path, monkeypatch):
    p = tmp_path / "X.toml"
    p.write_text(BASE, encoding="utf-8")
    monkeypatch.setitem(profile._active, "name", str(p))
    with pytest.raises(ProfileError, match="nothing is bound for `attack`"):
        Keys()


def _touch(p: Path, text: str):
    p.write_text(text, encoding="utf-8")
    st = p.stat()
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))    # a later stamp, whatever the clock's grain


def test_a_profile_edit_is_read_without_a_restart_and_gives_fact_events(tmp_path):
    """Step 6's gate: the file edited while running -> the registry holds the new values, each change a `fact`
    event with its old and new value; the derived Speed follows; a half-saved file keeps the last good profile."""
    from maplebrain.track import facts as F
    p = _jenkins(tmp_path)
    w = Watcher(profile.load(p), every_s=1.0)
    f = F.base()
    F.add_profile(f, w.profile)
    assert f.drain() == [] and f["key.q"] == "skill:Power Strike" and f["us.speed"] == 100
    assert w.poll(10.0) is None                                         # nothing changed
    new = re.sub(r'(name = "Polearm Mastery"[^\n]*\n)level = "\?"', r"\g<1>level = 3", p.read_text(encoding="utf-8"))
    new = new.replace('name = "Lemon"\nkey = "end"', 'name = "Lemon"\nkey = "home"')
    assert re.search(r'name = "Polearm Mastery"[^\n]*\nlevel = 3\n', new) and 'key = "home"' in new
    _touch(p, new)
    assert w.poll(10.5) is None                                         # looked at once a second
    prof = w.poll(11.5)
    assert prof is not None and prof.skill("Polearm Mastery").level == 3
    F.add_profile(f, prof, t=11.5)
    ev = {e["name"]: e for e in f.drain()}
    assert all(e["ev"] == "fact" and e["t"] == 11.5 and e["source"] for e in ev.values())
    assert (ev["profile.skill.Polearm Mastery.level"]["old"], ev["profile.skill.Polearm Mastery.level"]["new"]) == (None, 3)
    assert (ev["us.speed"]["old"], ev["us.speed"]["new"]) == (100, 103)
    assert (ev["key.role.mp_potion"]["old"], ev["key.role.mp_potion"]["new"]) == ("end", "home")
    assert ev["key.home"]["new"] == "item:Lemon"
    assert ev["skill.Polearm Mastery.numbers"]["new"]["x"] == 3
    assert "key.q" not in ev and "us.walk_speed" not in ev              # only what changed
    _touch(p, new + "\n[[skill]\nname = ")                              # saved half-written
    assert w.poll(13.0) is None and w.error and w.profile is prof
    _touch(p, new)
    assert w.poll(14.5) is None and w.error is None                     # reads again, nothing new


def test_a_recording_keeps_the_profile(tmp_path):
    from maplebrain.runtime import session
    s = session.facts(Config(), "test", ROOT / "assets")
    assert s["profile"]["name"] == "JenkinsJob" and "[[skill]]" in s["profile"]["text"]
    assert s["config"]["keys"]["attack"] == "q"
