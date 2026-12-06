# STAT 236 r/Dreams project: everything in one place

This guide brings together our work split, the data handoff, the setup, the run order, and notes for each section of the paper. It is written so a teammate, or a teammate's Claude agent, can follow it from top to bottom without any other context.

**How to read this guide**
- **Shared ground rules (please keep these, so the sections fit together):**
  - the data definitions (Part 3.4);
  - Period A for content, Period B only for Section 5;
  - privacy rules;
  - every number comes from a results file;
  - we report every event we test.
- **Everything else is a suggestion.** The per-section specs, settings and outlines in Part 5 are a starting point drafted from what's already in the repo. Each owner decides how to do their section: change methods, settings or structure as you see fit. Just let the group know if it changes a number someone else uses.

**Scope**
- **Primary period: January 2016 to June 2023 ("Period A").** Every claim about dream content comes from this period.
- **Supplementary period: July 2023 to September 2026 ("Period B").** Used only in Section 5, which is about AI and platform changes to writing. Never pool it with Period A, and never use it as evidence about dream content.

**Status labels**

| Label | Meaning |
|---|---|
| ✅ | The code exists on `main`; rerun it. |
| 🆕 | The script still has to be written; Part 5 has a step-by-step spec. |
| ✍️ | Text only, no code. |

**Contents**
1. Who does what
2. Data handoff
3. Rules and setup
4. Full run order
5. The paper, section by section (Sections 1–6 and Appendix A)
6. Where every number comes from
7. Definition of done and known open issues

---

## Part 1. Who does what

| Person | Sections | Question |
|---|---|---|
| **Mert** | 1 Introduction, 2 Data and Study Design, Appendix A | Can the archive support comparisons over time? |
| **Ingrid** | 3 Do Dreams Have Types? | Do dreams form distinct types? |
| **Sumin** | 4 Did COVID Change Dream Reports? | Did COVID change dream reports? |
| **Keyu** | 5 Did Dream Writing Change After 2023? | Did AI and platform changes alter dream writing? |
| **Everyone** | 6 Discussion and Limitations | Each person writes one paragraph; Keyu edits them into one section. |
| Not yet assigned | Abstract | Suggestion: Keyu, at the end. |

**Notes on the split**
- Each person owns one question, with its methods and results together.
- If anyone gets stuck or runs short on time, say so in the group chat and we'll rebalance.
- **Moved from Section 5 to Section 4:** the nightmare-flair relabelling. It is a 2020 result, inside Period A.

**Events and hypotheses (read this before writing Section 4)**
- We **report every event we tested, whatever the result.** These events were fixed in the code before we looked at any results:
  - COVID onset (2020 vs 2019);
  - COVID two years on (2021 vs 2019);
  - Ukraine (2022 vs 2021);
  - Ukraine skipping the COVID years (2022 vs 2019).
- **Adding events now** (for example the 2020 US election or the January 2021 vaccine rollout) is fine if we label them **exploratory**, use the same placebo calibration, and report them even when they show nothing.
- **The scan of all 75 one-year windows** already covers "other things that happened". It ranks where the big changes are without anyone picking them.
- **We do not choose hypotheses after seeing the results and present them as if they came first.** Our placebo p-values are only valid when the event is fixed in advance.
- **Framing:** the honest version is already a strong story. Published research expected dreams to change during COVID; that is our hypothesis. Our tests show the change is mostly literal pandemic words, used to describe waking life.

---

## Part 2. Data handoff

### 2.1 Where the data is

**Google Drive folder:** https://drive.google.com/drive/folders/1EjtYzwK8vfaZ-jccVM0l3-4XIkn2jqDU. It is shared with the group only, not with "anyone with the link".

```
data/
  DATA_README.md        description of the data
  raw/
    2016-01.jsonl.gz    one file per month: 129 files, 2016-01 to 2026-09 (~156 MB)
    ...
    2026-09.jsonl.gz
    manifest.json       posts per month and download time
```

**Verified on 3 December 2026**
- The Drive copy is complete: 129 monthly files plus the manifest.
- The file sizes match the local copy, which was recounted from scratch with these results:

| Quantity | Value |
|---|---|
| Raw posts (equal to the manifest sum, no duplicate IDs) | 399,952 |
| Clean posts | 313,470 |
| Period A clean posts | 161,920 |
| Period B clean posts | 151,550 |
| Period A posts with no text | 21.6% (18.9% deleted by authors, 2.7% removed by moderators) |

No month is empty.

### 2.2 What one post looks like

Each line of a monthly file is one JSON object with these 7 fields:

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Reddit post ID. **Never publish it**: it links straight back to the post. |
| `author` | string or null | The username, replaced by a 16-character salted hash. It is the same code for the same person. Null for deleted accounts and AutoModerator. |
| `created_utc` | int | Posting time, in seconds since 1970 (UTC). |
| `title` | string | Post title. |
| `selftext` | string | Post body: `"[deleted]"` if the author deleted it, `"[removed]"` if moderators removed it, empty for title-only posts. |
| `flair` | string or null | Label chosen by the poster ("Nightmare", "Question", and so on). |
| `removed` | bool | True if the body is `[deleted]` or `[removed]`, meaning the text is gone. |

### 2.3 Setting it up (each teammate)

```bash
mkdir -p data/dreams/raw
cp /path/to/drive/data/raw/*.jsonl.gz /path/to/drive/data/raw/manifest.json data/dreams/raw/
ls data/dreams/raw/*.jsonl.gz | wc -l        # must print 129
```

**Do not download r/Dreams again.** The archive changes over time, and a new download would give different author codes.

### 2.4 Does the data need processing? No.

- The raw files are the only input. Nobody processes anything by hand.
- **Cleaning:** `load_clean()` in `src/explore.py` applies the clean rule. Its first run saves `data/dreams/clean.pkl`, which takes a few minutes and is about 1.2 GB. Later runs load in seconds.
- **Method-specific steps:** each analysis script does its own steps inside the script. These are:
  - one post per author per month;
  - length bins;
  - the vocabulary;
  - the period split.
- **Don't build your own cleaned copy with different rules.** Use `load_clean()`, or copy the definitions in Part 3.4 exactly. Otherwise the numbers won't match across sections.

### 2.5 Things to know before analysing

