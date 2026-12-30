# Digital Concordance Audit of Probable and Corroborated Unmerged Duplicate Latin Inscriptions Across EDH, EDCS, and LIST v1.2

**Audit Date:** 2026-12-29 (`live_edh_cache.json` fetched `2026-12-29T23:49:00Z`)  
**Primary Datasets:** Latin Inscriptions in Space and Time (`LIST v1.2`, Zenodo `10.5281/zenodo.10473706`, CC BY 4.0) and cached live JSON responses from the Epigraphic Database Heidelberg (`https://edh.ub.uni-heidelberg.de/edh/inschrift/{HD}/json`).  
**Reproducible Script:** `scripts/reproduce_epigraphy_audit.py` (portable relative paths)  
**Retained Catalog:** `results/confirmed_edh_duplicates.csv` (28 pairs with per-pair adjudication tiers and notes)  

## 1. Core Finding: Unreconciled Digital Concordances Across EDH, EDCS, and LIST v1.2

A deterministic audit of all **80,407** unique Epigraphic Database Heidelberg (`EDH-ID`) records in `LIST v1.2`, combined with cached live EDH JSON verification (`2026-12-29T23:49:00Z`), `partner_link` concordance parsing, and manual epigraphic screening against genuine ancient twin monuments, identifies **28 retained duplicate-inscription pairs** in the high-similarity Tier-A audit slice (`normalized Indel similarity >= 95.0%` or exact shared print catalog number).

Across all 28 retained pairs, both `EDH-ID`s remain active as separate records in the cached live EDH JSON with **zero reciprocal `HD` cross-references** in EDH `literature` or `commentary`, and **26 of 28 pairs** carry **two distinct `trismegistos_uri` values** in live EDH (the remaining 2 pairs have one record with no `trismegistos_uri`).

The central structural finding is a **systematic digital concordance gap**:
- **25 of 28 pairs** are **already grouped under a single `EDCS-ID`** inside `LIST v1.2`'s `partner_link` field (populated from the Epigraphic Database Clauss-Slaby), yet remain unmerged in cached live EDH JSON and are emitted as **two separate rows in `LIST v1.2`** (one merged with the `EDCS-ID`, one unlinked EDH-only row). For example, `EDCS-16100218` groups `HD025090`, `HD023760`, and a third milestone-classified record `HD024564` for the Avitta Bibba dedication, yet EDH and `LIST v1.2` keep `HD025090` (Lambaesis, Algeria) and `HD023760` (Avitta Bibba, Tunisia, 326.8 km away) as separate records.
- **3 of 28 pairs** carry distinct `EDH-ID`s, distinct `trismegistos_uri` values in cached live EDH, distinct `EDCS-ID`s in `LIST v1.2`, and no shared `partner_link` in `LIST v1.2`.

We stratify the 28 retained pairs conservatively by independent physical/bibliographic corroboration:
1. **Independently corroborated single-stone duplicates (4 pairs):**
   - `HD048596` (`TM 121386`) vs `HD050944` (`TM 121575`), Eleftheroupoli, Greece (`97.35%`): both live EDH records cite the exact same single catalog entry, Pilhofer *Philippi 2* (2000/2009) `Nr. 644` (also grouped in `LIST v1.2` EDCS `partner_link`).
   - `HD048593` (`TM 121383`) vs `HD050778` (`TM 121571`), Eleftheroupoli, Greece (`90.16%`): both live EDH records cite Pilhofer *Philippi 2* `Nr. 638`, with matching dimensions `(75) x 56 x 19 cm` vs `75 x 57 x 19 cm` (also grouped in `LIST v1.2` EDCS `partner_link`).
   - `HD045137` (`TM 195250`, `EDCS-30100894`) vs `HD038080` (`TM 195094`, `EDCS-28000245`), Adony / Vetus Salina, Hungary (`97.20%`): unlinked in cached EDH and `LIST v1.2`, matching 8-fragment tablet dimensions `145 x 68 x 11 cm` (note: width and height order is reversed in Lupa relative to EDH), and independently concorded to a single museum inventory number (`2000.204.1`) in Ubi Erat Lupa `9095` (which lists both HD and both EDCS IDs).
   - `HD020292` (`TM 199819`) vs `HD023741` (`TM 200304`), Henchir Douemis / Uchi Maius, Tunisia (`100.0%`, 10 shared rare tokens): published concordance `AE 1895, 32 = AE 1907, 155 = CIL VIII 26415 = ILS 6024` (Naddari & Hamrouni, p. 426; individual inscribed lintel documented by Khanoussi & Mastino, p. 161; also grouped under `EDCS-25601522` in `LIST v1.2` `partner_link`).
