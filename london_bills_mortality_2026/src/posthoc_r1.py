"""POST-HOC checks raised by blind referee round 1. Not pre-registered; none used for verdicts."""
import csv, json, pathlib, sys, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from changepoint import Fitter, onset, segment_slopes
ROOT = pathlib.Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(ROOT / "results/annual_series.csv")))
spans = json.load(open(ROOT / "results/group_spans.json"))
def series(g, drop=()):
    t0, t1 = spans[g]
    sel = [r for r in rows if t0 <= int(r["bill_year"]) <= t1 and int(r["bill_year"]) not in drop]
    t = np.array([int(r["bill_year"]) for r in sel], float)
    y = np.log((np.array([float(r[g]) for r in sel]) + 0.5) / np.array([float(r["nonplague"]) for r in sel]))
    return t, y
def frozen_onset(m, t0, t1, f):   # the rule as written in FREEZE.txt, before D1
    sl = segment_slopes(m); end = f.predict(m, [t1])[0]
    for tau, seg in [(t0, 0)] + [(k, j + 1) for j, k in enumerate(m["knots"])]:
        if all(s < 0 for s in sl[seg:]) and f.predict(m, [tau])[0] - end >= np.log(1.5):
            return tau
    return None
def best_k(f, y, k):
    res = f._fit_k(y, k); rss, beta, ci = res; j = int(np.argmin(rss))
    m = dict(k=k, beta=beta[j], knots=[float(f.cand[i]) for i in ci[j]] if k else [])
    n = len(y); m["bic"] = n * np.log(rss[j] / n) + (2 + 2 * k) * np.log(n); return m
out = {}
# 1. frozen-rule (pre-D1) onsets
fr = {}
for g in ["smallpox", "fever", "dropsy", "childbed", "convulsions_only", "consumption", "infant", "flux", "whooping_cough", "rickets"]:
    t, y = series(g); f = Fitter(t); m = f.best(y)
    fr[g] = dict(D1_onset=onset(m, t.min(), t.max(), f), frozen_rule_onset=frozen_onset(m, t.min(), t.max(), f), knots=m["knots"],
                 slopes_pct_per_yr=[round(100 * s, 3) for s in segment_slopes(m)])
out["frozen_rule_vs_D1"] = fr
# 2. smallpox fragility
t, y = series("smallpox"); f = Fitter(t)
sp = {}
for k in (1, 2, 3):
    m = best_k(f, y, k); sp[f"k={k}"] = dict(bic=round(m["bic"], 2), knots=m["knots"], onset=onset(m, t.min(), t.max(), f))
t2, y2 = series("smallpox", drop=(1796,)); f2 = Fitter(t2); m2 = f2.best(y2)
sp["drop_1796"] = dict(k=m2["k"], knots=m2["knots"], onset=onset(m2, t2.min(), t2.max(), f2))
share = {int(r["bill_year"]): round(100 * float(r["smallpox"]) / float(r["nonplague"]), 1) for r in rows}
sp["share_pct_1794_1800"] = {y: share[y] for y in range(1794, 1801)}
out["smallpox_fragility"] = sp
# 3. Unknown label share of non-plague burials
out["unknown_share_pct"] = {int(r["bill_year"]): round(100 * float(r["unknown"]) / float(r["nonplague"]), 1) for r in rows if float(r["unknown"]) > 0}
# 4. 1770s decade shares
d = collections.defaultdict(lambda: [0, 0])
for r in rows:
    dec = int(r["bill_year"]) // 10 * 10
    if dec == 1770:
        for g in ("smallpox", "fever", "convulsions_only"):
            pass
dec = {}
for g in ("smallpox", "fever", "convulsions_only"):
    num = sum(float(r[g]) for r in rows if 1770 <= int(r["bill_year"]) <= 1779); den = sum(float(r["nonplague"]) for r in rows if 1770 <= int(r["bill_year"]) <= 1779)
    dec[g] = round(100 * num / den, 1)
out["decade_1770s_pct"] = dec
# 5. duplicated weekly bills in SN 854104 (identical cause vectors and begin dates)
RAW = ROOT / "data/raw/ukds/x"
bd = {r["weekID"]: r["begindate"] for r in csv.DictReader(open(RAW / "WeekDict.txt", encoding="latin-1"), delimiter="|")}
vec = collections.defaultdict(list)
for r in csv.DictReader(open(RAW / "cods.txt", encoding="latin-1"), delimiter="|"):
    vec[r["weekID"]].append((r["codspellcorrex"], r["codn"]))
sig = collections.defaultdict(list)
for w, v in vec.items():
    sig[tuple(sorted(v))].append(w)
dups = sorted([(ws, [bd[w] for w in ws]) for ws in sig.values() if len(ws) > 1])
out["duplicated_weekly_bills"] = dict(n_pairs_identical_cause_lists=len(dups),
    n_same_begin_date=sum(len(set(d)) == 1 for _, d in dups), pairs=dups)
json.dump(out, open(ROOT / "results/posthoc_r1.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in out.items() if k != "unknown_share_pct"}, indent=1, default=str)[:4000])
print("unknown", out["unknown_share_pct"])