- **Two periods.** In July 2023 the archive changed how it collects posts.
  - Before July 2023, deleted posts arrive with no text, so they drop out in cleaning: about 20–25% per year.
  - After July 2023, posts are saved when they are created, so later-deleted posts keep their text, and we can't tell which ones they are. The removed share is about 1–2%.
  - As a result, compare levels only within a period. Across the July 2023 line, compare only the direction of a trend.
- **Don't filter on flair.**
  - 95% of 2016 posts have no flair, against about a third from 2021.
  - The "Question" flair jumped in 2022.
  - A dream-flair filter keeps 3% of 2016 posts but 44% of 2021 posts.
  - Use the text instead: about half of clean posts say "I had a dream", "I dreamt", "in my dream" or "last night", and that share is steady.
- **Adjust for post length.** Median length fell from 199 words (2016) to 159 (2022). Raw shares therefore make almost every word look like it is declining.
- **Most people post once.** 84% of authors in 2016–2022 posted once. Use `author` to keep one post per person.
- **Removed posts have no text.** There are 45,817 in 2016–2022: 88% deleted by their authors and 12% removed by moderators. Nothing can be recovered from them.

### 2.6 Still missing

- **r/Vent control data**, needed for Sections 4 and 5.
  - Sumin already ran the r/Vent comparison, so she probably has it locally. Ask her to upload it to the Drive as `data/vent/raw/`.
  - Otherwise, download it with the commands in Part 3.3.

---

## Part 3. Rules and setup

### 3.1 Rules for anyone, human or agent

1. **Privacy.**
   - Committed files, the website and the paper contain **aggregates only**: no post text, no quotes, no usernames, no post IDs.
   - Example words such as "quarantine" are fine. Sentences from posts are not.
2. **Never upload, print or commit `data/.salt`.** It is the secret used to scramble usernames.
3. **Never commit anything under `data/`.** It is gitignored. The Drive folder stays group-only.
4. **Work on your own branch made from `main`.** Never push to another person's branch. Ask before editing a teammate's file; adding new files is fine.
5. **Seeds.** Every random step uses `SEED = 236` unless a script sets its own.
6. **Code style.**
   - Plain, readable Python.
   - A new script goes in `src/` and has a docstring saying how to run it and what it writes.
   - It writes JSON, CSV or PNG to `results/<area>/`.
7. **Numbers in the paper.**
   - Every number must come from a results file listed in Part 6.
   - Never type a number that no script produced.
   - Never hand-edit result files.

### 3.2 Environment

```bash
git clone <repo url> && cd stat-236-final-project
git checkout main && git pull
git checkout -b <yourname>-paper
python3 -m venv .venv && source .venv/bin/activate
pip install numpy pandas scipy scikit-learn matplotlib requests
```

You need Python 3.10 or newer. A laptop with 16 GB of RAM is enough; no GPU is needed.

### 3.3 Downloading r/Vent (only if Sumin hasn't uploaded it)

```bash
python src/fetch_archive.py --subreddit vent --start 2018-03 --end 2020-10 --first 2020-03,2020-06
python src/fetch_archive.py --subreddit vent --start 2021-03 --end 2022-06 --first 2022-03,2022-06
python src/fetch_archive.py --subreddit vent --start 2024-03 --end 2026-06 --first 2025-03,2025-06
```

- Files go to `data/vent/raw/`.
- The download can be stopped and restarted; months already downloaded are skipped.
- It takes a few hours, so run it in the background.
- The first run creates your own `data/.salt`. That is fine, because r/Vent author codes are only compared within r/Vent.

### 3.4 Shared definitions (all scripts must use these)

| Name | Definition | Where in code |
|---|---|---|
| text | `title + " " + selftext`, with URLs removed (`https?://\S+`, `www\.\S+`) | `src/check_data.py: load()` |
| n_words | number of whitespace-separated tokens in text | same |
| removed | selftext is `[deleted]` (removed by the author) or `[removed]` (removed by moderators) | `src/fetch_archive.py: to_row()` |
| **clean post** | not removed **and** n_words ≥ 30 | `src/explore.py: load_clean()` |
| low | lowercased text, with curly apostrophes made straight | same |
| month | `YYYY-MM` of `created_utc`, in UTC | same |
| **Period A** | `"2016-01" <= month < "2023-07"` (`PERIOD_A_END = "2023-07-01"`) | `src/act3_change.py` |
| **Period B** | `"2023-07" <= month <= "2026-09"` | — |
| dream-narrative post | text matches `NARRATIVE` ("I had a dream", "I dreamt", "in my dream", "last night", …) | `src/check_data.py` |
| question post | text matches `QUESTION` | `src/check_data.py` |
| tokens | `re.findall(r"[a-z]{3,}", low.replace("'", ""))`, minus sklearn English stop words and `GENERIC` | `src/course_methods_check.py` |
| length bins | 10 deciles of n_words (`pd.qcut(n_words, 10)`) | `act3_change.py`, `report_data.py` |
| one post per author per month | keep one random post per (author, month); posts with a null author are all kept | `act3_change.py: build()` |
| window | 4 calendar months (`WIN = 4`) | `act3_change.py` |
| year-lag comparison | the window starting at month s vs the window starting 12 × lag months earlier | `act3_change.py` |
| placebo pair | a lag-1 comparison starting no later than 2019-11, so both windows end before March 2020 (35 pairs) | `act3_change.py` |

---

## Part 4. Full run order

Run from the repo root, in this order. If a script crashes, fix the cause in a new commit and rerun it.

```bash
# --- Tests: all must pass before trusting anything ---
python src/test_hc_adjusted.py
python src/test_topic_methods.py
python src/test_topicscore.py

# --- Section 2 (Mert): data ---
python src/check_data.py              # monthly checks vs the archive -> results/data_check*.{csv,json}
python src/explore.py                 # builds data/dreams/clean.pkl; motifs -> results/explore/
python src/act1_data.py               # 🆕 Section 2 tables + monthly figure -> results/act1/
python src/act1_sensitivity.py        # 🆕 sampling-sensitivity experiment -> results/act1/

# --- Section 3 (Ingrid): dream structure, Period A ---
python src/act2_structure.py          # 🆕 about 30-60 min -> results/act2/

# --- Section 4 (Sumin): COVID and other events, Period A ---
python src/act3_change.py --selftest
python src/act3_change.py             # -> results/act3/act3_results.json, act3_by_window.csv
python src/act3_extensions.py pcdiag
python src/act3_extensions.py recent  # part (a) goes in Section 4; part (b) only in Section 5
python src/act3_extensions.py power
python src/act3_extensions.py robust
python src/act3_extensions.py context
python src/act3_extensions.py control # needs data/vent/raw, 2018-03 .. 2020-10
python src/act3_lfdr.py               # 🆕
python src/act3_extensions.py figure
python src/act3_extensions.py tables

# --- Section 5 (Keyu): writing after 2023, Period B ---
python src/act3_extensions.py ai_markers
python src/act3_extensions.py eerie
python src/act3_extensions.py vent_ai # needs r/Vent Mar-Jun 2022, 2024, 2025, 2026
python src/ai_hc_detector.py          # 🆕
python src/ai_same_author.py          # 🆕 optional
```