2. **Probable duplicates already grouped by EDCS `partner_link` in `LIST v1.2` (22 pairs):**
   - Includes three cross-country or lost-country provenance discrepancies in cached live EDH:
     - `HD028117` (Sofija / Serdica, Bulgaria, `AE 1900, 0017`) vs `HD050419` (Prosotsani, Greece, `CIL III 14206, 10`, Pilhofer 515; `100.0%` match; coordinates missing on one side so no haversine distance computed).
     - `HD025090` (Lambaesis, Algeria, `AE 1922, 0028`) vs `HD023760` (Avitta Bibba, Tunisia, `AE 1933, 0052`; `98.25%` match; computed coordinate separation **326.8 km**).
     - `HD017507` (Carthage, Tunisia, `AE 1899, 0061`) vs `HD028306` (Sainte-Monique, country `unknown`, `AE 1900, 0112`; `99.17%` match).
   - Also includes within-country spatial discrepancies such as `HD000550` (Tor Mastorta) vs `HD031645` (Roma, computed separation **27.0 km**) and `HD006758` (Mentana / Nomentum) vs `HD014763` (Visso; coordinates missing on one side).
3. **Probable duplicates unlinked in cached EDH and `LIST v1.2` (2 pairs, object-level and live EDCS verification pending):**
   - `HD013946` (`TM 247696`, `EDCS-09701461`, La Storta, Etruria / Regio VII, `AE 1968, 0177`) vs `HD014092` (`TM 264260`, `EDCS-09800047`, Tellenae, Latium / Regio I, `AE 1967, 0068`; `100.0%` match, identical line count, computed coordinate separation **41.4 km**).
   - `HD006713` (`TM 203505`, `EDCS-09400761`, `AE 1975, 0946`) vs `HD008727` (`TM 203535`, `EDCS-08900715`, `AE 1980, 0976`), Cherchell / Caesarea, Algeria (`97.20%` match).

## 2. Deterministic Pipeline, Exclusions, and Stratified Baseline

1. **Corpus Funnel (`scripts/reproduce_epigraphy_audit.py`):**
   - Unique `EDH-ID` records in `LIST v1.2`: **80,407**
   - After excluding mass-produced/formulaic inscription & monument types: **71,182**
   - After requiring normalized `clean_text_conservative` length `>= 40` characters (including single spaces) and `>= 7` words: **33,071**
   - After removing remaining diploma/stamp/milestone formulas: **33,043**
   - Candidate blocking (`>= 3` shared rare tokens of length `>= 5` with corpus frequency `2..40`): **3,655** pairs
   - Similarity gate (`rapidfuzz.fuzz.ratio`, normalized Indel similarity `>= 85.0%`): **263** pairs
     - **19** pairs already share a `trismegistos_uri` in `LIST v1.2` (positive calibration).
     - **244** pairs carry distinct (or missing) `trismegistos_uri` and were checked against cached live EDH JSON (`2026-12-29T23:49:00Z`).
2. **Automated Classification of 244 Distinct-TM Pairs:**
   - **25** pairs: HTTP/JSON fetch error on one or both records (`26` total fetch errors, including 1 pair with errors on both sides; not claimed as deleted).
   - **65** pairs: heuristic twin or consecutive-bibliography exclusions (EDH twin commentary keyword or `AE`/`CIL` catalog number difference `<= 2`, requiring adjudication if analyzed separately).
   - **4** pairs: known multi-copy ancient series (`3` Clarian Apollo oracle pairs, `1` live-tagged milestone pair).
   - **150** pairs: live, active, uncross-referenced candidates.
