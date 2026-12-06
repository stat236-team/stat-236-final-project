"""Load the r/Dreams posts from the Drive raw/ folder and keep the clean ones.

Uses the same cleaning rule as all of our analysis scripts:
  - text = title + body, with links removed
  - drop posts deleted by their authors or removed by moderators
  - keep posts with at least 30 words
  - drop duplicate post IDs

Put the Drive raw/ folder somewhere, set RAW_DIR below (or pass the path), then:

    python src/data/load_dreams.py             # prints the counts as a check

or in your own code / notebook:

    from load_dreams import load_clean
    df = load_clean()                     # all clean posts, 2016-01 .. 2026-09
    a = df[df.period == "A"]              # Jan 2016 - Jun 2023 (content analyses)
    b = df[df.period == "B"]              # Jul 2023 - Sep 2026 (AI / writing analyses only)

Expected: 399,952 raw posts, 313,470 clean, 161,920 in Period A, 151,550 in Period B.
"""
import glob
import gzip
import json
import os
import sys

import pandas as pd

RAW_DIR = "data/dreams/raw"  # change this to wherever you put the Drive raw/ folder
URL = r"https?://\S+|www\.\S+"


def load_raw(raw_dir=RAW_DIR):
    """Every post, including removed and short ones."""
    files = sorted(glob.glob(os.path.join(raw_dir, "*.jsonl.gz")))
    if not files:
        raise SystemExit(f"no .jsonl.gz files in {raw_dir}; set RAW_DIR to the Drive raw/ folder")
    rows = []
    for f in files:
        with gzip.open(f, "rt") as fh:
            rows += [json.loads(line) for line in fh]
    df = pd.DataFrame(rows).drop_duplicates("id")
    df["date"] = pd.to_datetime(df.created_utc, unit="s", utc=True)
    df["month"] = df.date.dt.strftime("%Y-%m")
    df["text"] = (df.title + " " + df.selftext).str.replace(URL, " ", regex=True)
    df["n_words"] = df.text.str.count(r"\S+")
    df["removed"] = df.removed | df.selftext.str.strip().isin(["[removed]", "[deleted]"])
    df["period"] = (df.month >= "2023-07").map({False: "A", True: "B"})
    return df


def load_clean(raw_dir=RAW_DIR):
    """Clean posts only: not removed, at least 30 words after removing links."""
    df = load_raw(raw_dir)
    df = df[~df.removed & (df.n_words >= 30)].drop(columns="removed").reset_index(drop=True)
    df["low"] = df.text.str.lower().str.replace("’", "'", regex=False)  # lowercase, curly ' -> '
    return df


if __name__ == "__main__":
    raw_dir = sys.argv[1] if len(sys.argv) > 1 else RAW_DIR
    raw = load_raw(raw_dir)
    clean = load_clean(raw_dir)
    print(f"raw posts:      {len(raw):,}  (expected 399,952)")
    print(f"clean posts:    {len(clean):,}  (expected 313,470)")
    print(f"Period A clean: {(clean.period == 'A').sum():,}  (expected 161,920)")
    print(f"Period B clean: {(clean.period == 'B').sum():,}  (expected 151,550)")
