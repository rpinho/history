# Referee report: "When did London's killers lose their grip? A pre-registered timing test on the Bills of Mortality, 1647–1845"

Referee: blind, independent. Audit date: 2026-12-12.

All of my scripts and outputs are in `_referee_audit/` (`scripts/`, `out/`). I re-downloaded the raw data myself. The UKDS SN 854104 zip MD5 is `05642784815756ffc9800fef5edb7e71` and the chnm Laxton file SHA-256 is `0842dc57…aa`; both match the frozen values. I re-implemented the series construction, the change-point fit, the onset rule, the block bootstrap and C6 from FREEZE.txt and groups.json, without reusing the authors' code.

---

## 1. Executive assessment

**What holds up**

- **The numbers reproduce exactly.** My independently built annual series matches `results/annual_series.csv` in all 180 bill years and all 24 columns, with zero differences. My own change-point code gives the same k, knots and point onsets for every group I fitted (14 of 15). My own bootstrap (200 replicates, different seed) gives the same intervals as the authors' 1000-replicate run:
  - smallpox 1790–1801 (theirs 1789–1801)
  - fever 1699.5–1795 (theirs 1699–1795)
  - dropsy 1827–1833
  - childbed 1829–1835
  - convulsions 1760–1792 (theirs 1764–1789)
- **Smallpox: the share's steep decline starts in the 1790s, and AT 1798 is the correct verdict under the frozen rule.** The result survives the four sensitivity runs, 3-year binning (1794–1796), and 169 of 180 leave-one-year-out refits.
- **Fevers: BEFORE 1802 is robust.** It holds in every run, in every leave-one-out refit (onset 1788–1790), under an alternative BIC penalty, and with "Unknown" removed from the denominator (1787).
- **Dropsy and childbed have no sustained decline before the 1830s.** This is confirmed, and even strengthened: see the "Unknown" finding below.
- **The failed controls are disclosed.** C1 and C4 are reported as failures and C3 as not run, rather than being hidden.

**What fails or is overstated**

1. **An undisclosed denominator break drives every 1828–1834 "onset".** A label "Unknown" appears from 1832 and is 29–42% of non-plague burials in 1840–45. That alone lowers every cause's log share at the series end by about 0.4, which is about log(1.5): the size of the frozen end-drop condition (b). The README blames the "1832 relabelling" and the "many missing weeks" but never mentions this label. With Unknown removed from the denominator:
   - dropsy and childbed become NONE
   - consumption moves from 1828 to 1809
   - the infant group moves from 1717 to 1780
   - **convulsions becomes NONE**, although the README calls the convulsions onset (1777) "robust: Yes".
2. **The smallpox "AT vaccination" reading is weaker than the README implies.**
   - The point onset (1796) falls in the largest epidemic year in the whole series (18.5% share, against 3.0% in 1797) and before London vaccination began (1799).
   - BIC prefers k=1 over k=2 by only 1.2 units. Forcing k=2 or k=3 gives onsets of 1787 and 1790.
   - Dropping 1796 alone gives onset 1779 (90% CI 1768–1790), which would be **BEFORE** vaccination.
   - The residual bootstrap is generated from the k=1 fit, so it cannot show this model-selection uncertainty: 192 of 200 of my replicates re-select k=1.
   - My synthetic test shows the method cannot tell "decline begins with vaccination" from "a real −0.6%/yr easing from 1765 followed by a steep fall from 1800". The second case is dated to the 1790s in most replicates (median 1793). Yet the second case is the published view (Krylova & Earn 2020: share "declined gradually" from about 1770).
   - The README's "both the timing and the size of the fall agree with the published view", and its statement that 1760s inoculation does not start a decline "of this size", say more than this design can show.
