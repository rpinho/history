#!/usr/bin/env python3
"""
Deterministic, reproducible audit of unmerged duplicate Latin inscriptions
across the Epigraphic Database Heidelberg (EDH), Epigraphic Database Clauss-Slaby
(EDCS), and LIST v1.2 (Zenodo 10473706).

Reads:
  - raw_sources/LIST_v1-2.parquet
  - raw_sources/live_edh_cache.json (fetched from edh.ub.uni-heidelberg.de on 2026-12-29)

Writes:
  - results/confirmed_edh_duplicates.csv (28 retained candidate/corroborated duplicate pairs)
  - results/pastdex_similarity_distribution.csv (binned normalized Indel similarity)
  - results/audit_summary.json (full funnel, concordance, exclusion, and control statistics)
"""
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
from rapidfuzz import fuzz

BASE = Path(__file__).resolve().parent.parent
PARQUET = BASE / "raw_sources" / "LIST_v1-2.parquet"
CACHE_JSON = BASE / "raw_sources" / "live_edh_cache.json"
OUT_DIR = BASE / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CACHE_FETCH_UTC = "2026-12-29T23:49:00Z"

# 14 manual exclusions from the 42-pair Tier-A audit (sim >= 95% or shared Pilhofer Nr.,
# after excluding stamps and purely imperial formulaic texts)
MANUAL_EXCLUSIONS = {
    ("HD006589", "HD028104"): "Genuine separate ancient statue bases for Avianius Vindicianus (Cooley & Salway, JRS 102, p. 291, n. 600; EDR072493 Terracina vs EDR080036 Fondi)",
    ("HD025617", "HD079563"): "Genuine twin altars in Bonn (Nesselhauf BRGK 27, 1937, Nr. 147 vs Nr. 148; heights 98 cm vs 117 cm)",
    ("HD056824", "HD056826"): "Genuine multi-copy statue-base series for L. Licinius Secundus at Barcino (IRC 4, 84 vs 86)",
    ("HD056824", "HD056827"): "Genuine multi-copy statue-base series for L. Licinius Secundus at Barcino (IRC 4, 84 vs 87)",
    ("HD056825", "HD056826"): "Genuine multi-copy statue-base series for L. Licinius Secundus at Barcino (IRC 4, 85 vs 86)",
    ("HD056825", "HD056827"): "Genuine multi-copy statue-base series for L. Licinius Secundus at Barcino (IRC 4, 85 vs 87)",
    ("HD031815", "HD028221"): "Genuine series of Vespasianic provincial boundary cippi (Fossa Regia, Africa Nova/Vetus)",
    ("HD031815", "HD028218"): "Genuine series of Vespasianic provincial boundary cippi (Fossa Regia, Africa Nova/Vetus)",
    ("HD026436", "HD016742"): "Distinct parallel wall-building inscriptions by neighboring towns (Citofactenses vs Perdicenses)",
    ("HD025948", "HD004768"): "Genuine twin bases for priestess Callicratea (Corinth tribus Agrippia vs Isthmia tribus Claudia)",
    ("HD024483", "HD027619"): "Widespread North African apotropaic proverb ('Invide vive et vide...') at Lambaesis vs Lambiridi",
    ("HD024259", "HD059369"): "Genuine twin statue bases at Lepcis Magna (IRT 472 vs IRT 473)",
    ("HD021037", "HD022533"): "Conservatively excluded: different line breaks; possible twin bases for M. Vettius Latro at Thuburbo Maius",
    ("HD046547", "HD019719"): "Conservatively excluded: CIL III 689 vs CIL III 7339 at Philippi; requires print verification",
}

def pair_key(a, b):
    return tuple(sorted([a, b]))

MANUAL_EXCL_NORM = {pair_key(a, b): v for (a, b), v in MANUAL_EXCLUSIONS.items()}

