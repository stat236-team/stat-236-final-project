# 4. Act 3: Did COVID change what people dream?

**Owner:** Sumin (§4.1–4.4), Ingrid (§4.5) · **Pages:** about 2.5 · **Reviewer:** Mert · **Draft due:** Tue Dec 1
**Code:** `src/act3_change.py` (main test; `--selftest` checks calibration), `src/act3_extensions.py` (equal-size placebos, power, robustness, PC diagnostic, control subreddit, website data)
**Numbers:** `results/act3/act3_results.json`, `act3_recent_placebos.json`, `act3_power.json`, `act3_robustness.json`, `act3_pc_diagnostic.json`, `act3_control_vent.json`
**Figures:** `results/act3/act3_hc_over_time.png` (Fig. 4.1), `results/act3/act3_power.png` (Fig. 4.2)

---

## 4.1 Test design

**Question.** Das et al. (2025) report that r/Dreams content shifted after COVID-19, based on smoothed topic trends with no test and no comparison with ordinary years. We ask whether dream reports changed beyond the community's normal year-to-year change, and if so, how.

**Data.**
- Period A only (January 2016 to June 2023; §2), clean posts.
- One randomly chosen post per author per month, so heavy posters can't dominate a window. That leaves 144,096 posts.
- A fixed vocabulary for every comparison: the 7,909 words in at least 100 posts and at most 50% of posts, after removing English stopwords and generic dream-report words. We record only which words each post contains.

**Per-word test.** We compare a 4-month window with the same calendar months a year earlier. Comparing with the months just before an event would mix it with seasonality. For each word we compare the share of posts containing it.
- **Length standardization.** Posts got about 20% shorter over the period (§2), and shorter posts mention fewer words. We therefore split posts into 10 length bins, average the within-bin shares using the two windows' pooled bin sizes as weights, and take the null variance from the pooled within-bin rates.
- **Calibration check.** On random half-splits of the same months, the z-scores have mean 0.00 and standard deviation 0.99–1.01.

**Two statistics, for two kinds of change.**
- **HC+** over the 7,909 p-values (Donoho and Jin 2004; $\alpha_0 = 0.5$) detects change spread over **many** words, each moving modestly (rare/weak to dense/weak). Its peak index $i^*$ says how many words carry the signal.
- **The largest single-word $|z|$** (a max- or Bonferroni-type test) detects change concentrated in a **very few** words, each moving a lot.

The power simulation in §4.3 confirms that the two tests cover different regimes.

**Calibration.** A permutation null is far too lenient here: every ordinary year-pair "rejects", because the community drifts. We therefore compare each event with **placebos** (the same statistic on ordinary year-pairs), in three ways:
1. **Pre-COVID placebos:** the 35 year-pairs with window starts from Jan 2017 to Nov 2019. Neighboring windows overlap (correlation 0.75), so these act like about 10 independent placebos, and an empirical p-value can't go below 1/36.
2. **Empirical null** (Efron 2004): standardize each comparison's z-scores by their central peak before HC+. This absorbs overdispersion that affects every word alike.
3. **Equal sample sizes.** The subreddit grew, and test statistics grow with sample size. The pre-COVID placebo windows have a median of 4,672 vs. 3,144 posts, against 11,245 vs. 7,574 for COVID onset. So we also (a) subsample COVID down to the placebo size, and (b) build **recent placebos**: 24 ordinary year-pairs from 2024–2026 (within Period B), each subsampled to exactly COVID's sizes (3 draws each).

**Events, fixed in advance:**
- COVID onset: Mar–Jun 2020 vs. 2019.
- COVID two years on: Mar–Jun 2021 vs. 2019.
- The Ukraine invasion: Mar–Jun 2022 vs. 2021, and vs. 2019.

## 4.2 COVID onset: a unique literal shift

**Few words, moving enormously.**
- The share of posts using a pandemic word goes from 0.1–0.5% in every month of 2016–2019 to 6.0% in April 2020.
- At COVID onset, the largest single-word $|z|$ is **10.5**, and 8 words exceed 5: *quarantine, covid, coronavirus, pandemic, virus, lockdown, corona*.
- **No ordinary year comes close.** At exactly COVID's sample sizes, the 24 recent year-pairs have a median largest $|z|$ of 4.8 (maximum 7.9), and the 35 pre-COVID placebos have a maximum of 5.2. Even when COVID is subsampled down to the pre-COVID placebo size, its largest $|z|$ (6.0–7.7) beats every placebo in 20 of 20 draws.
- **HC+ agrees on the shape of the signal:** at natural size it peaks at $i^* = 12$ words (0.15% of the vocabulary).

