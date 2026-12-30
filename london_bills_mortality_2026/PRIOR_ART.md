# PRIOR_ART — London Bills of Mortality: when did each killer lose its grip?

Lane: bills_mortality_1212 · written 2026-12-12 · status: **milestone 1 (prior-art verdict)**

## Verdict in one paragraph

The headline causes are **already well worked**, so the lane as briefed ("smallpox vs inoculation/vaccination, plague after 1666, convulsions, consumption") would mostly re-find published results. Smallpox has a full weekly time-series paper (Krylova & Earn 2020) and a decade-long Davenport–Razzell debate; plague's disappearance after 1666 has no medical fix to compare against; consumption did not fall in the Bills era, so before/after is moot. **What I could not find anywhere** is a single, pre-registered, cause-wide test that dates the turning point of *every* major Bills cause with one method and lines each one up against its usually-credited intervention, including the less-studied pairs (ague vs cinchona, dropsy vs digitalis, scurvy vs Lind, childbed vs lying-in hospitals, fever vs fever hospitals). That is a London, pre-1845 version of the McKeown question, and the 2020 Cambridge weekly-causes release makes it cheap. **Recommendation: do not stop; sharpen the question (below).** Novelty is moderate (5–6/10, not higher): the likely answer, "most declines started before or without the fix", echoes McKeown and Landers, so the value is the uniform method, artefact controls and open data, not a surprise.

## Cause by cause

| Cause | Credited fix (date) | What is known | Settled? |
|---|---|---|---|
| **Plague** | Quarantine / none (after 1665–66) | Gone from London by the late 1670s. Cummins, Kelly & Ó Gráda (EcHR 2016; 930k parish burials, 1560–1665) find 1563, 1603, 1625 and 1665 equally severe (5–6× normal) and warn that plague/typhus confusion makes a "sudden end" claim shaky. | **Yes for timing**; no medical fix to test. Use as a **control**, not a finding. |
| **Smallpox** | Inoculation (1721; Suttonian 1760s); vaccination (1796–1800) | Krylova & Earn (PLOS Biol 2020) digitised weekly smallpox 1664–1930: regular epidemics by ~1770, sharp amplitude drop ~1810 with vaccination. Smallpox share of burials **rose** to a peak in the 1760s, then fell slowly before 1800 (Davenport et al. 2011, checked in full text). Davenport, Schwarz & Boulton (EcHR 2011) find adult smallpox risk fell steeply from the 1770s (adults halved as a share of smallpox burials in 1767–74) with infant smallpox rising, which they attribute mainly to a change in smallpox's infectiousness or virulence (with inoculation of rural migrants likely contributing), not to inoculation in London; Razzell (EcHR 2011) disputes this and credits inoculation; the reply (EcHR 2016) holds. | **Mostly.** All-age decline is post-1800 (vaccination). The live residue is whether anything moved in the 1780s–90s, before 1796. |
| **Convulsions / infant causes** ("chrisoms", "infants", "teeth", "convulsions") | No specific medical fix | Large post-1750 fall; one decomposition attributes a large share of London's 1751–1801 death-rate fall to convulsions + teeth + infancy. Known to absorb infant smallpox and other undiagnosed infant deaths. | Timing known in outline, but **no one has separated real decline from relabelling** with a formal method. |
| **Consumption** | None before streptomycin (1940s) | Rose through the 18th c. in the Bills. | Before/after is **moot** (no fix in range). |
| **Fevers** | Fever hospitals (London House of Recovery, 1802), ventilation/cleanliness | Landers links "fever" to young adult (migrant) deaths; "typhus" is a mid-18th-c. label. | **Not formally dated.** |
| **Ague** | Cinchona/Peruvian bark (London use 1650s–1680s) | Dobson (1980, 1997) on marsh fever; generic accounts say decline "after 1800", cause unclear. | **Not tested against the Bills** that I could find. |
| **Dropsy** | Digitalis (Withering, 1785) | Only appears as counts in old tables. | **Not tested.** |
| **Scurvy** | Lind (1753) / naval citrus (1795) | Bills counts are tiny (single digits by the 1780s); probably undercounted. | Too small; likely drop. |
| **Childbed** | Lying-in hospitals (1739–1750s), man-midwifery | Endogenous infant and maternal mortality fell in the 18th c. (Davenport). | **Not formally dated** against the hospitals. |
| **Griping in the guts / flux** | Water supply, sanitation | Disappears as a label; no source ties it to a reform or a relabelling. | **Open**, and a good artefact test. |

## Data (best public sources)

1. **Smith, Davenport & Newton (2020), *London weekly bills of mortality, 1644–1849*, UK Data Service ReShare SN 854104, doi:10.5255/UKDA-SN-854104.** 9,950 extant weekly bills; `cods.txt` = 329,666 weekly cause counts with original and spelling-standardised names (338 standardised causes), 1644–1845; plus parish counts, age groups (1729–1849) and bread assize. **Public download, no login. Licence CC BY-NC-SA.** Downloaded to `data/raw/ukds/` (zip MD5 `05642784815756ffc9800fef5edb7e71`). Weekly causes are present for 120/312 weeks in the 1640s, 269/520 in the 1650s, 392/519 in the 1660s, then ~99–100% for 1670–1829, 342/416 in the 1830s and 300/522 in the 1840s. **This is the primary source.**
   - ⚠️ Licence consequence: derived data we publish must be **CC BY-NC-SA**, not CC-BY. Code and text can stay CC-BY/MIT. Flag for the release step.
