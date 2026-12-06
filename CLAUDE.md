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
```

The r/Vent marker comparison is already committed at
`results/act3/ai_markers_vent.json`. To reproduce it, place the shared r/Vent monthly files
under `data/vent/raw/`, then run:

```bash
python src/act3_extensions.py vent_ai
```

## Current verified results

The canonical Period-A vocabulary contains 7,909 words. The post-2023 detector compares
Jul 2023–Oct 2024 with Nov 2024–Sep 2026 using one post per author per month, equal sample
sizes across 20 seeded draws, post-length standardization, and adjacent Period-B placebos.

- Full empirical-null HC: 57.3; largest adjacent Period-B placebo: 4.8
- Remove all 12 style features and five prespecified AI-associated words: 50.3; largest
  placebo: 4.3
- Remove every em-dash post: 38.7; largest placebo: 5.1
- Returning authors in both windows: 3,189
- Mean within-author em-dash-share change: +1.56 percentage points
- Paired bootstrap 95% CI: +1.01 to +2.13 percentage points
- Planted-shift self-test: passed
- At the smallest placebo size (20,851/window): HC 26.8 / 21.6 / 15.1 (full / no style-AI /
  no em-dash posts), so the full-size 57.3 is inflated by window size
- Rolling cutoff (26 cutoffs, 7-month blocks): Nov 2024 ranks 15th of 26 on HC; only the
  em-dash single-feature |z| (17.5) ranks 1st. The broad shift is gradual, not a sharp break
- Restricted detector (English, non-question, no em dash, no style/AI words, n=16,145):
  HC 4.6, inside the placebo range (largest 5.1)
- Held-out excess vocabulary: +2.45 pp (95% CI 1.79–3.14) in non-em-dash posts; at least
  about 5–6% of post-cutoff posts carry AI-style changes (5.1–5.8% across thresholds)

Read exact values from:

- `results/ai/ai_hc_detector.json`
- `results/ai/ai_same_author.json`
- `results/act3/ai_markers.json`
- `results/act3/ai_eerie_check.json`
- `results/act3/ai_markers_vent.json`
- `results/ai/ai_rolling_cutoff.json`, `ai_composition.json`, `ai_excess_vocab.json`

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

