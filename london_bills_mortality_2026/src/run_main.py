"""Main analysis and sensitivity runs. Usage: run_main.py [main|S1|S2|S3|S4] [nrep]"""
import sys, json, csv, pathlib
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from changepoint import Fitter, onset, block_bootstrap

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODE = sys.argv[1] if len(sys.argv) > 1 else "main"
NREP = int(sys.argv[2]) if len(sys.argv) > 2 else (1000 if MODE == "main" else 200)
MINSEP = 10 if MODE == "S1" else 15
LOG_DROP = np.log(1.25) if MODE == "S3" else np.log(1.5)
DENOM = "all_causes" if MODE == "S2" else "nonplague"
EXCL_UNKNOWN = MODE == "S5"   # post-hoc (referee R1): drop "Unknown" from the denominator
WINDOW = (1670, 1829) if MODE == "S4" else (None, None)

REFS = {
    "smallpox": {"variolation_1721": 1721, "mass_inoculation_1763": 1763, "vaccination_1798": 1798},
    "fever": {"fever_hospital_1802": 1802},
    "dropsy": {"digitalis_1785": 1785},
    "childbed": {"lying_in_1739_1752": (1739, 1752)},
    "ague": {"cinchona_1672": 1672},
    "scurvy": {"lind_1753": 1753},
}
GROUPS = ["plague", "smallpox", "fever", "dropsy", "childbed", "ague", "scurvy", "infant",
          "convulsions_only", "consumption", "flux", "measles", "whooping_cough", "rickets", "aged"]
RECORDING_CHANGES = [1701, 1727, 1747, 1754, 1819, 1820, 1832]

rows = list(csv.DictReader(open(ROOT / "results/annual_series.csv")))
spans = json.load(open(ROOT / "results/group_spans.json"))
YEARS = np.array([int(r["bill_year"]) for r in rows])


def series(col, span_key=None, zeros_until=None):
    t0, t1 = spans[span_key or col]
    if zeros_until:
        t1 = zeros_until
    if WINDOW[0]:
        t0, t1 = max(t0, WINDOW[0]), min(t1, WINDOW[1])
    sel = [(int(r["bill_year"]), float(r[col]), float(r[DENOM]) - (float(r["unknown"]) if EXCL_UNKNOWN else 0)) for r in rows
           if t0 <= int(r["bill_year"]) <= t1]
    t = np.array([s[0] for s in sel], float)
    c = np.array([s[1] for s in sel])
    d = np.array([s[2] for s in sel])
    return t, c, np.log((c + 0.5) / d)


def fit_one(t, y, nrep, seed=20261212):
    f = Fitter(t, minsep=MINSEP)
    m = f.best(y)
    on = onset(m, t.min(), t.max(), f, LOG_DROP)
    boots = block_bootstrap(f, m, y, nrep=nrep, seed=seed, log_drop=LOG_DROP) if nrep else []
    ons = np.array([b for b in boots if b is not None])
    none_share = 1 - len(ons) / len(boots) if boots else float("nan")
    ci = (float(np.percentile(ons, 5)), float(np.percentile(ons, 95)), float(np.median(ons))) if len(ons) else (None, None, None)
    return dict(k=m["k"], knots=m["knots"], onset=on, ci5=ci[0], ci95=ci[1], boot_median=ci[2],
                none_share=none_share, n_years=len(t), t0=float(t.min()), t1=float(t.max()))


def verdict(res, ref):
    if res["onset"] is None or not (res["none_share"] <= 0.5):
        return "NONE"
    lo, hi = res["ci5"], res["ci95"]
    a, b = (ref, ref) if not isinstance(ref, tuple) else ref
    if hi < a:
        return "BEFORE"
    if lo > b:
        return "AFTER"
    return "AT"


