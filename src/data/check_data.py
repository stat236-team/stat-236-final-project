"""Data check for the fetched r/Dreams archive (aggregates only, no post text).

    python check_data.py              # every month in data/dreams/raw
    python check_data.py --compare    # also compare counts with the archive's own monthly totals

Per month: raw posts, removed share, clean posts (same rule as the pilots: not removed,
at least 30 words), authors, flair mix, dream-report vs question markers, length, and
the share of posts using pandemic, war and AI-style vocabulary. Flags months whose count
looks like an archive gap. Writes results/data_check_monthly.csv and results/data_check.json.
"""
import argparse
import datetime as dt
import glob
import gzip
import json
import os
import re
import time

import numpy as np
import pandas as pd
import requests
from scipy.stats import norm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RAW = os.path.join(ROOT, "data", "dreams", "raw")
OUT = os.path.join(ROOT, "results")
URL = re.compile(r"https?://\S+|www\.\S+")

DREAM_FLAIRS = r"dream|nightmare"
NOT_DREAM_FLAIRS = r"help|question|discussion|meta|article|art\b|video"
NARRATIVE = r"\bi (?:had|have) (?:a|this|the) dream|\bi dreamt|\bi dreamed|\bin my dream|\blast night\b"
QUESTION = r"what does .{0,40}mean|anyone else|does anyone|is it normal|why do i|interpret"

# word lists written from news vocabulary, not from the data
WORDS = {
    "pandemic": r"\b(?:covid|coronavirus|pandemic|quarantine\w*|lockdowns?|virus)\b",
    "war": r"\b(?:war|wars|soldiers?|nuclear|nukes?|missiles?|bombs?|bombing|invasion|invaded|russian?|ukrain\w*|putin|army|tanks?)\b",
    "ai_style": r"\b(?:delve|delving|tapestry|testament to|intricate|profound(?:ly)?|surreal journey)\b",
}
# Ukraine check: invasion window vs the same calendar window a year earlier
UKRAINE = (("2022-02-24", "2022-06-01"), ("2021-02-24", "2021-06-01"))


def load():
    files = sorted(glob.glob(os.path.join(RAW, "*.jsonl.gz")))
    if not files:
        raise SystemExit(f"no fetched months in {RAW} yet")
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
    df["clean"] = ~df.removed & (df.n_words >= 30)
    return df


def monthly_table(df):
    flair = df.flair.fillna("")
    low = df.text.str.lower()
    df = df.assign(no_flair=flair.eq(""),
                   dream_flair=flair.str.contains(DREAM_FLAIRS, case=False) & ~flair.str.contains(NOT_DREAM_FLAIRS, case=False),
                   question_flair=flair.str.contains(r"question|help", case=False),
                   narrative=low.str.contains(NARRATIVE), question=low.str.contains(QUESTION),
                   **{f"says_{k}": low.str.contains(p) for k, p in WORDS.items()})
    raw = df.groupby("month").agg(raw_posts=("id", "size"), removed_share=("removed", "mean"))
    c = df[df.clean]
    clean = c.groupby("month").agg(
        clean_posts=("id", "size"), authors=("author", "nunique"),
        median_words=("n_words", "median"), duplicate_share=("text", lambda s: s.duplicated().mean()),
        no_flair_share=("no_flair", "mean"), dream_flair_share=("dream_flair", "mean"),
        question_flair_share=("question_flair", "mean"), narrative_share=("narrative", "mean"),
        question_marker_share=("question", "mean"),
        **{f"{k}_share": (f"says_{k}", "mean") for k in WORDS})
    # removed posts carry no flair in some months, so report the flair-less share among
    # all posts too, to tell a real labeling change from an artifact of removals
    raw["no_flair_share_all_posts"] = df.groupby("month").no_flair.mean()
    t = raw.join(clean)
    # gap flag: far below the median of the surrounding 6 months
    neighbours = t.raw_posts.rolling(7, center=True, min_periods=3).median()
    t["possible_gap"] = t.raw_posts < 0.5 * neighbours
    return t, df