3. **D1 is verdict-neutral, but it changes descriptive onsets the README reports as findings.** Under the frozen (pre-D1) rule the onsets are fever 1686, convulsions 1705 and consumption 1791 (theirs: 1790, 1777, 1828). No verdict changes. The README should still show both.
4. **The childbed reading misses its own knot.** Childbed's main-run knot is **1743, inside the 1739–1752 lying-in window**. Before it the share fell (−0.8%/yr); after it the share rose slightly (+0.3%/yr). "No decline anywhere near the lying-in hospitals" is true only in a narrow sense: the share fell before the hospitals and stopped falling when they opened. A share of all burials is also not a measure of maternal mortality, which needs births as the denominator.
5. **The FREEZE requires failed controls to label the results "failed-validation"; the README does not.** C1 and C4 failed, so by FREEZE.txt the results must be reported as failed-validation. The README's headline table and "What I read from this" do not carry that label.
6. **Smaller issues:**
   - C6 is mis-computed, though conservatively. True agreement is 99.9%, not 98.9%.
   - UKDS contains 14 duplicated weekly bills, which nobody has noted.
   - Several prior-art paraphrases are inaccurate, and important Bills-of-Mortality prior art is missing (Landers 1987; Landers & Mouzas 1988; Davenport 2020).

Overall: a careful, honest and reproducible package. The headline verdicts (smallpox AT, fever BEFORE, no dropsy or childbed decline before the 1830s) survive my checks. Its interpretive prose is more confident than a hinge-fit on noisy all-age shares can justify, and one material confounder (the "Unknown" denominator) is undisclosed and overturns a claim the README marks as robust. None of this is fatal to the main claims, but the edits below are mandatory before release.

---

## 2. Detailed audit

### (a) Pre-registration and deviations

- **Order of commits.** `git log` shows FREEZE `c5956e2` (08:22:58) → D1–D3 plus code `169924f` (08:24:29) → analysis and results `3841663` (10:15:39). FREEZE.txt and groups.json were committed before any results file. No results, figure or series file appears before the third commit.
- **What git can and cannot show.** The second commit, 91 seconds after FREEZE, contains about 180 lines of working code, plus a DEVIATIONS entry describing a synthetic-test outcome. So the code was written before the freeze commit. That is legitimate, but it means "D1 was made before any real-data fit" rests entirely on the author's statement. Git timestamps are self-asserted. There is no external timestamp (OSF, a pushed tag, Zenodo), and the repo was cloned from a local directory with no remote history. The pre-registration is plausible but **not independently verifiable**. This should be stated.
- **Could D1 have been tuned to the outcome?** I implemented both rules. The frozen rule gives:

  | Group | Frozen rule | D1 rule |
  |---|---|---|
  | smallpox | 1796 | 1796 |
  | fever | 1686 | 1790 |
  | dropsy | 1830 | 1830 |
  | childbed | 1834 | 1834 |
  | convulsions | 1705 | 1777 |
  | consumption | 1791 | 1828 |
  | infant | 1717 | 1717 |

  **No verdict changes.** D1 actually moves fever *closer* to 1802, so it works against P2, not for it. The motivating defect is real: my own synthetic check confirms a flat series lands at the series start under the frozen rule. I see no evidence of outcome-tuning. D1 is still a substantive redefinition of "decline" (at least 0.405%/yr in the first segment). The README should report the frozen-rule onsets alongside the D1 onsets, because the narrative ("convulsions start falling around 1777", "fevers already falling by 1790") depends on D1.
- **D2.** The 2 + 2k parameter count is a defensible convention, but it is consequential for smallpox; see (c) and (d).
- **D3.** Using 200 replicates for S1–S4 is fine and disclosed.
- **D4.** C3 not run: honest. Note that FREEZE promised a hand-transcribed `data/derived/graunt_annual.csv`, which was never made.
- **D5.** Honest about why C6 matching was restricted. See (e) for a residual bug.
- **Post-hoc items.** `posthoc.py` and `posthoc.json` are clearly marked "POST-HOC, not pre-registered". The README labels the C4 knot midpoints "post hoc". The decade-share table and the C4 "consequence" paragraph are also post-hoc interpretation but are not labelled as such. Minor.
- **Prediction scoring.** "3 of 9 right" is fair.

### (b) Re-derived annual series

Written from FREEZE and groups.json alone (`scripts/my_series.py`):

- bill year = second year of `yeartext`, with century rollover
- usable year = at least 40 weeks with `codmissing == 0`
- nonplague = all cause counts minus the plague group

