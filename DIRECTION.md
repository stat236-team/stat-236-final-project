# Project direction (agreed Nov 28, 2026)

> **What's in a dream? Structure and change in 100,000 r/Dreams reports, and what a published claim misses.**

**Deliverables:** an 8-page report (90% of the grade) and a webpage (10%, plus the class vote for bonus points). **Due Sun Dec 6, 2026.**

## 0. Key message and key findings

> **Dream reports are strikingly stable; the way people write them is not.**

1. **Dream types are locally real, globally mixed, and method-dependent** (Act 2). Recognizable motifs exist (teeth, snakes, deceased relatives, lucid dreaming), but 83% of reports mix types, and four ways of defining "type" barely agree (ARI ≈ 0.04).
2. **The pandemic entered dream posts by name** (Act 3). A handful of words moved more than any word in an ordinary year (largest z = 10.5 vs. at most 7.9). These mentions are more often waking-life context than dream content (about 30% vs. 9%).
3. **Beyond those words, the language of dream reports barely moved.** Once sample size and post-2020 drift are accounted for, there's no broad change, and a power analysis bounds what we could have missed. Under the same test, a waking-life community (r/Vent) shifted broadly.
4. **The biggest shift in dream writing of the decade came from AI writing tools, not the pandemic.** From Nov 2024, em dashes rose 6.4× and AI-style intensifiers (*genuinely, incredibly, unsettling*) spread across thousands of authors, at z = 16.2 at COVID's sample size. At least about 4% of recent reports carry this fingerprint.
5. **Platforms manufacture trends.** A new "Nightmare" flair relabeled nightmares rather than revealing more of them; the archive's deletion policy and flair filters change who is in the sample. Placebo calibration at equal sample size is what separates real change from these artifacts.

**Implications:**
- **For dream science:** partial support for the continuity hypothesis. Waking events enter dreams explicitly, but the overall vocabulary of dreams stays put.
- **For computational social science:** platform design and AI writing assistants now shape personal text, so trend claims need placebo calibration.
- **For Das et al. (2025):** their uncalibrated post-COVID trends overstate what can be attributed to dreams.

## 1. The story in one paragraph
Reddit's r/Dreams holds about 100,000 usable dream reports per four years. A published study (Das et al. 2025, *EPJ Data Science*) used it to claim that dreams changed after COVID, based on smoothed topic trends with no statistical test. We ask three questions in order:
1. **Can these data be trusted, and where do they mislead?**
2. **Do dreams come in types?**
3. **Did COVID change what people dream, beyond the normal year-to-year drift of an online community?**

Along the way we show what STAT 236 methods (Higher Criticism, SCORE, Mixed-SCORE, Topic-SCORE) need in order to work on real, drifting text data.

## 2. Three acts

### Act 1: Data and traps
- **Question:** what are the data, and what can go wrong?
- **Content:**
  - r/Dreams 2016–2026 from the Arctic Shift archive (team Drive folder).
  - Cleaning rule: not removed, at least 30 words.
  - **Main window Jan 2016 to Jun 2023.** After July 2023 the archive keeps posts authors later deleted, so later data are only used to compare directions.
- **Traps to document:**
  - Flair isn't comparable across years (95% unlabelled in 2016).
  - Removals rose.
  - Posts got about 20% shorter.
  - The posting population changed (slang and therapy words, question posts doubling).
  - Curly-apostrophe tokenization.
- **Descriptives:** what people dream about (motifs, tone, people), and long-run change 2016 → 2022, length-adjusted.

### Act 2: Structure (do dreams have types?)
- **Hypotheses:**
  - **H2a:** dream reports form discrete types. *Expected and so far found: partly. A few sharp specialist types exist, but most posts are mixtures.*
  - **H2b:** different ways of defining similarity recover the same structure. *Expected and so far found: no (ARI ≈ 0.04).*
- **Methods:**
  - SCORE on a semantic post network (degree-corrected).
  - Mixed-SCORE memberships.
  - Topic-SCORE themes.
  - PPMI word co-occurrence network with SCORE.
  - Choice of K: eigengap (K = 5) vs. the controlled comparison (K = 12), plus split-half stability.
- **Headline:** dream types are **locally real, globally mixed, and method-dependent.**

