"""Continuous piecewise-linear (hinge) trend with k in {0..3} knots, BIC selection,
decline-onset rule and moving-block residual bootstrap, exactly as in FREEZE.txt."""
import itertools
import numpy as np

LOG_DROP = np.log(1.5)


def knot_grid(t, minsep=15, edge=10):
    lo, hi = t.min() + edge, t.max() - edge
    cand = np.arange(int(np.ceil(lo)), int(np.floor(hi)) + 1)
    out = {0: [()]}
    for k in (1, 2, 3):
        combos = [c for c in itertools.combinations(cand, k)
                  if all(c[i + 1] - c[i] >= minsep for i in range(k - 1))]
        out[k] = combos
    return cand, out


class Fitter:
    """Exhaustive OLS over all knot combinations via precomputed Gram blocks."""

    def __init__(self, t, minsep=15, edge=10):
        self.t = np.asarray(t, float)
        self.cand, self.combos = knot_grid(self.t, minsep, edge)
        tc = self.t - self.t.mean()
        self.base = np.column_stack([np.ones_like(tc), tc])           # n x 2
        self.H = np.maximum(0.0, self.t[:, None] - self.cand[None, :])  # n x m
        self.idx = {int(c): i for i, c in enumerate(self.cand)}
        B, H = self.base, self.H
        self.BB = B.T @ B
        self.BH = B.T @ H
        self.HH = H.T @ H
        self.cidx = {k: np.array([[self.idx[int(x)] for x in c] for c in cs], int).reshape(len(cs), k)
                     for k, cs in self.combos.items()}

    def _fit_k(self, y, k):
        B, H = self.base, self.H
        By, Hy, yy = B.T @ y, H.T @ y, y @ y
        n = len(y)
        if k == 0:
            beta = np.linalg.solve(self.BB, By)
            rss = yy - beta @ By
            return np.array([rss]), beta[None, :], np.zeros((1, 0), int)
        ci = self.cidx[k]
        if len(ci) == 0:
            return None
        M = len(ci)
        p = 2 + k
        G = np.empty((M, p, p))
        G[:, :2, :2] = self.BB
        G[:, :2, 2:] = self.BH[:, ci].transpose(1, 0, 2)
        G[:, 2:, :2] = G[:, :2, 2:].transpose(0, 2, 1)
        G[:, 2:, 2:] = self.HH[ci[:, :, None], ci[:, None, :]]
        r = np.empty((M, p))
        r[:, :2] = By
        r[:, 2:] = Hy[ci]
        beta = np.linalg.solve(G, r[..., None])[..., 0]
        rss = yy - np.einsum("ij,ij->i", beta, r)
        return rss, beta, ci

    def best(self, y, kmax=3):
        """Return dict for the BIC-best model."""
        y = np.asarray(y, float)
        n = len(y)
        best = None
        for k in range(kmax + 1):
            res = self._fit_k(y, k)
            if res is None:
                continue
            rss, beta, ci = res
            j = int(np.argmin(rss))
            r = max(rss[j], 1e-12)
            bic = n * np.log(r / n) + (2 + 2 * k) * np.log(n)   # slope+level+ (knot pos + slope change) per knot
            if best is None or bic < best["bic"]:
                knots = [float(self.cand[i]) for i in ci[j]] if k else []
                best = dict(k=k, bic=bic, rss=r, beta=beta[j], knots=knots)
        best["fitted"] = self.predict(best)
        return best

    def predict(self, m, t=None):
        t = self.t if t is None else np.asarray(t, float)
        tc = t - self.t.mean()
        X = [np.ones_like(tc), tc] + [np.maximum(0.0, t - kn) for kn in m["knots"]]
        return np.column_stack(X) @ m["beta"]


def segment_slopes(m):
    b = m["beta"]
    slopes = [b[1]]
    for j in range(len(m["knots"])):
        slopes.append(slopes[-1] + b[2 + j])
    return slopes  # slope of segment 0..k


def onset(m, t0, t1, fitter, log_drop=LOG_DROP):
    """Earliest of (series start, knots) after which every segment slope < 0 and the
    fitted end value is >= log_drop below the fitted value there. None if none."""
    slopes = segment_slopes(m)
    cands = [(t0, 0)] + [(kn, j + 1) for j, kn in enumerate(m["knots"])]
    end_val = fitter.predict(m, [t1])[0]
    min_slope = -log_drop / 100.0   # DEVIATIONS.md D1: first declining segment must fall >= log_drop per century
    for tau, seg in cands:
        if all(s < 0 for s in slopes[seg:]) and slopes[seg] <= min_slope:
            if fitter.predict(m, [tau])[0] - end_val >= log_drop:
                return float(tau)
    return None


def block_bootstrap(fitter, m, y, nrep=1000, block=8, seed=20261212, log_drop=LOG_DROP):
    rng = np.random.default_rng(seed)
    fitted = m["fitted"]
    resid = np.asarray(y) - fitted
    n = len(resid)
    t0, t1 = fitter.t.min(), fitter.t.max()
    out = []
    nb = int(np.ceil(n / block))
    for _ in range(nrep):
        starts = rng.integers(0, n - block + 1, size=nb)
        e = np.concatenate([resid[s:s + block] for s in starts])[:n]
        yb = fitted + e
        mb = fitter.best(yb)
        out.append(onset(mb, t0, t1, fitter, log_drop))
    return out
