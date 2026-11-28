# 4. Act 3: Did COVID change what people dream?

**Owner:** Sumin (§4.1–4.4), Ingrid (§4.5) · **Pages:** about 2.5 (§4.1–4.4 ≈ 1.6 incl. figure; §4.5 ≈ 0.8) · **Reviewer:** Mert · **Draft due:** Tue Dec 1
**Main figure:** `results/act3/fig_act3_main.png` (Fig. 4.1) · **Appendix:** `report/A_act3_tables.md` (Tables A3.1–A3.6; extra figures `act3_hc_over_time.png`, `act3_power.png`)
**Code:** `src/act3_change.py`, `src/act3_extensions.py` · **Numbers:** `results/act3/*.json`

---

## 4.1 Test design

Das et al. (2025) report that r/Dreams content shifted after COVID-19, but they compare nothing with ordinary years. We use Period A (§2), keeping one post per author per month (144,096 posts) and a fixed 7,909-word vocabulary. For each word we compare the share of posts containing it in a 4-month window vs. the same months a year earlier, standardized for post length (details and a calibration check are in Appendix A3). Two statistics cover two kinds of change: **HC+** (Donoho and Jin 2004) for change spread over many words, and the **largest single-word $|z|$** for change concentrated in a few.

A permutation null rejects for every ordinary year-pair, because the community drifts. We therefore compare each event with **placebos**, the same statistic on ordinary year-pairs:
- the 35 pre-COVID pairs (2017–2019), raw and after an empirical null (Efron 2004);
- **at equal sample sizes**, because statistics grow with sample size and the subreddit grew (pre-COVID windows have a median of 4,672 vs. 3,144 posts, against 11,245 vs. 7,574 at COVID onset). We subsample COVID down to the placebo size, and also compare it with 24 ordinary year-pairs from 2024–2026 subsampled to exactly COVID's sizes.

The events were fixed in advance: COVID onset (Mar–Jun 2020 vs. 2019) and the Ukraine invasion (Mar–Jun 2022 vs. 2021).

## 4.2 A unique literal shift

Posts naming the pandemic rose from 0.1–0.5% in every month of 2016–2019 to 6.0% in April 2020 (Fig. 4.1a). At COVID onset the largest single-word $|z|$ is 10.5 (*quarantine, covid, coronavirus, pandemic, virus, lockdown*). No ordinary year comes close: at most 7.9 among recent pairs at the same size, and 5.2 among the pre-COVID placebos (Fig. 4.1b). Even subsampled to the pre-COVID size, COVID beats every placebo in 20 of 20 draws.

## 4.3 No robust shift beyond those words

At natural size, COVID onset also beats every pre-COVID placebo on HC+ (10.6 vs. 6.9). Much of that lead is sample size, though: at the placebo size it does so in only 35% of draws, and against recent years at its own size it ranks 10th of 25 (Fig. 4.1b). Without 24 pandemic words, the empirical-null HC+ falls inside the placebo range (p = 0.11) and beats every placebo in only one of eight robustness variants (Table A3.3). What remains is posting style (*does, mean, lol*) and 2019 events fading from the baseline (*thanos, thrones*).

Could we have missed a real content change? In a power simulation with shifts planted into a real placebo pair (Table A3.4), HC+ always detects a 20% rise in the share of posts using each of 300 common words, or a 35% rise on 100 words. The max-type test instead catches 3–10 words rising by 50–100%, which HC+ misses: the two cover complementary regimes, as rare/weak detection theory predicts. **Any broad change in dream content at COVID onset was smaller than these detectable sizes.**

## 4.4 A control community, nightmares, and later drift

**Waking life changed, dreams didn't** (Fig. 4.1c). We ran the identical test on r/Vent, a non-dream subreddit of first-person emotional posts, at 2,500 posts per window in both subreddits. Both show the literal shift. Only r/Vent shifts broadly (HC+ 1.6× its largest placebo vs. 0.9× for r/Dreams), and only r/Vent keeps changing without the pandemic words: *risk, safe, grocery, cancelled* up; *school, interview, college* down. A small Reddit-wide component is shared (word-change correlation 0.09 vs. at most 0.03 in placebo years). Caveat: only six placebo years have enough posts in both subreddits.

**Composition and nightmares.** Dream-narrative posts alone give a weaker result, but random halves of all posts weaken it equally, so the cause is sample size (Table A3.1). The word *nightmare* rose slightly overall after a "Nightmare" flair appeared in October 2020, but fell among posts without that flair (10.5% → 8.6%). Nightmares were relabeled, not increased.

**Ukraine and later drift.** The invasion appears only as words (*ukraine, russia, putin, war*); without them it falls inside the placebo range. After 2020, change is faster in general: 9 of 12 windows starting in 2022 exceed every pre-COVID placebo after the empirical null. Recent changes are led by intensifiers (*genuinely, completely*) and Spanish words, consistent with AI-polished and non-English posting. Pre-COVID placebos therefore understate later drift.

> **Figure 4.1.** (a) Share of r/Dreams posts naming the pandemic, by month; shading marks the archive change (§2). (b) COVID onset vs. 24 ordinary year-pairs (2024–2026) at the same sample size: unique in its largest single-word change, ordinary in its broad (HC+) shift. (c) COVID onset relative to the largest pre-COVID placebo (dashed line = 1) in r/Dreams and the r/Vent control.

## 4.5 Themes, meaning and nightmares *(Ingrid)*

*To write, from `pilot3/RESULTS.md` (Direction 1, later phases, Direction 2, SESTM, emergence):*
- COVID onset at the theme and meaning levels, against the same placebos, with and without COVID words. **Please also check them at equal sample sizes and against recent placebos (§4.1, item 3).** At the word level, the smaller and quieter pre-COVID placebos overstated COVID.
- Which themes moved (babies, death and loved ones up; cars and travel down); later-phase fragility.
- Dreams more alike in spring 2020; possible pre-trend.
- No nightmare increase (SESTM, AUC 0.78), which agrees with §4.4.
- No new dream type emerged.

---

### One-paragraph summary (for the abstract and discussion)
The pandemic entered r/Dreams as a handful of words that moved more than any word does in an ordinary year, a very sparse, strong signal that a max-type test picks out at any sample size. Beyond those words we find no robust change. The apparent broad shift is explained by sample size and by faster drift after 2020, it disappears without the pandemic vocabulary, and a power analysis shows that a meaningful broad change would have been detected. The same test on a non-dream control community finds waking-life posts changing broadly. Nightmares were relabeled, not increased.

### Notes for the reviewer and editor
- **The pilot's HC+ = 31.2 (2018–2021) used a different design** (no length standardization, all posts per author, a vocabulary per pair), so magnitudes aren't comparable.
- **Write "beats every placebo"** rather than quoting small p-values; the floor is 1/36.
- **For §5 (Mert):** the PC-adjusted HC is unreliable with overlapping placebos (Table A3.6), and HC and max-type tests are complementary (Table A3.4).
