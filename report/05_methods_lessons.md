# 5. Methods lessons

**Owner:** Mert · **Pages:** 0.5 · **Reviewer:** Ingrid · **Draft due:** Tue Dec 1

---

## Must include
- [ ] HC under drift: the permutation null rejects every year-pair; placebo distribution and empirical null (Efron) fix it; the power check shows the empirical null is the more powerful of the two
- [ ] PC-adjusted HC: why it failed here. 35 overlapping placebos act like about 10 (neighbor correlation 0.75), so the K drift directions over-fit and the held-out residual variance is 1.3× (K=1) to 1.9× (K=5) the estimate (`results/act3/act3_pc_diagnostic.json`). It needs many independent placebos or shrinkage
- [ ] HC vs. max-type test: they cover different regimes (rare/weak vs. very sparse/strong); see the power grid `results/act3/act3_power.json` and Fig. 4.2
- [ ] Equal sample sizes: test statistics grow with n, and the subreddit grew 2.4× between the placebo years and 2020, so placebos must be size-matched (`results/act3/act3_recent_placebos.json`)
- [ ] Topic-SCORE: vocabulary pruning; Lecture 13 length normalization vs. ours; NMF anchors and LDA; K by split-half stability because the scree plot has no elbow
- [ ] SCORE vs. Mixed-SCORE: hard communities hide mixtures

## Inputs
- `src/hc_adjusted.py`
- `src/test_hc_adjusted.py`
- `results/act3/act3_results.json (PC-adjusted entries, power check)`
- `results/course_methods/summary.json`
- `src/test_topic_methods.py`

## Draft

_(write here)_