def run_group(g):
    zeros = 1700 if g == "plague" else None
    t, c, y = series(g, zeros_until=zeros)
    res = fit_one(t, y, NREP)
    res["group"] = g
    res["median_annual_count"] = float(np.median(c))
    res["underpowered"] = res["median_annual_count"] < 20
    # artefact rule
    res["artefact_suspect"] = None
    res["artefact_refit_onset"] = None
    if res["onset"] is not None:
        near = [rc for rc in RECORDING_CHANGES if abs(res["onset"] - rc) <= 2]
        if near:
            rc = near[0]
            keep = np.abs(t - rc) > 5
            f2 = Fitter(t[keep], minsep=MINSEP)
            m2 = f2.best(y[keep])
            res["artefact_suspect"] = rc
            res["artefact_refit_onset"] = onset(m2, t[keep].min(), t[keep].max(), f2, LOG_DROP)
    res["verdicts"] = {}
    for name, ref in REFS.get(g, {}).items():
        v = "UNDERPOWERED" if res["underpowered"] else verdict(res, ref)
        if res["artefact_suspect"] is not None and res["artefact_refit_onset"] is None and v not in ("UNDERPOWERED",):
            v = "NONE (artefact)"
        res["verdicts"][name] = v
    return res


def run_label(args):
    """C4: single label with zeros after its last year, over the merged group's span."""
    lab, merged = args
    t, c, y = series("label:" + lab, span_key=merged)
    f = Fitter(t, minsep=MINSEP)
    m = f.best(y)
    return lab, dict(k=m["k"], knots=m["knots"], onset=onset(m, t.min(), t.max(), f, LOG_DROP))


def run_merged(args):
    """C5: merged group, no bootstrap needed for the point onset; report knots too."""
    merged, end = args
    t, c, y = series(merged)
    f = Fitter(t, minsep=MINSEP)
    m = f.best(y)
    return merged, dict(k=m["k"], knots=m["knots"], onset=onset(m, t.min(), t.max(), f, LOG_DROP), label_end=end)


if __name__ == "__main__":
    groups_json = json.load(open(ROOT / "freeze/groups.json"))
    singles = groups_json["_artefact_single_labels"]
    with Pool(4) as p:
        res = p.map(run_group, GROUPS)
        lab = dict(p.map(run_label, [(l, v["merged_group"]) for l, v in singles.items()]))
        mer = dict(p.map(run_merged, [(v["merged_group"], v["label_end"]) for v in singles.values()]))
    out = ROOT / "results" / MODE
    out.mkdir(exist_ok=True)
    json.dump(res, open(out / "onsets.json", "w"), indent=1)
    # controls computed from these fits
    pl = [r for r in res if r["group"] == "plague"][0]
    c1 = pl["onset"] is not None and 1664 <= pl["onset"] <= 1668
    c4 = {l: (v["knots"], any(abs(k - singles[l]["label_end"]) <= 3 for k in v["knots"])) for l, v in lab.items()}
    c5 = {g: (v["onset"], not (v["onset"] is not None and abs(v["onset"] - v["label_end"]) <= 3)) for g, v in mer.items()}
    controls = dict(C1=dict(plague_onset=pl["onset"], ci=(pl["ci5"], pl["ci95"]), pass_=c1),
                    C4=dict(detail=c4, pass_=sum(x[1] for x in c4.values()) >= 3),
                    C5=dict(detail=c5, merged_fits=mer, pass_=sum(x[1] for x in c5.values()) >= 3))
    json.dump(controls, open(out / "controls_fit.json", "w"), indent=1, default=str)
    with open(out / "onsets.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "k", "knots", "onset", "ci5", "ci95", "boot_median", "none_share",
                    "median_annual_count", "underpowered", "artefact_suspect", "artefact_refit_onset", "verdicts"])
        for r in res:
            w.writerow([r["group"], r["k"], ";".join(str(int(k)) for k in r["knots"]), r["onset"], r["ci5"], r["ci95"],
                        r["boot_median"], round(r["none_share"], 3), r["median_annual_count"], r["underpowered"],
                        r["artefact_suspect"], r["artefact_refit_onset"],
                        "; ".join(f"{k}={v}" for k, v in r["verdicts"].items())])
    print(open(out / "onsets.csv").read())
    print(json.dumps(controls, indent=1, default=str))
