# 1. Introduction

**Owner:** Sumin · **Pages:** about 0.8 · **Reviewer:** Mert · **Draft due:** Tue Dec 1

---

Do world events find their way into dreams? Online dream-sharing communities make the question measurable at scale: Reddit's r/Dreams holds hundreds of thousands of time-stamped, first-person dream reports. Das et al. (2025, *EPJ Data Science*) used about 44,000 of them to argue that dream content shifted after the COVID-19 pandemic and the invasion of Ukraine. Their evidence is smoothed monthly topic prevalence. **No statistical test is reported, and no comparison is made with ordinary years.** Yet online communities change constantly as members, memes and posting conventions come and go, so a visible trend after an event is not, by itself, evidence that the event caused it.

We revisit r/Dreams with the methods of this course and every post from January 2016 to September 2026 (399,952 posts; 313,470 after cleaning), in three acts:

1. **Can these data be trusted?** (§2) Flair labels aren't comparable across years, the archive changed how it records deleted posts in July 2023, posts became shorter, and the posting population changed. Each trap would bias a naive analysis.
2. **Do dreams come in types?** (§3) SCORE and Mixed-SCORE on a semantic post network, Topic-SCORE themes, and a word co-occurrence network show that dream types are **locally real, globally mixed, and method-dependent.**
3. **Did COVID change what people dream?** (§4) Higher Criticism and a max-type test, calibrated against ordinary year-pairs at equal sample sizes, show that the pandemic entered dream posts as **a handful of words that moved more than any word does in an ordinary year**, with no robust change beyond them. The same test on a non-dream community finds waking-life posts changing broadly.

**Contributions:**
- A calibrated test of a published, untested claim, with a power analysis that turns "no evidence" into an upper bound and a control community that separates dreams from Reddit-wide drift.
- A data audit identifying traps that affect any analysis of this subreddit.
- Lessons on what course methods need on real, drifting text (§5).
- An interactive website for exploring dream structure and the COVID test.

**Ethics and privacy.** We analyze only aggregates. No post text, usernames or post IDs appear in the report or on the website, and author identifiers are one-way hashes.

---
*Numbers: `data/DATA_README.md` (corpus sizes), `results/act3/act3_results.json`, `pilot3/RESULTS.md`. Update §-numbers and the one-line results if other sections change.*
