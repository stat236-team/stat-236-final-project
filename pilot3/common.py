"""Shared setup for the three-level pilot (words / themes / meaning).

Everything here was fixed BEFORE looking at any results: cleaning rules (same as
Sumin's pilot_b.py), the event list, the comparison windows, and the
"obvious event word" lists (written from general news vocabulary, not from the
dream data).
"""
import glob
import gzip
import json
import os
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "dreams", "raw")
WORK = os.environ.get("PILOT_WORK", os.path.join(ROOT, "data", "pilot3"))   # gitignored (data/)
OUT = os.environ.get("PILOT_OUT", os.path.join(ROOT, "pilot3", "results"))  # aggregates only
os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
SEED = 236

# ---------------- tokenization (identical to Sumin's pilot) ----------------
STOP = set(ENGLISH_STOP_WORDS) | {"dream", "dreams", "dreamt", "dreamed", "like", "just", "im", "don", "didn",
                                  "know", "really", "got", "went", "said", "remember", "felt", "feel", "think",
                                  "thing", "things", "time", "did", "going", "was", "ve", "ll", "re", "s", "t",
                                  "m", "d", "it's", "i'm", "don't", "didn't"}
TOKEN = r"(?u)\b[a-z][a-z']+[a-z]\b"
URL = re.compile(r"https?://\S+|www\.\S+")
# curly apostrophes (common on phones, and more common over time) would split "haven’t" into "haven"
APOS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u2032": "'"})

# ---------------- obvious event words (fixed in advance) ----------------
LEX = {
    "covid": """covid coronavirus corona virus viruses pandemic epidemic outbreak quarantine quarantined
                quarantining lockdown lockdowns mask masks masked distancing infected infection infections
                vaccine vaccines vaccinated vaccination ppe sanitizer wuhan cdc ventilator ventilators fauci sars""",
    "politics": """election elections vote votes voting voted voter voters ballot ballots trump biden president
                   presidential presidency democrat democrats democratic republican republicans kamala harris
                   pence campaign polls electoral capitol riot riots rioters insurrection coup congress maga
                   impeachment impeach impeached inauguration senate protesters protest protests""",
    "christmas": """christmas xmas santa claus reindeer elf elves holiday holidays presents gifts ornament
                    ornaments snowman mistletoe carol carols nye""",
    "halloween": """halloween costume costumes pumpkin pumpkins trick treating thanksgiving turkey""",
}
LEX = {k: set(v.split()) for k, v in LEX.items()}


def lex_union(names):
    s = set()
    for n in names:
        s |= LEX[n]
    return s


def in_lex(token, words):
    """Token matches the list itself or as a possessive (trump's)."""
    return token in words or (token.endswith("'s") and token[:-2] in words)


def mask_text(text, words):
    if not words:
        return text
    pat = re.compile(r"\b(" + "|".join(sorted(map(re.escape, words))) + r")('s)?\b", re.I)
    return pat.sub(" ", text)


# ---------------- events and windows ----------------
D = pd.Timestamp


def ts(s):
    return D(s, tz="UTC")


# design "yearlag": event window vs the same calendar window one year earlier
# design "adjacent": event window (28 days) vs the 28 days just before it
EVENTS = [
    dict(name="COVID lockdowns", role="positive control", design="yearlag",
         A=("2020-03-01", "2020-07-01"), B=("2019-03-01", "2019-07-01"), base=[], event=["covid"]),
    dict(name="Christmas 2018", role="positive control", design="adjacent",
         A=("2018-12-14", "2019-01-11"), B=("2018-11-16", "2018-12-14"), base=[], event=["christmas"]),
    dict(name="Christmas 2019", role="positive control", design="adjacent",
         A=("2019-12-14", "2020-01-11"), B=("2019-11-16", "2019-12-14"), base=[], event=["christmas"]),
    dict(name="2020 US election", role="test", design="adjacent",
         A=("2020-11-03", "2020-12-01"), B=("2020-10-06", "2020-11-03"), base=["halloween"], event=["politics"]),
    dict(name="Jan 6 Capitol riot", role="test", design="adjacent",
         A=("2021-01-06", "2021-02-03"), B=("2020-12-09", "2021-01-06"), base=["christmas"], event=["politics"]),
]


