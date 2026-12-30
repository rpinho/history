# Epigraphy Digital Concordance Audit (EDH / EDCS / LIST v1.2)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25773231.svg)](https://doi.org/10.5281/zenodo.25773231)

Deterministic digital concordance audit of all **80,407** unique Epigraphic Database Heidelberg (`EDH-ID`) records in `LIST v1.2` (`10.5281/zenodo.10473706`) against cached live EDH JSON (`2026-12-29T23:49:00Z`).

## Headline Result

- **28 retained high-similarity unmerged duplicate pairs** in live EDH JSON (`median normalized Indel similarity 99.11%`, zero reciprocal `HD` cross-references in `literature` or `commentary`, **26/28** with two distinct `trismegistos_uri` values in cached live EDH).
- **25 of 28 pairs** are **already grouped under a single `EDCS-ID`** in `LIST v1.2`'s `partner_link` field, yet remain unmerged in cached live EDH JSON and duplicated as two separate rows in `LIST v1.2`.
- **4 pairs are independently corroborated** as single physical stones via shared print catalog numbers (Pilhofer *Philippi 2* `Nr. 644` and `Nr. 638`), museum inventory concordance (Ubi Erat Lupa `9095`, inv. `2000.204.1`), or published concordance (`AE 1895, 32 = AE 1907, 155 = CIL VIII 26415 = ILS 6024`, Naddari & Hamrouni p. 426; Khanoussi & Mastino p. 161).
- **3 pairs exhibit cross-country or lost-country provenance discrepancies** in cached live EDH (Bulgaria vs Greece `HD028117`/`HD050419`; Algeria vs Tunisia `HD025090`/`HD023760`, 326.8 km; Carthage vs `unknown` `HD017507`/`HD028306`).
- **14 genuine ancient twin monuments / parallel series** were manually excluded (including Tarracina/Fondi `HD006589`/`HD028104` per Cooley & Salway *JRS* 102 p. 291 n. 600 and EDR).
- **Dual cross-lab blind referee verdicts:** Claude Opus 4.6 (`VERDICT: ACCEPT`) and GPT-6.3 Astra (`VERDICT: ACCEPT`).

## Reproduce

1. Download `LIST_v1-2.parquet` from Zenodo (`https://zenodo.org/records/10473706`) into `raw_sources/LIST_v1-2.parquet`.
2. Run:

```bash
python3 scripts/reproduce_epigraphy_audit.py
```

## Files

- `scripts/reproduce_epigraphy_audit.py`: single deterministic script regenerating all counts, CSVs, and JSON summary.
- `results/EPIGRAPHY_AUDIT_REPORT.md`: full technical report, funnel partition (`150 = 3 + 10 + 95 + 14 + 28`), stratified random-pair baseline, and scope/caveats.
- `results/confirmed_edh_duplicates.csv`: all 28 retained pairs with per-pair adjudication tiers, `partner_link` status, coordinates, and notes.
- `results/audit_summary.json`: machine-readable summary and itemized list of all 14 manual exclusions.
- `results/pastdex_similarity_distribution.csv`: binned normalized Indel similarity distribution (10,000 stratified random pairs vs 28 retained duplicates).
- `raw_sources/live_edh_cache.json`: cached live EDH JSON responses fetched `2026-12-29T23:49:00Z`.
- `results/referee_claude_v3.txt` and `results/referee_codex_v3.txt`: full independent blind referee reports.

## Citation & License

Pinho, Ricardo (2026). *Digital Concordance Audit of Probable and Corroborated Unmerged Duplicate Latin Inscriptions Across EDH, EDCS, and LIST v1.2*. Zenodo. https://doi.org/10.5281/zenodo.25773231. Licensed under CC BY 4.0.