---

## Part 5. The paper, section by section

**How this matches the course report instructions.** They give a suggested structure, not a required one. We keep their five parts but put methods and results together within each research question:

| Their part | Our sections |
|---|---|
| Introduction | Section 1 |
| Methodology (including data collection and cleaning) | 2.1, 2.2, 3.1, 4.1, 5.1 |
| Results (including exploratory analysis) | 2.3, 3.2, 4.2, 5.2 |
| Discussion (strengths, limitations, future work) | Section 6 |
| Appendix (implementation, supplementary tables, simulations) | Appendix A |

**Formatting (course guidelines, page 3).** Recommended, not strict:
- 12pt font, single line spacing.
- Main body about **8 pages or fewer**, not counting the appendix.
- **Page budget:**

  | Section | Pages |
  |---|---|
  | 1 Introduction | 0.75 |
  | 2 Data | 1.5 |
  | 3 Types | 1.75 |
  | 4 COVID | 2 |
  | 5 After 2023 | 1.25 |
  | 6 Discussion | 0.75 |

  Extra tables and figures go in the appendix.
- **No code in the main report.** Give the implementation choices in words instead: how K was chosen, the tuning parameters, and whether package defaults were used. The rubric grades this under Methodology (25%).

The paper itself is written in the group's Overleaf template (one file per section under `sections/`). The notes below are suggestions for what each section could cover; each owner shapes their own section. Leave the older `report/0X_*.md` files alone unless their author agrees.

The numbers below come from the last run on `main`. After you rerun, use the new values and note any change in your pull request.

---

### Section 1. Introduction (Mert ✍️)

Length: about 1 page.

- **Research question:** do reported dreams change over time, and around major events? Or do they look stable once we account for how the data was collected?
- **Motivation:**
  - r/Dreams has 313,470 clean first-person dream reports over ten years, far more than any lab dream bank.
  - Big events give natural before-and-after comparisons.
- **The data, and why it suits the question** (one short paragraph; the course instructions ask for this):
  - Every r/Dreams post from January 2016 to September 2026.
  - The reports are written in the first person and close to waking.
  - Posts are timestamped, so they can be compared before and after events.
  - Volume is large enough to test thousands of words.
  - Caveats: posters are self-selected Reddit users, and some posts were deleted (details in Section 2).
- **Why it is hard:**
  - Words that change over time can describe waking life ("since lockdown I keep dreaming…") rather than what happened in the dream.
  - Platform changes (flair, post length, how the archive collects posts) move word frequencies on their own.
  - We test thousands of words at once.
- **Prior work:**
  - Das et al. (Reddit dream reports);
  - pandemic-dream surveys, which found more anxious and pandemic-related dreams in 2020 — the published expectation we test;
  - Higher Criticism (Donoho and Jin) and SCORE / Topic-SCORE (Jin; Ke and Wang) from class.
- **Contributions:**
  1. A cleaned ten-year corpus, with the July 2023 archive discontinuity documented.
  2. Dream types that are real locally but mixed overall.
  3. A calibrated change test showing that COVID appears as literal words, not as broadly different dreams.
  4. Evidence that text written after 2023 is affected by AI-assisted writing.
- **Headline results paragraph:** write this last.
- **Don't** claim that "dreams changed because of COVID". Our evidence is about the words used in posts.

---

### Section 2. Data and Study Design (Mert)

#### 2.1 Method: corpus construction (✅ existing scripts + 🆕 `act1_data.py`)

**Write** (about ½ page). Cover these points:
- **Data source and collection:**
  - The Arctic Shift API: every r/Dreams submission from January 2016 to September 2026, downloaded day by day.
  - Usernames are replaced by salted hashes at download.
- **Cleaning:**
  - The clean rule, and why the 30-word minimum is used: it drops title-only posts and posts with no dream report.
  - There is no flair filter (Part 2.5 says why).
- **Missing or deleted text:**
  - 21.6% of Period A posts have no text: 18.9% deleted by their authors and 2.7% removed by moderators.
  - The likely bias is that private posts (relationships, trauma, sex) get deleted more often. The deleted share also rose to 25% in 2020–2021.
- **Primary and supplementary periods:** Period A is used for content, Period B only for writing style.
- **July 2023 archive discontinuity:**
  - Before July 2023, deleted posts arrive with no text: we can count them but never read them.
  - After July 2023, deleted posts keep their text and can't be identified.
  - Levels are therefore not comparable across July 2023, only the direction of trends.
  - A word that rises in 2020–2021 could partly reflect which posts were *not* deleted. We state this as a limitation and don't correct for it.

**Spec for `src/act1_data.py`** (aggregates only; writes `results/act1/act1_data.json` and `results/act1/fig_monthly.png`):
- Reuse `check_data.load()` and `explore.load_clean()`; don't re-implement the cleaning.
1. **Totals** for all data, Period A and Period B:
   - raw posts;
   - removed posts, split into `[deleted]` and `[removed]`;
   - posts under 30 words;
   - clean posts.
2. **By year:**
   - Rows: 2016 … 2022, 2023 H1, 2023 H2, 2024, 2025, 2026 (January–September).
   - Columns: all posts; clean posts; unique authors among clean posts; median n_words; removed share (split into deleted by authors and removed by moderators); share of clean posts with no flair; share of clean posts matching NARRATIVE.
3. **Monthly series:** posts, clean posts and removed share, January 2016 – September 2026, with a vertical line at July 2023. This is Figure 1.
4. **Authors in Period A:**
   - share of authors with exactly one clean post;
   - share of clean posts written by the top 1% of authors;
   - number of clean posts left after keeping one post per author per month.
