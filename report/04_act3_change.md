> **Superseded for the paper:** the Section 4 text now lives in `report/overleaf/section4_covid.tex` (Period A only, all four events, local fdr). The AI-writing material in §4.5 below moves to Section 5 (Keyu).

# 4. Act 3: Did COVID change what people dream?

**Owner:** Sumin (§4.1–4.5), Ingrid (§4.6) · **Pages:** proposed 3.0 (§4.1–4.5 ≈ 2.2 incl. figure; §4.6 ≈ 0.8) · **Reviewer:** Mert · **Draft due:** Tue Dec 1
**Main figure:** `results/act3/fig_act3_main.png` (Fig. 4.1) · **Appendix:** `report/A_act3_tables.md` (Tables A3.1–A3.10; extra figures `act3_hc_over_time.png`, `act3_power.png`)
**Code:** `src/act3_change.py`, `src/act3_extensions.py` · **Numbers:** `results/act3/*.json`

---

## 4.1 Test design

We use Period A (§2): one post per author per month (144,096 posts) and a fixed 7,909-word vocabulary. For each word we compare the share of posts containing it in a 4-month window vs. the same months a year earlier, standardized for post length (Appendix A3). **HC+** (Donoho and Jin 2004) detects change spread over many words; the **largest single-word $|z|$** detects change concentrated in a few.

Because the community drifts, a permutation null rejects for every ordinary year-pair. We instead compare each event with **placebos**, the same statistic on ordinary year-pairs: the 35 pre-COVID pairs, raw and after an empirical null (Efron 2004). Statistics also grow with sample size, and COVID-era windows are 2.4× larger than pre-COVID ones, so we additionally compare **at equal sample sizes**, including 24 ordinary year-pairs from 2024–2026 subsampled to COVID's exact sizes. Events were fixed in advance: COVID onset (Mar–Jun 2020 vs. 2019) and the Ukraine invasion (Mar–Jun 2022 vs. 2021).

## 4.2 The pandemic entered dream posts by name

Posts naming the pandemic rose from 0.1–0.5% in every month of 2016–2019 to 6.0% in April 2020 (Fig. 4.1a). At COVID onset the largest single-word $|z|$ is 10.5 (*quarantine, covid, coronavirus, pandemic, virus, lockdown*). No ordinary year comes close (at most 7.9 at the same size; Fig. 4.1b), even when COVID is subsampled to the pre-COVID size (20 of 20 draws). These mentions are more often waking-life context than dream content: by sentence patterns, about 30% read as context ("since quarantine…") and 9% as inside the dream ("I dreamt … quarantine"), with the rest mixed or ambiguous (a rough heuristic, Table A3.7).

## 4.3 No broad change in word use beyond those words

On the broad HC+ scale, COVID beats every pre-COVID placebo at natural size (10.6 vs. 6.9), but only 35% of the time at the placebo size, and it ranks 10th of 25 against recent years at its own size (Fig. 4.1b). Without 24 pandemic words it falls inside the placebo range (empirical null, p = 0.11; 1 of 8 robustness variants, Table A3.3), leaving posting style (*does, mean, lol*) and fading 2019 events (*thanos, thrones*).

Could we have missed a change? In a power simulation (Table A3.4), HC+ always detects a 20% rise in the share of posts using each of 300 common words, or 35% on 100 words. The max-type test instead catches 3–10 words rising by 50–100%, which HC+ misses: two complementary regimes, as rare/weak detection theory predicts. **Any broad change in the words used to describe dreams at COVID onset was smaller than these detectable sizes.**

## 4.4 Waking life shifted more broadly than dream reports

We ran the identical test on r/Vent, a non-dream subreddit of first-person emotional posts, at 2,500 posts per window in both subreddits (Fig. 4.1c).
- **Both show the literal shift.**
- **Only r/Vent shifts broadly** (HC+ 1.6× its largest placebo vs. 0.9× for r/Dreams), and keeps changing without the pandemic words: *risk, safe, grocery, cancelled* up; *school, interview* down.
- **In ordinary years too, dream language drifts less:** a median HC+ of 5.8 for r/Dreams vs. 8.1 for r/Vent.

Caveats: only six placebo years have enough posts in both, and r/Vent is about daily life by design.

Platform changes, not dreams, explain the other apparent trends:
- **Nightmares were relabeled, not increased.** After a "Nightmare" flair appeared in October 2020, the word *nightmare* fell among posts without that flair (10.5% → 8.6%).
- **Ukraine appears only as words** (*ukraine, russia, putin, war*); without them it falls inside the placebo range (Table A3.1).

