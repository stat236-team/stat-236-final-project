# Do dreams have types? (STAT 236 final project)

Our final project asks whether dream reports form stable, discrete types or overlapping ingredients. We compare four views of 102,653 public r/Dreams posts: a semantic post network with SCORE, Mixed-SCORE memberships, Topic-SCORE themes, and a positive-PMI word network. The main result is that sharp motifs are locally real, most individual reports are mixtures, and the apparent structure depends strongly on how similarity is defined.

The repository also contains an earlier event-study pilot motivated by [Das et al. 2025, *EPJ Data Science*](https://arxiv.org/abs/2307.04167). That work tests COVID-related changes with Higher Criticism, Topic-SCORE, LDA, empirical placebo years, and text models over time. It remains useful supporting analysis, but it is no longer the webpage's organizing question.

This README has two parts:

| | What it covers | Status |
|---|---|---|
| **[Part 1: Pilot study](#part-1-pilot-study-completed)** | Feasibility and first results on r/Dreams 2018–2021, done by Sumin on Nov 12–13, 2026 | ✅ Done. Code, results and figures are in this repo |
| **[Part 2: Final project plan](#part-2-final-project-plan)** | What we will do for the report and webpage, due **Sun Dec 6, 2026** | 📋 To do |
| **[Part 3: Starting your own pilot](#part-3-starting-your-own-pilot)** | Datasets you can choose from, what's already established, and pitfalls to avoid | 📚 Reference |

**The final-project answer in one paragraph.** SCORE finds a large everyday-story community and eleven recognizable specialist communities, but Mixed-SCORE finds that 83.3% of posts have no community membership above 50%. Post communities and Topic-SCORE themes barely agree (ARI 0.036), as do word communities and themes (ARI 0.039). Even K is a modeling decision: the largest eigengap suggests five communities, while twelve were used for a controlled comparison with twelve text themes. The project therefore treats method disagreement and mixed membership as results, not defects.

## Latest integrated direction: Dream Community Atlas

The interactive site in [`site/`](site/) combines Ingrid's SCORE/Mixed-SCORE community analysis with the full-corpus audit and long-run motif results. Build its aggregate data with:

```bash
python3 src/build_dream_atlas.py
python3 -m http.server 8765 --directory site
```

The interactive site is organized as a statistical argument rather than a gallery of charts:

> **Dream types are locally real, globally mixed, and method-dependent.**

The map uses Ingrid's exact embedded visualization bundle: 620 sampled nodes, 2,043 sampled links, the original layout, and twelve community hulls. Its opening is a five-scene scroll journey—city, semantic route, separation, specialist islands, and bridges—inspired by the global/local graph interaction in [Obsidian](https://obsidian.md/help/plugins/graph). Hovering a post exposes its immediate semantic neighborhood. The site also corrects an easy interpretive trap: a rare community's chance-adjusted lift can be enormous simply because its baseline share is tiny. It therefore moves from lift to implied link retention before Mixed-SCORE, cross-method ARI, and the K = 5 versus K = 12 modeling choice. The completed COVID pilot remains below as supporting work.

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

**Deliverables:** an 8-page report (90% of the grade) and a webpage (10%, plus a class vote for bonus points). **Due: Sun Dec 6, 2026.**

## Research question
> **Did the world change what we dream? Testing a published claim with Higher Criticism and topic models.**

1. **Detection:** do major world events produce a detectable shift in dream-report language, *beyond* normal year-to-year drift?
2. **Nature of the shift:** is it rare/strong (a few event words) or dense/weak (broad content change)? Does it survive removing the explicit event vocabulary?
3. **Methods:** why do topic models (LDA, Topic-SCORE) miss shifts that HC detects, and how stable are their topics?
4. **Replication:** how do our calibrated results compare with Das et al.'s uncalibrated trend claims?

## Data
- **Source:** r/Dreams via the Arctic Shift archive, using the same fetcher as the pilot.
- **Coverage:** the subreddit starts in Sep 2008 but is very sparse until about 2013. The archive has posts right up to Nov 2026 (checked).
- **Plan:** **Jan 2016 to Sep 2026.** This covers Das et al.'s period, the Ukraine invasion, many placebo years, and recent months for the website. Oct–Nov 2026 are excluded because recent posts haven't finished going through moderation.
- **Still to fetch:** 2016–2017 and Jan 2022 to Sep 2026, about 81 months. Through the API this takes roughly 2–5 minutes per month, so it runs in the background over a day. The Academic Torrents dump (through Dec 2024) is a faster alternative.
- **Freeze:** once fetched, the corpus is frozen and the snapshot date recorded.
- **Audit:** monthly post counts and removal rates, with special attention to gaps around Reddit's mid-2023 API change.
- **Three filters,** reported side by side:
  1. All clean posts.
  2. Dream-flair posts.
  3. Posts with dream-narrative phrases. This filter doesn't depend on flair practice, which changed over time.

## Analysis plan

| # | Analysis | Course link | Builds on pilot | Output |
|---|---|---|---|---|
| A1 | **HC with a placebo distribution.** Calendar-matched, year-lagged comparisons for every window, giving about 100 placebo pairs across 2016–2026. Report each event's rank and empirical p-value within that distribution | Ch. 2 | Findings 1–2 | Main result table and figure |
| A2 | **Event vocabulary removed.** Rerun A1 without the explicit event words. Classify each signal as rare/strong or dense/weak (i\*/N) | Ch. 2 | Finding 3 | "Literal vs. content" result |
| A3 | **Second event: Ukraine invasion (Feb 2022)**, with 1-, 2- and 4-month windows. Any further events must be chosen and written down **before** looking at the data | Ch. 2 | New | Second case study |
| A4 | **Robustness:** the three filters, window length (1/2/4/8 months), HC vs. HC+, α₀ | Ch. 2 | Finding 4 | Appendix table |
| A5 | **Topic models:** LDA vs. Topic-SCORE (pruned vocabulary). K from 10 to 40, stability under resampling (matched cosine), agreement between the two methods, and whether either captures event themes | Ch. 4, 7 | Finding 5 | Methods comparison |
| A6 | **Replication:** compare our monthly theme trends with Das et al.'s published `theme temporal evolution.csv`, and show the centered-smoothing pre-trend issue | Ch. 7 | Finding 6 | Replication figure |
| A7 *(stretch)* | AI-text drift check after late 2022, by tracking typical ChatGPT-style phrasing over time | – | New | Caveat or appendix |

**Rules we commit to up front** (so results aren't cherry-picked):
- Events and windows are fixed before analysis.
- Placebo comparisons always use the same calendar months.
- Every reported p-value is relative to the placebo distribution, not only the permutation null.
- Null results get reported.

## Webpage plan
The webpage shows **aggregates only**: word frequencies, themes and charts, never actual Reddit posts.
- **Dream timeline (2016–2026):** themes and event-word shares over time, with event markers and a toggle between LDA and Topic-SCORE.
- **"Your birthday, every year":** enter a month and day to see which dream words or themes were unusually common around that date in each year, compared with the same week in other years.
- **"Pick any date" / life milestones:** the week you turned 18, started college, or went into lockdown in March 2020.
- **"Spot the real event":** a mini-game where visitors guess which HC signal is the real COVID shift and which are placebo years. It teaches calibration in about 30 seconds.
- **"What are people dreaming about now?":** the most recent complete months, so the page feels current on presentation day.

## Report outline (about 8 pages; rubric weights in brackets)
1. **Introduction** [problem formulation, 10%]: the published claim, why it matters, and why it needs a test.
2. **Data** [10%]: r/Dreams, filters, data-quality audit, and representativeness caveats.
3. **Methods** [methodology, 25%]: per-word tests, HC/HC+, author-level permutations, the placebo distribution, Topic-SCORE and LDA, plus tuning choices.
4. **Results** [25%]: A1–A6.
5. **Discussion** [insight, 15%]: literal vs. content change, why topic models miss rare/strong signals, limitations (Reddit ≠ all dreamers, removals, flair practice, AI text).
6. **Appendix and code** [reproducibility, 5%]: robustness tables and this repo.

## Timeline (today: Fri Nov 13)

| When | Tasks |
|---|---|
| **Nov 13–19** | Fetch 2016–17 and 2022–Sep 2026; freeze the corpus and run the audit; fix the filters; write down events and windows; start the webpage skeleton |
| **Nov 20–26** | A1–A4 (HC, placebo distribution, Ukraine, robustness); A5 topic models; download Das et al.'s figshare tables for A6 |
| **Nov 27–Dec 2** | A6 replication; final figures; first full report draft; webpage features wired to the aggregate data |
| **Dec 3–6** | Revise the report, polish the webpage, check reproducibility, **submit Dec 6** |

## Open decisions
- [ ] Data route: the API (known to work, slow) or the torrent dump (faster, needs `aria2c`, ends Dec 2024)?
- [ ] Should any events besides COVID and Ukraine be included? They must be chosen before looking at the data.
- [ ] Main filter for the headline result: all posts, dream-flair, or dream-narrative?
- [ ] Webpage stack: a static site with precomputed aggregate JSON is the simplest option.
- [ ] Who owns which analyses and which webpage features.

## Known risks and mitigations

| Risk | Mitigation |
|---|---|
| Drift makes everything "significant" | Use the placebo distribution as the reference (A1) |
| Signal is only literal event words | Report it honestly as a finding (A2); the methods story still holds |
| Flair practice changes over time | Use three filters, including the flair-free narrative filter |
| Archive gaps or slow API | Monthly audit; torrent fallback; fetch in the background early |
| AI-written posts after 2022 | Drift check (A7); results that rely on post-2022 data are flagged |
| Reddit ≠ all dreamers | Scope claims to "dream reports posted on r/Dreams" |

---

# Part 3: Starting your own pilot

Use this section if you want to run your own pilot, by hand or with an AI agent. Start from what is already established below rather than re-deriving it, and pick a dataset or angle that adds something new.

## Datasets you can choose from

✅ = used and verified in our pilot. ⚠️ = not yet checked by us: confirm access, coverage and license before relying on it.

| Dataset | What it is | Time range | Access | Status | Good for |
|---|---|---|---|---|---|
| **r/Dreams submissions (Arctic Shift API)** | Reddit dream posts: title, body, timestamp, author, flair | Sep 2008 to Nov 2026. Sparse before about 2013; solid from 2016 | Free, no key. Use `src/fetch_dreams.py`. Query day by day; month-wide queries time out. About 2–5 min per month | ✅ 2018–2021 fully downloaded (148k raw posts); later years spot-checked | The main corpus |
| **r/Dreams via Academic Torrents** (Watchful1's per-subreddit dumps) | The same posts as monthly-archive files (`Dreams_submissions.zst`) | 2008 to Dec 2024 | Free torrent; needs `aria2c` (`brew install aria2`) | ⚠️ Not tried | Faster bulk download than the API |
| **r/Dreams comments** | Replies to dream posts (interpretations, "same here") | Same as above | Same API (`/api/comments/search`) or torrent | ⚠️ Not tried | How the community responds; reply networks (Ch. 3/6) |
| **Related subreddits** (r/LucidDreaming, r/Nightmares, r/DreamInterpretation) | Other dream communities | Varies | Same fetcher with `subreddit=` changed | ⚠️ Not checked | Checking whether the COVID shift replicates in other communities |
| **Das et al. figshare release** ([doi 10.6084/m9.figshare.23618064](https://doi.org/10.6084/m9.figshare.23618064)) | The paper's topic and theme lists, odds ratios, monthly theme time series | 2019 to Aug 2022 (time series) | Free, CC BY 4.0. **Aggregates only, no posts** | ✅ File list checked; not downloaded | Replication target (analysis A6) |
| **DreamBank** (dreambank.net) | Curated dream reports, including the Hall–Van de Castle normative sample from the 1940s–50s and long personal dream journals | 1940s to present (not a continuous stream) | Website; terms of use need checking | ⚠️ Not checked | A "then vs. now" comparison; validated coding categories |
| **Sleep and Dream Database (SDDb)** | Dream reports with survey data, collected by Kelly Bulkeley | Varies | Website; access terms need checking | ⚠️ Not checked | Non-Reddit comparison sample |
| **Event-attention data** (e.g., Google Trends, Wikipedia pageviews) | How much the public was paying attention to each event over time | 2004+ / 2015+ | Free | ⚠️ Not checked | Testing whether dream-word shifts follow public attention |

## What's already established (from Part 1)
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

## Pitfalls we already hit (don't repeat them)
1. **The permutation null is too lenient on its own.** Every year-over-year placebo "rejects" because of community drift. Always compare with placebo years.
2. **Seasonality.** Comparing with the months just before an event picks up Christmas and similar effects. Compare the same calendar months a year apart.
3. **Repeat posters.** 16% of authors post more than once, so permute by author, not by post.
4. **Flair practice changed over time** (70% unflaired in 2018 → 0% from Aug 2020). A flair filter isn't comparable across years.
5. **Topic-SCORE needs a pruned vocabulary** (words in at least 200 documents). On the raw vocabulary its topics are rare-word junk.
6. **Removals rise from 19% to 25%**, and the newest months aren't finished going through moderation. Stop about 2 months before the present.
7. **Privacy.** Don't commit raw posts, usernames or post IDs. Hash authors when the data are collected, and keep raw data in the gitignored `data/` folder.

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