**Result: identical** for all 180 years and 24 columns, including the single-label columns. Every label in groups.json exists in cods.txt.

Further checks:
- The year list (1647, 1654–55, 1660, 1665–1833, 1835, 1840–45) matches the README.
- The README's corpus figures (9,950 bills; 329,666 cause rows; 338 labels) match the data.

Data issues the authors did not report:
- **14 pairs of weekly bills are duplicated in UKDS**: identical full cause vectors and identical begin dates under two weekIDs (e.g. 1703/06 = 1703/11, 1797/16 = 1797/26, 1807/01 = 1808/01). The effect on shares is negligible, but it should be noted and de-duplicated.
- 123 included weeks are flagged `codproblem = "part missing"`.

### (c) Change-point method

- **Independent fit.** Profile RSS over a residualised hinge basis, then explicit lstsq for the selected model. Same knots and onsets for smallpox, fever, dropsy, childbed, convulsions, infant, consumption, flux, whooping cough, measles, rickets, scurvy, ague and aged.
- **BIC count.** 2 + 2k is reasonable. Two caveats:
  - (i) BIC assumes independent errors. Smallpox residuals have a strong 2–3-year epidemic structure.
  - (ii) For smallpox, BIC prefers k=1 (−221.73) over k=2 (−220.50) by only 1.23. With one parameter per knot, BIC selects k=3 (knots 1657/1790/1835, onset 1790, 90% CI 1778–1802). That is still AT, but only just.
- **Bootstrap.** The implementation is correct: residual blocks of 8, uniform starts over 0..n−8, concatenated and truncated, k re-selected by BIC in each replicate, percentile interval among non-NONE replicates.
  - It is a *conditional* bootstrap: replicates are simulated from the selected fit, so they inherit its structure. For smallpox, 192 of 200 replicates re-select k=1, although k=2 is almost as good on the real data.
  - Bootstrapping around the k=2 fit instead gives onset 1787, 90% CI 1777–1798.05. The intervals therefore understate model-selection uncertainty.
  - Blocks also run across the data gaps (1648–53, 1656–59, 1661–64, 1834, 1836–39). This is minor.
- **Resolution.** A continuous hinge model cannot represent a step. C4 and S1 show any abrupt change becomes a ramp exactly `minsep` wide, centred on the change. My synthetic tests with smallpox-like noise:
  - a true kink at 1800 → median onset 1801
  - a step at 1801 → median 1795 (dated about 6 years early)
  - an easing from 1765 plus a kink at 1800 → median 1793, 5–95% range 1752–1799. In 58% of replicates the method dates the decline to 1790 or later and misses the 1765 start.

### (d) Headline claims

- **Smallpox 1796 (1789–1801), "AT vaccination", AFTER 1721 and 1763.** Reproduced, and correct under the frozen rule.
  - It is robust to S1–S4 (1791–1796), to removing 1796–1800 together (1797), to 3-year bins (1794–1796) and to excluding Unknown (1792). In leave-one-out, 169 of 180 refits give 1796 and all but two give 1793–1798.
  - **It is fragile to model choice and to single influential years:**
    - drop 1796 → k=2, onset 1779, CI 1768–1790 (BEFORE 1798)
    - drop 1844 → 1787
    - force k=2 → 1787
    - log counts to 1829 → onset 1769 (CI 1756–1778), although counts are confounded by declining Bills coverage
  - The k=1 model says the share *rose* at 0.6%/yr from 1647 to 1796. That contradicts the data's own decade shares: 10.6% (1760s), 10.2% (1770s, omitted from the README table), 8.7% (1780s), 9.2% (1790s).
  - The "AT" is real in the sense that the steep fall begins c.1795–1800. Still, the point estimate precedes vaccination in London, and the design cannot exclude a smaller pre-vaccination decline from the 1770s (cf. Krylova & Earn; Davenport et al.).
  - It is not an artefact of the denominator (S2: 1794; Unknown removed: 1792). The C4 ramp bias argues that a vaccination-era step would be dated a few years early, which is consistent with "AT".
  - Verdict: **supported, but the README must present it as compatible with vaccination, not as evidence that nothing moved before it.**
