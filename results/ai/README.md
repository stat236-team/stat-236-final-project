# Post-2023 writing experiment: review notes

These files extend the already-committed marker, r/Vent, and “eerie dreams” analyses in
`results/act3/`. They use the same `load_clean()` corpus, cleaning rule, Period A vocabulary,
and seeded one-post-per-author/month sampling as the other longitudinal experiments.

## Main new result

Comparing Jul 2023–Oct 2024 with Nov 2024–Sep 2026 within Period B, the median
empirical-null Higher Criticism statistic is **57.3**. The largest of three adjacent,
pre-shift Period-B placebo comparisons is **4.8**. The event remains far outside the
placebo range when we:

- remove all 12 style features and five prespecified AI-associated words: **50.3** versus
  a largest placebo of **4.3**;
- remove every post containing an em dash: **38.7** versus a largest placebo of **5.1**.

At full window size this looks like a broad change in the distribution of writing features
after November 2024. The calibration checks below show that most of it is window size,
markers, language and post type, and that the change is gradual rather than a sharp break.
It does **not** establish that AI caused the change and is not an individual-post AI detector.

The paired-author check includes **3,189** people who posted in both windows. Their mean
within-author em-dash share increased **1.56 percentage points** (paired bootstrap 95% CI:
**1.01–2.13**), so author turnover alone does not explain the punctuation change.

## Calibration checks (added Dec 2026)

**Window size.** Subsampling the headline windows to the smallest placebo size (20,851 posts
per window) gives empirical-null HC of **26.8** (all features), **21.6** (no style/AI words)
and **15.1** (no em-dash posts). The full-size 57.3 is inflated by sample size.

**Rolling cutoff** (`ai_rolling_cutoff.json`). Repeating the test at all 26 cutoffs from
Feb 2024 to Mar 2026 with 7-month blocks on each side, November 2024 ranks **15th of 26**
(HC 6.1 vs. 4.9 for the largest earlier cutoff). Without style/AI words (4.4 vs. 4.5) or
em-dash posts (5.1 vs. 6.2) it lies inside the range of earlier cutoffs. The largest single
feature change (em dash, |z| = 17.5) does rank **1st** at November 2024. The largest HC values
come around Feb 2025 and in 2026, when moderation changed (removal 7.8–11.2% in Jun–Aug 2026).

**Composition** (`ai_composition.json`). After the cutoff, likely-Spanish posts rise from
0.04% to 0.52%, posts have 23% more paragraphs and are 7% longer, while question-style posts
barely change (22.4% vs. 21.6%).

**Restricted detector.** On English, non-question posts without an em dash, with style
features and AI words removed, HC at equal size (16,145 per window) is **4.6**, inside the
placebo range (largest **5.1**). Beyond markers, language and post type, dream vocabulary
moved no more than between adjacent half-years.

**Excess vocabulary** (`ai_excess_vocab.json`). Authors are split at random. On one half we
select 358 words concentrated in em-dash posts after Nov 2024 that also rose. On the other
half, among posts *without* an em dash, the share using any of them rose **+2.45 pp**
(95% CI 1.79–3.14). Matched random word sets moved −0.01 pp (median; max 1.02), and the
pre-cutoff placebo split moved −0.6 pp. Combined with the em-dash rise, at least about
**5–6%** of post-cutoff posts (5.1–5.8% across thresholds) carry AI-style changes, roughly
40% of them without an em dash. This is a population-level bound; no post is labeled.

## Files

- `ai_hc_detector.json`: design metadata, full and sensitivity results, placebo results,
  top aggregate features, and the planted-shift self-test.
- `fig_ai_hc.png`: report-ready comparison of the event with the largest placebo.
- `ai_same_author.json`: paired-author aggregate results; no identities are retained.
- `ai_rolling_cutoff.json`, `fig_ai_rolling_cutoff.png`: rolling-cutoff falsification test.
- `ai_composition.json`, `ai_composition_monthly.csv`: monthly composition and the
  restricted detector.
- `ai_excess_vocab.json`, `ai_excess_vocab_monthly.csv`: held-out excess-vocabulary bound.
- `fig_ai_section5.{pdf,png}`: the paper's Figure `fig:ai` (built by `src/fig_ai_section5.py`).

Reproduce from the repository root:

```bash
python src/ai_hc_detector.py
python src/ai_same_author.py
python src/ai_rolling_cutoff.py
python src/ai_composition.py
python src/fig_ai_section5.py
```

Only aggregate statistics and feature names are committed. No post text, quotations,
usernames, or post IDs appear in these outputs.