> **Figure 4.1.** HC+ for every 4-month window vs. the same months a year earlier, Jan 2017 to Mar 2023. Grey band: range of the 35 pre-COVID placebos. Left: plain HC+. Right: after the empirical null. (`results/act3/act3_hc_over_time.png`)

## 4.3 Beyond the literal words: no robust shift

**Against the pre-COVID placebos, COVID onset looks exceptional, but much of that is sample size.**
- **At natural size:** HC+ is 10.6 vs. a placebo maximum of 6.9, and 7.7 vs. 4.0 after the empirical null. Among all 75 one-year comparisons in Period A, windows starting Feb–Jun 2020 take 4 of the 5 largest HC+ values (Fig. 4.1).
- **Subsampled to the placebo size,** COVID beats every placebo in only 35% of draws (30% with the empirical null).
- **Against the recent placebos at exactly COVID's sizes,** COVID ranks 10th of 25 on HC+ (6th after the empirical null). Ordinary years in 2024–2026 change the word distribution about as much as, or more than, the pandemic did.

**Remove the pandemic words and nothing robust remains.** Without 24 pandemic words (*covid, virus, quarantine, lockdown, mask, vaccine, sick, hospital, …*):
- The empirical-null HC+ falls inside the pre-COVID placebo range (2.4; p = 0.11).
- It ranks 15th of 25 against the recent placebos.
- It beats every pre-COVID placebo in only 1 of 8 robustness variants: window length 2, 3, 4 or 6 months; vocabulary threshold 50, 100 or 200 posts; $\alpha_0$ = 0.25, 0.5 or 0.75 (Appendix).
- The leading remaining words aren't dream content: "what does it mean" phrasing (*does, mean*), internet slang (*lol*), and 2019 baseline events that faded (*thanos, rings, thrones*).

**Would we have seen a broad content shift if there was one?** We planted shifts of known size into a real placebo pair (Mar–Jun 2019 vs. 2018) and counted how often each statistic beat every placebo (Fig. 4.2; 10 draws per cell):
- **A rise of +20% in the share of posts using each of 300 moderately common words** is detected by HC+ every time.
- **So is +35% on 100 words,** or +50% on 30 words.
- **The single-word test misses broad but small shifts** (+10% on 1,000 words, which HC+ always catches). It does catch 3–10 words rising by +50–100%, where HC+ mostly fails.

The tests complement each other exactly as the rare/weak detection theory predicts. Because nothing beyond the pandemic words survives, **any broad change in dream content at COVID onset was smaller than these detectable sizes.**

> **Figure 4.2.** Detection power for planted shifts: rows are the number of words shifted, columns the relative rise in the share of posts using them. Left: HC+; middle: HC+ after the empirical null; right: largest single-word $|z|$. (`results/act3/act3_power.png`)

## 4.4 Who posts, nightmares, Ukraine and drift

**Composition.**
- **Dream-narrative posts only** (about half of clean posts: "I had a dream", "last night"): the COVID signal is weaker. But 10 random subsamples of *all* posts at the same 50% rate behave the same way: plain HC+ never beats every placebo, while the empirical null does in 9 of 10. The difference is sample size, not an absence of the signal in actual dream reports.
- **Question-style posts excluded:** COVID onset still beats every pre-COVID placebo on plain HC+ (8.96 vs. 7.56), is borderline after the empirical null (p = 0.056), and nothing remains without the pandemic words.

**Nightmares.**
- After the "Nightmare" flair appeared in October 2020, posts using the word *nightmare* rose slightly overall (10.5% → 11.8%) but **fell** among posts without that flair (10.5% → 8.6%). *Recurring* behaves the same way.
- People are **labeling** dreams differently, not reporting more nightmares. This agrees with the nightmare index in §4.5.

**Ukraine.**
- Mar–Jun 2022 vs. 2021 is at the edge of the pre-COVID placebo range (HC+ 7.1, 1.03× the maximum), driven by *ukraine, russia, putin, war*, with *covid* and *pandemic* falling from the 2021 baseline.
- Without 23 war words it falls inside the range (p = 0.33).
- The war entered dream posts as words, as COVID did, but far more weakly.

