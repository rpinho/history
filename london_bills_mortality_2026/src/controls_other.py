"""C2 (1665 all-cause anomaly), C3 descriptive (Graunt 1625), C6 (UKDS vs chnm Laxton 1701-1752)."""
import csv, json, pathlib, collections, re
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(ROOT / "results/annual_series.csv")))
yr = np.array([int(r["bill_year"]) for r in rows]); tot = np.array([float(r["all_causes"]) for r in rows])

def robust_z(t, x, half=10):
    z = []
    for i, ti in enumerate(t):
        w = x[(t >= ti - half) & (t <= ti + half)]
        med = np.median(w); mad = np.median(np.abs(w - med)) * 1.4826
        z.append((x[i] - med) / mad if mad > 0 else 0.0)
    return np.array(z)

z = robust_z(yr, tot)
order = np.argsort(-z)
c2 = dict(top5=[(int(yr[i]), round(float(z[i]), 1), int(tot[i])) for i in order[:5]], pass_=bool(yr[order[0]] == 1665))

# C3: Graunt (1676 ed., Hull 1899, ch. I and IV) totals as printed; full 1604-1660 series not in the transcription.
graunt = {1603: 38244, 1622: 8000, 1623: 11000, 1624: 12210, 1625: 54265, 1626: None}
c3 = dict(status="NOT RUN AS FROZEN (see DEVIATIONS D4)", graunt_text_values=graunt,
          ratio_1625_to_1624=round(54265 / 12210, 2),
          plague_share_1625=round(35417 / 51758, 3), source="Graunt, Natural and Political Observations, ch. I s.3-4 and ch. IV s.1-13 (Hull ed. 1899, Wikisource)")

# C6: cross-source weekly comparison, matched on the bill's start date (day, month, year or year-1)
ukw = {}
for r in csv.DictReader(open(ROOT / "data/raw/ukds/x/WeekDict.txt", encoding="latin-1"), delimiter="|"):
    if r["begindate"]:
        d, m, y = r["begindate"].split("-")
        ukw[r["weekID"]] = (int(d), m.lower()[:3], int(y))
GROUPS = json.load(open(ROOT / "freeze/groups.json"))
want = {"smallpox": GROUPS["smallpox"], "fever": ["Fever"], "consumption": ["Consumption"], "convulsions": ["Convulsions"]}
lab2 = {l: v for v, ls in want.items() for l in ls}
uk = collections.defaultdict(lambda: collections.Counter()); seen = {}
for r in csv.DictReader(open(ROOT / "data/raw/ukds/x/cods.txt", encoding="latin-1"), delimiter="|"):
    k = ukw.get(r["weekID"])
    if k and 1700 <= k[2] <= 1752:
        if seen.setdefault(k, r["weekID"]) != r["weekID"]:
            continue  # referee R1: duplicated weekIDs with the same begin date were being summed
        uk[k]  # register week
        if r["codspellcorrex"] in lab2:
            uk[k][lab2[r["codspellcorrex"]]] += int(r["codn"] or 0)
f = open(ROOT / "data/raw/chnm/2025-07-23-Laxton-weeklybills-causes.csv", encoding="utf-8-sig")
rd = csv.reader(f); hdr = next(rd)
lax = {"smallpox": "Flox and Small-Pox", "fever": "Fever", "consumption": "Consumption", "convulsions": "Convulsion"}
col = {v: hdr.index(h) for v, h in lax.items()}
matched = collections.Counter(); same = collections.Counter(); close = collections.Counter(); nweeks = 0; daymis = 0
for r in rd:
    try:
        y = int(r[4]); d = int(r[13]); m = r[16].strip().lower()[:3]
    except Exception:
        continue
    hits = [k for k in ((d, m, y), (d, m, y - 1)) if k in uk]
    if len(hits) != 1:
        daymis += 1; continue
    key = hits[0]; nweeks += 1
    for v, i in col.items():
        if r[i].strip() == "" or r[i + 1].strip() or r[i + 2].strip():
            continue
        a = int(float(r[i])); b = uk[key].get(v, 0)
        matched[v] += 1; same[v] += a == b; close[v] += abs(a - b) <= 1
tm, ts, tc = sum(matched.values()), sum(same.values()), sum(close.values())
c6 = dict(weeks_matched=nweeks, start_day_mismatch=daymis, columns=list(col), cells=tm, identical=round(ts / tm, 4) if tm else None, within1=round(tc / tm, 4) if tm else None,
          by_cause={v: (matched[v], round(same[v] / matched[v], 4) if matched[v] else None) for v in want},
          pass_=bool(tm and ts / tm >= 0.90 and tc / tm >= 0.97))
out = dict(C2=c2, C3=c3, C6=c6)
json.dump(out, open(ROOT / "results/controls_other.json", "w"), indent=1)
print(json.dumps(out, indent=1))
