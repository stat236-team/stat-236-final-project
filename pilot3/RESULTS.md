# Three-level pilot: words, themes, meaning (r/Dreams 2018–2021)

Data: 102,653 clean posts (exactly matches Sumin's pilot). One post per author per window.
Every event is compared with **placebo dates** (ordinary periods run through the same test).
"Beats X/Y" = the event's score is higher than X of Y placebo scores.

Code: `pilot3/` (`common.py` fixes events and word lists, `build.py` builds the three levels,
`d1.py` / `d2.py` run the two directions). Figures and numbers are in `pilot3/results/`.

## Direction 1: did dream content change during events?

| Event | Words: total shift (DELVE) | Themes (Topic-SCORE) | Meaning (embeddings) | Sparse words (HC, top 1%) |
|---|---|---|---|---|
| COVID, Mar–Jun 2020 vs 2019 | 11/11 (≈1.8× largest placebo) | 11/11 (≈2×) | 11/11 (≈1.9×) | huge, but drops to 8/11 once COVID words are removed |
| COVID, COVID words removed | 11/11 (≈1.8×) | 11/11 (≈2×) | 11/11 (≈1.9×) | 8/11 (inside placebo range) |
| Christmas 2018 (control) | 6/47 | 46/47 | 34/47 | 1/47 |
| Christmas 2019 (control) | 29/47 | 24/47 | 17/47 | 10/47 |
| 2020 election | 28/47 | 42/47 | 29/47 | 33/47 |
| Jan 6, 2021 | 24/47 | 12/47 | 5/47 | 29/47 |

* **COVID:** a strong change at every level. The *few-big-words* part is just people naming the
  pandemic (quarantine, covid, virus…). After removing those words, the *broad* change remains at
  every level. Themes: more "babies, death & loved ones" (+0.8 pts), "teeth falling out" and
  "lucid dreaming"; fewer "food", "cars & travel" (−0.5) and "water, planes & crashing" (−0.5).
* **Caveat:** the broad COVID shift may partly reflect who posted and how (the community grew about 33%,
  and posting style changed: words like "mean", "does", "poll" rose). Not separable yet.
* **4-week events:** even Christmas is **not** reliably detected, because only 3.5% vs 1.5% of
  posts mention it and windows hold about 1,500 posts. So "no effect" for the election and Jan 6 is
  **not** evidence of no effect; these tests are underpowered at the 4-week scale.

## Direction 2: did dreams become more alike?

* **Monthly similarity:** in Mar–Jun 2020, dreams were **more alike in themes (−2.0%) and meaning
  (−0.9%)** than the same months in 2019, beyond every placebo year change, and this survives
  removing COVID words. Words: no clear effect. **But** the meaning curve already starts dipping in
  late 2019, before COVID (a possible pre-trend).
* **Same people (293 COVID-era authors vs 157 normal-year authors):** no detectable difference;
  confidence intervals include zero. Small samples, so this is inconclusive. A side fact: a person's
  dream a year later is only slightly more similar to their own earlier dream than to a stranger's.

## What to do next

1. Longer windows or more data (2016–2026) for acute events; Ukraine needs 2022.
2. Separate "dreams changed" from "posters and posting style changed": a dream-vs-question filter,
   a within-person design with the larger Nov 2019–Feb 2020 → Mar–Jun 2020 cohort (708 people), and
   a pre-trend check.
3. A larger theme count / stability work: 1 of 12 themes is unclear, and some themes are unstable across halves.
