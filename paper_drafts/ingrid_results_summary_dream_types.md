# Section 3 — Do dreams form distinct types?

**Owner:** Ingrid · **Status:** analysis done, paper text being written · **Code and results:** branch `ingrid-dream`, `src/act2_structure.py`, `results/act2/`

This brief summarizes the Section 3 results in plain English, for review. Every number in it comes from the files in `results/act2/`.

---

## 1. The one-sentence answer

**Dreams form a few distinct types at a coarse level, but below that level most dreams are blends of several themes.**

At the top level, posts split into four types: everyday scenes, sleep experiences, romance, and teeth. About a third of posts sit almost entirely in one type. Ask for 8 or more types and the picture flips: over 80% of posts are blends, with no single main type.

---

## 2. Data

- **Source:** all clean r/Dreams posts from **January 2016 to June 2023**, **161,920 posts** (the team's "Period A").
- **"Clean":** not deleted or removed, at least 30 words, links stripped. This comes from the team loader `load_dreams.py`.
- **All posts are used**, including repeat posts by the same person. A separate check with one post per author is in section 4.6.

---

## 3. The rule behind every choice

Every setting (how many links per post, how many types, and so on) was chosen the same way, and the rule was fixed before looking at any results:

> Try a range of values. For each one, rerun the analysis on two random 80% subsets of the posts and measure how much the two answers agree. That agreement is **reproducibility**. **Pick the smallest value whose reproducibility is within 2 standard errors of the best.**

Settings were never chosen by looking at the headline answer.

| Setting | Choice | Why |
|---|---|---|
| Embedding model | ModernBERT (`nomic-ai/modernbert-embed-base`) | Reads up to 8,192 tokens, so it sees the whole dream. Only 3 posts are longer. |
| Links per post (k) | 20 | Smallest value within 2 SE of the most reproducible; keeps all posts connected. |
| Number of types (K) | 4 | The elbow plot and the reproducibility rule both point to 4. |
| Blend-model settings | trim 2%, 10K centers | Standard defaults. Rerun with 6 settings; K = 4 results barely change (correlation ≥ 0.93). |
| Topic vocabulary | words in ≥ 0.2% of posts (4,067 words) | Team default. The rule always favors fewer words, because a small vocabulary looks more stable. |
| Number of topics | shown at K = 12 | Reproducibility is flat from 6 to 14, so the data don't prefer one K. |
| Word network | 1,000 words, 10 links each, pairs in ≥ 60 posts | The only setting within 2 SE of the best. The 60-post minimum makes each link strength precise to about ±0.13. |

---

## 4. Results, step by step

### 4.1 Turning each dream into numbers

- **What we did:** an embedding model turns each post into 768 numbers, so that posts about similar things get similar numbers. We used **ModernBERT**, which reads the whole post. It ran on Modal GPUs in 99 seconds.
- **Why it matters:** the median post is 209 tokens. A common short-window model (MiniLM, 256 tokens) would have cut off **39%** of posts. Switching models changes a lot: only **19%** of each post's 15 closest posts stay the same.
- **Takeaway:** reading the whole dream changes who a dream's "neighbors" are, so we use the whole-post model throughout. The old MiniLM results are archived in `results/act2/archive_minilm/` and not used.

### 4.2 Building a network of similar dreams

- **What we did:** linked each post to its **20 most similar posts**. A link exists if either post picks the other.
- **Result:** one connected network of all 161,920 posts with **2.75 million links**. Degrees are very uneven: a typical post has 26 links, the top 1% have over 132, and one has 1,134. That unevenness is why we use SCORE, which is designed for it.

### 4.3 Finding the types (SCORE)

- **What we did:** SCORE splits the network into K groups of posts that mostly link to each other. To pick K we used two independent checks:
  - **Elbow plot.** A big drop after the K-th eigenvalue suggests K real groups. The biggest drop comes **after the 4th** (a drop of 3.9, against at most 1.2 anywhere else in the top 20).
  - **Reproducibility.** **K = 4 is by far the most reproducible** (0.86 on a 0-to-1 scale; the next best is 0.75). No other K comes within 2 SE.
- **The four types:**

| Type | Share of posts | Top words |
|---|---|---|
| Everyday scenes (catch-all) | 74.8% | house, outside, door, running, car |
| Sleep · lucid dreaming · sleep paralysis | 14.1% | sleep, paralysis, lucid, wake, awake |
| Romance | 10.0% | relationship, crush, girl, love, dating |
| Teeth | 1.1% | teeth, tooth, mouth, jaw, spit |

- **On the network map, teeth forms its own island;** the other three touch at their edges.
- **Caveat:** a different clustering method (standard spectral clustering) agrees with SCORE only modestly (0.29 on the same 0-to-1 scale). The themes are clear, but where one type ends and another begins depends on the method.

### 4.4 Is each dream one type, or a blend? (Mixed-SCORE)

- **What we did:** instead of forcing each post into one group, Mixed-SCORE gives each post a **share in every type**, for example 70% romance and 30% sleep.
  - **Nearly pure:** one type has more than 80%.
  - **Mixed:** no type has more than 50%.
  - We ran it for every K from 4 to 20, each with 6 different settings.
- **Result: it depends on how many types you ask for.**

| | Nearly pure | In between | Mixed |
|---|---|---|---|
| **K = 4** | **36%** | 51% | **13%** |
| **K = 12** | 4% | 12% | **84%** |

- **At K = 4, the result holds across all 6 settings:** 31–44% nearly pure, 9–16% mixed.
- **At K ≥ 8, 68–94% of posts are mixed,** in 85 of 102 runs.
- **The nearly pure posts at K = 4 form four groups:**

| Pure group | Posts | Median length | Top words |
|---|---|---|---|
| Sleep · lucid · paralysis | 22,502 | 140 words | sleep, paralysis, lucid, asleep, wake |
| Romance | 17,175 | 149 words | relationship, girl, crush, love, dating |
| Long action stories (clean core of "everyday") | 17,107 | 335 words | people, gun, building, shot, war |
| Teeth | 1,844 | 103 words | teeth, tooth, mouth, jaw, spit |

(Median post overall: 169 words.)

- **Honest note for the paper:** our planned claim was "most dreams are mixed at *every* K". That is **false**. The correct story is about resolution: **a few distinct types at the top, blends underneath.**

### 4.5 What dreams are made of: topics and the word network

These two views use **only words, no embeddings**, so they don't depend on the embedding model at all.

**Topics (Topic-SCORE, K = 12).** Groups of words that tend to appear in the same posts. Each post is a mix of topics.

| Topic | Share of all topic weight | Top words |
|---|---|---|
| Rooms / doors / bed | 19.7% | room, door, bed, house, open |
| Cars / travel | 18.4% | car, driving, house, school, road |
| Books / apps / journals | 15.7% | app, book, school, place, journal |
| Pregnancy / death / family | 11.4% | pregnant, baby, died, birth, death |
| Dating / crush | 9.0% | girl, crush, girlfriend, dating, kiss |
| Lucid dreams / nightmares | 7.3% | lucid, sleep, wake, nightmares, vivid |
| Animals / snakes | 4.6% | cat, cats, snake, pet |
| Teeth falling out | 4.2% | falling, teeth, mouth, losing |
| Sky / space | 3.9% | sky, moon, sun, space, earth |
| Politics | 3.1% | won, country, trump, president |
| Music | 2.0% | heard, song, playing, music |
| *(artifact)* | 0.6% | *Spanish-language posts; see footnote* |

**Footnote:** the twelfth topic is made by about **23 Spanish-language posts**. Words like "era", "extra" and "normal" are Spanish words that also look English. It affects nothing else and is reported as a footnote.

**Word network (12 communities).** Words are linked when they appear together more than chance would predict. **Half of the network describes how people write, not what they dream:**

- **Content (8 communities):** violence & fear · travel & landscape · relationships · family · colors & clothes · lucid dreams & paralysis · sleep & time · speech & sounds
- **Writing style (4 communities):** story narration (the biggest, 472 of 1,000 words) · talking about the dream · Reddit posting · slang

**Takeaway:** dreams draw on a shared pool of themes (the "ingredients" of the blends in 4.4). Word co-occurrence alone mixes dream content with the subreddit's writing style.

### 4.6 Robustness: one post per author

37% of posts come from people who posted more than once, and the same author's posts tend to look alike. To make sure heavy posters aren't creating the types, we reran everything with **one random post per author** (120,501 posts).

| | All posts | One post per author |
|---|---|---|
| Biggest elbow drop after | 4th eigenvalue | 4th eigenvalue |
| Most reproducible K | 4 (only K within 2 SE) | 4 (only K within 2 SE) |
| Type shares | 75% / 14% / 10% / 1.1% | 74% / 14% / 10% / 1.4% |
| Agreement with all-posts types | — | **0.91** (0 = chance, 1 = identical) |
| Mixed at K = 4 | 13% | 11% |
| Mixed at K ≥ 8 | 68–94% | 69–92% |

**Result:** same four types, same words, same story. Heavy posters do not drive the result.

### 4.7 Limitations

- **Borders depend on the method:** spectral clustering vs. SCORE agree only 0.29.
- **Borders depend on the embedding model:** only 19% of nearest neighbors are shared with a short-window model.
- **Finer types aren't identified:** K = 4 is well supported, but any split into 8 or more types is a modelling choice, not a fact about the data.
- **Sample:** r/Dreams users are not a random sample of dreamers, and posts reflect what people choose to share.
