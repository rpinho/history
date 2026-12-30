#!/usr/bin/env python3
"""
Master Astronomical & Chronological Audit (v5, final)
of the Big Three Medieval East Slavic Chronicles (1064–1430 CE):
  - Laurentian Codex proper (PSRL Vol. 1, lavr01–lavr29.htm, 852–1305 CE)
  - Hypatian Codex (PSRL Vol. 2, ipat01–ipat38.htm, 852–1292 CE)
  - Novgorod First Chronicle (PSRL Vol. 3 / Nasonov 1950, novg01–novg35.htm,
    Elder Synod MS 1016–1352 + Younger Commission MS 854–1446 CE)
  - Michell & Forbes (1914) English translation of the Chronicle of Novgorod

Key v5 guarantees:
  - Body-text-only normalized excerpt extraction: skips editorial apparatus paragraphs
    (Варіанты, Примѣчанія, footnote/crossed-out annotations).
  - Complete solar (n=38, including 1064 Apr 19 in all 3 chronicles, Hypatian 1122 Mar 10,
    and Laurentian 1230 May 14 Kiev witness), lunar (n=10, including Hypatian 1122 Mar 24
    and Laurentian 1208 Feb 3), and sky-veil (n=3) tables.
  - Consistent Danjon umbral shadow model (r_umbra = 1.01 * pi_moon + pi_sun - s_sun,
    matching Skyfield eclipselib.lunar_eclipses) with brentq numerical U3 contact solving
    and 11-point [-3s, +3s] Delta-T propagation for both max and U3 altitudes.
  - Explicit tier precedence rule + sensitivity across recoding S07/S31 and S19, plus
    both unrestricted and multiplicity-stratified event-clustered permutation tests.
"""
import csv
import itertools
import json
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

CITIES = {
    "Novgorod": (58.525, 31.275),
    "Kiev":     (50.450, 30.523),
    "Vladimir": (56.129, 40.407),
    "Galich":   (49.124, 24.728),
    "Donets":   (49.500, 36.800),
}

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
R_EARTH_KM = 6378.137
R_SUN_KM = 696340.0
R_MOON_KM = 1737.4

_HTML_CACHE = {}
APPARATUS_RE = re.compile(r"^(Варіанты|Примѣчанія|1\s+[А-Яа-я]|А\s+Въ\s+А|зачеркнуто)", re.I)

def load_body_paras(rel_path):
    """Load normalized body-text paragraphs only, excluding editorial apparatus blocks."""
    if rel_path not in _HTML_CACHE:
        html = open(rel_path, encoding="windows-1251", errors="replace").read()
        soup = BeautifulSoup(html, "html.parser")
        paras = []
        for p in soup.find_all("p"):
            # Skip known footnote/apparatus CSS classes if present
            cls = " ".join(p.get("class", [])).lower()
            if any(k in cls for k in ("prim", "var", "foot", "note")):
                continue
            raw = p.get_text(" ", strip=True)
            s = re.sub(r"\s*Ђ\s*", "ѣ", raw)
            s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
            s = re.sub(r"\s+", " ", s).strip()
            if not s:
                continue
            if APPARATUS_RE.search(s) or "зачеркнуто" in s.lower() or "исправляется по другимъ" in s.lower():
                continue
            paras.append(s)
        _HTML_CACHE[rel_path] = paras
    return _HTML_CACHE[rel_path]

def extract_body_excerpt(rel_path, anchor_regex, before=25, after=210):
    """Extract normalized primary-text excerpt strictly from non-apparatus chronicle body."""
    paras = load_body_paras(rel_path)
    pat = re.compile(anchor_regex, re.I)
    for p in paras:
        m = pat.search(p)
        if m:
            s = max(0, m.start() - before)
            e = min(len(p), m.end() + after)
            return p[s:e].strip()
    raise RuntimeError(f"Body-text anchor not found in {rel_path}: {anchor_regex}")

def load_hmnao_deltat(path="raw_sources/hmnao_a_2021.eop"):
    mjds, dts, errs = [], [], []
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            p = line.split()
            if len(p) < 10:
                continue
            mjds.append(float(p[0]))
            dts.append(32.184 - float(p[3]))
            errs.append(float(p[8]))
    return np.array(mjds), np.array(dts), np.array(errs)

def julian_to_jd(year, month, day, hour=0.0):
    y, m = year, month
    if m <= 2:
        y -= 1
        m += 12
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day - 1524.5 + hour / 24.0

def jd_to_julian_ymd(jd):
    z = int(jd + 0.5)
    f = (jd + 0.5) - z
    b = z + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day = b - d - int(30.6001 * e)
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    return year, month, day, f * 24.0

def julian_weekday(year, month, day):
    jd = julian_to_jd(year, month, day, 12.0)
    return DAYS[int(jd + 0.5) % 7]

def get_deltat(jd, mjds, dts, errs):
    mjd = jd - 2400000.5
    return float(np.interp(mjd, mjds, dts)), float(np.interp(mjd, mjds, errs))

def load_evolv2k(path="raw_sources/evolv2k_v4.tab"):
    events = []
    with open(path) as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("*/")) + 2
    for l in lines[start:]:
        c = l.split("\t")
        if len(c) < 11:
            continue
        try:
            events.append({
                "year": int(float(c[0])),
                "lat": float(c[4]),
                "vssi_tg": float(c[7]),
                "vssi_sd": float(c[8]),
                "location": c[10].strip(),
            })
        except ValueError:
            continue
    return events