# Follow-up events: later phases of the pandemic, all 1-year comparisons so the yearlag placebos apply.
EXTRA_EVENTS = [
    dict(name="COVID onset (reference)", role="reference", design="yearlag",
         A=("2020-03-01", "2020-07-01"), B=("2019-03-01", "2019-07-01"), base=[], event=["covid"]),
    dict(name="COVID winter wave", role="test", design="yearlag",
         A=("2020-11-01", "2021-03-01"), B=("2019-11-01", "2020-03-01"), base=[], event=["covid"]),
    dict(name="Vaccine spring 2021 vs 2020", role="test", design="yearlag",
         A=("2021-03-01", "2021-07-01"), B=("2020-03-01", "2020-07-01"), base=[], event=["covid"]),
    dict(name="Late 2021 vs late 2020", role="test", design="yearlag",
         A=("2021-07-01", "2021-11-01"), B=("2020-07-01", "2020-11-01"), base=[], event=["covid"]),
    dict(name="2021 vs 2019 (2-year gap)", role="recovery", design="yearlag",
         A=("2021-03-01", "2021-07-01"), B=("2019-03-01", "2019-07-01"), base=[], event=["covid"]),
]


def placebo_windows(design):
    """Placebo comparisons: same design, ordinary dates."""
    out = []
    if design == "yearlag":
        # 4-month windows starting Jan..Nov 2019 vs same months 2018 (all pre-COVID)
        for m in range(1, 12):
            a0 = D(2019, m, 1)
            out.append(dict(A=(str(a0.date()), str((a0 + pd.DateOffset(months=4)).date())),
                            B=(str((a0 - pd.DateOffset(years=1)).date()),
                               str((a0 + pd.DateOffset(months=4) - pd.DateOffset(years=1)).date()))))
        return out
    # adjacent: 28-day pairs every 14 days, 2018-2021, avoiding holidays, COVID onset and the test events
    avoid = [("2020-02-01", "2020-07-15"), ("2020-10-01", "2021-02-10")]
    for y in range(2018, 2022):
        avoid += [(f"{y}-10-20", f"{y}-11-06"), (f"{y}-11-20", f"{y+1}-01-15")]
    avoid = [(D(a), D(b)) for a, b in avoid]
    start = D("2018-01-01")
    while start + pd.Timedelta(days=56) <= D("2022-01-01"):
        b0, a0, a1 = start, start + pd.Timedelta(days=28), start + pd.Timedelta(days=56)
        if not any(b0 < z1 and a1 > z0 for z0, z1 in avoid):
            out.append(dict(A=(str(a0.date()), str(a1.date())), B=(str(b0.date()), str(a0.date()))))
        start += pd.Timedelta(days=14)
    return out


# ---------------- data ----------------
def load_clean():
    """Same cleaning as Sumin: drop removed/deleted and posts under 30 words."""
    path = os.path.join(WORK, "posts.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "*.jsonl.gz"))):
        with gzip.open(f, "rt") as fh:
            rows += [json.loads(l) for l in fh]
    df = pd.DataFrame(rows).drop_duplicates("id")
    df["date"] = pd.to_datetime(df.created_utc, unit="s", utc=True)
    df["text"] = (df.title + " " + df.selftext).str.replace(URL, " ", regex=True)
    df["n_words"] = df.text.str.count(r"\S+")
    removed = df.removed | df.selftext.str.strip().isin(["[removed]", "[deleted]"])
    clean = df[~removed & (df.n_words >= 30)].copy()
    clean["author_key"] = clean.author.fillna("anon_" + clean.id)
    clean = clean.sort_values("date").reset_index(drop=True)
    clean[["id", "author_key", "date", "flair", "text", "n_words"]].to_pickle(path)
    stats = dict(raw_posts=len(df), removed_or_deleted=int(removed.sum()), clean_posts=len(clean),
                 months=sorted(clean.date.dt.strftime("%Y-%m").unique().tolist()))
    json.dump(stats, open(os.path.join(OUT, "data_summary.json"), "w"), indent=1)
    return clean[["id", "author_key", "date", "flair", "text", "n_words"]]


def window_idx(df, w, rng):
    """Row indices of posts in window w=(start,end), keeping one random post per author."""
    m = (df.date >= ts(w[0])) & (df.date < ts(w[1]))
    sub = df.loc[m, ["author_key"]]
    keep = sub.sample(frac=1, random_state=int(rng.integers(1 << 31))).drop_duplicates("author_key")
    return np.sort(keep.index.values)
