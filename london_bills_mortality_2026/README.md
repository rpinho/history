# When did London's killers lose their grip? A pre-registered timing test on the Bills of Mortality, 1647–1845

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25129011.svg)](https://doi.org/10.5281/zenodo.25129011)

Status: **candidate result, failed-validation (controls C1 and C4 failed; see Controls).** One blind AI referee round: ACCEPT_WITH_EDITS, nothing fatal; the edits are applied here. Timing only: nothing here shows that any intervention caused a decline.

![Timeline](figures/timeline.svg)

## Question

The weekly London Bills of Mortality count burials by cause for two centuries. For each major cause I asked: when did its sustained decline start, and was that before, at, or after the medical fix usually credited for it? I also asked which apparent declines are recording changes (renamed or merged labels) rather than real ones.

The headline causes are already well studied, so this is a re-test, not a discovery: one method, frozen in advance, applied to every cause the same way. See [PRIOR_ART.md](PRIOR_ART.md).

## Data

Smith, Davenport & Newton (2020), *London weekly bills of mortality, 1644–1849*, UK Data Service SN 854104, [doi:10.5255/UKDA-SN-854104](https://doi.org/10.5255/UKDA-SN-854104), CC BY-NC-SA. It holds 9,950 transcribed weekly bills; the cause file has 329,666 weekly counts under 338 standardised labels.

`src/fetch_data.sh` downloads it (public, no login) and checks the MD5. The raw data is not in this repo. Bill years run from mid-December to mid-December. A year is used if at least 40 weeks have cause data, which leaves 180 bill years: 1647, 1654–55, 1660, 1665–1833, 1835 and 1840–45.

Three things about the source matter for reading the results:
- From 1832 a cause called **"Unknown"** appears. It is 1.5–3.4% of non-plague burials in 1832–35 but **29–42% in 1840–45**. That shrinks every other cause's share at the end of the series.
- The cause list was reorganised in 1819–20 and again in 1832.
- 14 pairs of weekly bills in SN 854104 have identical cause lists: 4 share a begin date (the same bill under two week IDs), and 10 have different dates (likely copy errors). The effect on annual shares is negligible. They are listed in `results/posthoc_r1.json`.

## Method (frozen before analysis)

[FREEZE.txt](FREEZE.txt) was committed before any trend was computed (commit `c5956e2`). Every later change is in [DEVIATIONS.md](DEVIATIONS.md). The git timestamps are local and self-asserted; the first external timestamp is this release.

- **Cause groups:** exact labels in [freeze/groups.json](freeze/groups.json).
- **Measure:** the log of a cause's share of non-plague burials.
- **Change points:** a continuous piecewise-linear trend with 0–3 knots, at least 15 years apart, chosen by BIC.
- **Decline onset:** the first knot after which the trend only falls, its first falling segment drops at least a third per century, and the share ends at least a third lower. The per-century condition was added before any real fit, after a synthetic test showed the frozen rule dated flat series to their start (DEVIATIONS D1). No verdict changes under the frozen rule; descriptive onsets that do change are listed below.
- **Uncertainty:** moving-block bootstrap of residuals around the selected fit (8-year blocks, 1,000 replicates). This bootstrap is conditional on the selected model, so it understates uncertainty about how many knots there are.
- **Verdicts:** BEFORE, AT or AFTER the credited date, by whether the 90% interval lies before it, contains it, or lies after it. Causes with a median below 20 deaths a year get no verdict.
- **Sensitivity runs:** S1 knots 10 years apart; S2 plague kept in the denominator; S3 a 25% instead of a 33% fall; S4 only 1670–1829. Added post hoc after the referee's report: **S5, "Unknown" removed from the denominator**.

## Results

| Cause | Decline onset (90% interval) | Credited fix | Verdict | Sensitivity runs |
|---|---|---|---|---|
| **Smallpox** | **1796** (1789–1801) | inoculation 1721; Suttonian 1763; vaccination 1798 | AFTER 1721, AFTER 1763, **AT 1798** | 1791–1796 in S1–S4; 1792 (1785–1798) in S5. Fragile to model choice: see below |
| **Fevers** | **1790** (1699–1795) | London fever hospital 1802 | **BEFORE** | BEFORE in every run (1787 in S5) |
| Dropsy | 1830 (1827–1833) | digitalis 1785 | no decline before the 1830s | NONE in S4 and S5 |
| Childbed | 1834 (1829–1835) | lying-in hospitals 1739–1752 | no decline before the 1830s | NONE in S4 and S5 |
| Ague | none | cinchona 1672 | too few deaths (median 5/yr) | — |
| Scurvy | 1784 (1772–1803) | Lind 1753 | too few deaths (median 4/yr) | — |
| Convulsions | 1777 (1764–1789) | none in range | — | 1776–1778 in S1–S4, but **NONE in S5** |
| All infant causes | 1717 (1713–1721) | none in range | — | 1775 in S4, 1780 in S5 |
| Consumption | 1828 (1790–1830) | none in range | — | 1791 in S3, NONE in S4, 1809 in S5 |
| Flux / griping in the guts | 1814 (1673–1817) | none in range | — | near the 1819 relabelling |
| Measles | no sustained decline | none in range | — | — |
| Whooping cough | 1821 (1814–1827) | none in range | — | at the 1819 relabelling |
| Rickets | falling from the start | none in range | — | — |

Decade shares of non-plague burials, for scale:

| | 1760s | 1770s | 1780s | 1790s | 1800s | 1810s | 1820s | 1840s* |
|---|---|---|---|---|---|---|---|---|
| Smallpox | 10.6% | 10.2% | 8.7% | 9.2% | 7.2% | 4.3% | 3.4% | 1.0% |
| Fevers | 14.7% | 12.3% | 12.6% | 10.1% | 9.4% | 5.6% | 4.8% | 2.4% |
| Convulsions | 26.0% | 26.5% | 23.7% | 21.9% | 19.5% | 17.6% | 13.4% | 7.1% |

\* The 1840s shares are deflated by the "Unknown" label (about a third of burials).

What I read from this:

1. **Smallpox.** The steep fall in smallpox's share begins in the 1790s. That is compatible with vaccination (1798; widespread in London from 1799–1800), and neither inoculation date starts a fall of that steepness. It does not show that nothing moved before vaccination:
   - The point onset, 1796, is the biggest smallpox year in the whole series (18.5% of burials, against 3.0% in 1797), and it falls before vaccination reached London.
   - BIC prefers one knot over two by only 1.2 units. Forcing two or three knots gives onsets of 1787 and 1790. Dropping 1796 alone gives 1779, which would be BEFORE.
   - The decade shares ease from 10.6% (1760s) to 8.7–9.2% (1780s–90s). Krylova & Earn (2020) describe this as a gradual decline from about 1770, and Davenport, Schwarz & Boulton (2011) find adult smallpox fell from the 1770s. This method cannot detect an easing that slow: in the referee's synthetic test of a 1765 easing followed by a steep fall from 1800, it dated the onset to 1790 or later in 58% of replicates.

   So "AT 1798" means the steep fall lines up with vaccination, and nothing more.
2. **Fevers** fell before London's fever hospital (1802) in every run. The fitted share falls slowly from 1686 (about −0.3% a year), then steeply from 1790. The frozen onset rule dates it to 1686. A single hospital with a few hundred beds could hardly move a citywide share, so a BEFORE verdict was likely from the start.
3. **Dropsy and childbed** do not decline before the 1830s. Their only drops (1830, 1834) come where the cause list changed (1832) and "Unknown" began swelling the denominator. Removing "Unknown" (S5) or stopping in 1829 (S4) leaves no decline at all.
   - Childbed's fit has a knot at 1743, inside the lying-in window. Its share fell slowly before then (−0.8%/yr) and drifted up after (+0.3%/yr).
   - A share of all burials is not maternal mortality; that needs births as the denominator.
   - Lying-in hospitals' own maternal mortality was often higher than home births (Loudon 1992), so the credited fix is itself doubtful.
4. **Convulsions**, the largest infant label, start falling around 1777 under the main run, but S5 removes that decline. I don't count it as robust. The broader infant group moves between 1717 and 1780 depending on the run.
5. **Pre-registered predictions: 3 of 9 right** (smallpox; fevers; ague and scurvy too small). Prediction 9 (the credited fixes mostly come after the decline started, the McKeown pattern) fails as scored, because smallpox is AT and dropsy and childbed were mechanically AFTER.

   Read with the post-hoc checks: of the fixes the Bills have enough deaths to test, only vaccination lines up with a decline. Fevers fell before their fix. Dropsy and childbed did not fall before the 1830s.

Onsets under the frozen rule before D1 (descriptive; no verdict changes): smallpox 1796, fever 1686, dropsy 1830, childbed 1834, convulsions 1705, consumption 1791, infant group 1717. See `results/posthoc_r1.json`.

## Controls: two failed, one not run

By FREEZE.txt, a failed control means the results are reported as failed-validation. They are.

| Control | Result |
|---|---|
| C1: the plague series must turn in 1664–1668 | **FAIL.** The weekly cause data has only 4 usable years before 1665, so the fit starts the plague decline in 1647. |
| C2: 1665 must be the biggest all-cause anomaly in 1647–1845 | **PASS.** Robust z 27.3; the next largest is 2.4 (1800). An easy test. |
| C3: 1625 plague from annual Graunt/Marshall tables | **NOT RUN.** No public-domain transcription of the annual table was found within budget (DEVIATIONS D4). Graunt's text gives 54,265 burials in 1625, 4.4 times 1624. |
| C4: each relabelling (Flox and Smallpox 1701, Chrisoms 1727, Griping in the Guts 1747, Aged 1819) must give a knot within ±3 years | **FAIL (0/4).** The method sees each one, but as a pair of knots exactly the minimum separation apart that brackets the change. Post hoc, the pairs' midpoints are 1701.5, 1725.5, 1746.5 and 1820.5. |
| C5: the merged groups must not show a decline at those dates | **PASS (4/4).** Three of the four merged groups show no onset at all, so this is weak. |
| C6: UKDS vs the independent Death by Numbers (chnm/bom) transcription, 1701–1752 | **PASS.** 99.9% of 801 cause cells are identical across 201 date-matched weeks. The single disagreement is smallpox in one 1704 week (DEVIATIONS D8 corrects an earlier 98.9%). |

C4 means an abrupt change is dated as a ramp that starts up to about 7–8 years early. Onset dates are only good to about that precision, and any verdict within that distance of its reference year is resolution-limited. That applies to smallpox against 1798. It also means onsets in the decade before a recording change are suspect: flux (1814), whooping cough (1821), consumption (1828), dropsy (1830) and childbed (1834).

## Limits

- Causes were named by lay "searchers", not doctors. Shares are compositional: one cause shrinking makes others grow.
- The Bills count Anglican burials in a fixed set of parishes, and miss more of the city after 1750. Parish returns lapse from 1819, and the 1830s–40s have missing weeks and the "Unknown" label.
- The all-age Bills can't separate child from adult smallpox, which is where the inoculation debate lives (PRIOR_ART.md).
- Grouping choices are frozen and include some inconsistencies the referee found: "Water in the chest" (1798–1819) is left out of dropsy while its successor "Dropsy of the Chest" is in; "Scarlet Fever" and "Asthma" are left out. The referee's tests found none of these flips a headline verdict.
- Per-head rates for 1664–1800 are in `results/per_head_1664_1800.csv`. They are descriptive only, using rough population anchors.

## Reproduce

```bash
src/fetch_data.sh                              # downloads SN 854104 and the pinned chnm file, checks hashes
python3 -m venv .venv && .venv/bin/pip install numpy pandas
.venv/bin/python src/build_series.py
src/run_all.sh                                 # main + S1–S4, ~1–2 h on 4 cores
.venv/bin/python src/run_main.py S5 200        # post-hoc: "Unknown" out of the denominator
.venv/bin/python src/controls_other.py         # C2, C3 note, C6
.venv/bin/python src/posthoc.py && .venv/bin/python src/posthoc_r1.py
.venv/bin/python src/make_figure.py
```

`src/test_changepoint.py` checks the method on synthetic data (a known 1790 onset is recovered as 1789). The referee's report is in `referee/round1.md`.

## Licence and credit

- **Text:** CC-BY-4.0 (`LICENSE`).
- **Code:** MIT (`src/LICENSE`).
- **Derived data in `results/`:** CC BY-NC-SA 4.0 (`results/LICENSE-DATA`), as the source data's licence requires.

The transcription is the work of Richard Smith, Romola Davenport and Gill Newton (CAMPOP, Wellcome Trust grant 103322/Z/13/Z). The cross-check uses RRCHNM's Death by Numbers transcription (github.com/chnm/bom), pinned to a commit; it is not redistributed here.

Ricardo Pinho (ORCID 0009-0006-2744-2599) directed this work. AI agents (Claude) did the analysis and writing. A blind AI referee reproduced the numbers independently; no human historian has reviewed it.

Cite: Pinho, R. (2026). *When did London's killers lose their grip? A pre-registered timing test on the Bills of Mortality, 1647–1845* (v1.0). Zenodo. https://doi.org/10.5281/zenodo.25129011