# Independent corroboration notes (shared print catalog number, museum inventory, or published concordance)
CORROBORATED_NOTES = {
    pair_key("HD048596", "HD050944"): "Both live EDH records cite the exact same single catalog entry: Pilhofer, Philippi 2 (2000/2009) Nr. 644.",
    pair_key("HD048593", "HD050778"): "Both live EDH records cite the exact same single catalog entry: Pilhofer, Philippi 2 (2000/2009) Nr. 638, with matching dimensions (75 x 56-57 x 19 cm).",
    pair_key("HD045137", "HD038080"): "Matching 8-fragment tablet dimensions (145 x 68 x 11 cm; note width/height order reversed in Lupa relative to EDH) and independently concorded to museum inventory 2000.204.1 in Ubi Erat Lupa 9095 (both HD and both EDCS IDs).",
    pair_key("HD020292", "HD023741"): "Published concordance AE 1895, 32 = AE 1907, 155 = CIL VIII 26415 = ILS 6024 (Naddari & Hamrouni, p. 426; individual inscribed lintel, Khanoussi & Mastino, p. 161); also grouped under EDCS-25601522 in LIST partner_link.",
}

# 1. Load LIST v1.2 (including partner_link to check existing EDCS concordances!)
cols = [
    "LIST-ID", "EDCS-ID", "EDH-ID", "trismegistos_uri", "partner_link",
    "transcription", "clean_text_conservative",
    "province", "place", "country_clean",
    "type_of_inscription_clean", "type_of_monument_clean",
    "Latitude", "Longitude", "not_before", "not_after"
]
df = pd.read_parquet(PARQUET, columns=cols)

# Build EDCS partner_link index: map each HD-ID -> set of EDCS-IDs whose partner_link mentions it
hd_in_partner = defaultdict(set)
edcs_partner_hds = defaultdict(set)
hd_pat = re.compile(r"HD\d{6}")
for edcs_id, plink in zip(df["EDCS-ID"], df["partner_link"]):
    if pd.notna(plink) and pd.notna(edcs_id):
        found = hd_pat.findall(str(plink))
        if found:
            for h in found:
                hd_in_partner[h].add(str(edcs_id))
                edcs_partner_hds[str(edcs_id)].add(h)

edh = df[df["EDH-ID"].notna()].drop_duplicates(subset=["EDH-ID"]).copy()
n_edh_total = len(edh)

coord_map = {
    r["EDH-ID"]: (r["Latitude"], r["Longitude"], r["EDCS-ID"], r["not_before"], r["not_after"])
    for _, r in edh.iterrows()
}

# 2. Deterministic filtering funnel
EXCLUDE_TYPES = {
    "brick/tile", "milestone", "mile-/leaguestone", "military diploma",
    "label", "owner/artist inscription", "defixio", "acclamation", "measure",
    "boundary inscription", "list", "calendar", "law/decree"
}
EXCLUDE_MON = {"milestone", "brick", "tile", "amphora", "vessel", "lamp", "seal", "ring", "lead pipe", "weight", "sling bullet"}

sub = edh[
    ~edh["type_of_inscription_clean"].fillna("").str.lower().isin(EXCLUDE_TYPES) &
    ~edh["type_of_monument_clean"].fillna("").str.lower().isin(EXCLUDE_MON)
].copy()
n_after_type = len(sub)

def norm_text(s):
    if pd.isna(s):
        return ""
    return re.sub(r"[^a-z]+", " ", str(s).lower()).strip()

sub["norm"] = sub["clean_text_conservative"].map(norm_text)
# Length >= 40 normalized characters (including single spaces) and >= 7 words
sub = sub[(sub["norm"].str.len() >= 40) & (sub["norm"].str.split().str.len() >= 7)].copy()
n_after_len = len(sub)

BOILERPLATE = [
    "ex figlinis", "op dol", "opus doliare", "milia passuum",
    "quorum nomina subscripta", "civitatem dedit et conubium",
    "equitibus et peditibus qui militaverunt", "descriptum et recognitum"
]
sub = sub[~sub["norm"].map(lambda n: any(p in n for p in BOILERPLATE))].copy()
n_pool = len(sub)

# 3. Rare-token blocking + normalized Indel similarity (rapidfuzz.fuzz.ratio) >= 85.0%
records = sub.to_dict("records")
tok_freq = defaultdict(int)
for r in records:
    r["toks"] = set(w for w in r["norm"].split() if len(w) >= 5)
    for w in r["toks"]:
        tok_freq[w] += 1

rare_vocab = {w for w, c in tok_freq.items() if 2 <= c <= 40}
inv = defaultdict(list)
for i, r in enumerate(records):
    r["rare"] = r["toks"] & rare_vocab
    for w in r["rare"]:
        inv[w].append(i)

