# What's in a dream? Structure and change in 100,000 r/Dreams reports, and what a published claim misses (STAT 236 final project)

We study about 300,000 public dream reports from Reddit's r/Dreams (2016–2026) with STAT 236 methods.

> **Key message: dream reports are strikingly stable; the way people write them is not.** The pandemic entered dream posts by name, the language of dreams barely moved beyond that, and the decade's biggest shift in dream writing came from AI writing tools. Key findings are in [`DIRECTION.md`](DIRECTION.md#0-key-message-and-key-findings).

The project is one story in **three acts**:

| Act | Question | Short answer so far | Course methods |
|---|---|---|---|
| **1. Data and traps** | Can r/Dreams be trusted as data at all? | Yes, with care: flair labels aren't comparable across years, the archive stopped recording deletions in July 2023, posts got shorter, and the posting population changed | Data audit |
| **2. Structure** | Do dreams have types? | **Locally real, globally mixed, and method-dependent.** SCORE finds one large everyday-story community plus eleven specialist ones, but 83% of posts are mixtures (Mixed-SCORE), and different methods barely agree (ARI ≈ 0.04) | SCORE, Mixed-SCORE, Topic-SCORE, PPMI word network (Ch. 3–4) |
| **3. Change** | Did COVID change what people dream, beyond normal drift? | **A unique literal shift; no broad change in word use beyond it.** A handful of pandemic words moved more than any word in an ordinary year, more often as waking-life context than as dream content. Beyond them, the shift is explained by sample size and faster drift after 2020, and a power analysis bounds any broad word-level change. A non-dream control subreddit (r/Vent) does change broadly. **The biggest shift in dream writing came from AI writing tools** (em dashes ×6.4 since late 2024, a larger shift than COVID's; the same jump hits r/Vent, and it would make a naive analysis read dreams as getting eerier). Nightmares were relabeled, not increased | Higher Criticism with placebo calibration and an empirical null; topic models (Ch. 2, 4, 7) |

A methods thread runs through all three acts: **what course tools need in order to work on real data** (calibrating HC under drift, pruning vocabularies for Topic-SCORE, choosing K when the scree plot has no elbow, SCORE vs. Mixed-SCORE).

Starting point: [Das et al. 2025, *EPJ Data Science*](https://arxiv.org/abs/2307.04167) claim that r/Dreams content shifted after COVID, based on smoothed topic trends with no statistical test. Act 3 tests that claim.

**→ The full plan, report section assignments and timeline are in [`DIRECTION.md`](DIRECTION.md).** Deadline: **Sun Dec 6, 2026.**

## Data
- **Corpus:** r/Dreams submissions 2016–2026 from the Arctic Shift archive, already downloaded. **Don't re-download it:** get the monthly files from the team data folder on [Google Drive](https://drive.google.com/drive/folders/1aUGU5QwdWOwcRnI5l6hLxeiR-L3VNv8w?usp=sharing) and put them in `data/dreams/raw/` (one `YYYY-MM.jsonl.gz` per month, plus `YYYY-MM.flair.json` where present).
- **Main analysis window: Jan 2016 to Jun 2023.** After July 2023 the archive keeps posts that authors later deleted, so later months are analyzed separately and only *directions* of change are compared across the gap.
- **Control subreddit (Act 3):** r/Vent, Jan 2017 to Jun 2021 plus Mar–Jun of 2022 and 2024–2026, is in the same Drive folder under `data/vent/raw/` (70 monthly files and a `manifest.json` with post counts); put them in `data/vent/raw/`. There is no 2023 and nothing from Jul 2021 to Feb 2022, so recent comparisons use the Mar–Jun windows. To re-fetch instead, run `python src/fetch_archive.py --subreddit Vent --start 2017-01 --end 2021-06` (about 75 minutes) and the loop in [Reproduce Act 3](#reproduce-act-3) (about 50 minutes).
- **Privacy:** authors are salted hashes, raw posts stay in the gitignored `data/` folder, and everything committed is aggregates or word lists.

## Website: Dreamspace
The interactive site in [`site/`](site/) is the public voting site, mirrored from the deployment repository (<https://github.com/stat236-team/stat236-team.github.io>, live at <https://stat236-team.github.io/>). It tells the four acts as a scroll story: the archive, dream types, COVID and writing, plus a word search over the 7,909-word vocabulary. Every number comes from committed result files. Rebuild its data and serve it with:

```bash
python src/site_word_trends.py          # results/site/word_trends.json (needs the shared data)
python src/build_site_data.py site/data.js   # writes site/data.js and site/words.js
python3 -m http.server 8765 --directory site
```

`build_site_data.py` reads Section 3 results from `origin/ingrid-dream` and Section 4 results from `origin/sumin-paper`, so fetch those branches first.

The older Dream Community Atlas builder, `src/build_dream_atlas.py`, also writes `site/data.js` in its own format; running it would break this site.

## How this repo is organized

| Part | What it covers |
|---|---|
| **[`DIRECTION.md`](DIRECTION.md)** | Agreed direction, hypotheses, report sections and owners, timeline |
| **[Part 1: Pilot study](#part-1-pilot-study-completed)** | The first event-study pilot (r/Dreams 2018–2021, Nov 12–13): the groundwork for Act 3 |
| **[Part 2: Final project plan](#part-2-final-project-plan)** | Short summary of what remains; details in `DIRECTION.md` |
| **[Part 3: Starting your own analysis](#part-3-starting-your-own-analysis)** | Datasets, established facts, pitfalls |
| **`pilot3/`** | Three-level event analysis (words, themes, meaning), SESTM nightmare index, topic emergence, community detection: see [`pilot3/RESULTS.md`](pilot3/RESULTS.md) |
| **`results/report/`** | Data audit and long-run change findings (`dreams_findings.html`) |
| **`report/`** | Report drafts, one file per section, with owners and due dates |
| **`results/act3/`** | Act 3 results: HC over all year-pairs with placebo and empirical-null calibration (`src/act3_change.py`) |

---

# Part 1: Pilot study (completed)

**Scope:** r/Dreams submissions, Jan 2018 to Dec 2021: 148,277 raw posts, leaving 102,653 clean posts from 72,444 authors. The goal was to check whether the data are usable and whether there is a detectable signal before committing to the project.

## Findings

### 1. Higher Criticism detects a strong, sparse COVID signal
For each word, we compare the share of posts containing it in **Mar–Jun 2020 vs. Mar–Jun 2019** (12,563 vs. 8,457 posts) using a two-proportion z-test. We then compute the Donoho–Jin HC+ statistic across all **6,828** vocabulary words. The null distribution comes from 500 permutations of the period labels **at the author level**, which accounts for authors who post more than once.

| | HC+ | Permutation null (mean / max) | Permutation p | Words passing Bonferroni |
|---|---|---|---|---|
| **COVID: Mar–Jun 2020 vs. 2019** | **31.2** | 3.9 / 8.6 | ≤ 0.002 (floor) | 13 |
| Placebo: Mar–Jun 2019 vs. 2018 | 6.1 | 3.3 / 8.1 | 0.026 | 0 |

- **More common in 2020:** quarantine, covid, coronavirus, pandemic, virus, lockdown, corona, distancing.
- **The signal is rare and strong.** HC+ peaks at i\* = 35 words, 0.5% of the vocabulary: a handful of words carry huge effects, which is the regime HC is designed for.
- **Keyword share over 2018–2021:**
  - 0.1–0.5% of posts in every month of 2018–19.
  - An early tick up in Feb 2020 (0.7%).
  - **4.4% / 6.0% / 4.7% / 3.2%** for Mar–Jun 2020.
  - A decline, then a second rise in winter 2020–21 (about 3%).
  - Still 1.2–1.5% in late 2021.

![HC null vs observed](figures/B_hc_null.png)

### 2. COVID stands out against a placebo distribution, but the permutation null alone is not enough
We compared **every** 4-month window starting Jan–Nov 2019 with the same calendar window in 2018, giving 11 placebo pairs (200 permutations each).

- **Placebo HC+ ranges from 5.4 to 13.6 (median 10.0), and all 11 reject** under their own permutation null. Year-over-year community drift (posting conventions, recurring series, pop culture such as "thanos" in 2019) is enough to trigger the permutation test.
- **COVID (31.2) is 2.3× the largest placebo.** It ranks 1 of 12, so the empirical p-value against the placebos is about 0.08, a limit set only by having 11 placebos.
- **Comparing COVID with the 4 months just before it (Nov–Feb) gives 12.6**, inside the placebo range, because seasonality ("christmas") contaminates that comparison. **Calendar-matched, year-lagged comparisons are the right design.**

![placebo distribution](figures/B_placebo_distribution.png)

### 3. Beyond literally naming the pandemic, the evidence is weaker
After removing 26 pandemic-related words (covid, virus, quarantine, mask, sick, hospital, zombie, toilet paper, …), the COVID comparison still gives **HC+ = 23.9**. However, the leading words are "thanos" and "rings" falling (Avengers: Endgame in the 2019 baseline) and "does" and "mean" rising (more "what does my dream mean?" posts, probably newcomers in 2020).

**This is the open scientific question for the final project:** did the pandemic change *what people dreamed*, or mainly *what words they used and who posted*?

### 4. Among posts flaired as dreams, the signal persists, at a strength consistent with the smaller sample
Das et al. analyzed only dream-flaired posts, so we reran the COVID test on posts flaired Short/Medium/Long/Recurring Dream or Nightmare, excluding Question, Help, Discussion and Art. Flair coverage is 100% in all test months, and the dream-flair share is stable at 27–29% across them.

| | Posts (2020 vs. 2019) | HC+ | Permutation null max | Permutation p | Bonferroni hits |
|---|---|---|---|---|---|
| All posts | 12,563 vs. 8,457 | 31.2 | 8.6 | ≤ 0.002 | 13 |
| **Dream-flair posts only** | 3,811 vs. 2,328 | **7.9** | 8.8 | 0.006 | 5 |
| All posts, **randomly subsampled to the same sizes** (5 reps) | 3,811 vs. 2,328 | 6.8–16.5 (mean 10.9) | 5.1–8.2 | 0.005 each | 2–6 |

- **Most of the drop from 31.2 is sample size.** The flair-filtered value sits inside the size-matched range, at its low end.
- **The leading words are still quarantine, covid, coronavirus, pandemic and virus.** People's actual dream reports mention the pandemic.
- **The flair-filtered placebo (2019 vs. 2018) is null (HC+ 2.6, p = 0.48), but underpowered.** 2018 has only 780 dream-flair posts, because 70% of 2018 posts have no flair. At those sizes the COVID test itself is significant in only 1 of 5 subsamples (HC+ 2.8–6.4). A clean placebo here is therefore **not** evidence that drift is gone, which means more years of data are needed.

### 5. Topic models average the signal away
- **LDA (K = 20)** produces clean dream themes (water, family, teeth, aliens, school, pregnancy, sleep paralysis, lucid dreaming) but **no pandemic topic**. The "most pandemic" topic is a teeth/bathroom/money theme with flat prevalence from 2019 to 2020 (0.023 → 0.025), while pandemic-keyword share rose 15×.
- **Topic-SCORE** (our implementation of Ke & Wang, JASA 2024) **fails on the raw 16k-word vocabulary**: its vertices land on rare-word artifacts (podcast links, Spanish words). It works once the vocabulary is pruned to words in at least 200 documents (4,186 words), giving topics comparable to LDA's. It also shows no pandemic topic.
- **This contrast is the methods story:** a rare/strong word-level shift (Ch. 2) is invisible to low-rank topic models (Ch. 4).

![pandemic prevalence](figures/B_pandemic_prevalence.png)

### 6. What Das et al. actually did, and why our project adds something
- **Data:** Pushshift r/Dreams, Mar 2016 to Sep 2022, about 185k posts. They kept only **dream-flaired** posts, leaving 44,213 reports.
- **Method:** BERTopic on sentences, giving 217 topics grouped into 22 themes.
- **Their COVID and Ukraine evidence is visual only:** monthly prevalence z-scored per topic and smoothed with a **centered** 5-month window, with no statistical test. A centered window mixes later months into earlier ones and can create artificial "pre-trends".
- **Their figshare release** ([doi 10.6084/m9.figshare.23618064](https://doi.org/10.6084/m9.figshare.23618064)) is aggregates only. Its `theme temporal evolution.csv` is a direct replication target.

## Data quality (`results/B_data_quality.json`)

| Check | Value | Implication |
|---|---|---|
| Removed or deleted posts | 19% (2018), 21% (2019), 24% (2020), 25% (2021) | Selection changes over time; we see only surviving posts |
| Posts that are questions, not dreams | about 20%, stable across years | Noise for topic models; not what drives the COVID result |
| Posts with dream-narrative phrases ("I had a dream", "last night", …) | about 49% | Alternative filter that doesn't depend on flair |
| Median post length | 169 words (10th percentile 56, 90th percentile 507) | Long enough for document-level modeling |
| Exact duplicates / likely non-English / URL-only | 0.1% / 0.4% / 1.8% | Negligible |
| Concentration among authors | Top 10 authors write 1.3% of posts; 16% of authors post more than once (39% of posts) | Handled with author-level permutations |
| Community growth | Mean clean posts/month: 1.3k (2018) → 2.1k (2019) → 2.8k (2020, peak 3.8k in Apr) → 2.4k (2021) | Composition shift; another reason for placebo calibration |
| **Flair labeling changed** | No flair: 70% (2018), 54% (Mar 2019), 46% (Mar 2020), **0% (from Aug 2020)** | Flair filtering is comparable within Mar–Jun 2019 vs. 2020, but not across years in general |

## Pilot limitations
- **Only 4 years** of data, so only 11 placebo pairs (empirical p ≈ 0.08).
- **COVID is the only event tested**; Ukraine (Feb 2022) is outside the pilot window.
- **Topic models are untuned:** fixed K = 20, no stability analysis.
- **Analysis windows were fixed at 4 months**, with no sensitivity analysis over window length.

---

# Part 2: Final project plan

The agreed plan lives in **[`DIRECTION.md`](DIRECTION.md)**: headline, hypotheses, report sections with owners, website plan and timeline. In short:

- **Act 1 (data and traps):** freeze the 2016–2026 corpus; final audit tables (removals, flair, the July 2023 archive change, post length, composition).
- **Act 2 (structure):** final SCORE / Mixed-SCORE / Topic-SCORE / word-network comparison, with K chosen and justified.
- **Act 3 (change):** rerun the pilot's HC test on 2016–Jun 2023 with the full placebo distribution **and** an empirical null; literal vs. content; composition checks; theme- and meaning-level results; nightmare index.
- **Report:** about 8 pages, drafted section by section; **full draft Dec 2, submit Dec 6**.
- **Website:** the Dream Community Atlas (Act 2) plus a COVID panel (Act 3).

---

# Part 3: Starting your own analysis

Use this section if you want to run a new analysis, by hand or with an AI agent. Start from what is already established below rather than re-deriving it, and pick a dataset or angle that adds something new.

## Datasets you can choose from

✅ = used and verified in our pilot. ⚠️ = not yet checked by us: confirm access, coverage and license before relying on it.

| Dataset | What it is | Time range | Access | Status | Good for |
|---|---|---|---|---|---|
| **r/Dreams submissions (Arctic Shift API)** | Reddit dream posts: title, body, timestamp, author, flair | Sep 2008 to Nov 2026. Sparse before about 2013; solid from 2016 | Free, no key. Use `src/fetch_dreams.py`. Query day by day; month-wide queries time out. About 2–5 min per month | ✅ **2016–2026 already downloaded**: use the team Drive folder (see [Data](#data)) instead of re-fetching | The main corpus |
| **r/Dreams via Academic Torrents** (Watchful1's per-subreddit dumps) | The same posts as monthly-archive files (`Dreams_submissions.zst`) | 2008 to Dec 2024 | Free torrent; needs `aria2c` (`brew install aria2`) | ⚠️ Not tried | Faster bulk download than the API |
| **r/Dreams comments** | Replies to dream posts (interpretations, "same here") | Same as above | Same API (`/api/comments/search`) or torrent | ⚠️ Not tried | How the community responds; reply networks (Ch. 3/6) |
| **Related subreddits** (r/LucidDreaming, r/Nightmares, r/DreamInterpretation) | Other dream communities | Varies | Same fetcher with `subreddit=` changed | ⚠️ Not checked | Checking whether the COVID shift replicates in other communities |
| **Das et al. figshare release** ([doi 10.6084/m9.figshare.23618064](https://doi.org/10.6084/m9.figshare.23618064)) | The paper's topic and theme lists, odds ratios, monthly theme time series | 2019 to Aug 2022 (time series) | Free, CC BY 4.0. **Aggregates only, no posts** | ✅ Key tables already in `data/raw/` | Replication target |
| **DreamBank** (dreambank.net) | Curated dream reports, including the Hall–Van de Castle normative sample from the 1940s–50s and long personal dream journals | 1940s to present (not a continuous stream) | Website; terms of use need checking | ⚠️ Not checked | A "then vs. now" comparison; validated coding categories |
| **Sleep and Dream Database (SDDb)** | Dream reports with survey data, collected by Kelly Bulkeley | Varies | Website; access terms need checking | ⚠️ Not checked | Non-Reddit comparison sample |
| **Event-attention data** (e.g., Google Trends, Wikipedia pageviews) | How much the public was paying attention to each event over time | 2004+ / 2015+ | Free | ⚠️ Not checked | Testing whether dream-word shifts follow public attention |

## What's already established
- **Data access works.** r/Dreams is freely available through Arctic Shift with no API key, covering Sep 2008 to Nov 2026. Day-by-day queries are reliable; month-wide queries time out.
- **The data are usable.**
  - About 103k clean posts for 2018–2021, from 72k authors.
  - Median post length is 169 words.
  - Duplicates, non-English and link-only posts are each under 2%.
  - No single author dominates.
- **There is a strong COVID signal.** HC+ = 31.2 for Mar–Jun 2020 vs. 2019, which is 2.3× the largest of 11 placebo years. Pandemic-word share goes from 0.1–0.5% to 6% in April 2020.
- **The signal is rare and strong, and mostly literal.** About 35 words drive it. Without the pandemic words, what's left is mostly posting style and baseline events.
- **Topic models (LDA, Topic-SCORE) do not pick it up.**
- **Das et al. ran no statistical test.** That's the gap this project fills.
- **Act 1 (data):** 2016–2026 is fully downloaded. Flair is unusable for cross-year filtering (95% unlabelled in 2016); the archive changed in July 2023; posts got 20% shorter; slang and therapy words rose, suggesting a younger, more online posting population (`results/report/dreams_findings.html`).
- **Act 2 (structure):** one large everyday-narrative community (59%) plus 11 small, coherent ones; 83% of posts are mixtures; post communities, themes and word communities barely agree (ARI ≈ 0.04); the eigengap suggests K = 5 (`pilot3/RESULTS.md`).
- **Act 3 (change), beyond the pilot:** the broad COVID shift survives removing pandemic words at the theme and meaning levels; question-style posts doubled (7% → 15%); no nightmare increase (SESTM index); no new dream type emerged (`pilot3/RESULTS.md`).
- **Calibration:** plain HC flags even neighboring years; an empirical null (Efron) or placebo distribution is required (`src/hc_adjusted.py`).

## Pitfalls we already hit (don't repeat them)
1. **The permutation null is too lenient on its own.** Every year-over-year placebo "rejects" because of community drift. Always compare with placebo years.
2. **Seasonality.** Comparing with the months just before an event picks up Christmas and similar effects. Compare the same calendar months a year apart.
3. **Repeat posters.** 16% of authors post more than once, so permute by author, not by post.
4. **Flair practice changed over time** (70% unflaired in 2018 → 0% from Aug 2020). A flair filter isn't comparable across years.
5. **Topic-SCORE needs a pruned vocabulary** (words in at least 200 documents). On the raw vocabulary its topics are rare-word junk.
6. **Removals rise from 19% to 25%**, and the newest months aren't finished going through moderation. Stop about 2 months before the present.
7. **Privacy.** Don't commit raw posts, usernames or post IDs. Hash authors when the data are collected, and keep raw data in the gitignored `data/` folder.
8. **The archive changed in July 2023:** from then on it keeps posts that authors later deleted. Don't compare levels across mid-2023; analyze 2016–Jun 2023 as the main window.
9. **Posts got about 20% shorter from 2016 to 2022.** Adjust word shares for post length before comparing years.
10. **Curly apostrophes** (’, common on phones) split words like "haven’t" into a fake word. Normalize ’ to ' before tokenizing.

## Pilot ideas nobody has tried yet
- **Ukraine (Feb 2022)** with 1–4 month windows and placebo years (analysis A3).
- **Replication in other dream subreddits:** r/LucidDreaming, r/Nightmares.
- **Comments rather than posts:** do responses to dreams shift too?
- **Then vs. now:** DreamBank's 1940s–50s normative sample vs. r/Dreams in the 2020s.
- **Attention vs. dreams:** do event-word shares in dreams follow Google Trends or Wikipedia attention, or lag behind it?

---

## Repo map

| Path | What it is |
|---|---|
| `src/fetch_dreams.py` | Arctic Shift fetcher for r/Dreams, run day by day (month-wide queries time out). Authors are **salted-hashed at ingest**. A `flair` mode backfills post flair. |
| `src/hc.py` | HC / HC+ statistic and per-word two-proportion z-tests |
| `src/topicscore.py` | Topic-SCORE: normalize → SVD → ratio matrix → vertex hunting (k-means + successive projection) → topic matrix |
| `src/test_topicscore.py` | Simulation check: recovers planted topics (matched cosine 0.96–0.99) |
| `src/pilot_b.py` | Main pilot: loading and cleaning, HC test, LDA + Topic-SCORE, pandemic prevalence. `python pilot_b.py hc` or `topics`. `END_MONTH` sets the window; `FLAIR_FILTER=dream` keeps only dream-flair posts |
| `src/pilot_b_placebo.py` | Placebo distribution over 11 year-lagged windows, plus COVID comparisons |
| `src/pilot_b_residual.py` | HC with pandemic vocabulary removed |
| `src/pilot_b_sizematch.py` | All-posts HC subsampled to the flair-filtered sample sizes |
| `src/pilot_b_flair_power.py` | Power check for the flair-filtered placebo |
| `src/pilot_b_ts_vocab.py` | Topic-SCORE sensitivity to vocabulary size |
| `src/quality_dreams.py` | Aggregate data-quality checks |
| `src/act3_change.py` | **Act 3 main analysis:** HC over all calendar-matched year-pairs in 2016–Jun 2023, with placebo distribution, empirical null, event-vocabulary removal and composition checks |
| `src/act3_extensions.py` | **Act 3 extensions:** equal-size and post-2023 placebos, largest single-word z, power simulation, robustness, nightmare/flair check, PC-adjusted diagnostic, r/Vent control, website data, main figure, appendix tables |
| `src/act3_lfdr.py` | **Section 4, which words changed:** Efron local false discovery rate (Lindsey's method, empirical null) for each pre-specified event, calibrated against the placebo pairs and at placebo sample size |
| `src/act3_latex_tables.py` | **Section 4 appendix:** writes Tables B.1–B.7 (events × post sample, local fdr words, sample size, robustness, power, PC diagnostic, context vs. dream) as LaTeX to `report/overleaf/B_tables_sumin.tex` |
| `src/fetch_archive.py` | Fetcher for any subreddit and month range (2016-01 to 2026-09 by default; also control subreddits) |
| `src/check_data.py` | Monthly data audit: removals, flair mix, narrative vs. question markers, length, event and AI-style vocabulary |
| `src/explore.py`, `src/report_data.py`, `src/robustness_samples.py` | Act 1 descriptives and long-run (2016 → 2022) change, length-adjusted, across three post samples |
| `src/hc_adjusted.py`, `src/test_hc_adjusted.py` | HC with an empirical null (Efron) for drift; simulation check |
| `src/topic_methods.py`, `src/test_topic_methods.py`, `src/course_methods_check.py` | Topic-SCORE with the Lecture 13 length normalization, NMF anchor words, LDA; K by split-half stability |
| `src/build_site_data.py`, `src/site_word_trends.py`, `site/` | Website data build and the Dreamspace voting site |
| `pilot3/` | Three-level event analysis (words, themes, meaning), SESTM nightmare index, topic emergence, community detection (SCORE, Mixed-SCORE, PPMI word network) |
| `analysis/` | Single-week analysis of the Ukraine invasion (Feb 2022) |
| `results/report/`, `results/explore/`, `results/course_methods/` | Act 1 findings page and aggregates |
| `results/B_*.json, B_*.csv` | Every number quoted in Part 1 (aggregates and word lists only) |
| `figures/B_*.png` | Figures |
| `Project-Instruction-2026.pdf` | **Current** STAT 236 project guidelines (Fall 2026): requirements, rubric, timelines |
| `project-description.pdf` | Older project instructions (Spring 2023), kept for reference only; superseded by the 2026 guidelines |

## Reproduce the pilot

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/fetch_dreams.py          # r/Dreams 2018–2021 → data/dreams/raw/ (slow: ~2–5 min/month)
.venv/bin/python src/fetch_dreams.py flair    # backfill flair for months fetched before flair was recorded
cd src
../.venv/bin/python test_topicscore.py        # sanity check
../.venv/bin/python pilot_b.py hc             # HC test + placebo (Mar–Jun)
../.venv/bin/python pilot_b.py topics         # LDA + Topic-SCORE + prevalence
../.venv/bin/python pilot_b_placebo.py        # placebo distribution
../.venv/bin/python pilot_b_residual.py       # HC without pandemic words
FLAIR_FILTER=dream ../.venv/bin/python pilot_b.py hc   # HC on dream-flair posts
../.venv/bin/python pilot_b_sizematch.py      # all posts subsampled to flair-filtered sizes
../.venv/bin/python pilot_b_flair_power.py    # power check for the flair-filtered placebo
../.venv/bin/python pilot_b_ts_vocab.py       # Topic-SCORE vocabulary sensitivity
../.venv/bin/python quality_dreams.py         # data-quality stats
```

**Pilot implementation choices:**
- **Document** = title + body. Removed/deleted posts and posts under 30 words are dropped.
- **Tokens** = lowercase alphabetic. Stopwords = sklearn English plus dream filler words.
- **Vocabulary** = words in at least 20 and at most 50% of posts.
- **HC** uses HC+ (p ≥ 1/N) with α₀ = 0.5 on presence/absence per post.
- **LDA:** sklearn online, 10 passes, otherwise defaults, random_state = 0.
- **Topic-SCORE:** k-means with 10K centers before successive projection.
- **No tuning was done.**

## Reproduce Act 3

Needs the team data in `data/dreams/raw/` (see [Data](#data)) and, for the control, r/Vent in `data/vent/raw/`. Each step takes under 3 minutes on a laptop, except the r/Vent fetch.

```bash
cd src
python act3_change.py --selftest          # z-scores ~ N(0,1) on random splits (calibration check)
python act3_change.py                     # main test: all year-pairs, placebos, empirical null, event words removed, composition
python act3_extensions.py recent          # equal-size and post-2023 placebos; largest single-word z
python act3_extensions.py power           # detection-power simulation
python act3_extensions.py robust          # window / vocabulary / alpha0 variants; nightmare-flair check
python act3_extensions.py pcdiag          # why the PC-adjusted HC is not used
python fetch_archive.py --subreddit Vent --start 2017-01 --end 2021-06   # control data (~75 min)
python act3_extensions.py control         # r/Vent control comparison
python act3_extensions.py context         # pandemic words: waking-life context or dream content?
python act3_extensions.py ai_markers      # AI-writing markers 2016-2026 and alternative explanations
python act3_extensions.py eerie           # would a naive 2025-26 analysis say dreams got eerier?
for y in 2022 2024 2025 2026; do python fetch_archive.py --subreddit Vent --start $y-03 --end $y-06 --first $y-03,$y-03; done   # ~50 min
python act3_extensions.py vent_ai         # AI-writing markers in r/Dreams vs r/Vent
python ai_hc_detector.py                  # Period-B HC detector, placebos, marker-removal sensitivity
python ai_same_author.py                  # paired returning-author check for the em-dash shift
python act3_extensions.py web             # website data: results/act3/web_covid_panel.json
python act3_lfdr.py --selftest            # local fdr recovers planted words (compared with the oracle)
python act3_lfdr.py                       # which words changed: Efron local fdr per event vs placebos
python act3_latex_tables.py               # appendix Tables B.1-B.7 as LaTeX (report/overleaf/B_tables_sumin.tex)
python act3_extensions.py figure          # Section 4 figure (Period A only): results/act3/fig_act3_main.png
python act3_extensions.py tables          # appendix tables: report/A_act3_tables.md
```

## Data and privacy
- Raw posts live in `data/`, which is **gitignored and never committed**. Authors are stored only as salted hashes.
- Everything committed is aggregate statistics or word lists. No post text, usernames or post IDs.
- **Source:** [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift), an independent Reddit archive. Reddit content is subject to Reddit's terms, so use it for course research only and don't redistribute raw text.

## How to verify the pilot
1. **Every number in Part 1 is in `results/`:**
   - `B_results.json` → `hc_2020_vs_2019`, `hc_placebo_2019_vs_2018`, `topics`, `data`
   - `B_placebo_distribution.json`
   - `B_residual_hc.json`
   - `B_results_flair.json`
   - `B_sizematched_hc.json`
   - `B_flair_power_check.json`
   - `B_ts_vocab_sensitivity.json`
   - `B_data_quality.json`
   - `B_monthly_counts.csv`, `B_pandemic_prevalence.csv`
2. **Statistical core:** `src/hc.py` and `hc_compare` / `hc_ranges` in `src/pilot_b.py` and `src/pilot_b_placebo.py`. Check that permutations shuffle **(author, period) blocks**, not individual posts.
3. **Topic-SCORE:** `src/topicscore.py`, validated in `src/test_topicscore.py`.
4. **Known weaknesses are stated in findings 2–4 and "Pilot limitations".**