### Act 3: Change (did COVID change dreams?)
**Hypotheses:**

| # | Hypothesis | Evidence so far |
|---|---|---|
| H3a | COVID onset (Mar–Jun 2020 vs. 2019) shifts dream-report language beyond ordinary year-to-year change | ✅ **As a few literal words:** largest single-word z = 10.5, vs. at most 7.9 in any ordinary year at equal size; beats every placebo even subsampled (20 of 20). ⚠️ **As a broad shift:** beats the 35 pre-COVID placebos at natural size (HC+ 10.6 vs. 6.9), but only 35% of the time at equal size, and ranks 10th of 25 against recent ordinary years at COVID's exact sizes |
| H3b | The word-level shift is rare and strong: a few event words | ✅ HC+ peaks at 12 words (0.15% of the vocabulary): quarantine, covid, coronavirus, pandemic, virus, lockdown |
| H3c | A broader content shift remains after removing event words | ❌ Words: no. Inside the placebo range (empirical null 2.4, p = 0.11); 1 of 8 robustness variants; rank 15 of 25 vs. recent years. Power: +20% on 300 words or +35% on 100 words would have been detected. ⚠️ Themes and meaning (§4.5): to recheck at equal size |
| H3d | Nightmares increased | ❌ No. SESTM index flat; the word *nightmare* fell among posts without the new "Nightmare" flair (10.5% → 8.6%): relabeling, not more nightmares |
| H3e | New dream types emerged | ❌ No (themes matched better across COVID than across a placebo year) |
| H3f | Low-rank topic models miss the rare/strong signal | ✅ No pandemic topic in LDA or Topic-SCORE |
| H3g | The Ukraine invasion (Feb 2022) shifts dream language beyond placebos at month scale | ⚠️ Only literally: ukraine, russia, putin, war. Without 23 war words, plain HC+ is inside the placebo range (p = 0.33) |
| H3i | The non-literal shift is Reddit-wide (control subreddit shifts the same way) | ❌ No. r/Vent shifts broadly (life words: risk, grocery, cancelled ↑; school, interview ↓) while r/Dreams doesn't; small shared component (r = 0.09 vs. ≤ 0.03 in placebo years) |
| H3j | AI writing tools changed how dreams are written (after ChatGPT, Nov 2022) | ✅ Em dash 0.8% → 5.1% of posts (6.4×), first doubling in Nov 2024; z = 16.2 at COVID's size (COVID's largest word: 10.5). Not keyboards ("--" flat), not a few authors (3,631 authors), not slang (43% rarer in em-dash posts); AI-style intensifiers co-occur 2.6–4.5× (`results/act3/ai_markers.json`). A naive 2025–26 analysis would find "eerier" dreams (eerie lexicon z = 6.6); dropping just the 5% of em-dash posts cuts the top rising words' z by 22% (random drop: 0%) (`ai_eerie_check.json`). Platform-wide: r/Vent jumps in the same year (1.2% → 4.2%, z = 12.4; both flat 2021–22), but less than r/Dreams (4.2× vs. 6.9× the 2022 level) (`ai_markers_vent.json`) |
| H3h | Year-over-year drift is the same before and after 2020 | ❌ No: after the empirical null, 9 of 12 windows starting in 2022 exceed every pre-COVID placebo. Pre-COVID placebos understate later drift |

**Final analyses for Act 3** (code: `src/act3_change.py`; results: `results/act3/`; draft: `report/04_act3_change.md`):

