# 1. Introduction

**Owner:** Sumin · **Pages:** about 0.8 · **Reviewer:** Mert · **Draft due:** Tue Dec 1

---

Do world events find their way into dreams? Online dream-sharing communities make the question measurable at scale: Reddit's r/Dreams holds hundreds of thousands of time-stamped, first-person dream reports. Das et al. (2025, *EPJ Data Science*) used about 44,000 of them to argue that dream content shifted after the COVID-19 pandemic. Their evidence is smoothed topic trends, with **no statistical test and no comparison with ordinary years**. Yet online communities change constantly as members, platform features and writing habits come and go, so a trend after an event is not, by itself, evidence that the event changed dreams.

We revisit r/Dreams with the methods of this course and every post from January 2016 to September 2026 (399,952 posts; 313,470 after cleaning). Our central finding is that **dream reports are strikingly stable, while the way people write them is not.** Three acts build that case:

1. **Data and traps** (§2). Flair labels, the archive's deletion policy, post length and the posting population all shift over the decade. Each would manufacture a trend in a naive analysis.
2. **Structure** (§3). SCORE, Mixed-SCORE, Topic-SCORE and a word network show that dream types are **locally real, globally mixed, and method-dependent**: recognizable motifs (teeth, snakes, deceased relatives) exist, but most reports blend them.
3. **Change** (§4). Calibrated against ordinary years at equal sample sizes, the pandemic entered dream posts **by name**, as a few words that moved more than any word in an ordinary year, mostly as waking-life context. Beyond those words, the language of dream reports barely moved, while a waking-life community shifted broadly under the same test. The largest change in dream writing of the decade came instead from **AI writing tools**: from late 2024, AI-style punctuation and intensifiers spread across thousands of authors (and, in the same year, across r/Vent), a shift larger than the pandemic's.

**Implications:**
- **For dream science:** world events enter dreams explicitly but leave their overall vocabulary largely intact. That is partial support for the continuity hypothesis, which holds that dreams reflect waking concerns.
- **For computational social science:** platform design (a "Nightmare" flair relabeled nightmares rather than revealing more of them) and AI writing assistants now create apparent trends in personal text. Placebo calibration at equal sample size is what separates them from real change.
- **For the published claim:** its post-COVID trends need exactly this calibration before they can be read as changes in dreams.

We also contribute an interactive website for exploring dream structure and these tests.

**Ethics and privacy.** We analyze only aggregates. No post text, usernames or post IDs appear in the report or on the website, and author identifiers are one-way hashes.

---
*Numbers: `data/DATA_README.md` (corpus sizes), `results/act3/act3_results.json`, `pilot3/RESULTS.md`. Update §-numbers and the one-line results if other sections change.*