- **Fevers 1790, BEFORE 1802.** Robust (see above). The README's reading of the wide interval ("some replicates find an earlier, slower start in the 1680s–1690s") is honest. But the fitted trend has been *falling* since 1686 (−0.27%/yr), and the frozen rule dates the onset to 1686. "Already falling by 1790" understates this.
  - The comparison is also weak by design. The House of Recovery treated a few hundred patients a year, which could not plausibly move a citywide burial share. The paper should say BEFORE is nearly guaranteed for any small institution.
  - "Fever" also mixes typhus, relapsing and other fevers, and the group's label set changes in 1819.
- **Dropsy and childbed: declines only at the 1832 relabelling.** Supported, and the README's reading ("AFTER is mechanical") is honest.
  - The frozen artefact rule was applied permissively: "survives re-fitting" was coded as *any* non-NONE refit onset, even though the refits move to 1822 and 1824, near the 1819–20 relabelling.
  - The real driver is the "Unknown" denominator (see Executive assessment, item 1). With Unknown excluded, both become NONE over the full span.
  - Childbed's knot at 1743, inside the lying-in window (a pre-hospital decline that then stops), should be reported.
  - Dropsy's S4 knot at 1784 marks the end of a rise (+0.27 → −0.08%/yr), i.e. a levelling-off at digitalis. It is worth one sentence, not a claim.

### (e) Controls

- **C1 (FAIL).** Reported honestly. The explanation (only four usable pre-1665 years) is correct.
- **C2 (PASS).** z = 27.3 in 1665; next largest 2.4 in 1800, which my series confirms. The control is undemanding.
- **C3.** Not run; honestly disclosed.
- **C4 (FAIL 0/4).** Reported honestly, and the ramp explanation is correct. S1 (minimum separation 10) gives knot pairs 10 years apart, e.g. Aged 1815/1825. The pair midpoints sit within 1–2 years of each change (1701.5, 1725.5, 1746.5, 1820.5).
  - **Does it undermine the main results more than admitted?** Partly. The README's rule of thumb ("any onset within about 8 years before 1819 or 1832") omits 1727 (Chrisoms) and 1754 (Infants), though no onset falls within 8 years before either. More importantly, it shows the onset date is only defined to within about ±7 years for abrupt changes. Every BEFORE, AT or AFTER verdict within that distance of its reference year (smallpox vs 1798) is therefore resolution-limited.
  - By the frozen text, a failed C1 or C4 means "results are reported as failed-validation". The README should use that label on the results table.
- **C5 (PASS 4/4).** Passes, but trivially: three of the four merged groups return no onset at all.
- **C6 (98.9%).** The PASS is right, the figure is wrong.
  - The authors' dictionary is keyed by begin date. Where UKDS holds a duplicated bill (1703/06 and 1703/11; 1704/18 and 1704/23), it *sums* the two copies, so all four causes appear doubled and count as mismatches. That accounts for 8 of the 9 mismatches.
  - My independent matching gives 199 weeks, 793 cells, **99.87% identical**, with one real discrepancy (1704/20 smallpox: Laxton 22, UKDS 2).
  - The README number should be corrected and the duplicates disclosed.

### (f) Cause groupings

- "Flox and Smallpox" in smallpox: correct (Flox = confluent smallpox), and needed to bridge 1701.
- "Teeth", "Teething", "Dentition or Teething" in infant: standard.
- "Purples" in fever: acceptable. Purples could include haemorrhagic smallpox, but there are only 1,819 deaths in total, which is immaterial.
- "Water in the head" (1694–1819) and "Dropsy of the Brain" (1819–45) are hydrocephalus/meningitis. They are consistently excluded from dropsy, which is defensible, and post-hoc PH1 shows including them leaves dropsy at 1830.

Inconsistencies:
- "Water in the chest" (1798–1819) is excluded, while its successor "Dropsy of the Chest" (1819–45) is included. That adds a small upward step to dropsy at 1819.
- "Scarlet Fever" (1700–1845) is excluded, while the 1738 merged label containing it is included.
- "Asthma" (56k deaths, 1698–1845) is excluded from consumption, while "Tissick" and "Asthma and Tissick" are included.