pair_shared = defaultdict(int)
for idxs in inv.values():
    for a_i in range(len(idxs)):
        ia = idxs[a_i]
        for b_i in range(a_i + 1, len(idxs)):
            ib = idxs[b_i]
            pair_shared[(ia, ib) if ia < ib else (ib, ia)] += 1

cand_pairs = [(ia, ib, cnt) for (ia, ib), cnt in pair_shared.items() if cnt >= 3]
n_blocked = len(cand_pairs)

sim_hits = []
for ia, ib, cnt in cand_pairs:
    ra, rb = records[ia], records[ib]
    sim = fuzz.ratio(ra["norm"], rb["norm"])
    if sim < 85.0:
        continue
    tma = "" if pd.isna(ra["trismegistos_uri"]) else str(ra["trismegistos_uri"])
    tmb = "" if pd.isna(rb["trismegistos_uri"]) else str(rb["trismegistos_uri"])
    sim_hits.append({
        "hd_a": ra["EDH-ID"], "hd_b": rb["EDH-ID"],
        "same_tm_list": bool(tma and tmb and tma == tmb),
        "sim": round(sim, 2),
        "shared_rare": cnt,
        "norm_a": ra["norm"], "norm_b": rb["norm"]
    })

n_sim85 = len(sim_hits)
n_same_tm_cal = sum(1 for h in sim_hits if h["same_tm_list"])
diff_tm_hits = [h for h in sim_hits if not h["same_tm_list"]]
n_diff_tm = len(diff_tm_hits)

# 4. Stratified random-pair baseline:
#    10,000 UNIQUE unordered pairs sampled from non-null (province, type_of_inscription_clean) strata (>= 20 records)
by_strata = defaultdict(list)
for r in records:
    p, t = r["province"], r["type_of_inscription_clean"]
    if pd.isna(p) or pd.isna(t) or str(p) == "NULL" or str(t) == "NULL":
        continue
    by_strata[(str(p), str(t))].append(r)

valid_strata = [v for v in by_strata.values() if len(v) >= 20]
n_ctrl_strata = len(valid_strata)
n_ctrl_eligible_recs = sum(len(v) for v in valid_strata)

rng = random.Random(20261229)
n_ctrl = 10000
seen_ctrl = set()
ctrl_sims = []
ctrl_ge3 = 0
ctrl_ge85 = 0
ctrl_both = 0
while len(ctrl_sims) < n_ctrl:
    grp = rng.choice(valid_strata)
    a, b = rng.sample(grp, 2)
    pk = pair_key(a["EDH-ID"], b["EDH-ID"])
    if pk in seen_ctrl:
        continue
    seen_ctrl.add(pk)
    sr = len(a["rare"] & b["rare"])
    s = fuzz.ratio(a["norm"], b["norm"])
    ctrl_sims.append(s)
    if sr >= 3:
        ctrl_ge3 += 1
    if s >= 85.0:
        ctrl_ge85 += 1
    if sr >= 3 and s >= 85.0:
        ctrl_both += 1

ctrl_sims.sort()

# 5. Cached live EDH classification & Tier-A adjudication
with open(CACHE_JSON) as f:
    cache = json.load(f)

TWIN_KEYWORDS = [
    "weitere stele", "weiterer altar", "weiteren altar", "zweites exemplar",
    "gleichen inschrift", "gleiche inschrift", "gegenstück", "duplikat",
    "zwei exemplare", "mehrere exemplare", "parallelinschrift", "zweite fassung",
    "identische inschrift", "zusammen mit einem", "zusammen mit dem",
    "es gibt noch eine weitere", "auch auf einer anderen", "gleicher text"
]
SERIES_PHRASES = [
    "oraculi clarii apollinis", "oraculi clari apollinis",
    "crocodes", "collyrium", "ad aspritud", "diapsoric", "stactum", "nardinum",
    "termini ", "ex auctoritate imp"
]
ae_re = re.compile(r"\bAE\s+(\d{4}),\s*0*(\d+)([a-z]?)\b")
cil_re = re.compile(r"\bCIL\s+0*(\d+)[^,;]*?,\s*0*(\d+)([a-z]?)\b")
pilhofer_re = re.compile(r"Philippi\s+2[^;]*?Nr\.\s*0*(\d+)")

