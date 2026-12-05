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

This supports a broad change in the distribution of writing features after November 2024,
not merely an em-dash artifact. It does **not** establish that AI caused the change and is
not an individual-post AI detector.

The paired-author check includes **3,189** people who posted in both windows. Their mean
within-author em-dash share increased **1.56 percentage points** (paired bootstrap 95% CI:
**1.01–2.13**), so author turnover alone does not explain the punctuation change.

## Files

- `ai_hc_detector.json`: design metadata, full and sensitivity results, placebo results,
  top aggregate features, and the planted-shift self-test.
- `fig_ai_hc.png`: report-ready comparison of the event with the largest placebo.
- `ai_same_author.json`: paired-author aggregate results; no identities are retained.

Reproduce from the repository root:

```bash
python src/ai_hc_detector.py
python src/ai_same_author.py
```

Only aggregate statistics and feature names are committed. No post text, quotations,
usernames, or post IDs appear in these outputs.
