# STAT 236 Dream Project — Agent Handoff

Read this file before changing code, results, report text, or the website.

## Project goal

Analyze public r/Dreams submissions longitudinally while separating changes in dream
content from changes in Reddit composition, archiving, and writing style. The final product
is an approximately eight-page STAT 236 report plus an interactive public website.

The defensible headline is:

> Dream reports are comparatively stable, while the way people write them changes. A
> broad writing-distribution shift appears after November 2024, but the observational data
> cannot identify individual AI-written posts or uniquely attribute the shift to AI.

## Repository and deployment

- Team repository: <https://github.com/stat236-team/stat-236-final-project>
- Public website: <https://stat236-team.github.io/>
- Public deployment repository: <https://github.com/stat236-team/stat236-team.github.io>
- Website source in this repository: `site/`
- Root `index.html` redirects to `site/`.
- Current AI-analysis review branch: `keyu-paper-ai`
- Review pull request: <https://github.com/stat236-team/stat-236-final-project/pull/3>

The public website currently predates the new AI robustness work. Do not imply that PR #3
is already live until the site is explicitly rebuilt and deployed.

## Shared data contract

All sections must use the repository's shared loader and cleaning definitions. Do not create
a separately preprocessed corpus.

- Raw r/Dreams files: `data/dreams/raw/`
- Expected archive: 129 monthly `.jsonl.gz` files covering 2016–Sep 2026, plus manifest
- Expected raw posts: 399,952
- Expected clean posts: 313,470
- Period A: Jan 2016–Jun 2023, 161,920 clean posts
- Period B: Jul 2023–Sep 2026, 151,550 clean posts
- Clean post: not removed and at least 30 words after URL removal
- Loader/cache entry point: `src/explore.py::load_clean()`
- Validation loader supplied by the team: `load_dreams.py` outside the repository

Use Period A for content claims because the archive's deletion behavior changes in July
2023. Use Period B for the post-2023 writing/AI section. Comparisons spanning that boundary
must be presented as descriptive trends, not clean longitudinal content inference.

The raw data and caches are gitignored. Never commit or redistribute them.

## Privacy and reporting rules

- Commit only aggregate statistics, figures, and feature/word lists.
- Never put post text, quotations, usernames, unhashed author names, or post IDs in results,
  the report, the website, logs intended for sharing, or pull requests.
- Numbers in prose must come from committed result files, not memory or console output.
- Do not classify individual posts as AI-written.
- Phrase the post-2024 finding as a writing-distribution shift consistent with AI-mediated
  editing, not proof that AI caused it.

## Important source and result locations

- Data validation and shared cleaning: `src/check_data.py`, `src/explore.py`
- Longitudinal HC analysis: `src/act3_change.py`
- Existing extensions and controls: `src/act3_extensions.py`
- New post-2023 HC detector: `src/ai_hc_detector.py`
- New returning-author analysis: `src/ai_same_author.py`
- Existing AI-marker, r/Vent, and eerie results: `results/act3/`
- New robustness results and explanation: `results/ai/`
- Report drafts: `report/`; Keyu's Overleaf sections mirrored in `report/latex/`
- Interactive site: `site/index.html`, `site/styles.css`, `site/app.js`, `site/data.js`

## Reproduce the current Keyu experiment

From the repository root, after placing the shared data under `data/dreams/raw/`:

```bash
python src/test_hc_adjusted.py
python src/act3_extensions.py ai_markers
python src/act3_extensions.py eerie
python src/ai_hc_detector.py
python src/ai_same_author.py
python src/ai_rolling_cutoff.py
python src/ai_composition.py      # also writes ai_excess_vocab.json
python src/ai_calibration.py      # ~2.5 min; pre-ChatGPT calibration (current headline)
python src/fig_ai_section5.py   # Figure fig:ai (Section 6)
python src/fig_data_monthly.py  # Figure fig:data (Section 3), from results/data_check_monthly.csv
python src/fig_covid_main.py <dir>  # Figure fig:covid (Section 5); <dir> holds Sumin's act3 JSONs
```

Figure labels and captions are written for a reader outside the field: every axis says what is
counted, and every caption says how to read the panel and what it shows.

The r/Vent marker comparison is already committed at
`results/act3/ai_markers_vent.json`. To reproduce it, place the shared r/Vent monthly files
under `data/vent/raw/`, then run:

```bash
python src/act3_extensions.py vent_ai
```

## Current verified results