3. **Complete Partition of the 150 Candidates (`150 = 3 + 10 + 95 + 14 + 28`):**
   - **3** pairs at `>= 95.0%` excluded by the imperial-formula/stamp filter.
   - **10** pairs below `95.0%` excluded by the imperial-formula/stamp filter.
   - **95** non-imperial/non-stamp candidates remain in the `85.0%` to `94.99%` residual band (unadjudicated).
   - **14** of the remaining **42** Tier-A pairs were manually excluded as genuine separate ancient monuments, parallel municipal texts, apotropaic proverbs, or uncertain twin bases (fully itemized in `results/audit_summary.json`, explicitly including `HD006589`/`HD028104` at Tarracina/Fondi per Cooley & Salway, *JRS* 102, p. 291, n. 600 and EDR `EDR072493`/`EDR080036`; Bonn Matronae twin altars `BRGK 27 Nr. 147/148`; Barcino L. Licinius Secundus bases `IRC 4, 84-87`; Vespasianic Fossa Regia boundary cippi; Lepcis Magna `IRT 472/473`; Corinth/Isthmia priestess bases; Citofactenses/Perdicenses parallel wall inscriptions; North African proverb `Invide vive et vide`; and conservatively excluded `HD021037`/`HD022533` and `HD046547`/`HD019719`).
   - **28** pairs retained (`median normalized Indel similarity 99.11%`, minimum `90.16%`, `21/28` with identical line counts, `20/28` with computable coordinate distances up to `326.8 km`).
4. **Stratified Random-Pair Baseline (`N = 10,000` unique unordered pairs):**
   - Sampled uniformly across **112** non-null `(province, type_of_inscription_clean)` strata containing `>= 20` records (**22,364** eligible records; fixed seed `20261229`; zero duplicate retained pairs, with repeated draws rejected; zero `NULL` strata).
   - Median normalized Indel similarity: **38.96%** (99th percentile: **57.41%**, maximum: **100.0%**).
   - Pairs sharing `>= 3` rare tokens: **10 / 10,000 (0.10%)**; pairs with Indel similarity `>= 85%`: **5 / 10,000 (0.05%)**; pairs passing **both** gates: **1 / 10,000 (0.01%)**.
   - **Scope of baseline:** The sole pair passing both gates (`HD072574`/`HD072575`) consists of two related family statue bases erected by the same father for his two sons at Byllis. Accordingly, this baseline characterizes the similarity distribution of random stratified pairs in the corpus, rather than an unrelated-pair false-positive rate against genuine ancient multi-copy monuments (which must be separated by manual epigraphic adjudication).

## 3. Scope, Limitations, and Provenance

- **What is established:** All 28 retained pairs exist as separate active records in cached live EDH JSON (`2026-12-29T23:49:00Z`) with zero reciprocal HD references in `literature`/`commentary`, and as separate rows in `LIST v1.2`; 25 of 28 are already linked by EDCS `partner_link` in `LIST v1.2` but unreconciled in cached EDH and `LIST v1.2`, while 3 carry distinct `EDCS-ID`s and no shared `partner_link` in `LIST v1.2` (1 of which is corroborated by Ubi Erat Lupa `9095`).
- **What is NOT claimed:** We do not claim that print scholarship overlooked these republications, nor that live EDCS (`db.edcs.eu`) or live Trismegistos currently lacks reconciliations beyond what `LIST v1.2` and cached EDH JSON report, nor do we quantify downstream bias in external studies or `LIRE`. Except for the 4 independently corroborated pairs, the remaining 24 pairs are classified as **probable duplicate candidates** pending object-level verification of original editions and provenance. Because our conservative filter requires normalized length `>= 40` characters, `>= 7` words, and `>= 3` shared rare tokens, and excludes 65 heuristic-blocked pairs plus 95 unadjudicated candidates in the 85% to 95% similarity band, additional unmerged duplicates almost certainly exist outside this Tier-A audit slice.
- **Provenance & Ethics:** This audit analyzes published digital corpus metadata (`LIST v1.2`, CC BY 4.0, and public EDH JSON records) and makes no object-level ownership or excavation-date claims (`provenance: no-object` and `location: none` on Pastdex). No living people or human remains are exposed.
