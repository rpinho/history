"""POST-HOC (not pre-registered). PH1: broad dropsy incl. hydrocephalus labels. PH2: C4 knot-pair midpoints.
PH3: per-head rates 1664-1800 (the frozen secondary measure; descriptive only)."""
import csv, json, pathlib, collections, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from changepoint import Fitter, onset, block_bootstrap
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/ukds/x"
weeks = {}
for r in csv.DictReader(open(RAW / "WeekDict.txt", encoding="latin-1"), delimiter="|"):
    weeks[r["weekID"]] = (int(r["yeartext"][:4]) + 1, r["codmissing"] in ("1", "True", "TRUE"))
BROAD = {"Dropsy", "Tympany", "Dropsy of the Chest", "Dropsy of the Brain", "Dropsy of the brain", "Water in the head"}
cnt = collections.Counter()
for r in csv.DictReader(open(RAW / "cods.txt", encoding="latin-1"), delimiter="|"):
    by, miss = weeks[r["weekID"]]
    if not miss and r["codspellcorrex"] in BROAD:
        cnt[by] += int(r["codn"] or 0)
rows = list(csv.DictReader(open(ROOT / "results/annual_series.csv")))
t = np.array([int(a["bill_year"]) for a in rows], float)
y = np.array([np.log((cnt[int(a["bill_year"])] + 0.5) / float(a["nonplague"])) for a in rows])
f = Fitter(t); m = f.best(y); on = onset(m, t.min(), t.max(), f)
b = [v for v in block_bootstrap(f, m, y, nrep=200) if v is not None]
ph1 = dict(k=m["k"], knots=m["knots"], onset=on, ci=(float(np.percentile(b, 5)), float(np.percentile(b, 95))) if b else None,
           none_share=1 - len(b) / 200)
c = json.load(open(ROOT / "results/main/controls_fit.json"))
ends = {"Aged": 1819, "Chrisoms": 1727, "Griping in the Guts": 1747, "Flox and Smallpox": 1701}
ph2 = {}
for lab, (knots, _) in c["C4"]["detail"].items():
    pairs = [(a, b2) for a, b2 in zip(knots, knots[1:])]
    best = min(pairs, key=lambda p: abs((p[0] + p[1]) / 2 - ends[lab])) if pairs else None
    ph2[lab] = dict(knots=knots, label_end=ends[lab], nearest_pair_midpoint=(best[0] + best[1]) / 2 if best else None)
anchors = [(1650, 4.0e5), (1700, 5.75e5), (1750, 6.75e5), (1801, 9.0e5)]
def pop(yr):
    for (a, pa), (b2, pb) in zip(anchors, anchors[1:]):
        if a <= yr <= b2:
            return pa * (pb / pa) ** ((yr - a) / (b2 - a))
    return None
groups = ["smallpox", "fever", "consumption", "infant", "dropsy", "childbed", "flux", "aged"]
with open(ROOT / "results/per_head_1664_1800.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["bill_year", "population_est"] + [g + "_per_1000" for g in groups])
    for a in rows:
        yr = int(a["bill_year"])
        if 1664 <= yr <= 1800:
            p = pop(yr); w.writerow([yr, round(p)] + [round(1000 * float(a[g]) / p, 3) for g in groups])
out = dict(note="POST-HOC, not pre-registered; not used for verdicts", PH1_broad_dropsy=ph1, PH2_C4_knot_midpoints=ph2,
           PH3="results/per_head_1664_1800.csv (descriptive)")
json.dump(out, open(ROOT / "results/posthoc.json", "w"), indent=1)
print(json.dumps(out, indent=1))
