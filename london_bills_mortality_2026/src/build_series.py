"""Build annual (bill-year) counts per frozen cause group from UKDS SN 854104 cods.txt."""
import csv, json, collections, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/ukds/x"
groups = json.load(open(ROOT / "freeze/groups.json"))
G = {k: v for k, v in groups.items() if not k.startswith("_")}
SINGLE = list(groups["_artefact_single_labels"].keys())

weeks = {}
for r in csv.DictReader(open(RAW / "WeekDict.txt", encoding="latin-1"), delimiter="|"):
    by = int(r["yeartext"][:4]) + 1  # "1643-44" -> bill year 1644
    weeks[r["weekID"]] = (by, r["codmissing"] in ("1", "True", "TRUE"))
ncod = collections.Counter(by for by, miss in weeks.values() if not miss)

lab_by = collections.defaultdict(collections.Counter)   # label -> bill year -> n
tot = collections.Counter()
for r in csv.DictReader(open(RAW / "cods.txt", encoding="latin-1"), delimiter="|"):
    by, miss = weeks[r["weekID"]]
    if miss:
        continue
    n = int(r["codn"] or 0)
    lab_by[r["codspellcorrex"]][by] += n
    tot[by] += n

years = sorted(y for y in ncod if ncod[y] >= 40)
out = []
for y in years:
    row = {"bill_year": y, "weeks_with_causes": ncod[y], "all_causes": tot[y]}
    for g, labs in G.items():
        row[g] = sum(lab_by[l][y] for l in labs)
    row["nonplague"] = tot[y] - row["plague"]
    row["unknown"] = lab_by["Unknown"][y]  # post-hoc (referee R1): label appears from 1831
    for l in SINGLE:
        row["label:" + l] = lab_by[l][y]
    out.append(row)
# first/last year each group's labels are present
span = {}
for g, labs in list(G.items()) + [("label:" + l, [l]) for l in SINGLE]:
    ys = [y for y in years if any(lab_by[l][y] > 0 for l in labs)]
    span[g] = (min(ys), max(ys)) if ys else None
with open(ROOT / "results/annual_series.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
json.dump(span, open(ROOT / "results/group_spans.json", "w"), indent=1)
print(len(years), "usable bill years", years[0], "-", years[-1])
print("dropped:", sorted(y for y in ncod if ncod[y] < 40))
