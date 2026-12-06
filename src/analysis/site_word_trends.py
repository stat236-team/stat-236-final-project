"""Yearly share of clean posts that use each vocabulary word, for the website's word search.

    python src/analysis/site_word_trends.py

The vocabulary is the canonical Period-A vocabulary of src/analysis/act3_change.py (presence, df >= 100,
<= 50% of posts, after one post per author per month; 7,909 words). Each word's yearly value is
the share of all clean posts in that calendar year that contain it. Aggregates only: no post
text, usernames or post IDs are written.

After June 2023 the archive keeps posts that were later removed, so years from 2023 on are a
descriptive continuation, not a clean comparison with earlier years.

Writes results/site/word_trends.json.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
from act3_change import PERIOD_A_END, build  # noqa: E402
from course_methods_check import tokens  # noqa: E402
from explore import load_clean  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "results", "site")
EXPECTED_VOCAB = 7909


def main():
    df = load_clean()
    period_a = df[df.date < pd.Timestamp(PERIOD_A_END, tz="UTC")].copy()
    _, _, vocab, _, _ = build(period_a)
    assert len(vocab) == EXPECTED_VOCAB, len(vocab)

    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, binary=True,
                          vocabulary=list(vocab))
    X = vec.transform(df.low).tocsr()
    years = df.month.str[:4].to_numpy()
    year_list = sorted(set(years))
    n_posts, rows = [], []
    for y in year_list:
        m = years == y
        n_posts.append(int(m.sum()))
        rows.append(np.asarray(X[m].sum(axis=0)).ravel() / m.sum())
    share = np.vstack(rows).T  # word x year

    os.makedirs(OUT, exist_ok=True)
    out = {
        "note": "Share of clean posts per calendar year containing each word. Vocabulary: canonical "
                "Period-A vocabulary (act3_change.py). Years from 2023 on are descriptive only "
                "because archive deletion behaviour changes in July 2023. 2026 covers Jan-Sep.",
        "years": year_list,
        "n_posts": n_posts,
        "n_words": int(len(vocab)),
        "words": [str(w) for w in vocab],
        # per 100,000 posts, rounded to an integer, to keep the file small
        "per_100k": [[int(round(v * 1e5)) for v in row] for row in share],
    }
    path = os.path.join(OUT, "word_trends.json")
    with open(path, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"wrote {path}: {len(vocab)} words x {len(year_list)} years, posts {sum(n_posts):,}")


if __name__ == "__main__":
    main()
