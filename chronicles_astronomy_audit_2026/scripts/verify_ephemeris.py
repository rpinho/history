#!/usr/bin/env python3
"""
Truly independent verification suite (v5) — imports ZERO functions from build_master_audit.py.
Checks:
  1. All 38 solar, 10 lunar, and 3 veil excerpts exist in non-apparatus body text of their raw HTML.
  2. NASA 5MCSE exact Julian date match for all 23 unique visible solar eclipses.
  3. Independent JPL DE422 solar diameter ratio check against NASA 5MCSE (< 0.003) at 5 benchmarks.
  4. Independent JPL DE422 + HMNAO 2021 solar magnitude check (< 0.0002) for Galich 1187,
     Vladimir 1185, Vladimir 1230, and Kiev 1230.
  5. Independent Danjon (1.01*pi_moon) brentq U3 contact recomputation for L03 (1150 Mar 15)
     and L09 (1360 Nov 23), matching CSV U3 altitudes to < 0.05 deg.
  6. Independent event-mean Spearman & multiplicity-stratified permutation check (20,000 draws).
"""
import math
import os
import re
import unicodedata
import numpy as np
import pandas as pd
from bs4 import BeautifulSoup
from scipy import optimize, stats
from skyfield.api import load, wgs84
from skyfield import eclipselib

R_EARTH_KM = 6378.137
R_SUN_KM = 696340.0
R_MOON_KM = 1737.4
MONTHS = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,"Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12}

def ind_julian_to_jd(y, m, d, hr=0.0):
    if m <= 2:
        y -= 1
        m += 12
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d - 1524.5 + hr / 24.0

def ind_load_dt():
    mjds, dts = [], []
    for ln in open("raw_sources/hmnao_a_2021.eop"):
        if ln.startswith("#") or not ln.strip(): continue
        p = ln.split()
        if len(p) >= 10:
            mjds.append(float(p[0]))
            dts.append(32.184 - float(p[3]))
    return np.array(mjds), np.array(dts)

def ind_solar_mag(eph, ts, jd_tt, lat, lon, dt_sec):
    t0 = ts.tt_jd(jd_tt)
    lon_eff = lon - (dt_sec - float(t0.delta_t)) * (360.98564736629 / 86400.0)
    obs = eph["earth"] + wgs84.latlon(lat, lon_eff)
    offs = np.linspace(-4.0 / 24.0, 4.0 / 24.0, 241)
    tg = ts.tt_jd(jd_tt + offs)
    s = obs.at(tg).observe(eph["sun"]).apparent()
    m = obs.at(tg).observe(eph["moon"]).apparent()
    sep = s.separation_from(m).radians
    rs = np.arcsin(R_SUN_KM / s.distance().km)
    rm = np.arcsin(R_MOON_KM / m.distance().km)
    mag = (rs + rm - sep) / (2.0 * rs)
    alt = s.altaz()[0].degrees
    vis = np.where(alt > -0.833, mag, -99.0)
    i0 = int(np.argmax(vis))
    center = jd_tt + offs[i0]
    res = optimize.minimize_scalar(
        lambda dx: -float((
            math.asin(R_SUN_KM / obs.at(ts.tt_jd(center + dx)).observe(eph["sun"]).apparent().distance().km)
            + math.asin(R_MOON_KM / obs.at(ts.tt_jd(center + dx)).observe(eph["moon"]).apparent().distance().km)
            - obs.at(ts.tt_jd(center + dx)).observe(eph["sun"]).apparent().separation_from(
                obs.at(ts.tt_jd(center + dx)).observe(eph["moon"]).apparent()).radians
        ) / (2.0 * math.asin(R_SUN_KM / obs.at(ts.tt_jd(center + dx)).observe(eph["sun"]).apparent().distance().km))),
        bounds=(-3.0 / 1440.0, 3.0 / 1440.0), method="bounded", options={"xatol": 1e-8}
    )
    return float(-res.fun)

