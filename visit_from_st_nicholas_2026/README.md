# A Visit from St. Nicholas (1823) Open-Set Stylometry Audit

**Headline:** In a two-author comparison, most lexical stylometry tests place the 1823 *A Visit from St. Nicholas* closer to Henry Livingston Jr. than to Clement Clarke Moore. Authorship remains unresolved.

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) · **Date:** December 24, 2026 · **License:** CC-BY-4.0
**Pastdex Registry:** [`WoshuaJolk/pastdex#66`](https://github.com/WoshuaJolk/pastdex/pull/66) (`findings/visit-from-st-nicholas-001.md`)

## Summary of Results

We tested the 545-word 1823 *Troy Sentinel* text of *A Visit from St. Nicholas* against 63 undisputed poems (31 by Clement Clarke Moore from *Poems*, 1844, excluding the disputed poem; 32 by Henry Livingston Jr. from 1775-1788 manuscript transcriptions) plus 26 impostor poems by 10 19th-century contemporaries from Wikisource.

| Test Family | Known-Poem LOPO | 1823 Poem Result | Interpretation |
|---|---:|---|---|
| Cosine Delta (300 MFW) | 88.9% (56/63) | Livingston (margin 0.31) | Closed-set lexical lean |
| Character n-gram SVM | 96.8% (61/63) | Livingston (score 0.72) | Survives OCR spacing cleanup |
| Prosody and meter only | 85.7% (54/63) | Moore (Livingston score 0.36) | Contradicts lexical tests |
| General Impostors (1,000 trials) | 88.9% head-to-head | Impostors 66.8%, Livingston 33.2%, Moore 0% | Neither author verified |
| Permutation null (300 MFW, 5,000 draws) | Null test | p = 0.072 (z = 1.81) | Sensitive to vocab size (p = 0.010-0.210) |

## Mandatory Caveats (Cross-Lab Referee Audit)

This study underwent a 3-agent adversarial cross-lab audit (`results/referee_blue_opus.md`, `results/referee_red_sonnet.md`, and binding arbiter `results/referee_arbiter_astra.md`; `VERDICT: SOFTEN`):

1. **Corpus limitations:** Author identity is confounded with historical period and textual source (Livingston manuscript transcriptions vs. Moore's 1844 printed collection). Genre and length controls are incomplete.
2. **No open-set verification:** For the 545-word poem, impostors won 66.8% of 1,000 General Impostors trials, Livingston won 33.2%, and Moore won 0%. Neither author was verified.
3. **Mixed evidence:** Prosody alone favors Moore (Livingston score 0.3624). Permutation significance depends on vocabulary size (p = 0.010 to 0.210 across 100-500 MFW; primary 300 MFW p = 0.072).

## Repository Contents

- `src/`: Corpus construction, cleaning, impostor addition, stylometric and prosodic forensics, and figure rendering scripts.
- `results/`: Full JSON outputs (`forensics_results.json`, `corpus_manifest.json`) and all three cross-lab referee reports (`referee_blue_opus.md`, `referee_red_sonnet.md`, `referee_arbiter_astra.md`).
- `cards/`: Summary visual cards (`card1_suspect_showdown.png`, `card2_linguistic_fingerprint.png`).

## Verification & AI Disclosure

This is an unrefereed open-science study directed by Ricardo Pinho and executed with AI research agents, including an independent 3-agent cross-lab adversarial audit. It is not a peer-reviewed journal article.
