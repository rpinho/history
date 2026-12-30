import sys, time, numpy as np
sys.path.insert(0, "src")
from changepoint import Fitter, onset, block_bootstrap
rng = np.random.default_rng(1)
t = np.array([y for y in range(1647, 1846) if y not in (1648,1649,1650,1651,1652,1653,1656,1657,1658,1659,1661,1662,1663,1664,1834,1836,1837)], float)
# truth: flat until 1790, then decline 2%/yr
y = np.where(t < 1790, 0.0, -0.02 * (t - 1790)) + rng.normal(0, 0.08, len(t))
s = time.time(); f = Fitter(t); print("grid", {k: len(v) for k, v in f.combos.items()}, round(time.time()-s,2))
s = time.time(); m = f.best(y); print("k", m["k"], "knots", m["knots"], "fit s", round(time.time()-s,2))
print("onset", onset(m, t.min(), t.max(), f))
s = time.time(); b = block_bootstrap(f, m, y, nrep=20); print("20 reps s", round(time.time()-s,1), sorted(x for x in b if x))
# no-decline case
y2 = 0.001*(t-1700) + rng.normal(0, 0.08, len(t)); m2 = f.best(y2); print("null onset", onset(m2, t.min(), t.max(), f), m2["k"])
