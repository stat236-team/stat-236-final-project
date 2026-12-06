# Referee report on "What's in a Dream?" (Overleaf draft, 6 Dec 2026)

Written from the point of view of a statistics professor who works on sparse, large-scale
inference. Each item says **what is wrong or unexplained**, **why it matters**, and **what was
done**. Items in Keyu's sections (§2 Related work, §6 AI and platform, Tables B.7–B.9) were
fixed directly, with new analyses where needed. Items in teammates' sections were left to their
owners as red `\review{...}` notes inside the text (they disappear with `\draftfalse`).

Severity: **[M]** major (affects a claim), **[m]** minor (clarity, motivation or consistency).

---

## A. Paper-wide inferential issues

1. **[M] Placebo "p-values" from overlapping windows are not valid 1/(n+1) p-values.**
   §5 uses 35 lag-1 year-pairs whose 4-month windows slide by one month, so neighbouring
   placebos share most of their posts. A rank among dependent placebos is not uniform under the
   null, and "p = 1/36 = 0.028" overstates the evidence; the Discussion itself says 35
   overlapping placebos "act like about 10", which would make the smallest attainable p about
   0.09. *Action:* red note in §5 asking for (a) the number of non-overlapping placebos and the
   p-value they allow, or (b) describing the result as "beats every placebo" without a p-value.
   §6 now reports both the full overlapping set and states that it is not a valid p-value.

2. **[M] The empirical null absorbs a dense shift, so "no broad change" needs the null scale.**
   The empirical-null HC re-centres and re-scales all z-scores by (δ̂, σ̂) fitted to the bulk.
   If many words move a little at once, the bulk widens (σ̂ > 1) and the standardized HC no
   longer sees it. The two calibrations in the paper therefore answer different questions:
   theoretical-null HC⁺ responds to sparse *and* dense change; empirical-null HC only to sparse
   change beyond the bulk. In §6 the old headline used only the empirical-null version, and the
   restricted test reported "HC 4.6, inside the placebo range" while its theoretical HC⁺ was
   10.8 against a placebo maximum of 3.9 and σ̂ was 1.08 against ≤ 1.02. COVID onset in §5 has
   σ̂ = 1.07 (act3_results.json), and placebo σ̂ is not reported. *Action:* §6 rewritten to
   report σ̂ and theoretical HC⁺ next to the empirical-null HC; red note in §5 to report placebo
   σ̂ so readers can tell "no sparse change" from "no change".

3. **[M] Word-level z-statistics are correlated; the HC null assumes independence.**
   HC's null calibration assumes independent p-values; word indicators within a post are
   strongly dependent, which widens and correlates the z-scores (Efron 2007). The paper's fix,
   placebo calibration, is correct but is never stated as the reason. *Action:* §6 states it;
   red note in §5; related work now cites Efron (2007) and Hall & Jin (2010).

4. **[M] Placebos must match the event in sample size *and* time between windows.**
   Drift accumulates with time. §6's old headline compared windows 16 and 23 months long
   (centres about 19.5 months apart) with 7-month placebo blocks (7 months apart), which favours
   the event even at equal n. *Action:* new Period-A placebos with the same window lengths
   (`ai_calibration.py`, part 2). Red note in §5 for "two years on" (2021 vs 2019, lag 2), where
   the placebos come only from before 2020 although the Discussion says drift speeds up after
   2020.

5. **[M] One post per author per *window* (rule iv in §3) vs per author per *month* (§5–§6).**
   With 4-month windows an author can contribute up to four posts, so posts are not
   independent; placebo calibration absorbs this but the text must say which rule is used.
   *Action:* red note in §3; §6 states its rule and why.

6. **[M] Section summaries contradict §4.** The Abstract and Introduction describe four types
   (everyday, sleep and lucid, romance, teeth) and "68–94% of reports are blends with eight or
   more types"; §4 now uses K = 5 (adventure, lucid/everyday, nightmares, romance, teeth) with
   20.5% mixed. The story guide in macros.tex also says four. *Action:* red notes in the
   Abstract and Introduction (owners: all / Mert).

