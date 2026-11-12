# Raw data notes

## Published aggregate data

The four CSV/PDF files in this directory come from version 3 of the public Figshare dataset accompanying Das et al. (2025):

<https://figshare.com/articles/dataset/Data_Dream_Content_Discovery_from_Social_Media_with_an_Unsupervised_Mixed-Method_Approach/23618064/3>

The Figshare record is licensed CC BY 4.0. The files used here are:

- `discovered_dreaming_topics.csv`
- `discovered_themes.csv`
- `theme_temporal_evolution.csv`
- `topic_top50_temporal_evolution.csv`
- `files_description.pdf`

## Local archive inputs

`analysis/analyze_week.py` expects:

- `week_2021-02-24/`
- `week_2022-02-17/`
- `week_2022-02-24/`
- `week_2022-03-03/`

Each directory contains JSON responses from the public Arctic Shift submissions endpoint, split into 12-hour windows and limited to these fields: `id`, `created_utc`, `title`, `selftext`, `link_flair_text`, and `author`. API documentation:

<https://github.com/ArthurHeitmann/arctic_shift/blob/master/api/README.md>

These folders are ignored by Git. They may contain deleted text or stable identifiers and are deliberately not redistributed. The loader deduplicates overlapping retry responses by post ID and excludes deleted/removed bodies. Processed outputs contain aggregate statistics only.

The archive is an independent service and can have timeouts or coverage gaps. Before a final study, create an interval-level completeness manifest and confirm the corpus against a second source or data supplied by the paper authors.
