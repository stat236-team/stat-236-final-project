# STAT 236 Final Project — Dream / Signal

**Live project hub:** https://stat236-team.github.io/

The hub links the interactive [dream feasibility study](https://stat236-team.github.io/site/) and [citation-intent pilot](https://stat236-team.github.io/citation_pilot/site/).

An uncertainty-forward feasibility study for a STAT 236 group project: can public dream reports reveal a collective response to a major event?

This spike chooses **24 February–2 March 2022**, the first week of Russia's full-scale invasion of Ukraine, and compares it with the previous week, the following week, and the same calendar dates in 2021.

## Bottom line

The project is technically feasible and visually promising, but the single-week causal story is not supported by this first pass.

- 244 qualifying dream reports from 205 unique authors were available in the selected week.
- “Body and health” language rose from 21.5% in the preceding week to 29.5% in the selected week. Its nominal Fisher exact p-value is 0.043, but the Benjamini–Hochberg adjusted value across seven themes is 0.299.
- The exact word “gun” appeared in 5.7% of selected-week reports versus 2.9% in the preceding week. Fisher's exact p-value is 0.129, and the adjusted value across 16 event terms is not significant.
- A cross-validated TF-IDF classifier cannot distinguish selected-week reports from preceding-week reports (AUC 0.500).
- Eight-topic NMF solutions have moderate seed stability (mean optimally matched topic cosine 0.793), and their largest selected-week increase is generic rather than geopolitical.
- In the authors' published monthly series, two war-related topics appear to rise before February 2022. But the values use a centered five-month smoother, which leaks later months into January and February; the curve cannot establish a true pre-trend or pinpoint the invasion date.

A rough two-proportion planning calculation explains the weak week-level result. With 244 selected-week and 275 preceding-week reports, 80% power at a two-sided 5% level requires approximately a 7.4 percentage-point increase when baseline prevalence is 6.5%, or a 10.9-point increase when baseline prevalence is 21.5%. The observed changes in geopolitical language (+1.7 points) and body/health language (+8.1 points) are smaller. This calculation is unadjusted for multiple testing, author dependence, or exploratory week selection, so it is optimistic.

The better three-week project is therefore:

> **Which apparent event-linked shifts in collective dream reports survive alternative models, time windows, and placebo dates?**

That question supports an interactive “evidence lab”: let the reader choose an event, window, topic model, and placebo date, then watch which conclusions persist.

## What is here

- `site/` — a no-build interactive prototype; open `site/index.html` directly or serve it locally.
- `analysis/analyze_week.py` — aggregate week-level measurements, uncertainty intervals, tests, NMF sensitivity, and classifier separability.
- `analysis/build_site_data.py` — creates a browser-ready aggregate data bundle.
- `data/processed/` — derived aggregate CSV and JSON outputs. No post text, usernames, or IDs.
- `data/raw/` — small public supplementary tables and documentation from the published paper. Locally downloaded social-media archives are excluded from Git.

## Reproduce

```bash
python3 -m pip install -r requirements.txt
python3 analysis/fetch_archive.py
python3 analysis/analyze_week.py
python3 analysis/build_site_data.py
python3 -m http.server 8765 --directory site
```

Then visit `http://localhost:8765`.

The fetch command creates the four local archive folders described in `data/raw/README.md`. It uses a public, independently maintained service and needs no key. Those raw posts are analysis inputs only and should not be committed or republished.

## Feasibility assessment

| Dimension | Rating | Why |
|---|---:|---|
| Public data access | High | The supplementary aggregates and independent archive endpoint are public; no API key was needed for this spike. |
| Interactive visualization | High | Aggregate data are small enough for a fast, static site with responsive interaction. |
| Descriptive multi-week analysis | Medium–high | Adequate post volume, but archive coverage and selection effects require checks. |
| Stable unsupervised topics in one week | Medium–low | Hundreds, not thousands, of reports make topic labels seed-sensitive. |
| Single-week causal attribution | Low | No randomization, strong selection effects, multiple testing, and plausible pre-trends. |
| Three-week course scope | Medium–high | Feasible if the team fixes the corpus early and treats robustness as the main result. |

## Recommended scope for the full project

1. Freeze a reproducible corpus and audit missing archive intervals.
2. Analyze multiple pre/post windows (1, 2, 4, and 8 weeks), not one hand-picked week.
3. Use the paper's 217-topic taxonomy if sentence-level assignments or model artifacts can be obtained; otherwise pre-register a smaller transparent codebook.
4. Add placebo event dates and permutation tests.
5. Separate exploratory UI interactions from the confirmatory analysis.
6. Report uncertainty, model-seed stability, and sensitivity to filters directly in the visualization.
7. Ask the instructor about the course's expectations for research using public social-media text, even though the final visualization uses aggregates only.

## Data and attribution

- Team data folder: [Google Drive](https://drive.google.com/drive/folders/1aUGU5QwdWOwcRnI5l6hLxeiR-L3VNv8w?usp=sharing).
- Das, A. et al. (2025), [“Dream content discovery from social media using natural language processing”](https://link.springer.com/article/10.1140/epjds/s13688-025-00554-w), *EPJ Data Science* 14, 40.
- Published supplementary dataset: [Figshare, version 3](https://figshare.com/articles/dataset/Data_Dream_Content_Discovery_from_Social_Media_with_an_Unsupervised_Mixed-Method_Approach/23618064/3), CC BY 4.0.
- Archive access for the feasibility sample: [Arctic Shift API documentation](https://github.com/ArthurHeitmann/arctic_shift/blob/master/api/README.md). It is independently maintained and not the corpus distributed by the paper authors.

## Interpretation limits

Reddit posters are not representative of dreamers, posting is not the same as dreaming, and public attention can change what people choose to report. Keyword presence does not prove a dream was “about” an event. The selected week was chosen after exploratory inspection, so its numerical results are descriptive and hypothesis-generating.