5. **Archive check:** copy the "monthly counts equal archive totals" result from `results/data_check.json`.

#### 2.2 Sampling-sensitivity experiment (🆕 `src/act1_sensitivity.py`)

- **Purpose:** test whether our descriptive conclusions survive other reasonable sampling and preprocessing choices. Section 4 runs the same kinds of subsamples for the COVID test, so this section covers **descriptive trends** and Sumin covers HC.
- **Spec** (aggregates only; writes `results/act1/act1_sensitivity.json` and `fig_sensitivity.png`):
  1. **Items:** the 14 regexes in `ITEMS` from `src/robustness_samples.py`:
     - internet slang, therapy words;
     - monsters/demons, "nightmare" named, sleep paralysis, killing someone;
     - mother, sibling, partner;
     - fear words;
     - sex, naked in public, cheating, flying.
  2. **Sample:** Period A clean posts, grouped by year (2016 … 2022, 2023 H1).
  3. **Variants:** compute the yearly share of posts matching each item under the 2 × 2 × 2 × 2 = 16 combinations of four switches:
     - all posts vs one post per author per month (`act3_change.build` rule);
     - raw share vs length-adjusted share (`report_data.length_adjusted`);
     - all clean posts vs dream-narrative posts only (`NARRATIVE`);
     - question-style posts included vs excluded (`QUESTION`).
  4. **For each item and variant**, record the change 2016 → 2022 and the change 2019 → 2021 as a ratio.
  5. **Summary per item:**
     - whether all 16 variants agree in direction;
     - the minimum and maximum ratio;
     - which switch moves the ratio most.
  6. **Optional:** repeat for Topic-SCORE topic prevalence, using the per-post topic weights from Section 3 (`act2_structure.py`) once Ingrid has run it.
- **Expected:**
  - Length adjustment matters most: raw shares fall for almost everything.
  - Slang (+80%) and nightmares (+26%) keep their direction, as do monsters (+29%), sleep paralysis (+27%) and sex (−31%).
  - The earlier `robustness_samples.py` check (2018 → 2022, three samples) found the same directions.

#### 2.3 Results: data quality and final samples

| Quantity | Value |
|---|---|
| raw posts | 399,952 |
| clean posts | 313,470 |
| Period A clean posts | 161,920 |
| Period A after one post per author per month | 144,096 |
| Period B clean posts | about 151,550 |
| vocabulary for the change tests | 7,909 words |
| monthly counts vs archive totals | match in all 84 months of 2016–2022 |

- **Clean posts by year:** 2016 8,111; 2017 10,013; 2018 15,348; 2019 25,005; 2020 33,580; 2021 28,720; 2022 28,559.
- **Removed share by year:** 2016 14.0%; 2017 15.9%; 2018 19.3%; 2019 20.8%; 2020 24.4%; 2021 25.1% (moderators 7.6%); 2022 19.8%; 2023 H1 21.9%. After July 2023 it is about 1–2%.
- **Median post length:** 199 words (2016) falling to 159 (2022).
- **Authors:** 84% posted once.
- **Exploratory overview** (the course instructions allow exploratory analysis in Results). One short paragraph plus a small table, from `results/explore/` and `results/report/report_data.json`, recomputed on Period A:
  - shares of common motifs (falling, chase, teeth, death, sex, flying, …);
  - shares of people mentioned (mother, partner, ex, …);
  - shares of tone words;
  - motif pairs that often occur together;
  - posting time of day.
- **Write:**
  - Table 1 is the by-year table; Figure 1 is the monthly series.
  - Give the results of the sensitivity experiment.
  - **Limitations:** Reddit users are not the general population; deleted posts are not random.
  - **Implications for the two-period design.**

---

### Section 3. Do Dreams Have Types? (Ingrid, 🆕 `src/act2_structure.py`, Period A)

**Why the new script is needed:**
- The existing `pilot3/community.py` (on `main`) ran on 2018–2021 with sentence embeddings, not on Period A.
- Use it as a template: copy its functions `knn_graph`, `top_eigs`, `score_ratios`, Mixed-SCORE and `words_net` into the new script. Don't import from `pilot3/`.

#### 3.1 Method: community detection

**Suggested spec for `src/act2_structure.py`** (a starting point; Ingrid decides the final choices; aggregates only; writes to `results/act2/`):
1. **Sample:**
   - Period A clean posts, one post per author per month.
   - Then a random sample of **60,000** posts (`SEED = 236`). Record n.
2. **Semantic representation:**
   - `TfidfVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, stop_words=ENGLISH_STOP_WORDS | GENERIC, min_df=50, max_df=0.3, sublinear_tf=True)`.
   - Then `TruncatedSVD(n_components=100, random_state=236)`.
   - Then L2-normalise each row.
   - Record the vocabulary size and the explained variance.
3. **Nearest-neighbour network:**
   - Connect each post to its k = 15 nearest neighbours by cosine.
   - Symmetrise with A = max(A, Aᵀ), unweighted.
   - Keep the largest connected component and record the share kept.
4. **SCORE:**
   - Take the leading K eigenvectors and form the ratios ξ_k / ξ_1, truncated at ±log(n).
   - Run k-means with `n_init = 10` and `SEED`.
5. **Choice of K:** report three criteria.
   - (a) the eigengap in the top 20 eigenvalues;
   - (b) modularity for K = 4..20;
   - (c) split-half stability: the ARI of labels when the network is rebuilt on two random halves of the vocabulary.
   - Default to **K = 12** unless the criteria clearly disagree, and say which criterion decided.
6. **Mixed-SCORE:**
   - Vertex hunting: k-means with 10K centres, then the K-vertex convex hull.
   - Compute each post's membership π_i and its purity max_k π_ik.
   - Report:
     - mean purity;
     - share of pure posts (purity > 0.8);
     - share of mixed posts (purity < 0.5);
     - agreement between argmax π and the hard SCORE label.