2. **RRCHNM *Death by Numbers* (github.com/chnm/bom).** Weekly and general bills ~1636–1754 (Laxton, Bodleian, BL, Millar, Guildhall volumes), many files flagged DIRTYDATA. **The repo has no licence file** (GitHub reports none), so it is all-rights-reserved by default: use it only as an independent cross-check of overlapping weeks (1701–1752), and do not redistribute it.
3. **Krylova & Earn (2020)** weekly smallpox series 1664–1930 (their all-cause figure starts in 1661); data at IIDDA (iidda.mcmaster.ca) and github.com/davidearn/London_smallpox. Not used here.
4. **Annual general bills, public domain (Graunt 1662; Marshall 1832, *Mortality of the Metropolis*):** needed for the **1625 plague control**, because the weekly cause series starts in 1644. Within the weekly data the plague controls are **1665** (major) and **1647** (minor).

## Sharpened question (proposed for FREEZE)

> Using one pre-registered change-point method on the 1644–1845 weekly Bills, when did each of the ~12 major causes begin its sustained decline (as a share of burials and per head), and did that date fall **before, at, or after** its usually credited intervention? Which apparent declines are recording artefacts (renamed or merged categories) rather than real ones?

Pairs to test: smallpox × {1721 inoculation, 1760s Suttonian method, 1796/1800 vaccination}; ague × cinchona; dropsy × digitalis 1785; childbed × lying-in hospitals 1739–50; fever × 1802 House of Recovery; plague × none (control); convulsions/infant group × none (with a relabelling test against "teeth", "chrisoms", "infants" and smallpox).

## Risks to flag now

- Causes were assigned by lay "searchers", not doctors, so category drift is the main threat. The artefact controls are therefore central to the design.
- The Bills cover Anglican burials in a fixed parish set, so coverage shrinks as London outgrows it and as Dissenter burials grow. Proportional mortality (cause / all burials) avoids most of the denominator problem; per-head rates need population estimates (Wrigley, Finlay & Shearer, Landers) and will be reported only as a secondary analysis.
- Shares are compositional: one cause falling raises the others. Report counts and shares together.

## Added after blind referee round 1 (not read in full; listed so readers can follow them)

- Krylova & Earn (2020) also report that smallpox's share of deaths rose until about 1770 and then declined gradually, before the steep post-vaccination fall. The change-point method used here cannot detect a slow easing of that size (see README).
- Landers, J. (1987). Mortality and metropolis: the case of London 1675–1825. *Population Studies* 41.
- Landers, J. & Mouzas, A. (1988). Burial seasonality and causes of death in London 1670–1819. *Population Studies* 42. Cause-specific analysis of these same Bills.
- Davenport, R. (2020). Urbanization and mortality in Britain, c.1800–50. *Economic History Review* 73.
- Boulton, J. & Schwarz, L. on the reliability of the eighteenth-century Bills (listed below); their main point, that the Bills under-record burials and the gap grows after 1750, is why shares rather than counts are used here.
- Loudon, I. (1992). *Death in Childbirth*. Oxford. Reports lying-in hospital maternal mortality often above home deliveries, so "lying-in hospitals reduced childbed deaths" is itself contested.
- Mercer, A. (1990). *Disease, Mortality and Population in Transition*. Leicester. On smallpox and vaccination.

## Sources

- Krylova & Earn 2020, PLOS Biology, doi:10.1371/journal.pbio.3000506 — https://pmc.ncbi.nlm.nih.gov/articles/PMC7751884
- Davenport, Schwarz & Boulton 2011, EcHR 64(4):1289–1314 — https://pmc.ncbi.nlm.nih.gov/articles/PMC4373148 ; Razzell 2011 commentary; reply EcHR 2016 — https://pmc.ncbi.nlm.nih.gov/articles/PMC4737216
- Cummins, Kelly & Ó Gráda 2016, EcHR 69(1):3–34 — https://ideas.repec.org/a/bla/ehsrev/v69y2016i1p3-34.html ; WP — https://www.ucd.ie/t4cms/WP13_08.pdf
- Davenport 2021, "Mortality, migration and epidemiological change in English cities, 1600–1870", Int J Paleopathol 34 — https://www.repository.cam.ac.uk/handle/1810/325781
- Landers 1993, *Death and the Metropolis* (CUP); 1996 review in Continuity & Change — https://www.cambridge.org/core/journals/continuity-and-change/article/death-in-the-eighteenth-century/96778224EBE63787836F863A9F575C90
- Boulton & Schwarz, "Yet another inquiry into the trustworthiness of eighteenth-century London's Bills of Mortality" — https://www.researchgate.net/publication/51108891
- Smith, Davenport & Newton 2020 dataset — https://reshare.ukdataservice.ac.uk/854104/
- Death by Numbers — https://github.com/chnm/bom , https://deathbynumbers.org
- Dobson on marsh fever / ague — https://en.wikipedia.org/wiki/Malaria_in_the_River_Thames (pointer only; primary is Dobson 1980/1997)
- Polydect, a jump-detection method for cause-specific series — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3198909/ (candidate artefact detector)

Checked against open full texts on 2026-12-12: Krylova & Earn 2020 (amplitude drop c.1810; data at IIDDA and github.com/davidearn/London_smallpox), Davenport et al. 2011 and 2016 (adult decline from the 1770s; peak in the 1760s; Razzell's inoculation argument and their reply; Landers' Quaker attribution to inoculation). Not read in full: Landers 1993, Razzell 2011 and Davenport 2021 (PDF unreadable); claims attributed only to them are marked as secondary.
