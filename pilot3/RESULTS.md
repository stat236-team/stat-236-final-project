# Three-level pilot: words, themes, meaning (r/Dreams 2018–2021)

Data: 102,653 clean posts (exactly matches Sumin's pilot). One post per author per window.
Every event is compared with **placebo dates** (ordinary periods run through the same test).
"Beats X/Y" = the event's score is higher than X of Y placebo scores.

Code: `pilot3/`:
- `common.py` fixes events and word lists.
- `build.py` builds the three levels.
- `d1.py` / `d2.py` run the two directions.
- `emergence.py` and `sestm.py` are the follow-ups.

Figures and numbers are in `pilot3/results/`.

> **Fix applied (all numbers below are after it):** curly apostrophes (’, typical of phones and more common
> each year) split "haven’t" into a fake word "haven". Word counts now normalize ’ to ' before counting
> (`common.APOS`). The COVID conclusions did not change. The word level moved slightly. Themes were rebuilt
> and realigned to their old names (`realign_themes.py`). Three weak themes changed enough to be renamed:
> *Water, sky & landscapes*, *Fights & school drama*, *Struggling to wake / nightmares*.

## Direction 1: did dream content change during events?

| Event | Words: few (HC+) | Words: very few (sparse HC) | Words: total shift (DELVE) | Themes | Meaning |
|---|---|---|---|---|---|
| COVID, Mar–Jun 2020 vs 2019 | 11/11 | 11/11 (huge) | 11/11 (≈2.0× largest placebo) | 11/11 (≈2.9×) | 11/11 (≈1.9×) |
| COVID, COVID words removed | 11/11 | 8/11 | 11/11 (≈2.0×) | 11/11 (≈2.9×) | 11/11 (≈1.9×) |
| Christmas 2018 (control) | 8/47 | 1/47 | 9/47 | 42/47 | 34/47 |
| Christmas 2019 (control) | 16/47 | 10/47 | 30/47 | 18/47 | 17/47 |
| 2020 election | 36/47 | 33/47 | 28/47 | 41/47 | 29/47 |
| Jan 6, 2021 | 19/47 | 29/47 | 23/47 | 14/47 | 5/47 |

* **COVID:** a strong change at every level. The *very-few-words* part is just people naming the pandemic
  (quarantine, covid, virus…). It falls inside the placebo range once those words are removed. The *broad*
  change remains at every level.
  * Theme changes, robust across both theme fits: more **babies, death & loved ones** (+0.6 pts) and less
    **cars & travel** (−1.0 pt).
  * Also up: lucid dreaming, sleep paralysis.
  * Also down: water/sky, food. These smaller changes depend on the exact theme fit.
* **Caveat:** the broad COVID shift may partly reflect who posted and how. The community grew about 33%,
  "Question" posts doubled (7% → 15%), and words like "mean", "does" and "meaning" rose. Not separated yet.
* **4-week events:** even Christmas is **not** reliably detected (3.5% vs 1.5% of posts mention it; windows
  hold about 1,500 posts). "No effect" for the election and Jan 6 is **not** evidence of no effect.

### Later phases of the pandemic (`PILOT_EVENTS=extra python d1.py`)

Each row compares with the same months one year earlier, against the same 11 placebo year-pairs.

| Comparison | DELVE | Themes | Meaning | Theme direction vs 2020 onset |
|---|---|---|---|---|
| Winter wave: Nov 2020–Feb 2021 vs year before | 9/11 | 10/11 | 9/11 | same (r = 0.57) |
| Vaccine spring: Mar–Jun 2021 vs 2020 | 11/11 | 7/11 | 3/11 | weakly same (r = 0.39) |
| Late 2021 vs late 2020 | 11/11 | 10/11 | 2/11 | weakly same (r = 0.25) |
| Mar–Jun 2021 vs 2019 (2-year gap; 1-year placebos are too lenient) | 11/11 | 11/11 | 11/11 | same (r = 0.88) |

* The 2020 change **persisted** through 2021. Spring 2021 vs 2019 shows the same theme pattern (death &
  loved ones up, cars & travel down), and no later period clearly reverses it.
* **Robustness warning:** for these smaller later-phase effects, the theme results changed a lot between
  the two theme fits. Before the fix: winter 0/11, late 2021 5/11 and *reversed*. After: 10/11 and 10/11,
  same direction. Only the meaning level is unaffected by the rebuild (2–9/11). **Treat the later-phase theme results
  as fragile.** Only the onset and 2-year comparisons are solid at every level.
* DELVE flags almost every year-to-year comparison. That fits slow drift in vocabulary and posting style,
  not only dream content. A control subreddit is needed.

## Direction 2: did dreams become more alike?

* **Monthly similarity:** in Mar–Jun 2020, dreams were **more alike in themes (−2.1%) and meaning
  (−1.0%)** than the same months in 2019, beyond every placebo year change. This survives removing COVID words.
  * Words agree now: word diversity normally rises every year, and in 2020 it rose **less** than in any
    placebo year.
  * **But** the meaning curve already starts dipping in late 2019 (possible pre-trend).
* **Same people (293 COVID-era vs 157 normal-year authors):** no detectable difference. All confidence
  intervals include zero, and the point estimates flip sign between runs, so this is inconclusive.

## Topic emergence (`emergence.py`)

* **Theme timeline** (`emergence_theme_timeline.png`): monthly share of each theme. Spring 2020 changes are
  visible but small next to month-to-month noise. The clearest are the April 2020 spike in *babies, death &
  loved ones* and the dip in *cars & travel*. Dream-only posts show the same shapes.
* **New themes?** Topic-SCORE refit on 2018–19 vs 2020–21, with one extra theme slot afterwards. **No new dream
  type emerged.** The extra slot catches a junk theme (media / english / spanish / color), and the placebo
  refit (2018 → 2019) produces one too. Themes matched *better* across COVID (median 0.73) than across the
  placebo year (0.42). COVID changed *how much* of each theme, not *which* themes exist.
* **Emerging words** (`emergence_words_heatmap.png`): top risers are COVID words (covid, quarantine, pandemic,
  lockdown, masks). Then come posting-style words (does, mean, meaning, flair, idk, online): the "asking what
  dreams mean" signal.

## SESTM nightmare index (`sestm.py`, Lec 15)

* Label: "Nightmare" flair (exists from Oct 2020) vs ordinary dream flairs; 15,753 labelled posts. The words
  "nightmare(s)" and COVID words are excluded. The screening threshold was tuned on a validation split.
* **It works:** test AUC 0.78. On 2018–19, before the flair existed, posts that *say* "nightmare" score higher
  (AUC 0.70).
  * Nightmare words: screaming, terrifying, blood, fear, pain, crying.
  * Calm words: beautiful, crush, happy, romantic, love, fun ("recurring" is a label artifact).
* **COVID: no nightmare increase.** Mar–Jun 2020 vs 2019 is +0.005, which beats only 3/11 placebo years. The index
  drifts up slowly, peaks in late 2019 (before COVID) and dips in summer 2020. The 2020 shift is toward
  *death / loved ones* content, not toward more frightening dreams.

## What to do next

1. **Control subreddit** (difference-in-differences) to separate "dreams changed" from "Reddit / posting
   changed".
2. Separate dreams from questions: dream-only reruns, newcomers vs regulars, the 708-person cohort
   (Nov 2019–Feb 2020 → Mar–Jun 2020), and a pre-trend check.
3. **Theme stability:** themes shift with small preprocessing changes. Average over several fits, or report
   only themes that are stable across fits.
4. Dream-type communities (Ch 3) and LLM content ratings (Ch 7) as independent checks.
5. More years (2016–17, 2022–24): Ukraine, AI, and two-year placebos.