7. **Topic-SCORE and the choice of number of topics:**
   - Count matrix: `CountVectorizer(min_df=100, max_df=0.3, max_features=3000)` on the same tokens; keep posts with at least 10 vocabulary words.
   - For K in [6, 8, 10, 12, 15], fit three models:
     - Topic-SCORE: `topicscore.topic_score(D, K, n_clusters=10*K, seed=0)`;
     - NMF anchor words: `topic_methods.nmf_anchor`;
     - LDA: `course_methods_check.fit_lda`.
   - **Choose K by split-half author stability:**
     - Split authors by `int(author[:8], 16) % 2`.
     - Fit each model on each half and match topics by cosine (`topicscore.match_topics`).
     - Count the topics with cosine ≥ 0.8.
     - Pick the K with the most stable topics, summed over the three methods.
   - **For each topic at the chosen K, report:**
     - top 8 words;
     - stability;
     - best cosine with an NMF or LDA topic;
     - prevalence by year (2016 … 2023 H1).
8. **Word communities:**
   - PPMI between the top 2,000 words.
   - kNN graph with k = 20, then SCORE.
   - Report the top 10 words per community.
9. **ARI/NMI comparison:**
   - Main comparison: post communities vs each post's largest Topic-SCORE topic.
   - Baselines: a random relabelling (should give about 0), and SCORE vs normalised-cut spectral clustering.
10. **Outputs:**
    - `act2_structure.json`, containing all of the above;
    - `fig_eigs.png`;
    - `fig_purity.png`;
    - `fig_topics_by_year.png`.

**Checks:**
- Test SCORE and Mixed-SCORE first on a planted block model with three communities and a known mixed share. The labels must be recovered with ARI > 0.9.
- Don't name a topic unless its stability is at least 0.8. In the earlier run, teeth and school were **not** stable.

**Write** (about 1 page), one paragraph per method:
- semantic representation → kNN graph → SCORE, and how K was chosen;
- Mixed-SCORE as a degree-corrected mixed-membership model;
- Topic-SCORE as a topic model with anchor words;
- the word co-occurrence network;
- ARI and NMI, each defined in one line.

#### 3.2 Results: dream structure

Expected directions, from the earlier pilot on 2018–2021. **Replace these numbers with the Period A run.**
- **Large everyday-dream community:** about 59% of posts (house, room, door, woke, people). Modularity 0.39 for SCORE and 0.59 for normalised cut.
- **Specialist communities:** lucid dreaming, animals and demons, water and disaster, sleep paralysis.
- **Mixed membership:** about 83% of posts have purity < 0.5; about 3% are pure; mean purity is 0.43.
- **Disagreement between representations:** ARI ≈ 0.04, NMI ≈ 0.08. The eigengap suggests K ≈ 5.
- **Earlier 2016–2022 topic sweep:** number of stable topics by method and K.

  | Method | K = 6 | K = 8 | K = 10 | K = 12 | K = 15 |
  |---|---|---|---|---|---|
  | Topic-SCORE | 5 | 5 | 5 | 7 | 7 |
  | NMF | 2 | 4 | 5 | 5 | 7 |
  | LDA | 6 | 6 | 6 | 5 | 12 |

  So K = 15 was chosen.
- **Conclusion:** dream types are real locally, mixed overall, and depend on the method.
- **Limitations of the structural methods:** the choice of K, the text representation, and the sample.
- **Figures:** a histogram of purity, and a table of the stable topics with their top words.

---

### Section 4. Did COVID Change Dream Reports? (Sumin, ✅ `act3_change.py` + `act3_extensions.py`, 🆕 `act3_lfdr.py`)

#### 4.1 Method: temporal-change testing

The design already implemented in `act3_change.py` (Sumin can adapt it):
1. **Calendar-matched windows:** each 4-month window is compared with the same months one year earlier, which removes seasonality. Use lags of 1, 2 and 3 years, with all windows inside Period A.
2. **Word presence:**
   - Build a binary post × word matrix.
   - Vocabulary: words in at least 100 posts and at most 50% of posts (7,909 words).
   - Keep one post per author per month.
3. **Length-standardised z for each word:**
   - Within each of the 10 length bins, take the difference in rates between the two windows.
   - Average over bins, weighting each bin by its number of posts.
   - Divide by the standard error. This is `zscores()` in `act3_change.py`.
4. **Higher Criticism and maximum |z|:**
   - Compute two-sided p-values from the z-scores.
   - HC+ (α₀ = 0.5) = max over i ≤ α₀p with p₍ᵢ₎ ≥ 1/p of √p (i/p − p₍ᵢ₎) / √(p₍ᵢ₎(1 − p₍ᵢ₎)).
   - Report HC, i* and the top words that rose and fell.
   - Max-|z| is the largest single-word |z|.
   - In one sentence, say why: HC targets "rare and weak" changes; max-|z| targets "rare and strong" ones.
5. **Event-word removal:** recompute after dropping the fixed lists.
   - `EVENT_WORDS["pandemic"]`: 32 words, 24 of them in the vocabulary.
   - `EVENT_WORDS["war"]`: 26 words, 23 in the vocabulary.
   - The lists go in the appendix.
6. **Events tested:**

   | Event | Event window | Baseline |
   |---|---|---|
   | COVID onset | Mar–Jun 2020 | Mar–Jun 2019 |
   | COVID two years on | Mar–Jun 2021 | Mar–Jun 2019 |
   | Ukraine | Mar–Jun 2022 | Mar–Jun 2021 |
   | Ukraine skipping COVID | Mar–Jun 2022 | Mar–Jun 2019 |

   Each event is also run on three subsamples: all clean posts; dream-narrative posts only; question-style posts excluded.
7. **Broad scan:** all 75 lag-1 comparisons in Period A, ranked by HC.
8. **Calibration and robustness:**

| Check | Command | What it guards against |
|---|---|---|
| Placebo year pairs | in `act3_change.py` | A wrong null distribution. Uses 35 lag-1 pairs that end before March 2020. p = (1 + number of placebos at least as large) / 36, so the smallest possible p is 1/36 = 0.0278. |
| Empirical null | in `act3_change.py` (`hc_empirical_null`) | Correlated words. Efron central matching fits N(δ, σ²) to the central z-scores (half-width 1.5, 60 bins), then standardises before computing HC. |
| Equal sample sizes | `act3_extensions.py recent`, part (a) | HC growing with n. COVID windows are larger (11,245 / 7,574 posts) than the median placebo windows (4,672 / 3,144), so subsample COVID to placebo size many times. Part (b) uses Period B, so it belongs in Section 5 only. |
| Power | `act3_extensions.py power` | "No change" really meaning "no power". Plant rises in k = 3, 10, 30, 100 or 300 words with relative increase r from 0.1 to 2, in the 2019-03 vs 2018-03 placebo. |
| Alternative windows and preprocessing | `act3_extensions.py robust` | Analyst choices: window length, vocabulary threshold and α₀ varied for COVID onset. Also runs the nightmare/recurring flair check. |
| Context vs content | `act3_extensions.py context` | Pandemic words that describe waking life rather than the dream. Heuristic sentence patterns; say so in the text. |
| r/Vent control | `act3_extensions.py control` | Changes that aren't specific to dreams. 2,500 posts per window, 6 placebos. |
| PC-adjusted HC | `act3_extensions.py pcdiag` | Appendix only. **It fails here:** placebo windows overlap (r ≈ 0.75, so the 35 placebos act like about 10), and the held-out variance is 1.3–1.9 times the model's estimate. |
| **Local FDR** | **🆕 `act3_lfdr.py`** | Tells us *which* words changed, not only *whether* something did. |