**Drift speeds up after 2020.**
- After the empirical null, 9 of 12 windows starting in 2022 exceed every pre-COVID placebo.
- The largest recent changes (2026 vs. 2025) are led by intensifiers (*genuinely, completely, massive, incredibly, simply*), Spanish words (*los, las, sin, solo*), and fewer "what does it mean" questions. That is consistent with more AI-polished and non-English posts. We can't confirm the cause from aggregates.
- **Any claim about a post-2020 event has to be measured against this faster drift**, which pre-COVID placebos understate.

**A control subreddit: waking life changed, dreams didn't.** If the non-literal change in r/Dreams were Reddit-wide drift, a non-dream community should show it too. We ran the identical test on r/Vent: first-person emotional posts, about 81,000 clean posts in 2017–2021, using the r/Dreams vocabulary. Both subreddits were tested at a common 2,500 posts per window against the 6 pre-COVID placebo year-pairs with enough posts in both (10 draws for the event).
- **Both show the literal shift.** The largest single-word $|z|$ beats every placebo in 10 of 10 draws (r/Dreams 6.1, r/Vent 13.5, vs. placebo maxima of about 4.2).
- **Only r/Vent shows a broad shift.** Its HC+ beats every placebo in 10 of 10 draws (15.4 vs. 9.9); r/Dreams in only 4 of 10 (6.0 vs. 6.7).
- **Without the pandemic words, r/Vent still changes.** Its largest single-word $|z|$ beats every placebo in 10 of 10 draws. The words are about life being disrupted: *risk, safe, grocery, cancelled, government, cases, health* up; *school, class, interview, college, summer* down. r/Dreams beats every placebo in 1 of 10, and its remaining words are posting style (*does, mean, lol*) and fading 2019 events (*thanos, thrones*).
- **A small shared component exists.** The two subreddits' word changes (pandemic words removed) correlate at r = 0.09 at COVID onset, against at most 0.03 in placebo years. The words rising in both (*online, tiktok, scared, government*) are a Reddit-wide signal, but a weak one.

**So the same test, on the same site and period, finds that waking-life posts changed broadly while dream reports changed mainly by naming the pandemic.** Caveats: only 6 placebos are available at this size, and r/Vent is about daily life by design, so it is more sensitive to life changes than any dream community. (`results/act3/act3_control_vent.json`)

## 4.5 Themes, meaning and nightmares *(Ingrid)*

*To write, from `pilot3/RESULTS.md` (Direction 1, later phases, Direction 2, SESTM, emergence):*
- COVID onset at the theme and meaning levels, against the same placebos, with and without COVID words. **Please also check those results at equal sample sizes and against recent placebos (§4.1, item 3).** The word-level lesson is that pre-COVID placebos are smaller and quieter than later years.
- Which themes moved: babies, death and loved ones up; cars and travel down. Note the later-phase fragility.
- Dreams more alike in spring 2020; possible pre-trend.
- No nightmare increase (SESTM index, AUC 0.78), which agrees with the flair finding in §4.4.
- No new dream type emerged.

---

### One-paragraph summary (for the abstract and discussion)
The pandemic entered r/Dreams as a handful of words that moved more than any word does in an ordinary year, a sparse and strong signal that a max-type test picks out at any sample size. Beyond those words, we find no robust change, while the same test on a non-dream control subreddit (r/Vent) shows waking-life posts changing broadly. The apparent broad shift is explained by sample size and by the community's faster drift after 2020, it disappears without the pandemic vocabulary, and our power analysis shows that a broad content change of the size needed to matter would have been detected. Nightmares were relabeled, not increased.

### Notes for the reviewer and editor
- **The pilot's HC+ = 31.2 (2018–2021) used a different design:** no length standardization, all posts per author, a vocabulary per pair. Magnitudes aren't comparable across designs.
- **Empirical p-value floors:** 1/36 = 0.028 with 35 placebos. Write "beats every placebo" rather than quoting small p-values.
- **Methods lessons (§5, Mert):** the PC-adjusted HC is unreliable here because 35 overlapping placebos act like about 10. Its drift directions over-fit, so the held-out residual variance is 1.3–1.9× the estimate (`act3_pc_diagnostic.json`). Also include the HC-vs-max-test power complementarity (Fig. 4.2).