def compute_solar_eclipse_local(eph, ts, jd_approx_tt, lat_deg, lon_deg, dt_sec):
    """
    Compute local solar eclipse VisMag = (r_sun + r_moon - sep) / (2 * r_sun),
    solar altitude, and local mean solar time using JPL DE422 + imposed Delta T.
    """
    earth, sun, moon = eph["earth"], eph["sun"], eph["moon"]
    t0 = ts.tt_jd(jd_approx_tt)
    dt_builtin = float(t0.delta_t)
    lon_shift_deg = -(dt_sec - dt_builtin) * (360.98564736629 / 86400.0)
    obs = earth + wgs84.latlon(lat_deg, lon_deg + lon_shift_deg)

    offsets = np.linspace(-5.0 / 24.0, 5.0 / 24.0, 301)
    t_grid = ts.tt_jd(jd_approx_tt + offsets)
    app_sun = obs.at(t_grid).observe(sun).apparent()
    app_moon = obs.at(t_grid).observe(moon).apparent()
    sep = app_sun.separation_from(app_moon).radians
    r_sun = np.arcsin(R_SUN_KM / app_sun.distance().km)
    r_moon = np.arcsin(R_MOON_KM / app_moon.distance().km)
    mag = (r_sun + r_moon - sep) / (2.0 * r_sun)
    alt_deg = app_sun.altaz()[0].degrees

    idx_best = int(np.argmax(mag))
    jd_center = jd_approx_tt + offsets[idx_best]
    fine_offsets = np.linspace(-4.0 / 1440.0, 4.0 / 1440.0, 161)
    t_fine = ts.tt_jd(jd_center + fine_offsets)
    app_sun_f = obs.at(t_fine).observe(sun).apparent()
    app_moon_f = obs.at(t_fine).observe(moon).apparent()
    sep_f = app_sun_f.separation_from(app_moon_f).radians
    r_sun_f = np.arcsin(R_SUN_KM / app_sun_f.distance().km)
    r_moon_f = np.arcsin(R_MOON_KM / app_moon_f.distance().km)
    mag_f = (r_sun_f + r_moon_f - sep_f) / (2.0 * r_sun_f)
    alt_f = app_sun_f.altaz()[0].degrees

    vis_mask = alt_f > -0.833
    if np.any(vis_mask):
        idx_v = int(np.argmax(np.where(vis_mask, mag_f, -99.0)))
        max_vis_mag = float(mag_f[idx_v])
        alt_at_vis = float(alt_f[idx_v])
        jd_vis = jd_center + fine_offsets[idx_v]
    else:
        vis_coarse = alt_deg > -0.833
        if np.any(vis_coarse):
            idx_c = int(np.argmax(np.where(vis_coarse, mag, -99.0)))
            max_vis_mag = float(mag[idx_c])
            alt_at_vis = float(alt_deg[idx_c])
            jd_vis = jd_approx_tt + offsets[idx_c]
        else:
            max_vis_mag = -1.0
            alt_at_vis = float(alt_f[int(np.argmax(mag_f))])
            jd_vis = jd_center

    ut1_jd = jd_vis - dt_sec / 86400.0
    lmst_hr = (((ut1_jd + 0.5) % 1.0) * 24.0 + lon_deg / 15.0) % 24.0
    return {
        "max_vis_mag": round(max_vis_mag, 4),
        "alt_deg": round(alt_at_vis, 2),
        "lmst_hr": round(lmst_hr, 2),
    }

def compute_lunar_u3_danjon(eph, ts, jd_max_tt):
    """
    Numerically solve exact U3 (end of totality) TT JD via scipy.optimize.brentq
    using Danjon's shadow model (matching Skyfield eclipselib.lunar_eclipses):
      r_umbra = 1.01 * pi_moon + pi_sun - s_sun
    Totality ends when (r_umbra - s_moon) - sep(Moon, anti-Sun) = 0.
    """
    earth, sun, moon = eph["earth"], eph["sun"], eph["moon"]

    def margin(jd_val):
        t = ts.tt_jd(jd_val)
        e_sun = earth.at(t).observe(sun).apparent()
        e_moon = earth.at(t).observe(moon).apparent()
        p_s, p_m = e_sun.position.km, e_moon.position.km
        u_s = p_s / np.linalg.norm(p_s)
        u_m = p_m / np.linalg.norm(p_m)
        sep = math.acos(max(-1.0, min(1.0, float(np.dot(-u_s, u_m)))))
        d_s, d_m = float(np.linalg.norm(p_s)), float(np.linalg.norm(p_m))
        pi_m = math.asin(R_EARTH_KM / d_m)
        pi_s = math.asin(R_EARTH_KM / d_s)
        s_s = math.asin(R_SUN_KM / d_s)
        s_m = math.asin(R_MOON_KM / d_m)
        r_umbra = 1.01 * pi_m + pi_s - s_s
        return (r_umbra - s_m) - sep

    f0 = margin(jd_max_tt)
    if f0 <= 0:
        return jd_max_tt
    # Bracket root forward in 5-minute steps up to 90 minutes
    a = jd_max_tt
    b = jd_max_tt + 5.0 / 1440.0
    while margin(b) > 0 and (b - jd_max_tt) < 90.0 / 1440.0:
        a = b
        b += 5.0 / 1440.0
    if margin(b) > 0:
        return b
    return float(optimize.brentq(margin, a, b, xtol=1e-7))  # < 0.01 s precision

def format_hm(dec_hr):
    h = int(dec_hr) % 24
    m = int(round((dec_hr - int(dec_hr)) * 60))
    if m == 60:
        h = (h + 1) % 24
        m = 0
    return f"{h:02d}:{m:02d}"

