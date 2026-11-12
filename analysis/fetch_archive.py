#!/usr/bin/env python3
"""Fetch narrow r/Dreams windows from the public Arctic Shift API.

No API key is required. Responses are deliberately split into six-hour
intervals so a failed request is small and auditable. Raw files are ignored by
Git and must not be redistributed with the aggregate site.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ENDPOINT = "https://arctic-shift.photon-reddit.com/api/posts/search"
FIELDS = "id,created_utc,title,selftext,link_flair_text,author"
WINDOWS = {
    "week_2021-02-24": ("2021-02-24", "2021-03-03"),
    "week_2022-02-17": ("2022-02-17", "2022-02-24"),
    "week_2022-02-24": ("2022-02-24", "2022-03-03"),
    "week_2022-03-03": ("2022-03-03", "2022-03-10"),
}


def parse_date(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def request_interval(start: datetime, end: datetime) -> dict:
    query = urllib.parse.urlencode(
        {
            "subreddit": "Dreams",
            "after": start.isoformat().replace("+00:00", "Z"),
            "before": end.isoformat().replace("+00:00", "Z"),
            "sort": "asc",
            "limit": "auto",
            "fields": FIELDS,
        }
    )
    request = urllib.request.Request(
        f"{ENDPOINT}?{query}",
        headers={"User-Agent": "stat236-dream-feasibility/0.1 (course research)"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.load(response)
    if not isinstance(payload.get("data"), list):
        raise ValueError(f"Unexpected response for {start.isoformat()} to {end.isoformat()}")
    return payload


def main() -> None:
    failures = []
    for folder, (start_text, end_text) in WINDOWS.items():
        directory = RAW / folder
        directory.mkdir(parents=True, exist_ok=True)
        start, stop = parse_date(start_text), parse_date(end_text)
        current = start
        while current < stop:
            end = min(current + timedelta(hours=6), stop)
            filename = f"{current:%Y%m%dT%H%M}_{end:%Y%m%dT%H%M}.json"
            path = directory / filename
            if path.exists():
                current = end
                continue
            for attempt in range(1, 4):
                try:
                    payload = request_interval(current, end)
                    temporary = path.with_suffix(".tmp")
                    temporary.write_text(json.dumps(payload))
                    temporary.replace(path)
                    print(f"{folder} {current.isoformat()} {len(payload['data'])} posts")
                    break
                except (OSError, ValueError, urllib.error.URLError) as exc:
                    if attempt == 3:
                        failures.append((folder, current.isoformat(), end.isoformat(), str(exc)))
                    else:
                        time.sleep(2**attempt)
            current = end

    if failures:
        print("\nIncomplete intervals:")
        for failure in failures:
            print(" | ".join(failure))
        raise SystemExit(1)
    print("\nAll requested intervals are present.")


if __name__ == "__main__":
    main()
