# Stable Dreams, Changing Prose: A Decade of Dream Reports on Reddit

STAT 236 final project (Fall 2026) by Ege Mert Akin, Sumin Byun, Ingrid Chien and Keyu Wang.

We study public dream reports from Reddit's r/Dreams (2016–2026) and ask, for each apparent change,
whether it is larger than the change between two ordinary periods of the same size and length
(placebo calibration of word-level tests, including Higher Criticism).

**Main findings**
- The archive itself creates false trends (flair labels, deletions, post length, a 2023 archiving change).
- Posts form a few broad types, but their borders depend on the method.
- COVID entered dream reports by name; beyond such words, dream vocabulary changed little relative to ordinary years.
- From late 2024, the way people write changed (for example, many more em dashes, also among returning authors). This is consistent with AI-assisted editing, but the data cannot attribute it to AI.

**Report:** written on Overleaf; the final PDF will be added to this repository.

**Website:** <https://stat236-team.github.io/> (source in [`site/`](site/)).

## Data and privacy

The raw r/Dreams and r/Vent files come from the Arctic Shift archive and are not in this repository.
Team members can get them from the team's shared Drive folder and
place them in `data/dreams/raw/` and `data/vent/raw/`. Usernames are replaced by salted hashes at
download. Everything committed is aggregate statistics, figures or word lists; no post text,
usernames or post IDs.

## Reproduce

```bash
pip install -r requirements.txt
```

**Load the data first.** `src/data/load_dreams.py` reads the raw files and applies the cleaning rule used
everywhere (author-deleted and moderator-removed posts dropped, at least 30 words after links are removed).
`python src/data/load_dreams.py` checks the counts (399,952 raw posts, 313,470 clean); in your own code,
`from load_dreams import load_clean`. `src/data/explore.py` applies the same rule with a cache and is what
most analysis scripts import. Run from the repository root:

| Section | Commands |
|---|---|
| 3. Data | `python src/data/check_data.py`, `python src/analysis/fig_data_monthly.py`, `python src/analysis/robustness_samples.py`, `python src/analysis/sensitivity_bootstrap.py` |
| 4. Dream types | `python src/analysis/act2_structure.py <stage>` (stages listed at the end of the file), `python src/analysis/make_sec3_figures.py` |
| 5. COVID | `python src/analysis/act3_change.py`, `python src/analysis/act3_extensions.py recent\|power\|robust\|control\|context`, `python src/analysis/act3_lfdr.py`, `python src/analysis/act3_latex_tables.py` |
| 6. Writing and AI | `python src/analysis/act3_extensions.py ai_markers\|eerie\|vent_ai`, `python src/analysis/ai_hc_detector.py`, `python src/analysis/ai_same_author.py`, `python src/analysis/ai_rolling_cutoff.py`, `python src/analysis/ai_composition.py`, `python src/analysis/ai_calibration.py`, `python src/analysis/fig_ai_section5.py` |
| Website | `python src/analysis/site_word_trends.py`, `python src/analysis/build_site_data.py site/data.js` |

Results are written to `results/` (by section: `data/`, `act2/`, `act3/`, `ai/`).

## Repository layout

| Path | Contents |
|---|---|
| `src/data/` | Download, loading and cleaning (`load_dreams.py`, `explore.py`, `check_data.py`) |
| `src/analysis/` | All analyses, figures and the website data builder |
| `results/` | Committed aggregate results and figures, by section |
| `site/` | Interactive website |
| `Project-Instruction-2026.pdf` | Course project guidelines |