def ind_lunar_u3_alt(eph, ts, jd_approx, lat, lon, mjds, dts):
    """Independently find total lunar eclipse max, solve Danjon U3 via brentq, return Moon alt."""
    t_ev, y_ev, _ = eclipselib.lunar_eclipses(ts.tt_jd(jd_approx - 2.0), ts.tt_jd(jd_approx + 2.0), eph)
    ti = next(t for t, y in zip(t_ev, y_ev) if y == 2)
    earth, sun, moon = eph["earth"], eph["sun"], eph["moon"]

    def margin(dx):
        t = ts.tt_jd(ti.tt + dx)
        ps = earth.at(t).observe(sun).apparent().position.km
        pm = earth.at(t).observe(moon).apparent().position.km
        ds, dm = float(np.linalg.norm(ps)), float(np.linalg.norm(pm))
        sep = math.acos(max(-1.0, min(1.0, float(np.dot(-ps / ds, pm / dm)))))
        r_u = 1.01 * math.asin(R_EARTH_KM / dm) + math.asin(R_EARTH_KM / ds) - math.asin(R_SUN_KM / ds)
        return (r_u - math.asin(R_MOON_KM / dm)) - sep

    dx_u3 = optimize.brentq(margin, 0.0, 75.0 / 1440.0, xtol=1e-8)
    t_u3 = ts.tt_jd(ti.tt + dx_u3)
    dt = float(np.interp(t_u3.tt - 2400000.5, mjds, dts))
    lon_eff = lon - (dt - float(t_u3.delta_t)) * (360.98564736629 / 86400.0)
    obs = earth + wgs84.latlon(lat, lon_eff)
    return float(obs.at(t_u3).observe(moon).apparent().altaz()[0].degrees)

def ind_norm_body(path):
    soup = BeautifulSoup(open(path, encoding="windows-1251", errors="replace").read(), "html.parser")
    out = []
    for p in soup.find_all("p"):
        raw = p.get_text(" ", strip=True)
        s = re.sub(r"\s*Ђ\s*", "ѣ", raw)
        s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
        s = re.sub(r"\s+", " ", s).strip()
        if s and not re.search(r"^(Варіанты|Примѣчанія)", s, re.I) and "зачеркнуто" not in s.lower():
            out.append(s)
    return "\n".join(out)

