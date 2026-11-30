"""The card's mob search, as a prototype (PLAN-card-perception.md step 3's design; not the bot's code).

Input: the game window's brightness plane Y, the expected card brightness E for the camera (cardscene.card_expected),
which pixels are valid (known scenery, no UI).

Stage 1 - candidates, the way the scene camera matches landmarks: per pose `pts` INNER pixels (opaque with all 8
    neighbours opaque: the card's 3x3 filter mixes nothing foreign into them) where the sprite is locally flat (a
    place 1 px off still matches). A place = the pose's centre on the even-pixel lattice, tried only where a `box` px
    square around it is at least `cov_min` unexplained by the scene (D). Its score = the share of the pose's points
    showing the sprite's brightness. Candidates = local maxima of the best pose's share, at least `share_min`; for
    each the `top` poses.
Stage 1b - the exact place: each candidate at every shift within `shift` px, scored on the flat points + as many
    SHARP ones (inner pixels where the sprite changes most: they pin the place), no slack.
Stage 2 - the rule of today's fit (perception/fit.py) in brightness, opacity 1: per INNER pixel of the pose at that
    place, with s = the sprite's brightness, B = E:
        informative   |s - B| > inf
        SEEN          valid and |Y - s| <= tol_s
        ABSENT        valid, not SEEN and |Y - B| <= tol_b
        COVERED       the rest
    A mob = at least `min_seen` SEEN pixels, SEEN share >= seen_min, ABSENT share <= absent_max (of the informative
    pixels), and SEEN share >= band_min in BOTH halves of the sprite's brightness (its darker and its lighter
    informative pixels); accepted greedily by SEEN count, an accepted mob's SEEN pixels are taken (COVERED for the
    others). A second way in for half-covered mobs (SEEN pixels in purely seen, textured cells: `pure_px`) was
    measured and is off.
The front scenery of the mob's foothold layer makes a pixel not valid, read from today's Fitter (its `_layers`, its
front planes): called, nothing changed.
"""
import time
from dataclasses import dataclass

import cv2
import numpy as np

from maplebrain.perception.vote import PLAY_H, SW, load_poses


@dataclass
class MobCfg:
    pts: int = 48               # stage 1: flat inner points per pose (and as many sharp ones for the exact place)
    share_min: float = 0.55     # ... share of them showing the sprite's brightness (within tol_s + the point's slack)
    box: int = 24               # a place is tried when this box around the pose's centre is ...
    cov_min: float = 0.5        # ... at least this much unexplained
    max_places: int = 30000
    d_tol: float = 20.0         # the scene explains a pixel within this many levels
    peaks: int = 48             # candidates a frame
    top: int = 3                # poses tried per candidate
    shift: int = 3              # stage 1b: places tried around the candidate, +- px
    inf: float = 40.0
    tol_s: float = 24.0
    tol_b: float = 20.0
    min_seen: int = 60
    seen_min: float = 0.60      # SEEN share of the informative pixels, or ...
    cell: int = 16              # ... the sprite cut into cells of this size: a cell counts when the sprite has
    cell_range: float = 50.0    #     structure in it (its brightness spans this much) and it is
    cell_seen: float = 0.85     #     SEEN this purely (of its informative pixels, at least cell_inf of them);
    cell_inf: int = 40
    pure_px: int = 10 ** 9      #     a mob half covered = this many SEEN pixels in such cells. OFF: at 250 it found
                                #     +3 points of the covered mobs and 9 more false ones on a flat window
    band_min: float = 0.30
    absent_max: float = 0.15
    front_max: float = 0.5