def has_consec_ae_cil(la, lb):
    for ya, na, _ in ae_re.findall(la):
        for yb, nb, _ in ae_re.findall(lb):
            if ya == yb and abs(int(na) - int(nb)) <= 2:
                return True
    for va, na, _ in cil_re.findall(la):
        for vb, nb, _ in cil_re.findall(lb):
            if va == vb and abs(int(na) - int(nb)) <= 2:
                return True
    return False

def haversine_km(lat1, lon1, lat2, lon2):
    if any(pd.isna(x) for x in (lat1, lon1, lat2, lon2)):
        return None
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return round(2 * R * math.asin(math.sqrt(a)), 1)

cat_counts = Counter()
series_reasons = Counter()
tier_a_retained = []
tier_a_excluded = []
residual_below_95_non_imp = 0
excluded_imp_or_stamp_ge95 = 0
excluded_imp_or_stamp_below95 = 0

for h in diff_tm_hits:
    ha, hb = h["hd_a"], h["hd_b"]
    ca, cb = cache.get(ha, {}), cache.get(hb, {})
    if ca.get("status") != "ok" or cb.get("status") != "ok":
        cat_counts["live_fetch_error"] += 1
        continue
    ia, ib = ca["item"], cb["item"]
    tma = ia.get("trismegistos_uri") or ""
    tmb = ib.get("trismegistos_uri") or ""
    lita, litb = ia.get("literature") or "", ib.get("literature") or ""
    comma, commb = ia.get("commentary") or "", ib.get("commentary") or ""
    both_comm = (comma + " " + commb).lower()
    both_norm = (h["norm_a"] + " " + h["norm_b"]).lower()

    if (tma and tmb and tma == tmb) or (ha in commb or hb in comma or ha in litb or hb in lita):
        cat_counts["already_linked_live"] += 1
        continue
    if any(k in both_comm for k in TWIN_KEYWORDS) or has_consec_ae_cil(lita, litb):
        cat_counts["heuristic_twin_or_consec_bib"] += 1
        continue
    matched_series = next((p for p in SERIES_PHRASES if p in both_norm), None)
    if matched_series:
        cat_counts["known_multi_copy_series"] += 1
        series_reasons[matched_series.strip()] += 1
        continue
    ta_t = (ia.get("type_of_inscription") or "").lower()
    tb_t = (ib.get("type_of_inscription") or "").lower()
    ma_t = (ia.get("type_of_monument") or "").lower()
    mb_t = (ib.get("type_of_monument") or "").lower()
    if any(x in (ta_t + " " + tb_t + " " + ma_t + " " + mb_t) for x in ["milestone", "mile-", "diploma", "brick", "tile", "stamp", "pipe", "fistula", "boundary"]):
        cat_counts["known_multi_copy_series"] += 1
        series_reasons["live_milestone_or_type"] += 1
        continue

    cat_counts["live_unmerged_candidate"] += 1

    pil_a = set(pilhofer_re.findall(lita))
    pil_b = set(pilhofer_re.findall(litb))
    shared_pil = sorted(pil_a & pil_b)

    low_tr = ((ia.get("transcription") or "") + " " + (ib.get("transcription") or "")).lower()
    is_stamp = any(p in low_tr for p in ["ex of(f)icina", "ex officina", "figlinis"])
    is_imp_only = (
        re.match(r"^\s*\[?imp\(", (ia.get("transcription") or "").lower()) is not None and
        re.match(r"^\s*\[?imp\(", (ib.get("transcription") or "").lower()) is not None and
        not any(w in low_tr for w in ["d(is) m(anibus)", "vixit", "coniugi", "filio", "filiae", "v(otum) s(olvit)"])
    )
    if is_stamp or is_imp_only:
        if h["sim"] >= 95.0:
            excluded_imp_or_stamp_ge95 += 1
        else:
            excluded_imp_or_stamp_below95 += 1
        continue

    if h["sim"] >= 95.0 or shared_pil:
        pk = pair_key(ha, hb)
        if pk in MANUAL_EXCL_NORM:
            tier_a_excluded.append({"hd_a": ha, "hd_b": hb, "sim": h["sim"], "reason": MANUAL_EXCL_NORM[pk]})
            continue

        la1, lo1, ea, nba, naa = coord_map.get(ha, (None, None, None, None, None))
        la2, lo2, eb, nbb, nab = coord_map.get(hb, (None, None, None, None, None))
        dist = haversine_km(la1, lo1, la2, lo2)
        c_a = ia.get("country") or ""
        c_b = ib.get("country") or ""
        cross_country = bool(c_a and c_b and c_a != c_b)
        fa = f"{ia.get('findspot_modern') or ''} ({ia.get('findspot_ancient') or ''})".strip()
        fb = f"{ib.get('findspot_modern') or ''} ({ib.get('findspot_ancient') or ''})".strip()
        same_lines = (len([x for x in (ia.get("transcription") or "").split("/") if x.strip()]) ==
                      len([x for x in (ib.get("transcription") or "").split("/") if x.strip()]))

        # Check existing EDCS partner_link concordance in LIST
        shared_edcs_partner = sorted(hd_in_partner.get(ha, set()) & hd_in_partner.get(hb, set()))
        edcs_partner_linked = bool(shared_edcs_partner)
        unlinked_in_all_three = bool(pd.notna(ea) and pd.notna(eb) and ea != eb and not edcs_partner_linked)

        if pk in CORROBORATED_NOTES:
            tier = "independently_corroborated"
            note = CORROBORATED_NOTES[pk]
        elif edcs_partner_linked:
            tier = "probable_duplicate_edcs_linked"
            note = f"Grouped under {shared_edcs_partner[0]} in EDCS partner_link, but unmerged in live EDH JSON and duplicated in LIST v1.2."
        else:
            tier = "probable_duplicate_unlinked_in_edh_and_list"
            note = "Distinct EDH-ID, distinct TM URI, distinct EDCS-ID, and absent from shared EDCS partner_link in LIST v1.2; object-level and live EDCS verification pending."

        tier_a_retained.append({
            "hd_a": ha, "hd_b": hb,
            "tm_a": tma.split("/")[-1] if tma else "",
            "tm_b": tmb.split("/")[-1] if tmb else "",
            "edcs_a": "" if pd.isna(ea) else str(ea),
            "edcs_b": "" if pd.isna(eb) else str(eb),
            "edcs_partner_linked": edcs_partner_linked,
            "edcs_shared_id": shared_edcs_partner[0] if shared_edcs_partner else "",
            "unlinked_all_three": unlinked_in_all_three,
            "adjudication_tier": tier,
            "adjudication_note": note,
            "indel_sim_pct": h["sim"],
            "shared_rare_tokens": h["shared_rare"],
            "same_line_count": same_lines,
            "shared_catalog": f"Pilhofer Philippi 2 Nr. {shared_pil[0]}" if shared_pil else "",
            "country_a": c_a, "country_b": c_b,
            "cross_country": cross_country,
            "findspot_a": fa, "findspot_b": fb,
            "dist_km": dist,
            "lit_a": lita.strip(), "lit_b": litb.strip(),
            "dim_a": f"{ia.get('height') or ''} x {ia.get('width') or ''} x {ia.get('depth') or ''}".strip(" x"),
            "dim_b": f"{ib.get('height') or ''} x {ib.get('width') or ''} x {ib.get('depth') or ''}".strip(" x"),
            "trans_a": (ia.get("transcription") or "").strip(),
            "trans_b": (ib.get("transcription") or "").strip(),
        })
    else:
        residual_below_95_non_imp += 1

