Checks are done; I'm writing up the audit now.

# RED TEAM audit: Santa authorship forensics

**Verdict:** the numbers reproduce, but the Livingston corpus is contaminated and several conclusions are overstated. Fix both before release.

## Reproduction
I re-ran all six methods in memory: all **619 result values match**. Rows below are true Moore, then true Livingston.

| Method | LOPO accuracy and confusion matrix | 1823 result |
|---|---|---|
| M1 cosine, MFW 300 | .891 `[[29,2],[5,28]]` | margin .3187 |
| M1 Burrows, MFW 300 | .656 `[[9,22],[0,33]]` | Livingston |
| M2 SVM and LR | .953 `[[29,2],[1,32]]` each | .772 / .583 |
| M3 naive Bayes | .797 `[[29,2],[11,22]]` | LLR 20.38 |
| M4 combined | .875 `[[28,3],[5,28]]` | .987 |
| M5 GI | .953 | L .303, M .000 |
| M6 permutation | — | **p = .06379** |

## Real bugs
**1. Editorial prose is counted as Livingston** (highest severity).
- `liv_frogking.txt:37–109`: **419 of 642 words** are modern commentary (DeWitt Clinton, Andrew Jackson) and a separate "Original Source" poem, *Androboros*. This file is reported as the closest poem to 1823 (.7355).
- `liv_cathbreeseliv.txt`: mostly biography and a gravestone note around a four-line poem.

| After trimming Frog King and dropping Cathbreese | Before → after |
|---|---|
| M3 LLR | 20.38 → **15.58** |
| Permutation p | .064 → .070 |
| Closest poem | Frog King → **Moore, *Pig and Rooster*** (.749) |
| M2 SVM / LR | .772 / .583 → .742 / .574 |

**2. M5 leaks** (`run_forensics.py:558–563`). Vocabulary, mean and SD include each held-out poem. Over five seeds, accuracy is **92–95% as written and 86–88% with fold-only fitting**. This breaks "Zero Data Leakage" (line 4).

**M1–M4 are clean:** vocabulary and scalers are fit within folds (lines 139–143, 221–223, 336–338, 499–501). M3 and M4 use fixed features.

## Overstatements
- **M5 validation is not GI.** Lines 665 and 670 score only Moore versus Livingston, ignoring impostors.
- **GI does not verify Livingston.** Impostors win **69.7%** of trials. Line 688 still declares a Livingston winner.
- **Impostors are not all contemporaries.** They include much later Holmes, Longfellow and Whittier poems. The manifest's date ranges (e.g. "1825-1845") are assigned by poet, not by poem.
- **"Apples-to-apples" is unsupported** (lines 575–581): 31- and 33-poem author centroids compete with 2–3-poem impostor centroids (Drake's may be one).
- **M3's Bayes factor of 7.1×10⁸ and posterior of 1.0** (lines 305–308) assume independent words. LOPO misses 11 of 33 Livingston poems.
- **Burrows is badly biased at a zero threshold:** at MFW 500 it calls every poem Livingston. The 1823 margin still exceeds nearly every held-out Moore margin, so report the rank, not the "winner".
- **M4 disagrees with itself:** prosody alone gives Moore (P(Liv) = .321), while phonemes give .997 and may reflect topic.
- **M6 is not significant at .05.** The adversarial-genre probability, .533, is near chance.

## Exclusions and normalization
- **Exclusions pass.** *Visit* and the four non-Moore poems are omitted by line range (`build_corpus.py:115–137`), and a text search found no trace.
- **A further poem is missing.** `moore_07` (45 words) falls under the 50-word cutoff (line 180). The count of 31 is right, but disclose the drop.
- **`&` and elision handling are applied uniformly.** However, `'d` spellings are not normalized, and character n-grams keep manuscript-versus-print spelling and punctuation.
- **Noise remains:** a prose footnote (`moore_03:66–69`), Greek OCR garbage (`moore_27`), `3Tis`, and Livingston headers, dates and split lines.
- **Comments are stale:** genre counts at lines 731–734 say 18/10/18/15; actual counts are 17/11/16/17.

## Required fixes
1. Clean every poem against its source, then rerun everything.
2. Fit M5 within folds and validate the actual impostor test.
3. Use date-matched impostors.
4. Report the result as **leaning Livingston, not established**.

I did not check the texts against page scans, and the sensitivity run fixes only the two worst files. I changed no project files.
