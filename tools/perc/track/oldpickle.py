"""Load a pickle written before the rename maplebrain -> neuro (2026-12-06, 70948c6).

A pickle stores the full module name of every class in it; step 5's saved events
(`CORPUS/work/track-plan/step5/*_events*.pkl`, e.g. `maplebrain.track.events.Cast`) name the old package and fail
with ModuleNotFoundError under plain `pickle.loads`. `loads` reads `maplebrain.*` as `neuro.*`; anything else
loads as always. The files are not rewritten: they hold the plan's measured numbers.
"""
import io
import pickle

OLD, NEW = "maplebrain", "neuro"


class _Unpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if module == OLD or module.startswith(OLD + "."):
            module = NEW + module[len(OLD):]
        return super().find_class(module, name)


def loads(data: bytes):
    return _Unpickler(io.BytesIO(data)).load()