class CardMobs:
    def __init__(self, cal, map_id: int, assets, dev, torch, fitter=None, cfg: MobCfg | None = None):
        self.torch, self.dev, self.cfg, self.fitter = torch, dev, cfg or MobCfg(), fitter
        poses = load_poses(map_id, assets)
        self.poses, self.G = poses, len(poses)
        self.L = max(p.ox for p in poses)
        self.T = max(p.oy for p in poses)
        KW = self.L + max(p.pic.shape[1] - p.ox for p in poses)
        KH = self.T + max(p.pic.shape[0] - p.oy for p in poses)
        self.KW, self.KH = KW + KW % 2, KH + KH % 2
        G, K = self.G, self.cfg.pts
        S = np.zeros((G, self.KH, self.KW), np.float32)
        IN = np.zeros((G, self.KH, self.KW), bool)
        HI = np.zeros((G, self.KH, self.KW), bool)                    # the lighter half of the pose's inner pixels

        k3 = np.ones((3, 3), np.uint8)
        rng_ = np.random.default_rng(0)
        off = np.zeros((G, 2 * K, 2), np.int64)                       # flat points, then sharp points
        val = np.zeros((G, 2 * K), np.float32)
        slack = np.zeros((G, K), np.float32)
        self.centre = np.zeros((G, 2), np.int64)                      # the centre of the pose's inner pixels, from the feet
        for g, p in enumerate(poses):
            h, w = p.pic.shape[:2]
            y0, x0 = self.T - p.oy, self.L - p.ox
            op = (p.pic[..., 3] >= 250).astype(np.uint8)
            S[g, y0:y0 + h, x0:x0 + w] = cal.filt(cal.brightness(p.pic[..., :3]))   # exact where the 3x3 is all sprite
            IN[g, y0:y0 + h, x0:x0 + w] = cv2.erode(cv2.copyMakeBorder(op, 1, 1, 1, 1, cv2.BORDER_CONSTANT), k3)[1:-1, 1:-1] > 0
            HI[g] = IN[g] & (S[g] > np.median(S[g][IN[g]]))
            inner2 = cv2.erode(IN[g].astype(np.uint8), k3) > 0
            if inner2.sum() < 2 * K:
                inner2 = IN[g]
            r3 = cv2.dilate(S[g], k3) - cv2.erode(S[g], k3)
            ys, xs = np.nonzero(inner2)
            order = np.argsort(r3[ys, xs] + rng_.random(len(ys)) * 4, kind="stable")
            flat = order[:max(K, len(ys) // 2)]
            flat = flat[rng_.choice(len(flat), K, replace=len(flat) < K)]
            sharp = order[-max(K, len(ys) // 4):]
            sharp = sharp[rng_.choice(len(sharp), K, replace=len(sharp) < K)]
            pick = np.concatenate([flat, sharp])
            yy, xx = np.nonzero(IN[g])
            cy, cx = int(round(yy.mean())), int(round(xx.mean()))
            self.centre[g] = (cx - self.L, cy - self.T)

            off[g, :, 0], off[g, :, 1] = xs[pick] - cx, ys[pick] - cy
            val[g] = S[g][ys[pick], xs[pick]]
            slack[g] = np.minimum(r3[ys[flat], xs[flat]], 16)
        t = lambda a: torch.from_numpy(a).to(dev)                     # noqa: E731
        self.S, self.IN, self.HI = t(S), t(IN), t(HI)
        cl = self.cfg.cell                                            # which cells of each pose hold structure
        self.cpad = (0, (-self.KW) % cl, 0, (-self.KH) % cl)
        F = torch.nn.functional
        big = F.pad(torch.where(self.IN, self.S, torch.full_like(self.S, -1e4)), self.cpad, value=-1e4)[:, None]
        small = F.pad(torch.where(self.IN, self.S, torch.full_like(self.S, 1e4)), self.cpad, value=1e4)[:, None]
        self.STRUCT = (F.max_pool2d(big, cl) + F.max_pool2d(-small, cl))[:, 0] >= self.cfg.cell_range     # (G, rows, cols)
        self.PAD = max(self.KH, self.KW)
        self.WP = SW + 2 * self.PAD
        self.poff = t(off[..., 1] * self.WP + off[..., 0])            # (G, 2K) linear offsets in the padded picture
        self.pval, self.pslack, self.cen = t(val), t(slack), t(self.centre)
        d = np.arange(-self.cfg.shift, self.cfg.shift + 1)
        sdx, sdy = (a.ravel() for a in np.meshgrid(d, d))
        self.sdx, self.sdy = t(sdx), t(sdy)
        self.ms, self.n = {}, {}

    # ---- stage 1
    def candidates(self, Y, E, valid):
        """-> (g, fx, fy) tensors (n,): poses and feet (screen px) to try, or None."""
        torch, c, K = self.torch, self.cfg, self.cfg.pts
        F = torch.nn.functional
        bad = (valid & ((Y - E).abs() > c.d_tol)).float()
        cov = F.avg_pool2d(bad[None, None], c.box, 2, c.box // 2)[0, 0][:PLAY_H // 2, :SW // 2]     # the even lattice
        idx = (cov >= c.cov_min).flatten().nonzero()[:, 0]
        self.n["places"] = int(len(idx))
        if len(idx) == 0:
            return None
        if len(idx) > c.max_places:
            idx = idx[torch.randperm(len(idx), device=self.dev)[:c.max_places]]
        Wl = SW // 2
        qy, qx = 2 * (idx // Wl), 2 * (idx % Wl)                                      # a pose's centre is tried here
        P = self.PAD
        self.Yp = F.pad(Y, (P, P, P, P), value=-1e4).flatten()
        qlin = (qy + P) * self.WP + qx + P
        share = torch.empty((self.G, len(idx)), device=self.dev)
        step = max(1, int(6_000_000 // (len(idx) * K)))
        for g0 in range(0, self.G, step):
            sl = slice(g0, g0 + step)
            got = self.Yp[qlin[None, :, None] + self.poff[sl, None, :K]]              # (g, places, pts)
            share[sl] = ((got - self.pval[sl, None, :K]).abs() <= c.tol_s + self.pslack[sl, None, :]).float().mean(dim=2)
        best = share.max(dim=0).values
        grid = torch.zeros(PLAY_H // 2 * Wl, device=self.dev)
        grid[idx] = best
        grid = grid.reshape(PLAY_H // 2, Wl)
        peak = (grid >= F.max_pool2d(grid[None, None], 7, 1, 3)[0, 0]) & (grid >= c.share_min)
        pk = peak.flatten()[idx].nonzero()[:, 0]                                      # indexes into idx
        if len(pk) == 0:
            return None
        if len(pk) > c.peaks:
            pk = pk[best[pk].topk(c.peaks).indices]
        v, g = share[:, pk].topk(min(c.top, self.G), dim=0)                           # (top, n)
        ok = v >= c.share_min
        fx = (qx[pk][None] - self.cen[g][..., 0])[ok]
        fy = (qy[pk][None] - self.cen[g][..., 1])[ok]
        return g[ok], fx, fy

    def place(self, g, fx, fy):
        """Stage 1b: each candidate's best shift -> (fx, fy) tensors."""
        c = self.cfg
        cx, cy = fx + self.cen[g, 0], fy + self.cen[g, 1]
        lin = (cy[:, None] + self.sdy[None] + self.PAD) * self.WP + cx[:, None] + self.sdx[None] + self.PAD     # (n, shifts)
        got = self.Yp[lin[:, :, None] + self.poff[g][:, None, :]]                     # (n, shifts, 2K)
        sc = ((got - self.pval[g][:, None, :]).abs() <= c.tol_s).float().sum(dim=2)
        b = sc.argmax(dim=1)
        return fx + self.sdx[b], fy + self.sdy[b]

    # ---- stage 2
    def _front(self, g, fx, fy, C):
        """Per candidate (n, KH, KW) bool on the GPU: the front scenery of its layer covers the pixel."""
        fz, torch = self.fitter, self.torch
        if fz is None:
            return None
        li = np.array([l[0] for l in fz._layers(g, fx, fy, C)], np.int64)
        R = fy[:, None] - self.T + np.arange(self.KH)[None]
        Q = fx[:, None] - self.L + np.arange(self.KW)[None]
        MY, MX = R + int(C[1]) - fz.scene.y0, Q + int(C[0]) - fz.scene.x0
        MY = np.where((MY >= 0) & (MY < fz.ch), MY + 1, 0)
        MX = np.where((MX >= 0) & (MX < fz.cw), MX + 1, 0)
        t = lambda a: torch.from_numpy(a).to(self.dev)                                # noqa: E731
        return fz.front_a[t(li)[:, None, None], t(MY)[:, :, None], t(MX)[:, None, :]] >= 255 * self.cfg.front_max

    def labels(self, Y, E, valid, C, g, fx, fy):
        """Stage 2 at the given poses and feet (numpy) -> (inf, seen, absent, hi) bool (n, KH, KW) on the GPU."""
        torch, c = self.torch, self.cfg
        R = fy[:, None] - self.T + np.arange(self.KH)[None]
        Q = fx[:, None] - self.L + np.arange(self.KW)[None]
        on = ((R >= 0) & (R < PLAY_H))[:, :, None] & ((Q >= 0) & (Q < SW))[:, None, :]
        Rt = torch.from_numpy(np.clip(R, 0, PLAY_H - 1)).to(self.dev)[:, :, None]
        Qt = torch.from_numpy(np.clip(Q, 0, SW - 1)).to(self.dev)[:, None, :]
        I, B = Y[Rt, Qt], E[Rt, Qt]
        V = valid[Rt, Qt] & torch.from_numpy(on).to(self.dev)
        fr = self._front(g, fx, fy, C)
        if fr is not None:
            V &= ~fr
        gt = torch.from_numpy(np.asarray(g, np.int64)).to(self.dev)
        s, inner = self.S[gt], self.IN[gt]
        inf = inner & ((s - B).abs() > c.inf)
        iv = inf & V
        seen = iv & ((I - s).abs() <= c.tol_s)
        absent = iv & ~seen & ((I - B).abs() <= c.tol_b)
        return inf & torch.from_numpy(on).to(self.dev), seen, absent, self.HI[gt], gt

    def find(self, Y, E, valid, C) -> list:
        """-> [dict(type, pose, facing, feet, n_inf, n_seen, seen, absent, covered, lo, hi)] the frame's mobs."""
        torch, c = self.torch, self.cfg
        sync = torch.cuda.synchronize if self.dev != "cpu" else (lambda: None)
        t0 = time.perf_counter()
        cand = self.candidates(Y, E, valid)
        sync()
        t1 = time.perf_counter()
        self.ms = {"stage1": 1000 * (t1 - t0), "place": 0.0, "stage2": 0.0, "pick": 0.0}
        self.n["cands"] = 0
        if cand is None:
            return []
        g, fx, fy = cand
        fx, fy = self.place(g, fx, fy)
        g, fx, fy = (a.cpu().numpy() for a in (g, fx, fy))
        t2 = time.perf_counter()
        self.n["cands"] = len(g)
        inf, seen, absent, hi, gt = self.labels(Y, E, valid, C, g, fx, fy)
        f = lambda a: a.flatten(1).sum(1)                                             # noqa: E731
        F = torch.nn.functional
        a2 = c.cell * c.cell
        cs = F.avg_pool2d(F.pad(seen.float(), self.cpad)[:, None], c.cell)[:, 0] * a2  # SEEN / informative per cell
        ci = F.avg_pool2d(F.pad(inf.float(), self.cpad)[:, None], c.cell)[:, 0] * a2
        pure = self.STRUCT[gt] & (ci >= c.cell_inf) & (cs >= c.cell_seen * ci)
        cnt = torch.stack([f(inf), f(seen), f(absent), f(inf & hi), f(seen & hi), (cs * pure).flatten(1).sum(1).round().long()], 1).cpu().numpy()
        t3 = time.perf_counter()
        ni, nsn, nab, nih, nsh = (cnt[:, k] for k in range(5))
        hshare = cnt[:, 5]
        enough = (nsn >= c.seen_min * ni) | (hshare >= c.pure_px)
        lo = (nsn - nsh) / np.maximum(1, ni - nih)
        hi_s = nsh / np.maximum(1, nih)
        keep = np.nonzero((nsn >= c.min_seen) & enough & (nab <= c.absent_max * ni)
                          & (np.minimum(lo, hi_s) >= c.band_min))[0]
        mobs = []
        if len(keep):
            sbits = seen[torch.from_numpy(keep).to(self.dev)].cpu().numpy()
            P = self.PAD
            taken = np.zeros((PLAY_H + 2 * P, SW + 2 * P), bool)
            for q in np.argsort(-nsn[keep], kind="stable"):
                k = keep[q]
                y0, x0 = int(fy[k]) - self.T + P, int(fx[k]) - self.L + P
                sl = (slice(y0, y0 + self.KH), slice(x0, x0 + self.KW))
                px = sbits[q] & ~taken[sl]
                n_seen = int(px.sum())
                if n_seen < c.min_seen or n_seen < 0.6 * nsn[k]:                      # most of its pixels were taken
                    continue
                taken[sl] |= px
                p = self.poses[int(g[k])]
                mobs.append({"type": p.type, "pose": p.pose, "facing": p.facing, "feet": [int(fx[k]), int(fy[k])],
                             "n_inf": int(ni[k]), "n_seen": n_seen, "seen": round(n_seen / int(ni[k]), 3),
                             "absent": round(int(nab[k]) / int(ni[k]), 3), "lo": round(float(lo[k]), 2), "hi": round(float(hi_s[k]), 2), "pure_px": int(hshare[k]),
                             "covered": round(1 - (n_seen + int(nab[k])) / int(ni[k]), 3), "opacity": 1.0})
        t4 = time.perf_counter()
        self.ms.update(place=1000 * (t2 - t1), stage2=1000 * (t3 - t2), pick=1000 * (t4 - t3))
        return mobs