The canonical Period-A vocabulary contains 7,909 words. The **current** calibration is
`src/ai_calibration.py` → `results/ai/ai_calibration.json`. It compares Period B against
pre-ChatGPT Period-A placebos (2016-01..2022-11):

- one post per author per month
- median of 10 equal-size draws
- a common 6,000 posts per window, with 10,000 as a robustness tier
- pandemic and war words dropped

It reports theoretical HC+, empirical-null HC, max|z| and the empirical-null scale σ̂, a
dense-change index.

Headline split, Jul 2023–Oct 2024 vs Nov 2024–Sep 2026, against 45 Period-A placebos with the
same window lengths (16 and 23 months), at n=6,000. Each value is event [largest placebo]:

| Sample | HC+ | σ̂ | empirical-null HC |
|---|---|---|---|
| All posts | 9.1 [7.6] | 1.069 [1.058] | 3.9 [5.9] |
| No em-dash posts | 5.6 [8.7] | — | — |
| Restricted | 6.1 [6.9] | — | — |

Restricted means English, non-question posts, no em dash, and no style or AI words.

- **Dense shift:** with all posts, the shift beats every placebo in the dense statistics but
  not in the empirical-null HC.
- **What removes it:** dropping em-dash posts (about 5% of later posts) or using the
  restricted sample brings everything back inside ordinary drift.
- **Rolling cutoffs:** 49 Period-A pairs of 7-month blocks. HC+ exceeds every placebo at:
  - 8 of 17 cutoffs from Nov 2024 with all posts, against 1 of 9 before
  - 4 of 17 without em-dash posts
  - 0 of 17 for the restricted sample
  - at n=10,000: 11, 5 and 2 of 17
- **Power:** HC+ in the restricted sample detects +20% in 300 words or +10% in 1,000 words
  with power of at least 0.9.
- **Returning authors:** 3,189 people. Their em-dash share rises +1.56 pp (95% CI 1.01–2.13,
  from `ai_same_author.json`). Two pre-ChatGPT placebo splits give −0.06 pp and +0.23 pp,
  and both CIs cover 0.
- **Em-dash cutoff rule:** 1.5× / 2× / 2.5× / 3× the pre-ChatGPT maximum dates the break to
  2024-08 / 2024-11 / 2024-11 / 2025-02.
- **Excess vocabulary** (unchanged): +2.45 pp (95% CI 1.79–3.14) in non-em-dash posts. At
  least about 5–6% of post-cutoff posts carry AI-style changes (5.1–5.8%).
- **Flair:** the word "nightmare" steps up at the Nov–Dec 2020 Nightmare-flair launch (rolling
  z 4.29), not at COVID onset (−1.66). The SESTM index has no step there.

**Superseded** — do not cite in prose. These claims came from only three overlapping Period-B
placebos with an unmatched window length:

- empirical-null HC 57.3 vs 4.8
- 50.3 / 38.7
- rolling rank 15 of 26
- restricted 4.6 vs 5.1

The paper's AI section is now **§6** (§2 is related work); its appendix tables are B.7–B.9.

Read exact values from:

- `results/ai/ai_hc_detector.json`
- `results/ai/ai_same_author.json`
- `results/act3/ai_markers.json`
- `results/act3/ai_eerie_check.json`
- `results/act3/ai_markers_vent.json`
- `results/ai/ai_rolling_cutoff.json`, `ai_composition.json`, `ai_excess_vocab.json`
- `results/ai/ai_calibration.json` (current headline)
- Referee-style critique and remaining TODO list: `report/review_critique.md`

## Most valuable next analyses

1. ~~Rolling-cutoff falsification~~ (done: `src/ai_rolling_cutoff.py`).
2. **Full r/Vent HC comparison:** run the vocabulary-wide detector—not only marker trends—on
   the shared r/Vent data. This distinguishes a Reddit-wide writing shift from a shift more
   specific to r/Dreams.
3. ~~Platform/composition checks~~ (done: `src/ai_composition.py`; moderation change Jun–Sep
   2026 is in `results/data_check_monthly.csv`).

Do not add many exploratory analyses merely to increase volume. Prioritize calibrated
falsification tests that could overturn the headline.

## Git hygiene

- Preserve unrelated local work. The untracked `citation_pilot/` directory is unrelated to
  this branch and must not be staged, deleted, or modified.
- Work from the latest `main` and use a review branch.
- Run syntax checks, result assertions, and `git diff --check` before committing.
- Do not merge PR #3 or deploy the website without an explicit request from the user/team.