**Suggested spec for `src/act3_lfdr.py`** (a starting point; Sumin decides; Efron local FDR, Lecture 2; writes `results/act3/act3_lfdr.json` and `fig_lfdr.png`):
1. **Inputs:** per-word z-scores for each event and each of the 35 placebo pairs, using all clean posts. Reuse `act3_change.build`, `cell_counts` and `zscores`.
2. **Null:** N(δ, σ²) from `hc_adjusted.empirical_null(z)`.
3. **Mixture density f**, by Lindsey's method:
   - 120 equal bins on [−8, 8];
   - Poisson regression of the bin counts on a natural cubic spline with 7 degrees of freedom (`statsmodels` GLM, or `PoissonRegressor` on `SplineTransformer(n_knots=6, degree=3)`);
   - f = fitted count / (n × bin width).
4. **Local FDR:** estimate π₀ by central matching, capped at 1. Then lfdr(z) = π₀ f₀(z) / f(z), capped at 1.
5. **Report for each event:** the words with lfdr < 0.2 and their z, and how many there are, with and without event words.
6. **Calibrate:** count the words with lfdr < 0.2 in each placebo. The event's p-value is (1 + number of placebos with a count at least as large) / 36.
7. **`--selftest`:** draw 5,000 z from N(0.1, 1.1²) plus 50 from N(4, 1).
   - At least 70% of the 50 planted words must get lfdr < 0.2.
   - At most 1% of the null words may.
8. **Expected:** for COVID onset, the words with lfdr < 0.2 are almost all pandemic words. After removing them, few remain, and the count is within the placebo range.

#### 4.2 Results: changes from 2016 to June 2023

Write one paragraph per item, in this order:

- **Literal pandemic vocabulary (4.5):**
  - COVID onset: HC+ 10.56, against a placebo maximum of 6.93 (p = 1/36).
  - Empirical-null HC 7.69, against a placebo maximum of 4.04.
  - Driven by about 12 words: quarantine, covid, coronavirus, pandemic, virus, lockdown, …
  - Largest |z| 10.5, against a placebo maximum of 5.2.
- **After removing event words (4.6):**
  - Without the 24 pandemic words, HC+ is 7.11 (ratio to the placebo maximum 1.02), and empirical-null HC is 2.37 (p = 0.11).
  - At equal sample sizes it never beats every placebo.
  - What remains are Reddit-culture words ("does", "mean", "minecraft", "lol").
  - Two years on (2021 vs 2019), HC stays high (16.77) even after removal, but the words driving it are lol, nightmare, recurring and tiktok: slang and flair effects, not dream content.
- **Context vs dream content (4.7):**
  - 2,035 posts from March 2020 – June 2021 contain a pandemic word.
  - 30.4% use it only as waking-life context, and 9.1% only inside the dream.
  - Most posts match neither pattern; the patterns are heuristic.
- **r/Vent control (4.8):**
  - At a common size of 2,500 posts per window, r/Vent's COVID HC is 15.43, against a placebo maximum of 9.91.
  - Without pandemic words, r/Vent is still 12.02 against 10.74, with max-|z| 4.9 against 4.13. Its leading words are risk, safe, grocery and government.
  - r/Dreams without pandemic words is borderline: HC 6.20 against 6.03, and max-|z| 3.72 against 4.20.
- **Ukraine (4.9):**
  - 2022 vs 2021: HC+ 7.14 (p = 0.028), carried by ukraine, russia, putin and war.
  - Without war words, HC+ is 5.01 (p = 0.33).
- **Nightmare-flair relabelling (4.9):**
  - Flairs named "Nightmare" and "Recurring" were added in October 2020.
  - Among posts *without* the flair, the word "nightmare" fell from 10.5% to 8.6%, and "recurring" from 3.9% to 2.7%.
  - So the apparent rise is a labelling effect.
- **Robustness (4.9):**
  - With COVID-like sample sizes, HC detects 30 words rising by 50%, or 100 words rising by 35%, with power about 1. Max-|z| detects 3 words that double.
  - So "no broad change" rules out moderate, widespread shifts.
  - In the robustness variants, COVID onset beats every placebo (`beats_all`).
  - Also report the local-FDR words.
  - The PC-adjusted HC goes in the appendix as a negative result.
- **Figures and tables:**
  - Figure 4.1: `fig_act3_main.png`.
  - Table: events × (HC, placebo p, HC without event words, p).
  - Full tables: `report/A_act3_tables.md`, generated by the `tables` command.

---

### Section 5. Did Dream Writing Change After 2023? (Keyu, ✅ `act3_extensions.py ai_markers / eerie / vent_ai`, 🆕 `ai_hc_detector.py`, optional 🆕 `ai_same_author.py`)

#### 5.1 Method: platform-artifact diagnostics

1. **Separate post-2023 analysis period:** Period B only. Compare it with Period A only on the direction of trends.
2. **Em dash and AI-associated vocabulary** (`ai_markers`):
   - Monthly share of posts containing an em dash (—), "genuinely", "incredibly", "completely", "unsettling" or "lingering".
   - The pre-ChatGPT baseline is July 2021 – November 2022.
   - Find the first month in which the em-dash share is more than twice the highest pre-ChatGPT month.
   - Compare how often the AI words appear in posts with an em dash and in other posts.
3. **Keyboard controls** (same command): double hyphen, spaced hyphen, curly apostrophe, and lol/idk.
   - These change with keyboards and phones, not with AI.
   - If they stay flat while the em dash rises, the rise is not a typing artifact.