# Explicit, deterministic tier precedence rule (non-blind):
#   Tier 3: Explicit "stars visible" OR unqualified "perished / totally perished" (without crescent qualifier)
#   Tier 2: Explicit crescent / "like a moon [of N days]" / "little remained" (takes precedence over "perished" when paired, unless stars visible)
#   Tier 1: Unqualified "sign in the sun" / "darkening of the sun"
SOLAR_RECORDS = [
    ("S00a", "Laurentian", "raw_sources/lavr_psrl1/lavr08.htm", r"слнце З премѣнисѧ", "Kiev", 6573, "1065 [no day, MS +1 yr]", "", (1064, 4, 19), 13.3, 2, "Shared Primary Chronicle notice under AM 6573 [1065]; matches 1064 Apr 19."),
    ("S00b", "Hypatian", "raw_sources/ipat_psrl2/ipat08.htm", r"слнце прѣменисѧ", "Kiev", 6573, "1065 [no day, MS +1 yr]", "", (1064, 4, 19), 13.3, 2, "Shared Primary Chronicle notice under AM 6573 [1065]; matches 1064 Apr 19."),
    ("S00c", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg16.htm", r"солнце премѣнися", "Kiev", 6573, "1065 [Younger MS, PVL Kiev source]", "", (1064, 4, 19), 13.3, 2, "Copied from Primary Chronicle (Kiev) into NPL Younger Recension; assigned to Kiev."),
    ("S01", "Laurentian", "raw_sources/lavr_psrl1/lavr10.htm", r"знаменьє в слнци.{0,25}погъıбнути", "Kiev", 6599, "1091 May 21 (2nd hr)", "", (1091, 5, 21), 6.2, 2, ""),
    ("S02", "Hypatian", "raw_sources/ipat_psrl2/ipat10.htm", r"знаменье \. въ слнци погибе", "Kiev", 6599, "1091 May 21 (2nd hr)", "", (1091, 5, 21), 6.2, 2, ""),
    ("S03", "Hypatian", "raw_sources/ipat_psrl2/ipat12.htm", r"помраченье бы с въ слнци", "Kiev", 6614, "1106 Aug [no day]", "", (1106, 8, 1), 4.9, 1, ""),
    ("S04", "Hypatian", "raw_sources/ipat_psrl2/ipat12.htm", r"\[ 6621 \( 1113 \)\]", "Kiev", 6621, "1113 Mar 19 (1st hr)", "", (1113, 3, 19), 6.2, 2, ""),
    ("S05", "Laurentian", "raw_sources/lavr_psrl1/lavr15.htm", r"\[ 6622 \( 1114 \)\]", "Kiev", 6622, "1114 [main: Mar 19; RA var: Mar 29]", "", (1113, 3, 19), 6.2, 2, "Main text in lavr15.htm gives Mar 19 and downward horns; RA footnote 16 gives Mar 29."),
    ("S06", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg01.htm", r"бысть знамение въ солнци 7", "Novgorod", 6623, "1115 [no day]", "1115 [no day]", (1115, 7, 23), 4.8, 3, ""),
    ("S07", "Hypatian", "raw_sources/ipat_psrl2/ipat12.htm", r"погибе 44 слнце", "Kiev", 6623, "1115 [no day]", "", (1115, 7, 23), 4.8, 2, ""),
    ("S08a", "Laurentian", "raw_sources/lavr_psrl1/lavr15.htm", r"\[ 6630 \( 1122 \)\]", "Kiev", 6630, "1122 Mar 10", "", (1122, 3, 10), 6.0, 1, ""),
    ("S08b", "Hypatian", "raw_sources/ipat_psrl2/ipat13.htm", r"одиного 44 м с ца", "Kiev", 6629, "1121 [MS -1 yr, same-month pair]", "", (1122, 3, 10), 6.0, 1, "Misplaced under AM 6629 [1121]; Vyssotsky (1949) & Berezhkov (1963) identify as 1122 Mar 10."),
    ("S09", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg01.htm", r"6632 \[ 1124 \]", "Novgorod", 6632, "1124 Aug 11 (before vespers)", "1124 Aug 11", (1124, 8, 11), 12.5, 3, ""),
    ("S10", "Laurentian", "raw_sources/lavr_psrl1/lavr15.htm", r"знаменьє въ слнці Г", "Kiev", 6632, "1124 Aug 11 (9th hr)", "", (1124, 8, 11), 12.5, 2, ""),
    ("S11", "Hypatian", "raw_sources/ipat_psrl2/ipat13.htm", r"знамение въ слнци ѿ вечера", "Kiev", 6632, "1124 [Aug 11] (evening)", "", (1124, 8, 11), 12.5, 2, ""),
    ("S12", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg01.htm", r"6639 \[ 1131 \]", "Novgorod", 6639, "1131 Mar 30 (evening)", "MF_DISCREPANCY: prints Mar 20 vs Nasonov 1950 марта въ 30", (1131, 3, 30), 14.2, 1, ""),
    ("S13", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg01.htm", r"6641 \[ 1133 \]", "Novgorod", 6641, "1133 [Aug 2] (before vespers)", "1133 [no day]", (1133, 8, 2), 12.4, 1, ""),
    ("S14", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg01.htm", r"6648 \[ 1140 \]", "Novgorod", 6648, "1140 Mar 20 (before sunset)", "1140 Mar 20", (1140, 3, 20), 14.1, 2, ""),
    ("S15", "Laurentian", "raw_sources/lavr_psrl1/lavr16.htm", r"знаменьє 10 \. в слнци", "Kiev", 6655, "1147 [Oct 26]", "", (1147, 10, 26), 11.2, 1, ""),
    ("S16", "Hypatian", "raw_sources/ipat_psrl2/ipat22.htm", r"знамение въ слнци 82", "Kiev", 6670, "1162 Aug 17 Thu", "", None, None, 1,
     "No solar eclipse near Aug 17 in 1161-1163 (Aug 17 was Thu in 1161, Fri in 1162); Berezhkov (1963) pp. 163-164 proposes month corruption for 1162 Jan 17 (Kiev VisMag=0.6383, Wed)."),
    ("S17", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg03.htm", r"6693 \[ 1185 \]", "Novgorod", 6693, "1185 May 1 (10th hr)", "1185 May 1", (1185, 5, 1), 13.5, 3, ""),
    ("S18", "Hypatian", "raw_sources/ipat_psrl2/ipat27.htm", r"видѣ слнце \. стоӕще", "Donets", 6693, "1185 May 1 (evening, Donets)", "", (1185, 5, 1), 13.5, 2, ""),
    ("S19", "Laurentian", "raw_sources/lavr_psrl1/lavr22.htm", r"\[ 6694 \( 1186 \)\]", "Vladimir", 6694, "1186 May 1 Wed [Ultra-March]", "", (1185, 5, 1), 13.5, 3, "Tier 3 by 'stars visible' precedence (source also includes crescent phrasing)."),
    ("S20", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg03.htm", r"знамение въ солнци въ полъдни", "Novgorod", 6695, "1187 Sep 9 [MS day +5d]", "1187 Sep 9 [inherited MS day +5d]", (1187, 9, 4), 11.9, 2, ""),
    ("S21", "Hypatian", "raw_sources/ipat_psrl2/ipat28.htm", r"знамениѥ \. м с ца сентѧбрѧ", "Galich", 6695, "1187 Sep 15 [MS day +11d] (Galich)", "", (1187, 9, 4), 11.9, 3, ""),
    ("S22", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg06.htm", r"солнче помьрце", "Novgorod", 6738, "1230 May 14 (mid-morning)", "1230 May 14", (1230, 5, 14), 4.9, 2, ""),
    ("S23a", "Laurentian", "raw_sources/lavr_psrl1/lavr26.htm", r"слнце на ч погъıба т", "Vladimir", 6738, "1230 May 14 (morning, Vladimir)", "", (1230, 5, 14), 4.9, 2, ""),
    ("S23b", "Laurentian", "raw_sources/lavr_psrl1/lavr26.htm", r"того грознѣє в Къıєвѣ", "Kiev", 6738, "1230 May 14 (morning, Kiev eyewitnesses)", "", (1230, 5, 14), 4.9, 2, "Separate Kiev eyewitness observation embedded in lavr26.htm ('бывшю слнцю мсцемъ... так сказаша нам самовидці бывши там')."),
    ("S24", "Laurentian", "raw_sources/lavr_psrl1/lavr26.htm", r"\[ 6744 \( 1236 \)\]", "Vladimir", 6744, "1236 Aug 3 Sun (after dinner)", "", (1236, 8, 3), 11.5, 2, ""),
    ("S25", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg07.htm", r"6745 \[ 1237 \]", "Novgorod", 6745, "1237 Aug 3 [Ultra-March]", "MF_CAL_SHIFT: prints 1237", (1236, 8, 3), 11.5, 2, ""),
    ("S26", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg08.htm", r"6779 \[ 1271 \]", "Novgorod", 6779, "1271 5th Sun of Lent, mid-morning", "MF_DISCREPANCY + CAL_SHIFT: 'Wednesday morning' for средѣутра; prints 1271", (1270, 3, 23), 6.7, 1, "Easter 1270 = Apr 13, so Mar 23 = 4th Sunday of Lent (Sunday opening 5th week); Younger MS (novg26.htm) reads 'в недѣлю 5 недѣли поста в полутра'."),
    ("S27", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg09.htm", r"мѣсяца июня 26, бысть знамение", "Novgorod", 6829, "1321 Jun 26 (before Liturgy)", "1321 Jun 26", (1321, 6, 26), 6.9, 2, "Old East Slavic 'пред обѣднею' = before the Divine Liturgy."),
    ("S28", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg09.htm", r"ноября въ 30.{0,45}помрачение", "Novgorod", 6839, "1331 Nov 30 (from 1 to 3)", "1331 Nov 30", (1331, 11, 30), 7.9, 1, ""),
    ("S29", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg30.htm", r"6883 \[ 1375 \]", "Novgorod", 6883, "1375 Jul 29 Sun", "1375 Jul 29", (1375, 7, 29), 3.8, 1, ""),
    ("S30", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg31.htm", r"знамение въ солнци, мѣсяца генваря въ 1", "Novgorod", 6893, "1385 winter Jan 1 [March-yr]", "MF_CAL_SHIFT: prints 1385", (1386, 1, 1), 10.5, 1, ""),
    ("S31", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg32.htm", r"помрачение въ солнци.{0,80}серп", "Novgorod", 6907, "1399 Oct 29 (St Anastasia)", "1399 Oct 29", (1399, 10, 29), 12.3, 2, ""),
    ("S32", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg33.htm", r"6923 \[ 1415 \]", "Novgorod", 6923, "1415 Jun 7", "1415 Jun 7", (1415, 6, 7), 7.4, 1, ""),
    ("S33", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg33.htm", r"6931 \[ 1423 \]", "Novgorod", 6931, "1423 [no day, MS -1 yr]", "Inherited MS -1 yr error (prints 1423)", (1424, 6, 26), 14.6, 1, "AM 6931 - 5508 = 1423 in March/Sept styles; requires primary-manuscript -1 yr slip to match 1424 Jun 26."),
]

LUNAR_RECORDS = [
    ("L01", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg01.htm", r"А на вечеръ бысть знамение", "Novgorod", 6625, "1117 [evening after May 14 storm]", "1117", (1117, 12, 11),
     "UNSUBSTANTIATED: follows May 14 thunderstorm; 1117 Dec 11 peaked at 02:42 LMST (not evening); 1117 Jun 16 peaked below horizon (-1.1 deg). Possibly lunar halo or misdated."),
    ("L02a", "Laurentian", "raw_sources/lavr_psrl1/lavr15.htm", r"и в лунѣ бъı с знаменьє", "Kiev", 6630, "1122 Mar 24 [local: Mar 25 00:46]", "", (1122, 3, 24),
     "Partial lunar eclipse 14 days after S08a (1122 Mar 10); UT max Mar 24 22:44 = Mar 25 00:46 LMST at Kiev."),
    ("L02b", "Hypatian", "raw_sources/ipat_psrl2/ipat13.htm", r"одиного 44 м с ца", "Kiev", 6629, "1121 [MS -1 yr, same-month pair]", "", (1122, 3, 24),
     "Misplaced under AM 6629 [1121]; Vyssotsky (1949) & Berezhkov (1963) identify as 1122 Mar 24/25."),
    ("L03", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg02.htm", r"знамение въ лунѣ.{0,45}феурар", "Novgorod", 6657, "1149 [Feb, matins, whole perished]", "1149 Feb [inherited MS month err]", (1150, 3, 15),
     "TENSION: No Feb 1149/1150 lunar eclipse; 1150 Mar 15 peaked at 05:23 LMST (Alt +4.6 deg), but exact Danjon U3 totality end occurred below horizon, contradicting reported recovery."),
    ("L04", "Hypatian", "raw_sources/ipat_psrl2/ipat21.htm", r"знамение в лунѣ \. страшно и дивно", "Kiev", 6669, "1161 [Feb 12, dark black then blood-red]", "", (1161, 2, 12),
     "Total lunar eclipse, vivid dark-to-blood-red sequence."),
    ("L05", "Hypatian", "raw_sources/ipat_psrl2/ipat21.htm", r"знамение в лунѣ \. ӕко погъıбнути", "Kiev", 6669, "1161 Aug 20 [whole perished]", "", (1161, 8, 7),
     "COMPETING ID: Berezhkov (1963) p. 172 prefers 1160 Aug 18 (partial, umb=0.58, Alt=+18.4 deg) with textual conflation; 1161 Aug 7 is total (umb=1.71, Alt=+15.6 deg)."),
    ("L06", "Laurentian", "raw_sources/lavr_psrl1/lavr23.htm", r"знаменьє в лунѣ \. м с ца \. дека б", "Vladimir", 6709, "1201 winter Dec 24 [RA: Dec 29]", "", (1200, 12, 22),
     "Total lunar eclipse at low altitude (+0.7 deg at max), 2 days before St. Eugenia's Day (Dec 24); within 1200 CE NH eruption window."),
    ("L07", "Laurentian", "raw_sources/lavr_psrl1/lavr24.htm", r"знаменьє в лунѣ \. мца февра л", "Vladimir", 6715, "1207 winter Feb 3 (St Simeon)", "", (1208, 2, 3),
     "Total lunar eclipse (March-style winter of AM 6715 = Feb 1208 CE), exact match to St. Simeon's Day (Feb 3); cataloged by Vyssotsky (1949)."),
    ("L08", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg07.htm", r"6767 \[ 1259 \]", "Novgorod", 6767, "1259 [no day, followed by autumn/winter]", "MF_CAL_SHIFT (conditional on 1258 ID): prints 1259", (1258, 11, 12),
     "COMPETING CANDIDATES: (1) 1258 Nov 12 total (umb=1.61, Alt=+34.2, favored by 'that same winter/autumn' + Samalas; Zhuravel 2010; Guillet+2023); (2) 1258 May 18 total (umb=1.18, Alt=+9.3, also L=0 in Guillet+2023); (3) 1259 Nov 1 partial (umb=0.73, Alt=+45.6, no year shift)."),
    ("L09", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg30.htm", r"аки 44 темно 45 кровию", "Novgorod", 6868, "1360 Philip's Fast [dark blood]", "MF_DISCREPANCY: 'dark covering' omits кровию ('with blood')", (1360, 11, 23),
     "Nasonov reads 'аки темно кровию покровенъ' ('as if covered with dark blood', Vyssotsky 1949). Establishes color description without excluding atmospheric aerosols."),
]

VEIL_RECORDS = [
    ("V01", "Laurentian", "raw_sources/lavr_psrl1/lavr25.htm", r"мнози борове и болота", "Vladimir", 6731, 1223, "Explicit forest and bog wildfire smoke (birds fell)"),
    ("V02", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg31.htm", r"бысть помрачение на многы дни", "Novgorod", 6892, 1384, "Multi-day darkness, birds fell to ground and water (no fire mentioned in NPL)"),
    ("V03", "Novgorod_NPL", "raw_sources/npl_nasonov1950/novg33.htm", r"земля и лѣсы горяху", "Novgorod", 6938, 1430, "Explicit soil and forest wildfire smoke (water low, birds and fish died)"),
]

def stratified_permutation_p(ev_df, obs_rho):
    x = ev_df["mean_tier"].to_numpy()
    y = ev_df["mean_mag"].to_numpy()
    mult = ev_df["n_cities"].to_numpy()
    strata = {}
    for idx, m in enumerate(mult):
        strata.setdefault(int(m), []).append(idx)
    total_perms = 1
    for idxs in strata.values():
        total_perms *= math.factorial(len(idxs))
    rng = np.random.default_rng(2026)
    if total_perms <= 100000:
        ge_count = 0
        strata_lists = [list(itertools.permutations(idxs)) for idxs in strata.values()]
        strata_keys = list(strata.values())
        for combo in itertools.product(*strata_lists):
            y_perm = y.copy()
            for orig_idxs, perm_idxs in zip(strata_keys, combo):
                for o, p in zip(orig_idxs, perm_idxs):
                    y_perm[o] = y[p]
            if stats.spearmanr(x, y_perm).statistic >= obs_rho - 1e-12:
                ge_count += 1
        return ge_count / total_perms, total_perms, True
    n_mc = 20000
    ge_count = 0
    for _ in range(n_mc):
        y_perm = y.copy()
        for idxs in strata.values():
            p_idxs = rng.permutation(idxs)
            for o, p in zip(idxs, p_idxs):
                y_perm[o] = y[p]
        if stats.spearmanr(x, y_perm).statistic >= obs_rho - 1e-12:
            ge_count += 1
    return (ge_count + 1) / (n_mc + 1), n_mc, False

def main():
    os.makedirs("results", exist_ok=True)
    mjds, dts, errs = load_hmnao_deltat()
    ts = load.timescale()
    eph = load("raw_sources/de422.bsp")
    evolv = load_evolv2k()
    sigma_grid = np.linspace(-3.0, 3.0, 11)

    # --- 1. SOLAR ECLIPSES ---
    solar_rows = []
    for rec in SOLAR_RECORDS:
        rid, chron, rel_path, anchor, city, am, tdate, mf_note, ymd, ut_hr, tier, alt_note = rec
        quote = extract_body_excerpt(rel_path, anchor)
        sfile = os.path.basename(rel_path)
        lat, lon = CITIES[city]
        if ymd is None:
            solar_rows.append({
                "id": rid, "chronicle": chron, "source_file": sfile, "city": city,
                "am_year": am, "edition_ce": am - 5508, "text_date": tdate,
                "mf1914_audit": mf_note, "true_julian_date": "UNRESOLVED",
                "true_weekday": "", "year_offset": "UNRESOLVED",
                "dt_sec": "", "dt_err": "", "vis_mag": -1.0,
                "mag_dt_lo3s": -1.0, "mag_dt_hi3s": -1.0,
                "mag_100km_lo": -1.0, "mag_100km_hi": -1.0,
                "alt_deg": "", "lmst_hm": "", "severity_tier": tier,
                "visible_at_city": False, "notes": alt_note, "oes_excerpt": quote,
            })
            continue
        y, m, d = ymd
        jd = julian_to_jd(y, m, d, ut_hr)
        dt, err = get_deltat(jd, mjds, dts, errs)
        r0 = compute_solar_eclipse_local(eph, ts, jd, lat, lon, dt)
        dt_mags = [compute_solar_eclipse_local(eph, ts, jd, lat, lon, dt + s * err)["max_vis_mag"] for s in sigma_grid]
        dlat = 100.0 / 111.32
        dlon = 100.0 / (111.32 * math.cos(math.radians(lat)))
        sp_mags = [r0["max_vis_mag"]] + [
            compute_solar_eclipse_local(eph, ts, jd, lat + la, lon + lo, dt)["max_vis_mag"]
            for la, lo in [(dlat, 0), (-dlat, 0), (0, dlon), (0, -dlon)]
        ]
        solar_rows.append({
            "id": rid, "chronicle": chron, "source_file": sfile, "city": city,
            "am_year": am, "edition_ce": am - 5508, "text_date": tdate,
            "mf1914_audit": mf_note, "true_julian_date": f"{y:04d}-{m:02d}-{d:02d}",
            "true_weekday": julian_weekday(y, m, d),
            "year_offset": (am - 5508) - y,
            "dt_sec": round(dt, 1), "dt_err": round(err, 1),
            "vis_mag": r0["max_vis_mag"],
            "mag_dt_lo3s": round(min(dt_mags), 4),
            "mag_dt_hi3s": round(max(dt_mags), 4),
            "mag_100km_lo": round(min(sp_mags), 4),
            "mag_100km_hi": round(max(sp_mags), 4),
            "alt_deg": r0["alt_deg"],
            "lmst_hm": format_hm(r0["lmst_hr"]),
            "severity_tier": tier,
            "visible_at_city": r0["max_vis_mag"] > 0.05,
            "notes": alt_note, "oes_excerpt": quote,
        })

    with open("results/solar_eclipses_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(solar_rows[0].keys()))
        w.writeheader()
        w.writerows(solar_rows)

    # --- 2. LUNAR ECLIPSES (exact Danjon brentq U3 + 11-point Delta-T for max & U3) ---
    lunar_rows = []
    for rec in LUNAR_RECORDS:
        rid, chron, rel_path, anchor, city, am, tdate, mf_note, ymd, notes = rec
        quote = extract_body_excerpt(rel_path, anchor)
        sfile = os.path.basename(rel_path)
        lat, lon = CITIES[city]
        y, m, d = ymd
        jd = julian_to_jd(y, m, d, 12.0)
        t_ev, y_ev, det = eclipselib.lunar_eclipses(ts.tt_jd(jd - 3.0), ts.tt_jd(jd + 3.0), eph)
        best = None
        for ti, yi, umb in zip(t_ev, y_ev, det["umbral_magnitude"]):
            if yi >= 1:
                dt, err = get_deltat(ti.tt, mjds, dts, errs)
                alts = []
                for s in sigma_grid:
                    lon_shift = -((dt + s * err) - float(ti.delta_t)) * (360.98564736629 / 86400.0)
                    obs = eph["earth"] + wgs84.latlon(lat, lon + lon_shift)
                    alts.append(float(obs.at(ti).observe(eph["moon"]).apparent().altaz()[0].degrees))
                lon_shift0 = -(dt - float(ti.delta_t)) * (360.98564736629 / 86400.0)
                obs0 = eph["earth"] + wgs84.latlon(lat, lon + lon_shift0)
                alt0 = float(obs0.at(ti).observe(eph["moon"]).apparent().altaz()[0].degrees)
                u3_alt, u3_range, u3_lmst = "", "", ""
                if yi == 2:
                    jd_u3 = compute_lunar_u3_danjon(eph, ts, ti.tt)
                    t_u3 = ts.tt_jd(jd_u3)
                    u3_alts = []
                    for s in sigma_grid:
                        ls_u3 = -((dt + s * err) - float(t_u3.delta_t)) * (360.98564736629 / 86400.0)
                        obs_u3 = eph["earth"] + wgs84.latlon(lat, lon + ls_u3)
                        u3_alts.append(float(obs_u3.at(t_u3).observe(eph["moon"]).apparent().altaz()[0].degrees))
                    ls_u3_0 = -(dt - float(t_u3.delta_t)) * (360.98564736629 / 86400.0)
                    u3_alt = round(float((eph["earth"] + wgs84.latlon(lat, lon + ls_u3_0)).at(t_u3).observe(eph["moon"]).apparent().altaz()[0].degrees), 2)
                    u3_range = f"[{round(min(u3_alts),2)}, {round(max(u3_alts),2)}]"
                    _, _, _, u3_hr = jd_to_julian_ymd((jd_u3 - dt / 86400.0) + lon / 360.0)
                    u3_lmst = format_hm(u3_hr)
                ut1_jd = ti.tt - dt / 86400.0
                lmst_jd = ut1_jd + lon / 360.0
                jy_ut, jm_ut, jd_ut, _ = jd_to_julian_ymd(ut1_jd)
                jy_loc, jm_loc, jd_loc, lmst_hr = jd_to_julian_ymd(lmst_jd)
                best = {
                    "type": eclipselib.LUNAR_ECLIPSES[yi],
                    "umb_mag": round(float(umb), 3),
                    "alt_deg": round(alt0, 1),
                    "alt_3s": f"[{round(min(alts),1)}, {round(max(alts),1)}]",
                    "u3_alt": u3_alt, "u3_3s": u3_range, "u3_lmst": u3_lmst,
                    "lmst_hm": format_hm(lmst_hr),
                    "jul_ut_date": f"{jy_ut:04d}-{jm_ut:02d}-{jd_ut:02d}",
                    "jul_local_date": f"{jy_loc:04d}-{jm_loc:02d}-{jd_loc:02d}",
                }
                break
        v_hits = [e for e in evolv if (y - 2) <= e["year"] <= y and e["lat"] >= -20.0]
        v_str = "; ".join(f"{e['year']} ({e['vssi_tg']:.2f} TgS, lat {e['lat']:+.1f}, {e['location']})" for e in v_hits) or "NONE"
        lunar_rows.append({
            "id": rid, "chronicle": chron, "source_file": sfile, "city": city,
            "am_year": am, "edition_ce": am - 5508, "text_date": tdate,
            "mf1914_audit": mf_note,
            "true_julian_ut_date": best["jul_ut_date"] if best else "NONE",
            "true_julian_local_date": best["jul_local_date"] if best else "NONE",
            "eclipse_type": best["type"] if best else "NONE",
            "umb_mag": best["umb_mag"] if best else -1.0,
            "moon_alt_deg": best["alt_deg"] if best else -99.0,
            "moon_alt_3s_range": best["alt_3s"] if best else "",
            "u3_lmst_hm": best["u3_lmst"] if best else "",
            "u3_alt_danjon_deg": best["u3_alt"] if best else "",
            "u3_alt_3s_range": best["u3_3s"] if best else "",
            "lmst_hm": best["lmst_hm"] if best else "",
            "year_offset": (am - 5508) - y,
            "evolv2k_v4_0to2yr": v_str,
            "notes": notes, "oes_excerpt": quote,
        })

    with open("results/lunar_eclipses_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lunar_rows[0].keys()))
        w.writeheader()
        w.writerows(lunar_rows)

    # --- 3. NON-ECLIPSE SKY VEILS ---
    veil_rows = []
    for vid, chron, rel_path, anchor, city, am, yr, interp in VEIL_RECORDS:
        quote = extract_body_excerpt(rel_path, anchor)
        v_hits = [e for e in evolv if (yr - 3) <= e["year"] <= yr and e["lat"] >= -20.0]
        v_str = "; ".join(f"{e['year']} ({e['vssi_tg']:.2f} TgS, lat {e['lat']:+.1f}, {e['location']})" for e in v_hits) or "NONE"
        veil_rows.append({
            "id": vid, "chronicle": chron, "source_file": os.path.basename(rel_path), "city": city,
            "am_year": am, "ce_year": yr, "interpretation": interp,
            "evolv2k_v4_0to3yr": v_str, "oes_excerpt": quote,
        })
    with open("results/sky_veils_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(veil_rows[0].keys()))
        w.writeheader()
        w.writerows(veil_rows)

    # --- 4. STATISTICS + TIER-CODING SENSITIVITY ---
    df = pd.DataFrame(solar_rows)
    vis = df[df["visible_at_city"] == True].copy()
    dedup = vis.drop_duplicates(subset=["city", "true_julian_date"]).copy()
    rho_dedup, p_dedup = stats.spearmanr(dedup["severity_tier"], dedup["vis_mag"])

    ev_grp = dedup.groupby("true_julian_date").agg(
        mean_tier=("severity_tier", "mean"),
        mean_mag=("vis_mag", "mean"),
        n_cities=("city", "count"),
    ).reset_index()
    obs_rho_cluster = float(stats.spearmanr(ev_grp["mean_tier"], ev_grp["mean_mag"]).statistic)

    rng = np.random.default_rng(2026)
    n_perm = 10000
    x_v, y_v = ev_grp["mean_tier"].to_numpy(), ev_grp["mean_mag"].to_numpy()
    perm_rhos = np.array([stats.spearmanr(x_v, rng.permutation(y_v)).statistic for _ in range(n_perm)])
    p_unrestricted = float((np.sum(perm_rhos >= obs_rho_cluster) + 1) / (n_perm + 1))
    p_strat, n_strat_perms, is_exact_strat = stratified_permutation_p(ev_grp, obs_rho_cluster)

    t3 = dedup[dedup["severity_tier"] == 3]["vis_mag"]
    t12 = dedup[dedup["severity_tier"] < 3]["vis_mag"]
    u_stat, p_u = stats.mannwhitneyu(t3, t12, alternative="greater")

    sub12 = dedup[dedup["severity_tier"] < 3]
    rho_12, p_12 = stats.spearmanr(sub12["severity_tier"], sub12["vis_mag"])

    # Tier-coding sensitivity checks requested by referee
    def eval_recode(recode_map):
        d2 = dedup.copy()
        for rid_k, new_t in recode_map.items():
            d2.loc[d2["id"] == rid_k, "severity_tier"] = new_t
        eg2 = d2.groupby("true_julian_date").agg(
            mean_tier=("severity_tier", "mean"), mean_mag=("vis_mag", "mean"), n_cities=("city", "count")
        ).reset_index()
        r2 = float(stats.spearmanr(eg2["mean_tier"], eg2["mean_mag"]).statistic)
        ps2, _, _ = stratified_permutation_p(eg2, r2)
        return {"event_rho": round(r2, 4), "stratified_p": round(ps2, 5)}

    sens_s07_s31_t3 = eval_recode({"S07": 3, "S31": 3})
    sens_s19_t2 = eval_recode({"S19": 2})

    tier_stats = {}
    for t_val, t_name in [
        (1, "Tier 1: Unqualified 'sign / darkening'"),
        (2, "Tier 2: Explicit crescent / 'moon of N days' / 'little remained'"),
        (3, "Tier 3: 'Stars visible' OR unqualified 'perished / totally perished'"),
    ]:
        sub = dedup[dedup["severity_tier"] == t_val]["vis_mag"]
        tier_stats[t_name] = {
            "n": int(len(sub)),
            "min_mag": round(float(sub.min()), 4),
            "median_mag": round(float(sub.median()), 4),
            "max_mag": round(float(sub.max()), 4),
        }

    summary = {
        "version": "v5 (final)",
        "corpus": "Big Three Medieval East Slavic Chronicles (1064-1430 CE): Laurentian codex proper (PSRL 1, lavr01-29, 852-1305), Hypatian codex (PSRL 2, ipat01-38, 852-1292), Novgorod First Chronicle (PSRL 3 / Nasonov 1950, novg01-35, 1016-1446)",
        "ephemeris": "JPL DE422 + HMNAO 2021 Delta-T (11-point [-3s, +3s] grid) + +-100 km solar spatial sensitivity + Danjon (1.01*pi_moon) brentq lunar U3",
        "volcanic_catalog": "eVolv2k_version4 (Sigl & Toohey 2024, PANGAEA.971968)",
        "solar_records_total": len(solar_rows),
        "solar_records_compatible_visible": int(len(vis)),
        "solar_records_unresolved": int(len(solar_rows) - len(vis)),
        "unique_city_x_eclipse_n": int(len(dedup)),
        "unique_eclipse_events_n": int(len(ev_grp)),
        "spearman_dedup_city_x_eclipse_ignoring_event_dependence": {"rho": round(float(rho_dedup), 4), "p_value": round(float(p_dedup), 6)},
        "event_clustered_permutation_unrestricted": {"n_clusters": int(len(ev_grp)), "rho": round(obs_rho_cluster, 4), "p_onesided": round(p_unrestricted, 5)},
        "event_clustered_permutation_multiplicity_stratified": {"n_perms": int(n_strat_perms), "exact": is_exact_strat, "p_onesided": round(p_strat, 5)},
        "mann_whitney_tier3_vs_tier12": {"n_t3": int(len(t3)), "n_t12": int(len(t12)), "U": float(u_stat), "p_onesided": round(float(p_u), 5)},
        "sensitivity_tier1_vs_tier2_only": {"n": int(len(sub12)), "rho": round(float(rho_12), 4), "p_value": round(float(p_12), 5)},
        "sensitivity_recode_S07_S31_to_T3": sens_s07_s31_t3,
        "sensitivity_recode_S19_to_T2": sens_s19_t2,
        "solar_tier_summary_dedup": tier_stats,
        "lunar_records_total": len(lunar_rows),
        "veil_records_total": len(veil_rows),
    }
    with open("results/master_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("\n=== V02 BODY EXCERPT CHECK ===")
    print(" ", veil_rows[1]["oes_excerpt"][:180])
    print("\n=== L03 DANJON U3 CHECK ===")
    l03 = next(x for x in lunar_rows if x["id"] == "L03")
    print(f"  L03: max={l03['lmst_hm']} alt={l03['moon_alt_deg']} {l03['moon_alt_3s_range']} | U3={l03['u3_lmst_hm']} alt={l03['u3_alt_danjon_deg']} {l03['u3_alt_3s_range']}")

if __name__ == "__main__":
    main()