## 4.5 The biggest shift in dream writing wasn't the pandemic

The same machinery finds a larger change two years after ChatGPT's release (Fig. 4.1d). The em dash, a well-known marker of AI-polished text, appeared in 0.8% of posts from July 2021 to November 2022 and in **5.1% in 2025–26** (length-adjusted), first doubling past its old peak in November 2024. At COVID's sample size, Mar–Jun 2025 vs. 2024 gives **z = 16.2, above COVID's largest word change (10.5)**.
- **Ordinary explanations don't fit.** Typed "--", spaced hyphens and curly apostrophes (signs of a keyboard change) are flat; the 3,798 em-dash posts come from 3,631 authors; slang is 43% *rarer* in em-dash posts.
- **AI-style words travel with it:** *genuinely* (2.6×), *incredibly* (3.3×), *unsettling* and *lingering* (4.5×).
- **r/Vent jumps in the same year** (1.2% → 4.2%, z = 12.4 at a common size; both flat from 2021 to 2022). This is a platform-wide writing change, not something specific to r/Dreams, and it is larger in dream reports (6.9× vs. 4.2× their 2022 level; Table A3.10).

At least about 4% of recent dream reports carry this fingerprint (a lower bound); no single post can be identified as AI-written.

**This would fool a naive trend analysis.** From Jul 2023 – Jun 2024 to 2025–26, the top rising words suggest dreams growing stranger and more introspective (*genuinely, strange, symbolic, deeply, psychological*), and an eerie-word lexicon rises from 10.9% to 12.2% of posts (z = 6.6). Dropping only the 5% of posts with an em dash cuts the top 30 words' z by 22% on average (*unsettling* 5.6 → 3.6, *surreal* 3.0 → 1.2); dropping as many random posts changes nothing (Table A3.9). Since the em dash flags only part of AI-polished text, 22% is a lower bound.

> **Figure 4.1.** (a) Share of r/Dreams posts naming the pandemic; shading marks the archive change (§2). (b) COVID onset vs. 24 ordinary year-pairs (2024–2026) at the same sample size: unique in its largest single-word change, ordinary in its broad (HC+) shift. (c) COVID onset relative to the largest pre-COVID placebo (dashed line = 1) in r/Dreams and the r/Vent control. (d) Em dash, "genuinely" and typed "--" in r/Dreams posts (length-adjusted, 3-month average).

## 4.6 Themes, meaning and nightmares *(Ingrid)*

*To write, from `pilot3/RESULTS.md` (Direction 1, later phases, Direction 2, SESTM, emergence):*
- COVID onset at the theme and meaning levels, against the same placebos, with and without COVID words. **Please also check them at equal sample sizes and against recent placebos (§4.1, item 3).** At the word level, the smaller and quieter pre-COVID placebos overstated COVID.
- Which themes moved (babies, death and loved ones up; cars and travel down); later-phase fragility.
- Dreams more alike in spring 2020; possible pre-trend.
- No nightmare increase (SESTM, AUC 0.78), which agrees with the flair finding in §4.4.
- No new dream type emerged.

---

### One-paragraph summary (for the abstract and discussion)
Dream reports are strikingly stable; the way people write them is not. The pandemic entered r/Dreams by name: a handful of words moved more than any word does in an ordinary year, more often as waking-life context than inside the dream. Beyond those words, we find no broad change in how dreams are described once sample size and faster post-2020 drift are accounted for, and a power analysis bounds what we could have missed. Meanwhile a waking-life community, under the same test, shifted broadly. The largest change in dream writing of the decade came instead from AI writing tools: from late 2024 the em dash and AI-style intensifiers spread across thousands of authors, a shift larger than COVID's that appears in r/Vent in the same year and that would make a naive analysis read dreams as growing eerier. Nightmares were relabeled by a new flair, not increased. Calibrated against ordinary years, the data separate what happened to dreams from what happened to the descriptions.

### Notes for the reviewer and editor
- **The pilot's HC+ = 31.2 (2018–2021) used a different design** (no length standardization, all posts per author, a vocabulary per pair), so magnitudes aren't comparable.
- **Write "beats every placebo"** rather than quoting small p-values; the floor is 1/36.
- **Dream-narrative-only rows in Table A3.1 are weaker because the sample is smaller** (random halves of all posts behave the same way); cut from §4.4 for space.
- **For §5 (Mert):** the PC-adjusted HC is unreliable with overlapping placebos (Table A3.6), and HC and max-type tests are complementary (Table A3.4).
