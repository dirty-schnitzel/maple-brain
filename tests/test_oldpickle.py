"""tools/perc/track/oldpickle.py: a pickle written before the rename (maplebrain -> neuro, 2026-12-06) still loads."""
import importlib.util
import pickle
from pathlib import Path

import pytest

from neuro.config import corpus_root
from neuro.track.events import Cast

ROOT = Path(__file__).resolve().parents[1]


def _oldpickle():
    spec = importlib.util.spec_from_file_location("oldpickle", ROOT / "tools" / "perc" / "track" / "oldpickle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cast():
    import dataclasses
    return Cast(**{f.name: None for f in dataclasses.fields(Cast)})


def test_a_class_saved_under_maplebrain_loads_as_the_neuro_class():
    new = pickle.dumps({"casts": [_cast()]}, protocol=2)          # protocol 2: the module name is plain text
    old = new.replace(b"cneuro.track.events\n", b"cmaplebrain.track.events\n")
    assert old != new
    with pytest.raises(ModuleNotFoundError):
        pickle.loads(old)
    got = _oldpickle().loads(old)
    assert type(got["casts"][0]) is Cast and got == pickle.loads(new)


def test_a_new_pickle_and_other_modules_load_as_always():
    op = _oldpickle()
    assert op.loads(pickle.dumps({"a": [1, 2.5], "p": Path("x")}, protocol=pickle.HIGHEST_PROTOCOL)) == \
        {"a": [1, 2.5], "p": Path("x")}
    assert type(op.loads(pickle.dumps(_cast(), protocol=pickle.HIGHEST_PROTOCOL))) is Cast


def test_step_5s_saved_events_load():
    p = corpus_root() / "work" / "track-plan" / "step5" / "20261120_235747_1_0_events.pkl"
    if not p.exists():
        pytest.skip(f"{p} not here")
    res = _oldpickle().loads(p.read_bytes())
    assert "witnesses" in res