def main():
    sdf = pd.read_csv("results/solar_eclipses_audit.csv")
    ldf = pd.read_csv("results/lunar_eclipses_audit.csv")
    vdf = pd.read_csv("results/sky_veils_audit.csv")
    assert len(sdf) == 38 and len(ldf) == 10 and len(vdf) == 3

    # 1. Verify EVERY excerpt exists in non-apparatus body text of its raw HTML
    dir_map = {"Laurentian": "raw_sources/lavr_psrl1", "Hypatian": "raw_sources/ipat_psrl2", "Novgorod_NPL": "raw_sources/npl_nasonov1950"}
    body_cache = {}
    for _, frame in [("solar", sdf), ("lunar", ldf), ("veil", vdf)]:
        for _, row in frame.iterrows():
            fp = os.path.join(dir_map[row["chronicle"]], row["source_file"])
            if fp not in body_cache:
                body_cache[fp] = ind_norm_body(fp)
            ex = str(row["oes_excerpt"])
            assert "зачеркнуто" not in ex.lower(), f"Apparatus leaked into {row['id']}"
            assert ex in body_cache[fp], f"Excerpt not found in non-apparatus body of {fp} for {row['id']}"
    print("CHECK 1 PASS: All 51/51 excerpts verified in non-apparatus raw HTML body text.")

    # 2. NASA 5MCSE exact Julian date match
    nasa = {}
    for ln in open("raw_sources/5MCSEcatalog.txt", encoding="latin-1"):
        p = ln.split()
        if len(p) < 13: continue
        try:
            y, m, d = int(p[2]), MONTHS[p[3]], int(p[4])
            hh, mm, ss = map(int, p[5].split(":"))
            lat = float(p[12][:-1]) * (1 if p[12][-1] == "N" else -1)
            lon = float(p[13][:-1]) * (1 if p[13][-1] == "E" else -1)
            nasa[(y, m, d)] = {"td_hr": hh + mm/60.0 + ss/3600.0, "dt": float(p[6]), "mag": float(p[11]), "lat": lat, "lon": lon}
        except Exception:
            continue

    vis = sdf[sdf["visible_at_city"] == True].copy()
    u_dates = sorted(vis["true_julian_date"].unique())
    for dstr in u_dates:
        y, m, d = map(int, dstr.split("-"))
        assert (y, m, d) in nasa, f"Date {dstr} missing from NASA 5MCSE"
    print(f"CHECK 2 PASS: All {len(u_dates)}/{len(u_dates)} unique visible solar eclipses matched in NASA 5MCSE.")

    # 3. Independent NASA 5MCSE greatest-eclipse diameter ratio check (< 0.003)
    ts = load.timescale()
    eph = load("raw_sources/de422.bsp")
    mjds, dts = ind_load_dt()
    for dkey in [(1124,8,11), (1185,5,1), (1187,9,4), (1236,8,3), (1270,3,23)]:
        n = nasa[dkey]
        jd = ind_julian_to_jd(*dkey, n["td_hr"])
        t0 = ts.tt_jd(jd)
        lon_eff = n["lon"] - (n["dt"] - float(t0.delta_t)) * (360.98564736629 / 86400.0)
        obs = eph["earth"] + wgs84.latlon(n["lat"], lon_eff)
        s = obs.at(t0).observe(eph["sun"]).apparent()
        m = obs.at(t0).observe(eph["moon"]).apparent()
        ratio = math.asin(R_MOON_KM / m.distance().km) / math.asin(R_SUN_KM / s.distance().km)
        assert abs(ratio - n["mag"]) < 0.003, f"NASA ratio mismatch on {dkey}: {ratio} vs {n['mag']}"
    print("CHECK 3 PASS: 5/5 NASA 5MCSE greatest-eclipse diameter ratios agree to < 0.003.")

    # 4. Independent DE422 solar magnitude check for Galich 1187, Vladimir 1185, Vladimir/Kiev 1230
    for rid, lat, lon, ymd, hr in [
        ("S21", 49.124, 24.728, (1187,9,4), 11.9),
        ("S19", 56.129, 40.407, (1185,5,1), 13.5),
        ("S23a", 56.129, 40.407, (1230,5,14), 4.9),
        ("S23b", 50.450, 30.523, (1230,5,14), 4.9),
    ]:
        jd = ind_julian_to_jd(*ymd, hr)
        dt = float(np.interp(jd - 2400000.5, mjds, dts))
        m_ind = ind_solar_mag(eph, ts, jd, lat, lon, dt)
        m_csv = float(sdf[sdf["id"] == rid].iloc[0]["vis_mag"])
        assert abs(m_ind - m_csv) < 0.0002, f"Mismatch on {rid}: ind={m_ind} csv={m_csv}"
    print("CHECK 4 PASS: Independent DE422 magnitudes match CSV to < 0.0002 (Galich 1187, Vladimir 1185, Vladimir/Kiev 1230).")

    # 5. Independent Danjon U3 recomputation for L03 (1150 Mar 15) and L09 (1360 Nov 23)
    u3_summary = []
    for lid, ymd, lat, lon in [("L03", (1150,3,15), 58.525, 31.275), ("L09", (1360,11,23), 58.525, 31.275)]:
        u3_ind = ind_lunar_u3_alt(eph, ts, ind_julian_to_jd(*ymd, 12.0), lat, lon, mjds, dts)
        u3_csv = float(ldf[ldf["id"] == lid].iloc[0]["u3_alt_danjon_deg"])
        assert abs(u3_ind - u3_csv) < 0.05, f"U3 mismatch on {lid}: ind={u3_ind:.2f} csv={u3_csv:.2f}"
        u3_summary.append(f"{lid} ({u3_csv:+.2f} deg)")
    print(f"CHECK 5 PASS: Independent Danjon U3 altitudes match CSV to < 0.05 deg for {', '.join(u3_summary)}.")

    # 6. Independent event-mean Spearman & multiplicity-stratified permutation (20,000 draws)
    dedup = vis.drop_duplicates(subset=["city", "true_julian_date"])
    ev = dedup.groupby("true_julian_date").agg(mt=("severity_tier","mean"), mm=("vis_mag","mean"), nc=("city","count")).reset_index()
    x, y, nc = ev["mt"].to_numpy(), ev["mm"].to_numpy(), ev["nc"].to_numpy()
    rho_ind = float(stats.spearmanr(x, y).statistic)
    strata = {}
    for i, c in enumerate(nc):
        strata.setdefault(int(c), []).append(i)
    rng = np.random.default_rng(777)
    ge = 0
    for _ in range(20000):
        yp = y.copy()
        for idxs in strata.values():
            p_idxs = rng.permutation(idxs)
            for o, p in zip(idxs, p_idxs):
                yp[o] = y[p]
        if stats.spearmanr(x, yp).statistic >= rho_ind - 1e-12:
            ge += 1
    p_strat_ind = (ge + 1) / 20001
    assert abs(p_strat_ind - 0.13544) < 0.015, f"Stratified p drift: {p_strat_ind}"
    print(f"CHECK 6 PASS: Independent event-mean rho = {rho_ind:.4f} (n={len(ev)}), stratified p = {p_strat_ind:.5f}.")
    print("ALL 6 INDEPENDENT VERIFICATION CHECKS PASSED.")

if __name__ == "__main__":
    main()