Alternative groupings tested (adding the chest and brain dropsy labels; Unknown out of the denominator) do not flip any headline verdict for smallpox, fever, dropsy or childbed. The **denominator** choice, not the grouping, is the sensitive point.

### (g) Prior art

Checked by web search. Item-by-item findings:

- **Krylova & Earn 2020.** The amplitude drop "beginning around 1810", associated in time with vaccination, is confirmed. Two inaccuracies:
  - PRIOR_ART's data section says the series starts in 1661; it starts in 1664.
  - The paper also says smallpox's share of deaths rose until about 1770 and then "declined gradually". The README's "agree with the published view" glosses over this pre-vaccination decline, which this method cannot detect.
- **Davenport, Schwarz & Boulton 2011.** The adult decline from the 1770s and the 1760s peak are confirmed. Their interpretation is mischaracterised: they favour a change in smallpox's infectiousness or virulence (with inoculation of migrants "doubtless" contributing), not simply "endemicity".
- **Razzell 2011 and the reply (Davenport, Boulton & Schwarz, EcHR 69(1), 2016).** Confirmed.
- **Cummins, Kelly & Ó Gráda 2016.** Confirmed, including the 5–6× severity and the plague/typhus caveat.
- **Landers 1993.** The book exists. The "~43%" decomposition could not be verified, but it is correctly flagged as secondary; give a page reference or drop it.
- **Missing, and important for a Population Studies or EcHR audience:**
  - Landers, "Mortality and metropolis: the case of London 1675–1825", *Population Studies* 41 (1987)
  - Landers & Mouzas, "Burial seasonality and causes of death in London 1670–1819", *Population Studies* 42 (1988), cause-specific analysis of these same Bills
  - Davenport, "Urbanization and mortality in Britain c.1800–50", EcHR 73 (2020)
  - Boulton & Schwarz's work on the Bills' reliability (listed in Sources but never discussed)
  - Loudon, *Death in Childbirth* (1992), and the literature on lying-in hospital mortality; Loudon reports hospital rates often *above* home deliveries
  - Mercer (1990) on smallpox and vaccination
  - Woods 2006 (*Local Population Studies*) on the Bills
  - the Death by Numbers publications

  The first two citations are from my own knowledge; please verify them.
- **Novelty.** No prior pre-registered, cause-wide change-point study of the Bills was found (searches of journals, arXiv, medRxiv and SocArXiv). "A re-test, not a discovery" is a fair framing.

### (h) README numbers vs results files

Every number in the README results table, decade table, controls table and sensitivity "Robust?" column matches the results files and my recomputation. The checks covered: onsets and CIs after rounding (convulsions 1763.95 → 1764); robustness ranges (smallpox 1791–1796; convulsions 1776–1778; infant 1775 in S4; consumption 1791 in S3, NONE in S4); C2 27.3 / 2.4; C6 98.9% / 801 / 201; C4 midpoints; medians (ague 5, scurvy 4).

Three corrections:
- the C6 figure is computed wrongly (see (e))
- "Convulsions … Robust? Yes" is not robust to the Unknown denominator
- the decade table omits the 1770s (smallpox 10.2%), which matters for the "peak then easing" narrative

### (i) Release hygiene

- No local paths, secrets or tokens in tracked files. The commit email is a GitHub noreply address. Author name and ORCID are intentional. "the shared Mini" in DEVIATIONS D3 is a harmless local reference.
- Raw data are not redistributed. Derived data in `results/` carry the full CC BY-NC-SA 4.0 text (`results/LICENSE-DATA`), consistent with the source data's licence (confirmed CC BY-NC-SA 4.0). The chnm/bom file is not redistributed; that is appropriate, since its LICENSE file is missing even though its README says MIT.
- Minor:
  - Code is licensed CC-BY-4.0; Creative Commons advises against CC licences for software, so MIT or Apache-2.0 is preferable.
  - `fetch_data.sh` pulls chnm from the unpinned `main` branch and does not check the SHA-256 recorded in `freeze/`.
  - FREEZE promised `results/onsets.csv` and `controls.json`; the actual files are `results/main/…` and `controls_fit.json` / `controls_other.json`.
  - `.gitignore` mentions referee artefacts. Harmless.