| ID | Analysis | Owner |
|---|---|---|
| A3.1 | ✅ HC over **all** calendar-matched 4-month year-pairs in 2016–Jun 2023. The placebo distribution uses pre-COVID pairs (2017 vs. 2016, 2018 vs. 2017, 2019 vs. 2018). Report COVID's rank and empirical p-value | Sumin |
| A3.2 | ✅ The same comparisons calibrated with an **empirical null** (`src/hc_adjusted.py`), as a second calibration next to the placebo distribution. The PC-adjusted HC was also tried and is unreliable here (see §5) | Sumin (with Mert's code) |
| A3.3 | ✅ Event vocabulary removed; classify each signal as rare/strong vs. dense/weak (i\*/N) | Sumin |
| A3.4 | ✅ **Composition checks:** dream-narrative posts only; question-style posts excluded; power check with random subsamples. (Same-author cohorts: see Ingrid's Direction 2) | Sumin |
| A3.5b | ✅ Equal-size and post-2023 placebos; largest single-word z; detection-power simulation; robustness (window, vocabulary, α₀); nightmare/flair check; PC-adjusted diagnostic; website data (`src/act3_extensions.py`) | Sumin |
| A3.5c | ✅ Control subreddit r/Vent (2017–2021): waking-life posts changed broadly in word use at COVID onset (also without pandemic words); dream reports didn't (`results/act3/act3_control_vent.json`) | Sumin |
| A3.5e | ✅ AI-writing markers 2016–2026 with checks for keyboards, author concentration, length and slang; size-matched z vs. COVID (`act3_extensions.py ai_markers`) | Sumin |
| A3.5f | ✅ "Eerier dreams?" pseudo-trend: naive 2025–26 word trends with and without em-dash posts, random-removal control (`act3_extensions.py eerie`; Table A3.9) | Sumin |
| A3.5g | ✅ AI markers in r/Dreams vs. r/Vent, Mar–Jun 2019–2026, at a common sample size (`act3_extensions.py vent_ai`; Table A3.10) | Sumin |
| A3.5d | ✅ Context vs. dream content of pandemic mentions (heuristic): about 30% waking-life context, 9% inside the dream, 4% both, 57% ambiguous (`results/act3/act3_context_vs_dream.json`) | Sumin |
| A3.5 | ✅ Ukraine: Mar–Jun 2022 vs. 2021 (and vs. 2019, to skip the COVID years), against the same placebo distribution | Sumin |
| A3.6 | Theme- and meaning-level COVID shift, later pandemic phases, homogenization, nightmare index, emergence (`pilot3/`) | Ingrid |

### Methods thread (runs through all acts)
- **HC under drift:** a plain permutation null rejects for every pair of years; we use placebo calibration and an empirical null.
- **Topic-SCORE:** it needs vocabulary pruning; Lecture 13 length normalization vs. ours; NMF anchor words and LDA as comparisons; K chosen by stability because the scree plot has no elbow.
- **SCORE vs. Mixed-SCORE:** hard communities hide mixtures.

## 3. Report: sections and owners

Drafts go in **[`report/`](report/)**, one file per section. Each file lists what it must include and which results files to use.

Target about **8 pages** of main text (12 pt, single spacing), plus references and appendix.

| § | Section | Pages | Owner | Must include | Inputs |
|---|---|---|---|---|---|
| 0 | Abstract | 0.2 | Keyu (written last) | Headline + one result per act | All |
| 1 | **Introduction** | 0.8 | **Sumin** | Das et al.'s claim and its gap; why r/Dreams; the three questions; contributions | Part 1 of README |
| 2 | **Act 1: Data and traps** | 1.2 | **Mert** | Corpus, cleaning rule, main window; traps table; descriptive motifs and tone; long-run change (length-adjusted) | `results/report/`, `results/explore/`, `src/check_data.py` |
| 3 | **Act 2: Structure** | 2.0 | **Ingrid** | Networks and methods (SCORE, Mixed-SCORE, Topic-SCORE, PPMI); K choice; communities; mixedness; agreement (ARI/NMI); figure from the Atlas | `pilot3/results/community_*`, `site/` |
| 4 | **Act 3: Change** | 2.5 (proposed 3.0) | **Sumin** (4.1–4.5), **Ingrid** (4.6) | 4.1 Test design. 4.2 The pandemic entered by name. 4.3 No broad change beyond it (power). 4.4 Waking life vs. dream reports (r/Vent), platform artifacts. 4.5 AI writing tools. 4.6 Themes, meaning, nightmares, emergence | `results/act3/`, `pilot3/results/d1_*`, `sestm_*`, `emergence_*` |
| 5 | **Methods lessons** | 0.5 | **Mert** | HC calibration under drift; Topic-SCORE normalization and pruning; K by stability | `src/hc_adjusted.py`, `results/course_methods/` |
| 6 | **Discussion and limitations** | 0.8 | **Keyu** (with input from all) | What the three acts add up to; what Das et al. miss; limitations (Reddit ≠ all dreamers, removals, the archive change, composition, possible AI-written text); future work (control subreddit, difference-in-differences) | All |
| A | Appendix: robustness and reproducibility | — | **Mert** | Robustness tables (filters, window length, α₀); how to reproduce; data access | `src/robustness_samples.py`, README |
| — | **Website** | — | **Keyu** | Atlas (Act 2) + COVID panel (Act 3: placebo bars and keyword timeline) | `site/`, `results/act3/` |
| — | **Final edit and number check** | — | **Keyu + Sumin** | One voice; every number traced to a file in `results/` or `pilot3/results/` | — |

**Writing rules**
- **Every number in the report must come from a committed results file.** Cite the file in a comment or footnote while drafting.
- **Figures:** one main figure per act (at most 5 in the main text). Use the same colors as the website.
- **Code isn't included in the report.** Explain implementation choices instead: K, windows, thresholds, defaults used (rubric: methodology and reproducibility).
- **Privacy:** aggregates only, with no quotes from posts.

## 4. Internal cross-review
Each section gets one reviewer who didn't write it. Reviewers check that claims match the numbers, that methods are explained well enough to reproduce, and that the section answers its act's question.

| Section | Reviewer |
|---|---|
| Introduction, Act 3 (4.1–4.4) | Mert |
| Act 1, Methods lessons, Appendix | Ingrid |
| Act 2, Act 3 (4.5) | Sumin |
| Discussion, Abstract | Everyone (quick read) |

## 5. Timeline (today: Sat Nov 28)

| Date | Milestone |
|---|---|
| **Sat Nov 28 – Sun Nov 29** | Everyone gets the data from the team Drive folder into `data/dreams/raw/`. **Data freeze** (Mert posts the final month list and `check_data` output). Final K choice for Act 2 (Ingrid). *Done:* team Drive data verified (129 months, 399,952 posts, counts match the manifest); Act 3 runs A3.1–A3.5 (Sumin); §1 and §4.1–4.4 first drafts in `report/`. |
| **Mon Nov 30 – Tue Dec 1** | Section drafts and final figures (each owner). Website COVID panel (Keyu). |
| **Wed Dec 2** | **Full draft assembled** (Keyu), using `python report/build_draft.py`. |
| **Thu Dec 3** | Cross-review (table above) with `report/REVIEW_CHECKLIST.md`. Number check against results files. |
| **Fri Dec 4** | Revisions; website polish. |
| **Sat Dec 5** | Final read-through; reproducibility check from a fresh clone. |
| **Sun Dec 6** | **Submit** report and webpage link. |

## 6. Rubric map

| Rubric criterion (weight) | Where we earn it |
|---|---|
| Problem formulation (10%) | Intro: a published, untested claim; three clear questions |
| Methodology and technical understanding (25%) | Act 3 test design; Act 2 SCORE / Mixed-SCORE; Methods lessons |
| Results and analysis (25%) | Calibrated COVID result; structure results; robustness appendix |
| Intellectual contribution and insight (15%) | Literal vs. content; methods disagreeing as a finding; what calibration changes about a published claim |
| Organization and clarity (10%) | Three-act structure; one figure per act |
| Reproducibility (5%) | Repo, README, data access, results files |
| Webpage (10%) | Dream Community Atlas + COVID panel |

## 7. Open decisions
- [ ] Report format: Overleaf (LaTeX) or Google Doc? Decide by Nov 30 so drafts land in one place.
- [ ] **Title (proposed):** "Stable dreams, shifting descriptions: what 300,000 Reddit dream reports reveal about structure, the pandemic and AI." It keeps the three acts and states the key message. Keep the agreed headline if the team prefers.
- [ ] **Page reallocation (proposed),** to give the new AI finding room: Abstract 0.2, Intro 0.9, Act 1 1.2, Act 2 1.7, Act 3 3.0 (Sumin 2.2 incl. figure, Ingrid 0.8), Methods lessons 0.4, Discussion 0.6 = 8.0.
- [ ] Ukraine (A3.5) in the main text, or the appendix if the result is null and short?
- [x] Control subreddit: done with r/Vent (Act 3, §4.4). r/LucidDreaming could be added as a dream-community replication if time allows.