4. **Author concentration** (same command): em-dash posts in 2025–26, the number of distinct authors, and the share posted by the top 10 authors.
5. **r/Vent comparison** (`vent_ai`):
   - The same markers in March–June of 2019, 2021, 2022, 2024, 2025 and 2026.
   - z computed at a common size of 8,751 posts.
6. **"Eerie dreams" sensitivity test** (`eerie`):
   - A naive comparison within Period B: July 2023 – June 2024 vs January 2025 – September 2026.
   - Measure an eerie lexicon (unsettling, eerie, ominous, surreal, liminal, …).
   - Repeat after removing posts with an em dash.
   - As a comparison, remove the same number of random posts instead.
7. **HC as a detector** (🆕 `src/ai_hc_detector.py`; a suggested spec, Keyu decides; Lecture 5; writes `results/ai/ai_hc_detector.json` and `fig_ai_hc.png`):
   1. **Data:** Period B clean posts, one post per author per month.
   2. **Features:** the 7,909-word vocabulary plus 12 style features, each coded as present or absent per post:
      - em dash, en dash, double hyphen, spaced hyphen;
      - curly apostrophe, curly double quote;
      - the ellipsis character, "...";
      - semicolon, colon;
      - "genuinely";
      - paragraph breaks.
   3. **Windows:**
      - before = July 2023 – October 2024;
      - after = November 2024 – September 2026. November 2024 is the first month above twice the pre-ChatGPT maximum.
   4. **Test:**
      - Subsample both windows to the same n, with 20 draws (`SEED = 236 + draw`).
      - Compute length-standardised z, then HC+, empirical-null HC and max-|z|.
      - Report the median over draws.
   5. **Calibration within Period B:**
      - Pairs of equal-length adjacent blocks inside July 2023 – October 2024 (July 2023 – January 2024 vs February – August 2024, and every one-month shift that stays inside), each subsampled to the same n.
      - Second reference: adjacent 8-month block pairs inside Period A. Label these as a different sample.
   6. **Which features drive the result:**
      - List the top 30 features up and the top 30 down by z.
      - Mark which are style features and which are AI words.
   7. **Remove and retest:**
      - Drop the style features and the 5 AI words, then recompute HC.
      - Separately, drop posts that contain an em dash, then recompute.
      - If HC falls into the placebo range, the shift is mainly AI-style writing.
   8. **Self-test:** plant 10 features with a +100% rise in a before/before placebo pair. HC must beat every placebo.
8. **Same-author check** (optional 🆕 `src/ai_same_author.py`; writes `results/ai/ai_same_author.json`):
   1. Select authors with at least one post both before and after (windows as above).
   2. For each author, compute the em-dash share before and after.
   3. Report:
      - the number of authors;
      - the mean change, with a paired bootstrap 95% CI (2,000 resamples);
      - the share of authors who went from 0% to above 0%.
   4. A rise within the same authors can't come from new kinds of people joining the subreddit.
   5. If fewer than 500 authors qualify, report the number and say the check is underpowered.

#### 5.2 Results: the post-2023 writing shift

- **Large increase in em-dash use:**
  - 0.79% of posts before ChatGPT, against 5.05% in 2025–26 (×6.4).
  - The first month above twice the pre-ChatGPT maximum is **November 2024**.
  - The excess share is about 4.3% of posts.
  - March–June 2025 vs 2024: z = 16.2 at COVID's sample size, larger than any single word at COVID onset (10.5).
- **AI-associated intensifiers:** relative to other posts, posts with an em dash are more likely to contain:

  | Word | Ratio |
  |---|---|
  | unsettling | 4.5× |
  | lingering | 4.5× |
  | incredibly | 3.3× |
  | genuinely | 2.6× |

  Slang is *less* common in them (0.57×).
- **Keyboard controls flat:** double hyphen ×0.88, spaced hyphen ×1.05, curly apostrophe ×1.13, slang ×1.12.
- **Broad author participation:** 3,798 em-dash posts in 2025–26 from 3,631 different authors; the top 10 authors account for only 1.1%.
- **Timing in r/Vent:** report from `ai_markers_vent.json` whether r/Vent shows the same rise.
- **Spurious "eerier dreams" reading:**
  - A naive analysis says the eerie lexicon rose ×1.12 (z = 6.6).
  - Without em-dash posts, it is ×1.095 (z = 5.2). Random removal leaves z at about 6.7.
  - "genuinely" stays at z ≈ 12–14 either way.
  - Posts polished by AI without an em dash are still in the sample.
- **Period B is noisier in general:** at COVID's sample sizes, ordinary 2024–26 year pairs reach HC 14.6 (median 9.4). The words driving them are completely, genuinely, massive, era, and Spanish words. COVID onset would rank only 10th of 24 among them (`act3_recent_placebos.json`, part b).
- **Results from the HC detector and the same-author check.**
- **Interpretation and limitations:**
  - This is evidence that the *writing* changed, not that dreams changed. It is why Period B is excluded from claims about content.
  - No single post is labelled as AI-written.
- **Figure:** `fig_ai_markers.png`.

---

### Section 6. Discussion and Limitations (everyone writes one paragraph; Keyu edits ✍️)

About 1 page. Cover:
1. **The three findings together:**
   - dream types are mixed;
   - COVID appears as named words, with little sign of broadly different dreams, while r/Vent changes broadly;
   - text written after 2023 is affected by AI-assisted writing.
2. **Comparison with prior work:**
   - Pandemic-dream surveys found changed dreams; we mostly see waking-life context.
   - Why the results might differ: surveys vs naturally occurring text, and the power of our tests.
3. **Strengths of the methods** (the instructions ask for strengths as well as limitations):
   - placebo-calibrated nulls instead of theoretical ones;
   - comparisons matched by calendar and by sample size;
   - checks on sensitivity to how the data is sampled;
   - a control subreddit;
   - several structural methods that check each other;
   - everything reproducible from one command list.
4. **Lessons about the methods:**
   - HC needs a null calibrated with placebos.
   - Comparisons must use equal sample sizes.
   - The PC adjustment failed because the placebo windows overlap.
   - HC should be paired with max-|z| and a power analysis.
5. **What we can claim:** the words used in posts, calibrated against placebos.
6. **What we cannot claim:**
   - what people actually dreamt;
   - anything about deleted posts (21.6%, probably the private ones);
   - anything about the general population.
