![rpinho/history: Open-Science Historical, Archival & Cipher Audits](assets/social_preview.png)

# history

**Open-science hub for historical, archival, epigraphy, maritime, stylometry, and cipher audits.**

This repository houses our historical and archival open-science studies as in-hub subfolders and cross-links to our reproducible historical cipher benchmark (`cipher-bench`).

All original standalone repositories remain live at their original URLs so published links and Zenodo DOIs stay intact. Going forward, new historical and archival audits are added as subfolders inside this hub.

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) · **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) · **License:** [CC-BY-4.0](LICENSE)

Sister hubs: [biology](https://github.com/rpinho/biology) · [math](https://github.com/rpinho/math) · [lean](https://github.com/rpinho/lean) · [physics](https://github.com/rpinho/physics) · [space](https://github.com/rpinho/space) · [earth](https://github.com/rpinho/earth) · [science](https://github.com/rpinho/science) · [oss](https://github.com/rpinho/oss)

## Indexed Historical & Archival Studies

| Study | Summary | Zenodo DOI | Folder |
|---|---|---|---|
| **Epigraphy Digital Concordance Audit (EDH / EDCS / LIST v1.2)** | Deterministic digital concordance audit of all 80,407 unique Epigraphic Database Heidelberg (`EDH-ID`) records in `LIST v1.2` against live EDH JSON: 28 retained unmerged duplicate pairs (25 already grouped under one `EDCS-ID`, 4 independently corroborated via print/museum catalogs). Dual cross-lab blind referee ACCEPT. | [`10.5281/zenodo.25773231`](https://doi.org/10.5281/zenodo.25773231) | [`epigraphy_audit_2026/`](epigraphy_audit_2026/) |
| **A Visit from St. Nicholas (1823) Open-Set Stylometry Audit** | Tests the 1823 *Troy Sentinel* text against 63 undisputed poems (31 Moore, 32 Livingston) plus 26 impostor poems. Closed-set lexical stylometry leans Livingston (88.9%-96.8% LOPO), but open-set General Impostors rejects both (66.8% impostors) and prosody favors Moore, leaving authorship unresolved. Cross-lab audited; merged in [`WoshuaJolk/pastdex#66`](https://github.com/WoshuaJolk/pastdex/pull/66). | Pending | [`visit_from_st_nicholas_2026/`](visit_from_st_nicholas_2026/) |
| **Goryeosa Solar Eclipse Audit** | Open audit of which solar eclipses recorded in the *Goryeosa* (高麗史) could not have been seen from Kaesong, using DE441 ephemerides, Delta-T bands, controls, and a blind AI referee. | [`10.5281/zenodo.25245090`](https://doi.org/10.5281/zenodo.25245090) | [`goryeosa_eclipse_audit_2026/`](goryeosa_eclipse_audit_2026/) |
| **London Bills of Mortality (1647-1845)** | Pre-registered change-point test measuring when each major cause of death in the London Bills of Mortality began to decline relative to its credited medical intervention. | [`10.5281/zenodo.25129011`](https://doi.org/10.5281/zenodo.25129011) | [`london_bills_mortality_2026/`](london_bills_mortality_2026/) |
| **WWI Ship-Loss Bearings Audit** | Pre-registered test checking whether WWI ship-loss bearings were recorded as magnetic or true against 316 charted wrecks (UKHO/EMODnet, IGRF-14). | [`10.5281/zenodo.25127803`](https://doi.org/10.5281/zenodo.25127803) | [`wwi_loss_bearings_2026/`](wwi_loss_bearings_2026/) |

## Cross-Linked Benchmarks & Sister-Hub Studies

| Project | Summary | Zenodo DOI | Repository |
|---|---|---|---|
| **Cipher Bench** | 2.16-billion-check reproducible forensic audit of four unsolved historical ciphers: Kryptos K4, Voynich Manuscript, Elgar's Dorabella Cipher, and the Beale Ciphers (B1/B2/B3). | [`10.5281/zenodo.25261990`](https://doi.org/10.5281/zenodo.25261990) | [`cipher-bench`](https://github.com/rpinho/cipher-bench) |
| **Dinosaur Discovery Forecast (2006-2026)** | Scoring the 2006 Wang & Dodson dinosaur discovery forecast against PBDB, 20 years on: discovery ran 2.3-2.6x the forecast. Pre-registered, blind-refereed. Consolidated in `rpinho/earth`. | [`10.5281/zenodo.25133724`](https://doi.org/10.5281/zenodo.25133724) | [`rpinho/earth/dinosaur_discovery_forecast_2026/`](https://github.com/rpinho/earth/tree/main/dinosaur_discovery_forecast_2026) |

## Verification & AI Disclosure

These are unrefereed open-science studies directed by Ricardo Pinho and executed with AI research agents, using pre-registered protocols, null controls, and independent cross-model blind AI referee audits where noted in each repository. They are not peer-reviewed journal articles.