7. **[M] Motivation gap between §4 and §5.** §4 ends "with no clean fine-grained types, §5
   tests change word by word", but §4 *did* find coarse types. A reader will ask why §5 does
   not test whether type shares changed at COVID, the natural use of §4. The parked note in
   04_covid.tex says such tests exist (pilot3 d1/d2). *Action:* red note in §5 (one sentence
   on the type-share test or why it is not used).

8. **[m] Methods referenced but never defined.** SESTM (in §6, fixed) and PC-adjusted HC (in the
   Discussion, flagged). Every method named in the paper needs one sentence and a citation.

9. **[m] Appendix tables print their number twice** ("Table 5: Table B.7."). *Action:* table
   counter reset to B.1, B.2, … in the appendix; manual numbers removed from the captions
   (placeholder offset kept for Sumin's B.1–B.6). Appendix now prints B.7–B.9 (Keyu) and
   B.10 (sensitivity, Mert).

9b. **[m] Main-text Tables 1, 2 and 4 printed after the References.** Table 1 (`tab:traps`,
    §3) was a one-column `table[t]` taller than a top float may be, so it could never be
    placed; LaTeX keeps tables in order, so every later table queued behind it. *Action:*
    Table 1 is now `table*` (full width), with a comment in `02_data.tex`; all main tables are
    back in the body. Mert may restyle it.

10. **[m] Paper length.** About 17 pages before the References (two-column, with review notes) against an 8-page target. Owners
    should cut to budget once content is final.

## B. Choices that must be motivated (numbers the reader cannot check)

| Where | Choice | Status |
|---|---|---|
| §3 | 30-word minimum | motivated, with 20/50 sensitivity ✓ |
| §3 | ten length bins, 2018 vs 2022, the 14 features | bins and years motivated; how the 14 features were chosen is not → red note |
| §3 | relative changes in Table B.10 (formerly B.9) have no uncertainty | red note: add bootstrap intervals or post counts per cell |
| §4 | k = 20 neighbours | rule given; which K was used while choosing k, and how the directed kNN graph was symmetrized, are not → red note |
| §4 | K = 5 | eigenvalue plateau plus interpretability; needs the scree plot or a stability criterion → red note |
| §4 | τ = 0.5 | well motivated ✓ |
| §4 | stability threshold 0.85, refit on weight ≥ 0.6, 2,000-post minimum | not motivated; refitting on a subset of the same posts overstates stability (a split-half refit is the honest check) → red note |
| §4 | 4,067-word vocabulary (≥ 0.2%) vs 7,909 words (≥ 100 posts) in §5 | two vocabularies, never reconciled → red note |
| §4 | "values from 3 to 7 fit about equally well"; "most typical run" | criterion not given → red note |
| §5 | α₀ = 0.5, vocabulary ≥ 100 posts and ≤ 50%, 4-month windows, lfdr 0.2, 120 bins/6 knots | mostly stated; α₀ and window length need a reason (robustness variants exist) → red note |
| §5 | length-standardized z | the formula is not in the text (stratified difference with pooled-bin weights) → red note |
| §6 | 7-month blocks | **now motivated** (longest block giving several pre-cutoff pairs in Period B; same design in the Period-A reference) |
| §6 | Nov 2024 cutoff ("twice the pre-ChatGPT maximum") | **now with sensitivity**: 1.5× → Aug 2024, 3× → Feb 2025; rolling cutoffs cover all |
| §6 | 6,000 posts per block | **now motivated** (largest size available in ≥ 43 pre-ChatGPT placebos), 10,000 as robustness |
| §6 | 10/20 draws, medians | stated |
| §6 | five AI words, 12 style features, eerie lexicon | provenance now stated honestly (chosen before the vocabulary-wide tests, not pre-registered) |
| §6 | excess-vocabulary thresholds (lift ≥ 2, rise ≥ 30%) | stated with sensitivity (70 and more words give the same result) |

## C. Keyu's sections — problems found and fixed

### §2 Related work
- Takeaway box removed (takeaways belong to the main sections).
- Added the sparse-inference work the methods rest on: Donoho & Jin (2015) on HC for rare and
  weak effects, Hall & Jin (2010) on HC under correlated noise, Efron (2007) on correlation and
  the empirical null, and in-time placebos from the synthetic-control literature (Abadie et al.
  2015), which is what our placebo calibration is.
- The novelty statement now says exactly what is new.

### §6 AI and platform
1. **[M] Only three placebos, sharing six of seven months.** "Largest placebo 4.8" was in effect
   one placebo. *Fixed:* a reference distribution of 49 pre-ChatGPT adjacent-block pairs
   (43 for the restricted variant) at a common size, plus 45 placements of the headline's
   window lengths.
2. **[M] Empirical null hid a dense shift** (item A2). *Fixed:* every comparison now reports
   theoretical HC⁺, empirical-null HC, max|z| and σ̂. Result: with all posts the post-2024 shift
   exceeds every pre-ChatGPT placebo in the dense statistics; removing the em-dash posts (about
   5% of later posts) brings every statistic back inside the placebo range.
3. **[M] Time-gap mismatch in the headline split** (item A4). *Fixed* with matched-length
   placebos.
4. **[M] "Inside the placebo range" without power.** *Fixed:* power grid planting rises of
   10–100% in 3–1,000 words into real placebo pairs.
5. **[M] "The em dash breaks sharply at Nov 2024" was partly circular,** because the cutoff was
   defined from the em-dash series. *Fixed:* stated as a change-point estimate, with the rule's
   sensitivity.
6. **[M] Returning-author rise had no placebo.** *Fixed:* two pre-ChatGPT splits with the same
   window lengths give −0.06 and +0.23 points, both with CIs covering 0, against +1.56.
7. **[M] Flair relabelling evidence was mechanical** (the share of "nightmare" among posts
   *without* the Nightmare flair must fall once the flair takes nightmare posts), and SESTM was
   never defined. *Fixed:* the word steps up when the flair appears (largest rolling z at the
   Nov–Dec 2020 cutoffs), not at COVID onset (z = −1.7), while the SESTM index, which excludes
   the word, has no step; SESTM defined and cited.
8. **[m] Removing em-dash posts conditions on a marker of the treatment.** Stated as a
   limitation.
9. **[m] Excess-vocabulary logic not explained.** Why the excess share is a lower bound, why
   authors (not time) are held out, and the pre-cutoff counterfactual are now stated.
10. **[m] Inconsistent ratios** (6.4× vs 6.9× vs 4.2×) came from different baselines. *Fixed:*
    one baseline per comparison, named.
11. **[m] "Markers fixed in advance"** overstated pre-registration. *Fixed* wording.
12. **[m] "At COVID's sample size"** did not give n. *Fixed.*

## D. Remaining TODO list (after this pass)

Dec 6, third pass (motivation and figures):
- Every section now opens by saying why it is needed and ends by handing off to the next.
  Insertions in teammates' sections (§3 Mert, §4 Ingrid, §5 Sumin) are wrapped in `\kadd{}`,
  teal in draft mode and plain black in the final version: owners, please check, edit and
  remove the wrapper.
- Figures: Fig. 1 (`src/fig_data_monthly.py`) and Fig. 5 (`src/fig_covid_main.py`, same data
  as `fig_act3_main.png`) were redrawn with plain-language axis labels; Fig. 6 relabelled. All
  six captions now say how to read the panel. Fig. 5 is `[!tp]` and Fig. 6 sits before the §6
  text, so both now land next to their sections, not after the References.
- §6 was condensed on Overleaf by a parallel session (14.9k to 6.2k characters); the motivation
  pass was applied to the condensed text, not by restoring the longer version.
- New references: `liang2023detectors`, `sadasivan2023detect` (why no per-post detector),
  `nielsen2003typical` (typical dreams, motivating §4).
- Length: the PDF is 24 pages (References from p. 18) against an ~8-page target.

Dec 6, second pass:
- The Abstract and Introduction are rewritten. Terms are defined at first use (continuity
  hypothesis, sparse/dense change, HC, placebo, empirical null, flair, pure post, em dash).
  Six references were added (Hall & Van de Castle 1966; Domhoff 2003; Ruths & Pfeffer 2014;
  Lazer et al. 2014; Proferes et al. 2021; Bertrand et al. 2004). The introduction ends with four
  numbered contributions, each set against related work.
- The `\src{…json}` tags no longer print. One repository link replaces them.

Every item below also appears as a red `[Review: …]` note at the place it applies in the
Overleaf draft. The notes are printed only while `\drafttrue` is set in `main.tex`.

**Sumin (§5 COVID; Tables B.1–B.6)**
1. Replace the placeholder `\todo` lines with Tables B.1–B.6, then delete the
   `\addtocounter{table}{6}` line in `B_tables.tex`.
2. Placebo dependence (A1). Report how many placebos do not overlap and the p-value that
   number allows, or drop "p = 1/36" in favour of "beats every placebo".
3. Report σ̂ for the placebos next to COVID's σ̂ = 1.07 (A2), so readers can tell "no sparse
   change" from "no change".
4. Give the formula for the length-standardized z: stratified difference with pooled-bin
   weights.
5. Give reasons for α₀ = 0.5 and 4-month windows; the robustness variants exist in
   `act3_robustness.json`.
6. Lag-2 placebos ("two years on") come only from before 2020. State this, and say that
   drift speeding up after 2020 makes the test anti-conservative.
7. ~~Why words rather than type shares (A7)~~: done in the first sentence of §5.
8. Validate the context-vs-dream heuristic. The r/Vent placebo count only allows p ≥ 1/7.

**Ingrid (§4 Structure)**
1. Evidence for K = 5: a scree plot or a stability criterion. Also give the criterion behind
   "values from 3 to 7 fit about equally well" and "the most typical run".
2. Say which K was used while choosing k = 20, and how the directed kNN graph was made
   symmetric.
3. Stability check: refitting on posts with weight ≥ 0.6 reuses the same posts. Use a
   split-half refit instead, and give reasons for the 0.85 threshold and the 2,000-post
   minimum.
4. Reconcile the 4,067-word vocabulary with the 7,909-word one used in §5–§6.
5. ~~`[Owner: Ingrid]` plain text~~: done (now uses `\owner`).
6. ~~Hand-off into §5 (A7)~~: done. Type shares are not a stable outcome because borders depend
   on the method (ARI 0.06), so §5 tests words. The same sentence now opens §5.

**Mert (§1 Introduction, §3 Data; Table B.10)**
1. ~~Type count in Abstract/Introduction (A6)~~: done. Keyu rewrote the Abstract and §1 on
   Dec 6, and the story guide now says five types. Mert, please review §1.
2. ~~Rule (iv) wording (A5)~~: done. It now reads one post per author per month whenever periods
   are compared; the takeaway was updated to match.
3. Add uncertainty to Table B.10: bootstrap intervals or post counts per cell.
4. Say how the 14 features were chosen, and resolve the "within 2 points" ambiguity
   (percentage points or percent).
5. Table 1 is now `table*` to fix float placement. Restyle it if wanted.
6. ~~Website and repository URLs~~: done (`\siteurl`, `\repourl`). The repository is
   still private; the team has decided to make it public before submission, so the link stays.

**Keyu (§2, §6; Tables B.7–B.9)**
1. The website (`site/`) still shows the old 57.3 headline. Rebuild it from
   `ai_calibration.json` before any deployment, and only on the team's request.
2. The PR #3 description is out of date. Update it to the calibrated result.
3. Optional calibrated falsification: run the full vocabulary-wide detector on r/Vent
   (CLAUDE.md next-analysis 2).

**All**
1. The Discussion needs an owner and a rewrite. PC-adjusted HC is never defined, so define it
   or cut it.
2. The Abstract is drafted (Dec 6). Re-check its numbers once §4–§6 are final.
3. Cut to about 8 pages. The draft is 22 pages with references, appendix and review notes,
   and about 17 before the References.
4. Make `stat236-team/stat-236-final-project` public before submission (team decision, Dec 6).
   Checked Dec 6. No raw posts, caches or Arctic Shift downloads appear anywhere in the history.
   The tracked `data/` files are aggregates; `data/raw/` holds the CC BY 4.0 Figshare files from
   Das et al. (2025), with attribution in its README. Two things become public with the history:
   - The unrelated `citation_pilot/` was committed to `main` on Nov 12 (89e7b17) and removed on
     Nov 26, so it stays in the history.
   - Every commit's author email becomes visible.
5. Settle the title. Switch to `\draftfalse` for submission, which hides every red note and
   `\todo`.