def ukraine_check(df):
    c = df[df.clean]
    out = {}
    (a0, a1), (b0, b1) = UKRAINE
    a = c[(c.date >= a0) & (c.date < a1)]
    b = c[(c.date >= b0) & (c.date < b1)]
    if len(a) == 0 or len(b) == 0:
        return {"note": "Ukraine windows not fetched yet"}
    out["posts"] = {"2022 window": len(a), "2021 window": len(b)}
    for k in ["war", "pandemic"]:
        x1, x0 = a[f"says_{k}"].sum(), b[f"says_{k}"].sum()
        p1, p0 = x1 / len(a), x0 / len(b)
        pp = (x1 + x0) / (len(a) + len(b))
        z = (p1 - p0) / np.sqrt(pp * (1 - pp) * (1 / len(a) + 1 / len(b)))
        out[k] = {"share_2022": round(p1, 4), "share_2021": round(p0, 4), "ratio": round(p1 / p0, 2) if p0 else None,
                  "z": round(float(z), 1), "p": float(2 * norm.sf(abs(z)))}
    # which war words moved, counted per post (aggregate counts only)
    words = {}
    for w in ["war", "soldier", "nuclear", "bomb", "missile", "russia", "ukrain", "putin", "army", "invasion"]:
        pat = rf"\b{w}\w*"
        words[w] = [int(a.text.str.lower().str.contains(pat).sum()), int(b.text.str.lower().str.contains(pat).sum())]
    out["posts_mentioning (2022, 2021)"] = words
    return out


def archive_counts(years):
    """Monthly totals from the archive's aggregate endpoint, one year per request."""
    api = "https://arctic-shift.photon-reddit.com/api/posts/search/aggregate"
    counts = {}
    for y in years:
        for attempt in range(6):
            try:
                body = requests.get(api, params={"aggregate": "created_utc", "frequency": "month", "subreddit": "Dreams",
                                                 "after": f"{y}-01-01", "before": f"{y + 1}-01-01"}, timeout=120).json()
            except (requests.RequestException, ValueError):
                body = {}
            if body.get("data"):
                for r in body["data"]:
                    # buckets are labelled a few hours before the month starts (server time zone)
                    d = dt.datetime.fromisoformat(r["created_utc"].replace("Z", "+00:00")) + dt.timedelta(days=1)
                    counts[f"{d:%Y-%m}"] = int(r["count"])
                break
            time.sleep(5 * (attempt + 1))
        time.sleep(3)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true")
    args = ap.parse_args()
    df = load()
    t, df = monthly_table(df)
    if args.compare:
        arc = archive_counts(sorted({int(m[:4]) for m in t.index}))
        t["archive_count"] = pd.Series(arc)
        t["fetched_vs_archive"] = t.raw_posts / t.archive_count
    t.round(4).to_csv(os.path.join(OUT, "data_check_monthly.csv"))

    c = df[df.clean]
    summary = {
        "months": [t.index.min(), t.index.max(), len(t)],
        "raw_posts": int(len(df)), "clean_posts": int(df.clean.sum()),
        "authors_clean": int(c.author.nunique()),
        "share_posts_by_repeat_authors": float(c.author.value_counts().pipe(lambda s: s[s > 1].sum() / s.sum())),
        "possible_gap_months": t.index[t.possible_gap].tolist(),
        "removed_share_by_year": df.groupby(df.month.str[:4]).removed.mean().round(3).to_dict(),
        "clean_posts_per_month_by_year": c.groupby(c.month.str[:4]).size().div(t.groupby(t.index.str[:4]).size()).round(0).to_dict(),
        "ukraine_check": ukraine_check(df),
    }
    if args.compare:
        r = t.fetched_vs_archive.dropna()
        summary["fetched_vs_archive_range"] = [round(float(r.min()), 3), round(float(r.max()), 3)]
        summary["months_off_by_more_than_2pct"] = r.index[(r - 1).abs() > 0.02].tolist()
    json.dump(summary, open(os.path.join(OUT, "data_check.json"), "w"), indent=1, default=str)

    cols = ["raw_posts", "removed_share", "clean_posts", "no_flair_share", "no_flair_share_all_posts", "dream_flair_share",
            "question_flair_share", "narrative_share", "question_marker_share", "pandemic_share", "war_share",
            "ai_style_share", "possible_gap"] + (["fetched_vs_archive"] if args.compare else [])
    with pd.option_context("display.width", 250, "display.max_rows", 200, "display.max_columns", 30):
        print(t[cols].round(3).to_string())
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