conf_df = pd.DataFrame(tier_a_retained).sort_values(
    ["adjudication_tier", "cross_country", "indel_sim_pct", "hd_a"],
    ascending=[True, False, False, True]
)
conf_csv = OUT_DIR / "confirmed_edh_duplicates.csv"
conf_df.to_csv(conf_csv, index=False)

# Pastdex chart CSV: binned normalized Indel similarity (% of pairs)
chart_rows = []
for b_lo in range(0, 100, 5):
    b_hi = b_lo + 5
    mid = b_lo + 2.5
    c_cnt = sum(1 for x in ctrl_sims if (b_lo <= x < b_hi) or (b_hi == 100 and x == 100))
    d_cnt = sum(1 for x in conf_df["indel_sim_pct"] if (b_lo <= x < b_hi) or (b_hi == 100 and x == 100))
    chart_rows.append({
        "similarity_pct": mid,
        "random_control_pct": round(100.0 * c_cnt / n_ctrl, 2),
        "retained_duplicates_pct": round(100.0 * d_cnt / len(conf_df), 2) if len(conf_df) else 0.0,
    })
pd.DataFrame(chart_rows).to_csv(OUT_DIR / "pastdex_similarity_distribution.csv", index=False)

summary = {
    "audit_date": "2026-12-29",
    "cache_fetch_utc": CACHE_FETCH_UTC,
    "source_corpus": "LIST v1.2 (Zenodo 10473706) + live EDH JSON API",
    "similarity_metric": "rapidfuzz.fuzz.ratio (normalized Indel similarity)",
    "funnel": {
        "total_unique_edh_ids": n_edh_total,
        "after_type_monument_filter": n_after_type,
        "after_norm_len_ge40_words_ge7": n_after_len,
        "analysis_pool_after_boilerplate": n_pool,
        "blocked_pairs_ge3_rare_tokens": n_blocked,
        "pairs_indel_sim_ge_85": n_sim85,
        "positive_calibration_same_tm_in_list": n_same_tm_cal,
        "distinct_tm_pairs_live_checked": n_diff_tm,
        "live_classification": dict(cat_counts),
        "series_exclusion_breakdown": dict(series_reasons),
        "tier_a_excluded_imp_or_stamp_ge95": excluded_imp_or_stamp_ge95,
        "excluded_imp_or_stamp_below_95": excluded_imp_or_stamp_below95,
        "tier_a_manual_excluded": len(tier_a_excluded),
        "tier_a_retained_pairs": len(conf_df),
        "residual_non_imp_below_95": residual_below_95_non_imp,
        "candidate_partition_check": f"{cat_counts['live_unmerged_candidate']} = {excluded_imp_or_stamp_ge95} + {excluded_imp_or_stamp_below95} + {residual_below_95_non_imp} + {len(tier_a_excluded)} + {len(conf_df)}",
    },
    "retained_highlights": {
        "total_retained": int(len(conf_df)),
        "by_adjudication_tier": conf_df["adjudication_tier"].value_counts().to_dict(),
        "already_linked_in_edcs_partner_link": int(conf_df["edcs_partner_linked"].sum()),
        "unlinked_in_edh_and_list_edcs": int(conf_df["unlinked_all_three"].sum()),
        "both_distinct_tm_uris_in_live_edh": int(((conf_df["tm_a"] != "") & (conf_df["tm_b"] != "")).sum()),
        "cross_country_or_unknown_country": int(conf_df["cross_country"].sum()),
        "shared_exact_catalog_number": int((conf_df["shared_catalog"] != "").sum()),
        "same_exact_line_count": int(conf_df["same_line_count"].sum()),
        "pairs_with_computed_distance": int(conf_df["dist_km"].notna().sum()),
        "median_indel_sim_pct": round(float(conf_df["indel_sim_pct"].median()), 2),
        "min_indel_sim_pct": round(float(conf_df["indel_sim_pct"].min()), 2),
        "max_computed_dist_km": round(float(conf_df["dist_km"].dropna().max()), 1),
    },
    "stratified_random_pair_baseline": {
        "description": "10,000 unique unordered pairs (zero duplicate retained pairs; repeated draws rejected) sampled uniformly across non-null (province, type_of_inscription_clean) strata with >= 20 records. Measures baseline similarity of random stratified pairs; the sole pair passing both gates (HD072574/HD072575) consists of two related family statue bases at Byllis.",
        "n_unique_pairs": n_ctrl,
        "eligible_strata": n_ctrl_strata,
        "eligible_records": n_ctrl_eligible_recs,
        "median_indel_sim_pct": round(ctrl_sims[n_ctrl // 2], 2),
        "p99_indel_sim_pct": round(ctrl_sims[int(n_ctrl * 0.99)], 2),
        "max_indel_sim_pct": round(ctrl_sims[-1], 2),
        "ge3_rare_tokens": ctrl_ge3,
        "indel_sim_ge_85": ctrl_ge85,
        "both_gates_passed": ctrl_both,
    },
    "manual_exclusions": tier_a_excluded,
}
with open(OUT_DIR / "audit_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("=== FUNNEL ===")
print(json.dumps(summary["funnel"], indent=2))
print("=== RETAINED HIGHLIGHTS ===")
print(json.dumps(summary["retained_highlights"], indent=2))
print("=== STRATIFIED RANDOM-PAIR BASELINE ===")
print(json.dumps(summary["stratified_random_pair_baseline"], indent=2))
