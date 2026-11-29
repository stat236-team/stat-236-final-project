# Cross-review checklist (Thu Dec 3)

Each section gets one reviewer who didn't write it (see `DIRECTION.md` §4). Leave comments in the section file as `> REVIEW (name): …` lines, or in the shared doc once we pick a format. Run `python report/build_draft.py` first to see the page budget.

## For every section
- [ ] **Answers its question.** Can you say in one sentence what the section concludes?
- [ ] **Numbers trace to files.** Every number appears in a committed results file, and the section names the file. Spot-check at least five.
- [ ] **Methods are reproducible.** K, windows, thresholds, filters and defaults are stated (rubric: methodology 25%, reproducibility 5%).
- [ ] **Claims match the evidence.** No "dreams changed" or "dreams didn't change" where only word use or themes were measured, and no causal language for an observational comparison.
- [ ] **Calibration stated.** Every "significant" or "beyond placebo" claim says what it was compared with (placebo years? at equal sample sizes?).
- [ ] **Caveats present.** Flair drift, the July 2023 archive change, sample size, posting ≠ dreaming, where relevant.
- [ ] **Within budget.** One main figure per act; the figure has a caption that says what to look at.
- [ ] **Privacy.** No post quotes, usernames or post IDs.

## Act 2 (structure), reviewer: Sumin
- [ ] **Why these four views?** Is it clear what each method assumes about "type" (hard community, mixed membership, topic, word co-occurrence)?
- [ ] **K.** Is the eigengap (K = 5) vs. controlled comparison (K = 12) choice explained, and are results reported at both or justified at one?
- [ ] **Network construction.** Is the post network defined (embedding, k nearest neighbors, weighting), and is the degree heterogeneity that motivates SCORE shown?
- [ ] **83% mixed.** Is the threshold (> 50% membership) stated, and is the sensitivity to it reported?
- [ ] **ARI ≈ 0.04.** Is it compared with a reference (random = 0, method vs. itself under resampling), so readers know whether 0.04 is "barely" or "not at all"?
- [ ] **Sample size and period.** Does the analysis use 2018–2021 or Period A? State which, and why.
- [ ] **Link to Act 3.** One sentence on whether the community shares moved at COVID, at equal sample sizes.

## §4.6 (themes, meaning, nightmares), reviewer: Sumin
- [ ] **Equal sample sizes.** Are the theme- and meaning-level COVID results compared with placebos at COVID's sample size, or with recent ordinary years (as in §4.3)? If not, say that the pre-COVID placebos are smaller and quieter.
- [ ] **Consistency with §4.3.** If themes or meaning shift beyond placebos while words don't, explain how (e.g., many small word shifts below the power bound, or embedding-level change). That reconciliation is a key insight.
- [ ] **Composition.** Is the question-post rise (7% → 15%) handled, for example with dream-narrative posts only?
- [ ] **Fragile results flagged.** The later-phase theme results changed after the tokenizer fix; say so or leave them out.
- [ ] **Nightmares.** SESTM agrees with the flair finding in §4.4; cross-reference it.
- [ ] **Space.** With the proposed 3.0 pages for Act 3, about 0.8 pages remain for §4.6 after §4.1–4.5. If you need more, the platform-artifact paragraph in §4.4 can move to the appendix.

## Act 3 §4.1–4.5 and the Introduction, reviewer: Mert
- [ ] AI finding (§4.5): are the alternative explanations (keyboards, few authors, slang, length) convincingly ruled out, and is it clear that no single post is labeled AI-written?
- [ ] "Eerier dreams" check (§4.5, Table A3.9): is the random-removal control a fair comparison, and is it clear that the 22% is a lower bound on the writing-trend share, not an estimate of it?
- [ ] r/Vent AI comparison (Table A3.10): §4.5 says it is Reddit-wide but larger in dream reports. Is "larger" fair given that r/Vent's baseline for *genuinely* is higher and r/Vent fell back in 2026 (z = −6.0)?
- [ ] Is the equal-sample-size argument convincing? Is the 2024–26 placebo set a fair comparison, given that Period B is a different sample (it includes later-deleted posts)?
- [ ] Is the r/Vent control framed with its caveats (6 placebos; a daily-life focus)?
- [ ] Does the wording stay at "word use in posted reports"?
- [ ] Do the numbers match `report/A_act3_tables.md`, which is generated from the results?