---

## 3. Required fixes

1. **NON-FATAL (mandatory).** Disclose the "Unknown" label: 1.5–3.4% of non-plague burials in 1832–35 and 29–42% in 1840–45. Add a sensitivity run with Unknown excluded from the denominator, or restrict the main window to 1829 or 1831.
   - Report that, under this run, dropsy, childbed and convulsions become NONE, consumption moves to 1809 and the infant group to 1780.
   - Withdraw "Robust: Yes" for convulsions.
   - Re-attribute the 1828–1834 "onsets" to the denominator break as well as the relabelling.
2. **NON-FATAL (mandatory).** Label the results "failed-validation (C1, C4)" as FREEZE.txt requires, in the results table and the figure caption.
3. **NON-FATAL (mandatory).** Re-word the smallpox conclusion. Say:
   - the point onset (1796) is the largest epidemic year and precedes London vaccination (1799)
   - BIC prefers k=1 over k=2 by only 1.2 units; k=2 and k=3 give 1787 and 1790; dropping 1796 alone gives 1779 (CI 1768–1790, BEFORE)
   - the bootstrap is conditional on the selected model
   - the method cannot detect a gradual easing after the 1760s peak (as reported by Krylova & Earn), so "AT" means "compatible with vaccination", not "nothing moved before it"

   Remove "both the timing and the size of the fall agree with the published view" and the "of this size" inference about inoculation, or qualify them. Restore the 1770s column (10.2%).
4. **NON-FATAL.** Report the frozen-rule (pre-D1) onsets next to the D1 onsets (fever 1686, convulsions 1705, consumption 1791), and state that D1 changes no verdict. Re-word "fevers already falling by 1790": the fitted share falls from 1686, slowly at first, then steeply from 1790. Note that a hospital of a few hundred beds makes BEFORE nearly certain.
5. **NON-FATAL.** Childbed: report the 1743 knot inside the lying-in window (the share fell before it and was flat or rising after). State that share of burials is not maternal mortality, and recommend christening-based ratios from printed annual totals. The transcribed christenings in SN 854104 cover only the 1640s–50s and post-1820.
6. **NON-FATAL.** Artefact rule: state that "survives" was implemented as "any non-NONE refit onset", and report that the refits move dropsy to 1822 and childbed to 1824.
7. **NON-FATAL.** Fix C6: de-duplicate dates instead of summing them (true identity is 99.87% of 793 cells), and disclose the 14 duplicated weekly bills in SN 854104.
8. **NON-FATAL.** PRIOR_ART:
   - correct the Krylova & Earn start year (1664)
   - add their note on the gradual share decline from about 1770
   - correct the Davenport et al. 2011 interpretation (change in infectiousness or virulence)
   - give a page reference for the Landers figure or drop it
   - add Landers 1987, Landers & Mouzas 1988, Davenport 2020, Loudon 1992 and Mercer 1990, and discuss Boulton & Schwarz
9. **NON-FATAL.** State that the pre-registration timestamps are self-asserted (local git, code committed 91 s after FREEZE). Before release, deposit the repo with an external timestamp (a signed tag pushed to a remote, or Zenodo/OSF).
10. **NON-FATAL.** Grouping consistency: add "Water in the chest" to dropsy (or drop "Dropsy of the Chest"), and resolve the "Scarlet Fever" and "Asthma" inconsistencies. Neither changes a headline.
11. **NON-FATAL.** Hygiene: use an OSI licence for code, pin the chnm commit and verify its SHA-256 in `fetch_data.sh`, and align output file names with FREEZE or note the change.

No FATAL issues: the three headline verdicts reproduce and survive my independent checks. Fixes 1–3, however, correct statements that would mislead readers if released unchanged.

VERDICT: ACCEPT_WITH_EDITS
