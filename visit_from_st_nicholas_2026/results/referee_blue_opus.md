# Blue Team Brief: In Defense of Clement Clarke Moore

*Unmarked figures come from the results JSON, manifest or source. **†** marks my own reruns, which are not in the JSON.*

## Position
Most tests lean Livingston in a two-man contest. That shows relative similarity, not authorship. Moore printed the poem in his own 1844 *Poems*, and nothing here is strong enough to overturn that.

## Moore's affirmative case
- **Meter favors Moore.** Prosody-only gives P(Livingston) = **0.3213**, with 0.844 leave-one-poem-out (LOPO) accuracy.
- **He wrote a close match.** "The Pig and the Rooster" ranks **#2 of 64** (0.7726, against 0.7355 for Livingston's "Frog King"). It is 67.4% anapestic; the *Visit* is 76.8%.
- **A bug hides that match.** *Pig* is in couplets but scores AABB **0.0233**, because one wrapped line ("drinking.") shifts the pairing. Rejoined, it scores **0.8837†**, against 0.8929 for the *Visit*.
- **Some function words favor him:** "like" (−6.05), "to" (−4.41), "were" (−4.01). "Ere" (−2.45) also does, but rests on one occurrence.

## Attacks on the Livingston evidence

**1. The Bayes factor of 710,091,626 is not credible.**
- Naive Bayes treats every word as independent evidence, yet LOPO accuracy is only **0.797**. It gives **11 of 33** Livingston poems to Moore.
- "The" (+11.29) and "his" (+9.81) total 21.10, more than the whole net score of 20.38. "His" runs at 38.5 per 1,000 words, against 6.2 (Moore) and 9.9 (Livingston). That reflects a poem about one man.
- Held out, Moore's own "Trip to Saratoga" scores **+45.17 for Livingston†**. It is long (6,881 words), but the error shows that large scores do not mean certainty.

**2. Burrows' Delta is biased toward Livingston.** Its Moore-to-Livingston errors rise from 12 to 16, 22 and **31 of 31** as vocabulary grows, with no errors the other way. At 500 words it calls every poem Livingston. Its votes deserve no weight.

**3. The open-set test rejects both men.** Livingston beats the impostors in only **0.303** of trials; impostors win **0.697**. The matched-document version gives him 0.424. The 0.9531 validation covers only the head-to-head, not this open-set result. Moore does worse (0.0 and 0.206), so the supported verdict is "neither verified."

**4. The permutation test misses 0.05.** At 300 words, p = **0.0638** (z = 1.83). The result depends on vocabulary size: p ≈ 0.18, 0.026, 0.066 and 0.010 at 100, 200, 300 and 500 words†. Two settings pass, so this is suggestive but not robust.

**5. Author is inseparable from era and source.** All 33 Livingston poems are dated 1775–1788 and come from one website's manuscript transcriptions. All 31 Moore poems come from OCR of one 1844 book. High LOPO accuracy could therefore partly reflect period, editing or source. No control separates these.

**6. The length control is incomplete.** Moore has 21,270 words and Livingston 6,935. Only **one** Livingston poem reaches 545 words. Truncating long poems cannot lengthen the short ones.

**7. The genre control nearly erases the signal.** Moore's light verse against Livingston's non-light verse gives **0.5327**, close to a coin flip. The *Visit* also sits nearer Livingston's non-light poems (0.8055) than his light ones (0.9958), which is odd for a signature in comic verse.

**8. The phoneme result is mostly vocabulary.** Phonemes alone give 0.9966 and pull the combined model to 0.9873, overriding meter. They come from a modern pronouncing dictionary, so they track word choice, and LOPO accuracy is 0.781.

**9. The "6 Independent Forensic Families" are not independent.** Methods 1, 5 and 6 share frequent-word features. Method 6 tests the same 0.3187 margin Method 1 reports.

## What the defense concedes
- Cosine Delta favors Livingston at all four vocabulary sizes, with LOPO accuracy of 0.859–0.953.
- Character n-grams favor him (SVM 0.7723, logistic regression 0.583). Moore's OCR has 733 spaces before punctuation and Livingston's texts have none†, but removing them barely moves the SVM (**0.752†**). OCR spacing does not explain that result.
- Livingston has seven poems at least 50% anapestic; Moore has one.

## Claims that cannot survive
1. "Livingston wrote it," or any "proven" or "solved" wording.
2. "710 million to 1" or "posterior 1.0."
3. "Six independent methods agree."
4. "General Impostors verifies Livingston."
5. "Statistically significant," without the full vocabulary sweep.
6. "Meter points to Livingston."
7. "Genre, length and era are controlled."

## Strongest defensible verdict
> *In a closed comparison confounded by era and source, most lexical tests place the* Visit *nearer Livingston than Moore. Meter-only leans Moore, and open-set verification supports neither. Authorship remains unresolved.*
