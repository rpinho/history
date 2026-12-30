# Astronomical & Chronological Audit of the Big Three Medieval East Slavic Chronicles (PSRL Vols. 1-3, 1064-1430 CE)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25773816.svg)](https://doi.org/10.5281/zenodo.25773816)

An open, reproducible primary-text concordance and modern ephemeris recalculation of **38 solar eclipse**, **10 lunar eclipse**, and **3 multi-day sky-darkening / wildfire-smoke** records across the Laurentian Codex proper (PSRL Vol. 1, 852-1305 CE), the Hypatian Codex (PSRL Vol. 2, 852-1292 CE), and the Novgorod First Chronicle (PSRL Vol. 3 / Nasonov 1950, Elder Synod and Younger Commission recensions, 1016-1446 CE), alongside a structured errata audit of Michell & Forbes (1914).

![Audit summary](figures/rus_chronicles_eclipse_audit.png)

## Key Findings

- **37 of 38 solar eclipse records (23 unique eclipses, 31 unique city x eclipse pairs)** are compatible with solar eclipses locally visible at the chronicler's city under **JPL DE422 + HMNAO 2021 Delta T** across an 11-point `[-3s, +3s]` uncertainty grid and `+-100 km` spatial sensitivity (`23/23` unique visible eclipses matched on exact Julian date in NASA 5MCSE). One record (`S16`, Hypatian AM 6670 [1162] Aug 17 Thu) remains unresolved.
- **Qualitative Old East Slavic severity wording tracks local eclipse magnitude**, with city-level Spearman `rho = 0.5376` (`p = 0.00182`, ignoring within-event dependence), Mann-Whitney Tier 3 vs Tier 1+2 `U = 113.0` (`p = 0.00370`), unrestricted event-clustered permutation `p = 0.0207`, and multiplicity-stratified permutation `p = 0.1354` (suggestive and sensitive to reporting multiplicity and coding rules).
- **Three textual/translation discrepancies in Michell & Forbes (1914) vs. Nasonov (1950)** (previously noted in Russian by Vyssotsky 1949): `S12` (1131 "March 20" vs. `марта въ 30`), `S26` (1270 "Wednesday morning" vs. `средѣ утра` = mid-morning, Sunday in Younger MS), and `L09` (1360 "dark covering" omitting `кровию` = "with blood"), separated cleanly from 4 mechanical `AM - 5508` calendar-style year shifts and 3 inherited primary-manuscript date slips.
- **Exact Danjon (`1.01 * pi_moon`) lunar `U3` contact geometry** confirms an observational tension in `L03` (Novgorod AM 6657 -> 1150 Mar 15): the Moon set below the horizon (`-2.16 deg [-2.25, -2.06]`) before totality ended, contradicting the reported recovery during matins.
- **Dual cross-lab blind refereeing:** Independently audited and accepted (`VERDICT: ACCEPT`) by both GPT-6.3 Astra (`referee/astra_v5_final_verdict.txt`) and Claude Opus (`referee/opus_v5_accept.txt`).

## Reproducibility

```bash
./fetch_data.sh
python3 -m venv .venv && .venv/bin/pip install skyfield numpy scipy pandas matplotlib beautifulsoup4 requests
.venv/bin/python scripts/build_master_audit.py
.venv/bin/python scripts/verify_ephemeris.py
.venv/bin/python scripts/make_figures.py
```

Full methodology, exclusion table, competing identifications, and bibliography are in [REPORT.md](REPORT.md).
