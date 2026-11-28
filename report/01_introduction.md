# 1. Introduction

**Owner:** Sumin · **Pages:** about 0.8 · **Reviewer:** Mert · **Draft due:** Tue Dec 1

---

People have long suspected that what happens in the world finds its way into dreams. Online dream-sharing communities now make that question measurable at scale. Reddit's r/Dreams holds hundreds of thousands of first-person dream reports posted since 2008, each time-stamped to the minute. Das et al. (2025, *EPJ Data Science*) used about 44,000 of them to argue that dream content shifted after the COVID-19 pandemic and the invasion of Ukraine, toward violence, death and the body. Their evidence is monthly topic prevalence from BERTopic, smoothed with a centered five-month window. **No statistical test is reported, and no comparison is made with ordinary years.** Online communities change constantly as members, memes and posting conventions come and go, so a visible trend after an event isn't, by itself, evidence that the event caused it.

We revisit r/Dreams with the methods of this course and a larger corpus: every post from January 2016 to September 2026 (399,952 posts; 313,470 after cleaning). The project is organized as three questions, each building on the last:

1. **Can these data be trusted, and where do they mislead?** (§2) We document traps that change any conclusion drawn from the data:
   - Flair labels aren't comparable across years.
   - The archive changed how it records deleted posts in July 2023.
   - Posts became shorter.
   - The posting population changed.
2. **Do dreams come in types?** (§3) We compare four views of structure: SCORE and Mixed-SCORE on a semantic network of posts, Topic-SCORE themes, and a word co-occurrence network. Dream types turn out to be **locally real, globally mixed, and method-dependent.**
3. **Did COVID change what people dream, beyond normal drift?** (§4) We test the published claim with Higher Criticism and a max-type test over the vocabulary, calibrated against ordinary year-to-year placebo comparisons at equal sample sizes and an empirical null. The pandemic entered dream posts as **a handful of words that moved more than any word does in an ordinary year**. Beyond those words, we find no robust change: the apparent broad shift reflects sample size and faster drift after 2020, a power analysis shows that a meaningful broad change would have been detected, and the same test on a non-dream control subreddit (r/Vent) does find waking-life posts changing broadly. Nightmares were relabeled, not increased.

**Our contributions:**
- A calibrated test of a published, untested claim, showing which parts survive, with a power analysis that turns "no evidence" into an upper bound.
- A data audit that identifies two traps (flair, archive change) that affect any analysis of this subreddit.
- A comparison of course methods on real, drifting text, including what they need in order to work: placebo or empirical-null calibration for Higher Criticism, vocabulary pruning and stability-based choice of K for Topic-SCORE, and Mixed-SCORE where hard communities hide mixtures (§5).
- An interactive website that lets readers explore the structure of dreams and the COVID test.

**Ethics and privacy.** We analyze only aggregates. No post text, usernames or post IDs appear in the report or on the website, and author identifiers are one-way hashes.

---
*Numbers: `data/DATA_README.md` (corpus sizes), `results/act3/act3_results.json`, `pilot3/RESULTS.md`. Update §-numbers and the one-line results if other sections change.*
