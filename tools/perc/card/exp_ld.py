"""Measurement 11 (PLAN-card-perception.md): today's Lie Detector look CALLED on the card's brightness plane.

    exp_ld.py calib.json one_card_frame.jpg [--every N]

The bank's Lie Detector captures (CORPUS\\lie\\*) and a capture without one: each sampled native frame scored twice
by perception/liedetector.LieDetector.score (unchanged) - as captured, and put through the simulated card (sim.py:
the card's brightness weights, its filter, its JPEG). Per capture: frames at or over the bar (0.75) both ways, the
score's fall, and the best score on frames the native look calls clean.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as fr  # noqa: E402
from cardscene import Calib  # noqa: E402
from sim import CardSim  # noqa: E402
from maplebrain import config  # noqa: E402
from maplebrain.perception.liedetector import LieDetector  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 12
cal = Calib(a[0])
sim = CardSim(a[0], open(a[1], "rb").read(), cal=cal)
ld = LieDetector.load(ROOT / "assets", background=False)
BAR = ld.min_score
runs = sorted(p for p in (Path(config.CORPUS) / "lie").iterdir() if p.is_dir())
for run in runs:
    rows = []
    for n, name, t in fr.saved(run)[::EVERY]:
        im = fr.read(run, name)
        if im is None or im.shape[:2] != (768, 1366):
            continue
        rows.append((ld.score(im)[0], ld.score(sim.frame(im))[0]))
    r = np.array(rows)
    on = r[:, 0] >= BAR
    print(f"{run.name}: {len(r)} frames; Lie Detector on (native look) {int(on.sum())}; of those the card look is at or over {BAR}: "
          f"{int((r[on, 1] >= BAR).sum())}" + (f" (card score min {r[on, 1].min():.3f} median {np.median(r[on, 1]):.3f}; native min {r[on, 0].min():.3f} "
          f"median {np.median(r[on, 0]):.3f}; the largest fall {np.max(r[on, 0] - r[on, 1]):.3f})" if on.any() else "")
          + (f"; frames without it: best card score {r[~on, 1].max():.3f} (native {r[~on, 0].max():.3f})" if (~on).any() else ""))
