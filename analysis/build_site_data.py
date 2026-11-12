#!/usr/bin/env python3
"""Build a browser-ready aggregate data bundle for the interactive prototype."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
SITE = ROOT / "site"


def monthly_topics() -> list[dict]:
    frame = pd.read_csv(RAW / "topic_top50_temporal_evolution.csv")
    rows = []
    for topic_no, short_label in [(46, "Nuke · war · fires · missile"), (49, "Soldiers · Hitler · Russia · world war")]:
        row = frame[frame["Topic Name"].str.startswith(f"{topic_no}  ")].iloc[0]
        values = []
        for month, value in row.items():
            if month == "Topic Name":
                continue
            parsed = pd.to_datetime(month.replace("Sept.", "Sep.").replace("March", "Mar."), format="mixed")
            values.append({"date": parsed.strftime("%Y-%m"), "value": float(value)})
        rows.append({"topic": topic_no, "label": short_label, "values": values})
    return rows


def main() -> None:
    summary = json.loads((PROCESSED / "dream_week_analysis.json").read_text())
    bundle = {
        "title": "Dreams at the edge of an event",
        "selectedWeek": summary["selected_week"],
        "counts": summary["counts"],
        "themes": summary["theme_rows"],
        "eventTerms": summary["event_term_rows"],
        "topics": summary["topic_rows"],
        "monthlyPublishedTopics": monthly_topics(),
        "metrics": {
            "auc": summary["classifier_auc_selected_vs_prior"],
            "nmfStability": summary["nmf_stability"]["mean_matched_topic_cosine"],
            "selectedDocuments": next(x["documents"] for x in summary["counts"] if x["week"] == "Selected week"),
            "selectedAuthors": next(x["unique_authors"] for x in summary["counts"] if x["week"] == "Selected week"),
        },
        "sources": {
            "paper": "https://link.springer.com/article/10.1140/epjds/s13688-025-00554-w",
            "figshare": "https://figshare.com/articles/dataset/Data_Dream_Content_Discovery_from_Social_Media_with_an_Unsupervised_Mixed-Method_Approach/23618064/3",
            "archiveDocs": "https://github.com/ArthurHeitmann/arctic_shift/blob/master/api/README.md",
        },
        "notes": {
            "monthly": "Published values are within-topic z-scores of sentence-share importance, smoothed with a centered five-month window.",
            "privacy": "Only aggregate counts are displayed. Post text, usernames, and IDs are excluded.",
        },
    }
    SITE.mkdir(parents=True, exist_ok=True)
    payload = "window.DREAM_DATA = " + json.dumps(bundle, separators=(",", ":")) + ";\n"
    (SITE / "data.js").write_text(payload)


if __name__ == "__main__":
    main()