7. **Other limitations:**
   - the context patterns are heuristic;
   - flair and slang drift;
   - the placebos are few and correlated (effectively about 10).
8. **Text data after 2023:** AI-assisted writing now confounds any study of online self-reports. Our checks are cheap: markers, keyboard controls, author spread, and a control subreddit.
9. **Future work:** comparison with a dream bank, context labels checked by hand, posts in other languages.

---

### Appendix A. Data access and reproducibility (Mert ✍️)

1. **Code:**
   - repo URL;
   - commit hash of the final run;
   - the command list from Part 4.
2. **Data:**
   - Arctic Shift API, downloaded November 2026: r/Dreams posts from January 2016 to September 2026.
   - Monthly counts were checked against the archive's totals.
   - The raw data is not redistributed, because Reddit content belongs to its users. It is available to the instructor on request.
3. **Privacy:**
   - Usernames are hashed with a secret salt at download and never stored.
   - Outputs are aggregates only; no posts are quoted.
4. **Randomness:** seed 236. Subsample sizes and draw counts are recorded in each JSON.
5. **Tests:** synthetic tests cover HC, the empirical null, Topic-SCORE, NMF anchors, SCORE/Mixed-SCORE and local FDR (`src/test_*.py` and the `--selftest` options).
6. **Runtime:** a full rerun takes about 2–3 hours on a laptop, not counting the r/Vent download.
7. **Supplementary tables:**
   - the event-word lists;
   - the full Section 4 tables (`report/A_act3_tables.md`);
   - the full topic sweep;
   - the full results of the sampling-sensitivity experiment.
8. **Simulation results** (the instructions name these explicitly):
   - the power grid (`act3_power.json`, `act3_power.png`);
   - the self-tests that recover planted signals: HC, local FDR, SCORE / Mixed-SCORE, the HC detector, Topic-SCORE;
   - the PC-adjusted HC diagnostic as a negative result.
9. **Implementation details:**
   - library versions;
   - vectorizer settings;
   - seeds;
   - runtimes per script.

---

## Part 6. Where every number comes from

| Paper item | File | JSON path or column |
|---|---|---|
| Raw, clean, Period A and B counts; removed share by year | `results/act1/act1_data.json` | `totals`, `by_year` |
| Archive match | `results/data_check.json` | archive comparison |
| Sampling sensitivity | `results/act1/act1_sensitivity.json` | per item and variant |
| SCORE K, eigenvalues, modularity | `results/act2/act2_structure.json` | `score`, `eigs` |
| Mixed-SCORE purity | same | `mixed` |
| Topics, stability, K sweep | same | `topics`, `k_sweep` |
| ARI / NMI | same | `agreement` |
| Event HC, placebo p, top words | `results/act3/act3_results.json` | `events["all clean posts"][<event>]` |
| Event words removed | same | `...["event_words_removed"]` |
| Subsample filters | same | `events["dream-narrative posts only"]`, `events["question-style posts excluded"]` |
| Ranking of all one-year windows | same | `one_year_comparisons_ranked` |
| COVID at equal size | `results/act3/act3_recent_placebos.json` | `a_covid_shrunk_to_median_placebo_size` |
| Period B is noisier (Section 5 only) | same | `b_recent_placebos_at_covid_size` |
| PC-adjusted diagnostic | `results/act3/act3_pc_diagnostic.json` | all |
| Power | `results/act3/act3_power.json` | `grid`, `thresholds_max_of_placebos` |
| Robustness, nightmare flair | `results/act3/act3_robustness.json` | `covid_onset_robustness`, `nightmare_recurring_by_flair` |
| Context vs content | `results/act3/act3_context_vs_dream.json` | shares |
| r/Vent control | `results/act3/act3_control_vent.json` | `Dreams`, `vent` |
| Local FDR | `results/act3/act3_lfdr.json` | per event |
| AI markers | `results/act3/ai_markers.json` | `ratio_late_to_pre`, `first_month_em_dash_above_2x_pre_max`, `em_dash_*` |
| AI markers in r/Vent | `results/act3/ai_markers_vent.json` | `Dreams`, `vent` |
| "Eerie dreams" check | `results/act3/ai_eerie_check.json` | `eerie_lexicon_share`, `focus_words` |
| HC as an AI detector | `results/ai/ai_hc_detector.json` | all |
| Same-author check | `results/ai/ai_same_author.json` | all |

**Figures**

| Figure | File |
|---|---|
| Fig 1 | `results/act1/fig_monthly.png` |
| Fig 2 | `results/act1/fig_sensitivity.png` |
| Fig 3 | `results/act2/fig_purity.png` and `fig_eigs.png` |
| Fig 4 | `results/act3/fig_act3_main.png` |
| Fig 5 | `results/act3/fig_ai_markers.png` |
| Appendix | `fig_lfdr.png`, `act3_power.png`, `fig_ai_hc.png` |

---

## Part 7. Definition of done and known open issues

**Done means:**
- [ ] All tests and `--selftest` runs pass.
- [ ] Every 🆕 script exists, runs, has a docstring, and writes only aggregates.
- [ ] Every number in the Overleaf paper appears in a file listed in Part 6. Each one matches the expected value above, or the difference is explained.
- [ ] No Period B result is used as evidence about dream content. Period B appears only in Section 2 (as the supplementary period and in the discontinuity discussion) and in Section 5.
- [ ] A privacy check before each commit:
  - `git diff --stat` shows no files under `data/`;
  - running `grep -rE '"(id|author)"' results/` finds no post IDs or author codes.
- [ ] A pull request is open from your branch into `main`. No pushes to other people's branches.

**Known open issues:**
1. `pilot3/community.py` results use 2018–2021 data and sentence embeddings. The paper must use the Period A run of `act2_structure.py`.
2. Part (b) of `act3_extensions.py recent` uses Period B pairs. Cite it only in Section 5.
3. `report_data.py` and `robustness_samples.py` (older, used for the pitch page) use 2016–2022 instead of Period A. Don't cite their numbers unless they are rerun with `PERIOD_A_END`.
4. The context-vs-content patterns are heuristic and not checked by hand. Say so in the text.
5. The r/Vent raw data is not on the Drive yet (see Part 2.6).
6. `DATA_README.md` on the Drive still says the scripts are on `mert-dev-dream`. They are now on `main`.
