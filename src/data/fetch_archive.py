"""Fetch a subreddit's submissions for a range of months from the Arctic Shift API.

    python fetch_archive.py                                  # r/Dreams, 2016-01 .. 2026-09
    python fetch_archive.py --start 2021-01 --end 2022-12    # a sub-range
    python fetch_archive.py --subreddit LucidDreaming        # a control subreddit

Writes one gzipped JSONL file per month to data/<subreddit>/raw/, in the same format
as fetch_dreams.py, so the pilot scripts read it unchanged. Authors are replaced by
a salted hash at ingest; no usernames are stored. The salt is random, created on the
first run and kept in data/.salt (gitignored), so hashes can't be checked against a
known username without that file. Months that already have a
file are skipped, so the script can be stopped and restarted. A manifest with the
post count and fetch time of every month is kept next to the files.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import secrets
import time

import requests

API = "https://arctic-shift.photon-reddit.com/api/posts/search"
FIELDS = "id,author,created_utc,title,selftext,link_flair_text"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
DAY = 86400


def load_salt():
    path = os.path.join(ROOT, "data", ".salt")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(secrets.token_hex(16))
    with open(path) as f:
        return f.read().strip()


SALT = load_salt()


def hash_author(author):
    if author in (None, "[deleted]", "AutoModerator"):
        return None
    return hashlib.sha256((SALT + author).encode()).hexdigest()[:16]


def get_page(session, params, tries=12):
    for attempt in range(tries):
        try:
            r = session.get(API, params=params, timeout=90)
            body = r.json()
            if body.get("data") is not None:
                return body["data"]
            err = body.get("error")
            if err and "timeout" not in err.lower() and "slow down" not in err.lower():
                raise RuntimeError(f"API rejected {params}: {err}")  # not worth retrying
        except (requests.RequestException, ValueError) as e:
            err = repr(e)
        wait = min(2 ** attempt, 120)
        print(f"  retry {attempt + 1}: {err}; waiting {wait}s", flush=True)
        time.sleep(wait)
    raise RuntimeError(f"gave up on {params}")


def to_row(p):
    text = p.get("selftext") or ""
    return {"id": p["id"], "author": hash_author(p.get("author")),
            "created_utc": int(p["created_utc"]),
            "title": p.get("title") or "", "selftext": text,
            "flair": p.get("link_flair_text"),
            "removed": text.strip() in ("[removed]", "[deleted]")}


def fetch_day(session, subreddit, start, end, seen, rows):
    after = start
    while True:
        page = get_page(session, {"subreddit": subreddit, "after": after, "before": end,
                                  "limit": 100, "sort": "asc", "fields": FIELDS})
        new = [p for p in page if p["id"] not in seen]
        for p in new:
            seen.add(p["id"])
            rows.append(to_row(p))
        if not new or len(page) < 100:
            return
        after = max(int(p["created_utc"]) for p in page) - 1  # 1s overlap, deduplicated by id
        time.sleep(0.3)


def month_starts(first, last):
    y, m = first
    while (y, m) <= last:
        yield dt.date(y, m, 1)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def fetch_month(session, subreddit, month, out_dir, manifest):
    path = os.path.join(out_dir, f"{month:%Y-%m}.jsonl.gz")
    if os.path.exists(path):
        return
    nxt = dt.date(month.year + (month.month == 12), month.month % 12 + 1, 1)
    t0 = int(dt.datetime(month.year, month.month, 1, tzinfo=dt.timezone.utc).timestamp())
    t1 = int(dt.datetime(nxt.year, nxt.month, 1, tzinfo=dt.timezone.utc).timestamp())
    seen, rows, clock = set(), [], time.time()
    for day in range(t0, t1, DAY):  # month-wide queries time out on the server
        fetch_day(session, subreddit, day, min(day + DAY, t1), seen, rows)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(tmp, path)
    manifest[f"{month:%Y-%m}"] = {"posts": len(rows), "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    print(f"{month:%Y-%m}: {len(rows)} posts in {time.time() - clock:.0f}s", flush=True)


def parse_month(s):
    y, m = s.split("-")
    return int(y), int(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subreddit", default="Dreams")
    ap.add_argument("--start", default="2016-01")
    ap.add_argument("--end", default="2026-09")
    ap.add_argument("--first", default="2021-01,2022-12",
                    help="range fetched before the rest (default: the Ukraine comparison years)")
    args = ap.parse_args()

    out_dir = os.path.join(ROOT, "data", args.subreddit.lower(), "raw")
    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.join(out_dir, "manifest.json")
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}

    months = list(month_starts(parse_month(args.start), parse_month(args.end)))
    lo, hi = (parse_month(s) for s in args.first.split(","))
    early = [m for m in months if lo <= (m.year, m.month) <= hi]
    order = early + [m for m in months if m not in early]

    with requests.Session() as session:
        for month in order:
            fetch_month(session, args.subreddit, month, out_dir, manifest)
            json.dump(manifest, open(manifest_path, "w"), indent=1, sort_keys=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
