# DEVIATIONS from FREEZE.txt

## D1 (2026-12-12, before any real cause series was fitted) — onset rule
Found on synthetic data (`src/test_changepoint.py`: flat until 1790, then -2%/yr). The frozen rule
"every fitted segment slope after tau is negative" accepts a flat pre-decline segment whose fitted
slope is -0.0001/yr, so the onset lands at the series start (1647) instead of 1789.
Fix: the segment that starts at tau must itself fall at least as fast as log(1.5) per century
(slope <= -log(1.5)/100 ≈ -0.405%/yr); all later segments must still be negative, and the
end-drop condition (b) is unchanged. Under S3 the same rule uses log(1.25).
On the synthetic test this returns 1789 (truth 1790) and NONE for a no-decline series.

## D2 (2026-12-12, implementation detail, not a change) — BIC parameter count
FREEZE says "choose k by BIC" without a parameter count. Used 2 + 2k (level, slope, and for each knot
its position and slope change), the standard count for segmented regression with estimated knots.

## D3 (2026-12-12) — bootstrap replicates for sensitivity runs
FREEZE fixes 1000 replicates for the main analysis; it does not say how many for S1–S4. Used 200
for S1–S4 to bound compute on a shared machine. Main results keep 1000.

## D4 (2026-12-12) — C3 (1625 plague, annual series) not run as frozen
The frozen C3 needs an annual 1604–1660 total-burials series from Graunt/Marshall. The only public-domain
transcription I found within budget (Hull's 1899 edition of Graunt on Wikisource) prints scattered
totals in its text (1603: 38,244; 1622: ~8,000; 1623: ~11,000; 1624: 12,210; 1625: 54,265; 1636 Apr–Dec: 23,359),
not the fold-out annual table. A 21-year running-median z cannot be computed from six points.
Reported instead, descriptively: 1625 burials were 4.4× 1624, with 68% attributed to plague
(Graunt ch. IV; Graunt himself argues plague was under-reported that year). C3 is marked NOT RUN, not PASS.

## D5 (2026-12-12) — C6 matched on dated weeks only
602 of the 902 chnm Laxton rows (695 of all rows) have no start date. Matching by (year, week number)
misaligned 41 of 207 dated weeks with the UKDS numbering, so undated rows were not matched.
C6 is computed on the 201 uniquely date-matched weeks (801 cause cells). chnm "Flox and Small-Pox"
is compared to the UKDS smallpox group (Smallpox + Flox and Smallpox) and chnm "Convulsion" to UKDS "Convulsions".

## D6 (2026-12-12, reporting) — output file names
FREEZE named `results/onsets.csv` and `results/controls.json`. The files are `results/<run>/onsets.csv`
(run = main, S1–S5) and `results/<run>/controls_fit.json` plus `results/controls_other.json`. Same content.

## D7 (2026-12-12, disclosed after referee round 1) — how "survives re-fitting" was coded
The artefact rule says an onset near a recording change counts only if it "survives re-fitting with the 5 years
either side dropped". That was coded as: the refit returns any onset at all (not NONE). Under that coding the
refits move dropsy to 1822 and childbed to 1824, themselves near the 1819–20 relabelling. The README now treats
both as artefact-driven.

## D8 (2026-12-12, after referee round 1) — post-hoc checks added, none used for verdicts
- S5: the same analysis with the label "Unknown" removed from the denominator. "Unknown" first appears in 1832
  and is 29–42% of non-plague burials in 1840–45, which shrinks every other cause's share at the series end.
- `src/posthoc_r1.py`: onsets under the frozen (pre-D1) rule, smallpox fragility (forced k, dropping 1796),
  1770s decade shares, and duplicated weekly bills in SN 854104.
- C6 fixed: duplicated weekIDs with the same begin date had been summed. Corrected agreement is 99.9%.

## Timestamps
The FREEZE commit time is a local git timestamp, so it is self-asserted. The analysis code was committed
91 seconds after FREEZE; D1 says it was tested only on synthetic data before the real fits, and nothing in
git can prove that. The first external timestamp is the public release (GitHub push and Zenodo DOI).
