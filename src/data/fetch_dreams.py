"""Fetch r/Dreams submissions (Jan 2018 - Dec 2021) from the Arctic Shift API.

Saves one gzipped JSONL file per month under data/dreams/raw/. Authors are
replaced by a salted hash at ingest so no usernames are stored. Resumable:
months whose file already exists are skipped.
"""
import datetime as dt
import gzip
import hashlib
import json
import os
import sys
import time

import requests

API = "https://arctic-shift.photon-reddit.com/api/posts/search"
FIELDS = "id,author,created_utc,title,selftext,link_flair_text"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "dreams", "raw")
SALT = "stat236-pilot"
os.makedirs(OUT, exist_ok=True)


def h(author):
    if author in (None, "[deleted]", "AutoModerator"):
        return None
    return hashlib.sha256((SALT + author).encode()).hexdigest()[:16]


def get(params, tries=15):
    for t in range(tries):
        try:
            r = requests.get(API, params=params, timeout=60)
            d = r.json()
            if d.get("data") is not None:
                return d["data"]
            err = d.get("error")
        except Exception as e:  # network / JSON errors
            err = repr(e)
        wait = min(2 ** t, 60)
        print(f"  retry {t+1} after error: {err}; sleeping {wait}s", flush=True)
        time.sleep(wait)
    raise RuntimeError(f"giving up on {params}")


def month_range(y0, y1):
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            yield dt.date(y, m, 1)


def next_month(d):
    return dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def fetch_month(start):
    end = next_month(start)
    path = os.path.join(OUT, f"{start:%Y-%m}.jsonl.gz")
    if os.path.exists(path):
        return
    m0 = int(dt.datetime(start.year, start.month, 1, tzinfo=dt.timezone.utc).timestamp())
    m1 = int(dt.datetime(end.year, end.month, 1, tzinfo=dt.timezone.utc).timestamp())
    seen, rows = set(), []
    t0 = time.time()
    # query one day at a time: month-wide queries kept timing out server-side
    for day0 in range(m0, m1, 86400):
        fetch_window(day0, min(day0 + 86400, m1), seen, rows)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(tmp, path)
    print(f"{start:%Y-%m}: {len(rows)} posts in {time.time()-t0:.0f}s", flush=True)


def fetch_window(after, before, seen, rows):
    while True:
        data = get({"subreddit": "Dreams", "after": after, "before": before,
                    "limit": 100, "sort": "asc", "fields": FIELDS})
        if not data:
            break
        new = 0
        for p in data:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            new += 1
            rows.append({"id": p["id"], "author": h(p.get("author")),
                         "created_utc": int(p["created_utc"]),
                         "title": p.get("title") or "",
                         "selftext": p.get("selftext") or "",
                         "flair": p.get("link_flair_text"),
                         "removed": (p.get("selftext") or "").strip() in ("[removed]", "[deleted]")})
        last = max(int(p["created_utc"]) for p in data)
        if new == 0 or len(data) < 100:
            break
        after = last - 1  # overlap by 1s; duplicates removed via `seen`
        time.sleep(0.3)


def backfill_flair(start):
    """Light id+flair query for a month fetched before flair was added."""
    path = os.path.join(OUT, f"{start:%Y-%m}.jsonl.gz")
    fpath = os.path.join(OUT, f"{start:%Y-%m}.flair.json")
    if not os.path.exists(path) or os.path.exists(fpath):
        return
    with gzip.open(path, "rt") as fh:
        if "flair" in json.loads(fh.readline()):
            return  # fetched after flair was added
    end = next_month(start)
    m0 = int(dt.datetime(start.year, start.month, 1, tzinfo=dt.timezone.utc).timestamp())
    m1 = int(dt.datetime(end.year, end.month, 1, tzinfo=dt.timezone.utc).timestamp())
    flair, t0 = {}, time.time()
    for day0 in range(m0, m1, 86400):
        after, before = day0, min(day0 + 86400, m1)
        while True:
            data = get({"subreddit": "Dreams", "after": after, "before": before, "limit": 100,
                        "sort": "asc", "fields": "id,created_utc,link_flair_text"})
            if not data:
                break
            new = sum(p["id"] not in flair for p in data)
            for p in data:
                flair[p["id"]] = p.get("link_flair_text")
            if new == 0 or len(data) < 100:
                break
            after = max(int(p["created_utc"]) for p in data) - 1
            time.sleep(0.3)
    json.dump(flair, open(fpath, "w"))
    print(f"{start:%Y-%m}: flair for {len(flair)} posts in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    if "flair" in sys.argv:
        hc = [dt.date(y, m, 1) for y in (2020, 2019, 2018) for m in (3, 4, 5, 6)]
        for m in hc + [m for m in month_range(2018, 2021) if m not in hc]:
            backfill_flair(m)
        print("DONE flair", flush=True)
        sys.exit()
    # priority months (needed for the HC test) first, then the rest of 2018-2021
    prio = [dt.date(y, m, 1) for y in (2020, 2019, 2018) for m in (3, 4, 5, 6)]
    rest = [m for m in month_range(2018, 2021) if m not in prio]
    order = rest[::-1] if "reverse" in sys.argv else prio + rest
    for m in order:
        fetch_month(m)
    print("DONE", flush=True)
