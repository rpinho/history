"""Timeline figure as a dependency-free SVG: one row per cause.
Grey line = the cause's share of non-plague burials (log scale, row-normalised).
Blue band = 90% bootstrap interval of the decline onset; blue dot = point onset.
Orange diamond = the credited intervention. Hover <title> tooltips on every mark."""
import csv, json, math, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
res = {r["group"]: r for r in json.load(open(ROOT / "results/main/onsets.json"))}
rows = list(csv.DictReader(open(ROOT / "results/annual_series.csv")))
REFS = {"smallpox": [("inoculation", 1721), ("Suttonian inoculation", 1763), ("vaccination", 1798)],
        "fever": [("fever hospital", 1802)], "dropsy": [("digitalis", 1785)],
        "childbed": [("lying-in hospitals", 1749)], "ague": [("cinchona", 1672)], "scurvy": [("Lind", 1753)]}
ORDER = [("plague", "Plague (control)"), ("smallpox", "Smallpox"), ("fever", "Fevers"), ("dropsy", "Dropsy"),
         ("childbed", "Childbed"), ("infant", "Infant causes"), ("convulsions_only", "  of which convulsions"),
         ("consumption", "Consumption"), ("flux", "Flux / griping in the guts"), ("measles", "Measles"),
         ("whooping_cough", "Whooping cough"), ("rickets", "Rickets"), ("ague", "Ague"), ("scurvy", "Scurvy")]
X0, X1, Y0 = 1640, 1850, 1640
STATUS = {"plague": "control failed: few usable years pre-1665", "dropsy": "only at 1832 relabelling / Unknown",
          "childbed": "only at 1832 relabelling / Unknown", "consumption": "late; none within 1670-1829",
          "flux": "near the 1819 relabelling", "whooping_cough": "at the 1819 relabelling",
          "ague": "too few deaths (<20/yr)", "scurvy": "too few deaths (<20/yr)",
          "infant": "not robust (1717-1780 by run)", "rickets": "falling from the start", "convulsions_only": "not robust (none in S5)", "smallpox": "fragile to model choice"}
W, LEFT, RIGHT, ROWH, TOP = 1180, 210, 250, 44, 92
H = TOP + ROWH * len(ORDER) + 78
BLUE, ORANGE, INK, INK2, GRID, SURF = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"


def x(year):
    return LEFT + (year - X0) / (X1 - X0) * (W - LEFT - RIGHT)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;")


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="13">',
       f'<rect width="{W}" height="{H}" fill="{SURF}"/>',
       f'<text x="{LEFT}" y="26" font-size="17" fill="{INK}" font-weight="600">When each killer in the London Bills of Mortality began its sustained decline, 1647–1845</text>',
       f'<text x="{LEFT}" y="48" fill="{INK2}">Grey line: the cause\'s share of non-plague burials (log scale, each row scaled to its own range).</text>',
       f'<text x="{LEFT}" y="66" fill="{INK2}">Blue dot and band: start of sustained decline and its 90% interval. Orange ◆: the intervention usually credited.</text>']
for yr in range(1650, 1851, 25):
    out.append(f'<line x1="{x(yr):.1f}" x2="{x(yr):.1f}" y1="{TOP-6}" y2="{TOP + ROWH*len(ORDER)}" stroke="{GRID}" stroke-width="1"/>')
    out.append(f'<text x="{x(yr):.1f}" y="{TOP + ROWH*len(ORDER) + 18}" text-anchor="middle" fill="{INK2}">{yr}</text>')
for i, (g, label) in enumerate(ORDER):
    r = res[g]
    yc = TOP + ROWH * i + ROWH / 2
    out.append(f'<text x="{LEFT-12}" y="{yc+4:.1f}" text-anchor="end" fill="{INK}">{esc(label)}</text>')
    t0, t1 = r["t0"], r["t1"]
    pts = [(int(a["bill_year"]), math.log((float(a[g]) + 0.5) / float(a["nonplague"]))) for a in rows if t0 <= int(a["bill_year"]) <= t1]
    lo, hi = min(p[1] for p in pts), max(p[1] for p in pts)
    def yy(v):
        return yc + ROWH * 0.38 - (v - lo) / (hi - lo + 1e-9) * ROWH * 0.76
    if r["ci5"] is not None and r["onset"] is not None:
        bx0, bx1 = x(r["ci5"]), max(x(r["ci95"]), x(r["ci5"]) + 3)
        out.append(f'<rect x="{bx0:.1f}" y="{yc-ROWH*0.42:.1f}" width="{bx1-bx0:.1f}" height="{ROWH*0.84:.1f}" rx="4" fill="{BLUE}" fill-opacity="0.18"><title>{esc(label.strip())}: onset 90% interval {r["ci5"]:.0f}–{r["ci95"]:.0f}</title></rect>')
    path, prev = [], None
    for yr, v in pts:
        cmd = "M" if prev is None or yr - prev > 1 else "L"
        path.append(f"{cmd}{x(yr):.1f},{yy(v):.1f}")
        prev = yr
    out.append(f'<path d="{" ".join(path)}" fill="none" stroke="{INK2}" stroke-width="1.5" stroke-opacity="0.8"/>')
    if r["onset"] is not None:
        out.append(f'<circle cx="{x(r["onset"]):.1f}" cy="{yc:.1f}" r="5" fill="{BLUE}" stroke="{SURF}" stroke-width="2"><title>{esc(label.strip())}: decline onset {r["onset"]:.0f}</title></circle>')
    status = STATUS.get(g, "no sustained decline" if r["onset"] is None else "")
    if status:
        out.append(f'<text x="{W-RIGHT+16}" y="{yc+4:.1f}" fill="{INK2}" font-style="italic" font-size="12">{esc(status)}</text>')
    for name, yr in REFS.get(g, []):
        cx = x(yr); s = 6
        out.append(f'<path d="M{cx:.1f},{yc-s:.1f} L{cx+s:.1f},{yc:.1f} L{cx:.1f},{yc+s:.1f} L{cx-s:.1f},{yc:.1f} Z" fill="{ORANGE}" stroke="{SURF}" stroke-width="2"><title>{esc(name)} ({yr})</title></path>')
        out.append(f'<text x="{cx:.1f}" y="{yc-ROWH*0.42+2:.1f}" text-anchor="middle" font-size="10.5" fill="{INK2}">{esc(name)}</text>')
out.append(f'<text x="{LEFT}" y="{H-28}" font-size="11" fill="{INK2}">Data: Smith, Davenport &amp; Newton (2020), UK Data Service SN 854104 (CC BY-NC-SA). Method: pre-registered piecewise-linear change points, block bootstrap.</text>')
out.append(f'<text x="{LEFT}" y="{H-12}" font-size="11" fill="{INK2}">Failed-validation: controls C1 and C4 failed, C3 not run (see README). Timing only, not causation.</text>')
out.append("</svg>")
(ROOT / "figures").mkdir(exist_ok=True)
open(ROOT / "figures/timeline.svg", "w").write("\n".join(out))
print("wrote figures/timeline.svg")
