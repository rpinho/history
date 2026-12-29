VERDICT: SOFTEN

## I. Binding ruling

The cleaned rerun establishes a **credible, reproducible closed-set stylometric preference for Henry Livingston Jr.** It does not establish historical authorship or justify overturning the traditional attribution to Clement Clarke Moore.

The Livingston signal survives the identified implementation corrections. The principal remaining objections concern inference and experimental design.

## II. Disposition of referee objections

### Resolved

- **Red — Corpus contamination.** *Frog King* trimmed to 233 words, Cathbreese excluded. Livingston retains 32 poems.
- **Blue — Broken couplet detection.** *The Pig and the Rooster* now scores 0.8837 AABB and ranks as the closest individual poem (0.7496).
- **Blue — OCR spacing artifact.** Corrected. Character classifiers still favor Livingston (SVM 0.7189, LR 0.5639).
- **Red — M5 validation leakage.** Corrected through fold-specific vocabulary and scaling. Strict head-to-head accuracy is 88.89%. Open-set recall is now separately reported.
- **Blue/Red — Selective permutation reporting.** Full vocabulary sweep disclosed.

### Still live

- **Era and source confounding.** Livingston manuscript transcriptions and Moore’s 1844 printed collection remain inseparable from author identity. Cross-validation cannot eliminate this confound.
- **Open-set verification failure.** Across 1,000 trials, Livingston wins 33.2%, Moore 0%, impostors 66.8%. Livingston’s open-set recall is only 46.88%. Neither candidate is verified. Impostor chronology and corpus-size imbalance further limit interpretation.
- **Contradictory prosodic evidence.** Prosody alone favors Moore (Livingston score 0.3624). Phoneme features may encode vocabulary.
- **Statistical sensitivity.** The 100/200/300/500 MFW permutation p-values are 0.20976, 0.02979, 0.07199 and 0.01000. The primary 300-word test misses 0.05.
- **Residual methodological weaknesses.** Genre stress-testing approaches chance (0.5145), length matching remains incomplete, Burrows classifies every poem as Livingston at 500 MFW, and overlapping features preclude independent-vote counting. The revised 8.1-million Bayes factor remains unsuitable as authorship odds.

## III. Mandatory public wording

**EXACT HEADLINE**

> In a two-author comparison, most lexical stylometry tests place the 1823 *A Visit from St. Nicholas* closer to Henry Livingston Jr. than to Clement Clarke Moore. Authorship remains unresolved.

**THREE MANDATORY CAVEATS**

1. **Corpus limitations.** Author identity is confounded with historical period and textual source. Genre and length controls are incomplete.
2. **No open-set verification.** For the 545-word poem, impostors won 66.8% of trials, Livingston 33.2% and Moore 0%. Neither author was verified.
3. **Mixed evidence.** Prosody alone favors Moore. Permutation significance depends on vocabulary size (p = 0.010–0.210, primary p = 0.072).

**Publication order:** Approved exclusively under this qualified framing. Claims of proof, definitive attribution, independent six-method consensus, or calibrated authorship odds are barred.