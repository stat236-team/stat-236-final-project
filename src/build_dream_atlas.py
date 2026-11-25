#!/usr/bin/env python3
"""Build the aggregate browser data for the Dream Community Atlas.

The output intentionally contains no post text, usernames, or post IDs.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

COMMUNITY_LABELS = {
    0: "Everyday dream stories",
    1: "Water, planes & disasters",
    2: "Lucid & sleep experiences",
    3: "Animals & demons",
    4: "Songs, food & funny dreams",
    5: "Crushes & romance",
    6: "Partners & family conflict",
    7: "Recall, journals & tips",
    8: "Places & maps",
    9: "Deceased grandparents",
    10: "Snakes",
    11: "Teeth",
}


def load_json(relative: str):
    return json.loads((ROOT / relative).read_text())


def load_monthly(relative: str):
    with (ROOT / relative).open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [
        {
            "month": row[""],
            "shares": [round(float(row[f"c{i}"]) * 100, 4) for i in range(12)],
            "entropy": round(float(row["mix_entropy"]), 5),
        }
        for row in rows
    ]


def load_ingrid_bundle():
    """Recover the aggregate visualization bundle embedded by the team report."""
    source = (ROOT / "pilot3" / "summary.html").read_text()
    match = re.search(r"const D=(\{.*?\});\n", source, re.DOTALL)
    if not match:
        raise RuntimeError("Could not find the embedded report data in pilot3/summary.html")
    return json.loads(match.group(1))["comm"]


def main() -> None:
    posts = load_json("pilot3/results/community_posts.json")
    words = load_json("pilot3/results/community_words.json")
    report = load_json("results/report/report_data.json")
    course = load_json("results/course_methods/summary.json")
    ingrid = load_ingrid_bundle()

    changes = {item["community"]: item for item in posts["covid_share_change_pts"]}
    communities = []
    for item in posts["score"]["communities"]:
        cid = item["id"]
        communities.append(
            {
                "id": cid,
                "label": COMMUNITY_LABELS[cid],
                "share": round(item["share"] * 100, 3),
                "words": item["words"],
                "topTheme": item["top_theme"],
                "topThemeShare": round(item["top_theme_share"] * 100, 2),
                "questionShare": round(item["question_share"] * 100, 2),
                "nightmareShare": round(item["nightmare_share"] * 100, 2),
                "withinLift": ingrid["net"]["cmap"]["within"][cid],
                "withinRetention": round(
                    item["share"] * ingrid["net"]["cmap"]["within"][cid] * 100, 2
                ),
                "covidChange": round(changes[cid]["change"], 3),
                "placeboMax": round(changes[cid]["placebo_max_abs"], 3),
                "beyondPlacebos": changes[cid]["beyond_all_placebos"],
            }
        )

    long_run = []
    for key, ratio in report["change_2016_to_2022_adjusted"].items():
        group, label = key.split(":", 1)
        long_run.append(
            {
                "group": group,
                "label": label,
                "ratio": round(ratio, 3),
                "percentChange": round((ratio - 1) * 100, 1),
                "baselineShare": round(report["share_2016_2022"][key] * 100, 2),
            }
        )

    payload = {
        "meta": {
            "posts": posts["network"]["nodes"],
            "edges": posts["network"]["edges"],
            "authors": report["main_window"]["authors"],
            "coverage": "2018–2021 for communities; 2016–2022 for long-run motifs",
        },
        "communities": communities,
        "monthly": load_monthly("pilot3/results/community_monthly.csv"),
        "network": {
            "knn": posts["network"]["knn"],
            "degreeMedian": posts["network"]["degree_median"],
            "degreeMax": posts["network"]["degree_max"],
            "eigengapK": posts["network"]["eigengap_K"],
            "topEigenvalues": posts["network"]["top_eigenvalues"],
            "scoreModularity": round(posts["score"]["modularity"], 3),
            "spectralModularity": round(posts["baseline_spectral"]["modularity"], 3),
            "scoreVsSpectralAri": round(posts["baseline_spectral"]["ari_vs_score"], 3),
        },
        "ingridNetwork": {
            "post": ingrid["net"]["post"],
            "words": ingrid["net"]["words"],
            "wordNames": ingrid["wnames"],
            "purityHistogram": ingrid["net"]["purity_hist"],
            "purityExamples": ingrid["net"]["purity_examples"],
            "communityLinks": ingrid["net"]["cmap"]["edges"],
            "wordSameCommunityShare": ingrid["net"]["words"]["same_comm_link_share"],
        },
        "mixture": {
            "meanPurity": round(posts["mixed"]["mean_purity"] * 100, 1),
            "underHalf": round(posts["mixed"]["share_mixed_under_0_5"] * 100, 1),
            "overEighty": round(posts["mixed"]["share_pure_over_0_8"] * 100, 1),
            "hardAgreement": round(posts["mixed"]["agrees_with_hard_label"] * 100, 1),
            "themeEntropyCorrelation": round(posts["mixed"]["theme_ent_corr"], 3),
            "matches": posts["mixed"]["matched_theme_corr"],
        },
        "methodAgreement": {
            "postVsThemeAri": round(posts["vs_themes"]["ari"], 3),
            "postVsThemeNmi": round(posts["vs_themes"]["nmi"], 3),
            "wordVsThemeAri": round(words["ari_vs_topic_score"], 3),
            "wordVsThemeNmi": round(words["nmi_vs_topic_score"], 3),
            "wordModularity": round(words["modularity"], 3),
            "wordNodes": words["V"],
            "wordEdges": words["edges"],
        },
        "covid": {
            "hard": posts["covid_test_hard"],
            "mixed": posts["covid_test_mixed"],
            "entropy": posts["covid_entropy_change"],
        },
        "motifPairs": [
            {"source": a, "target": b, "lift": lift}
            for a, b, lift in report["motif_pairs"]
        ],
        "longRun": long_run,
        "seasonalityMax": round(max(report["seasonality_peak_ratio"].values()), 3),
        "courseMethods": {
            "topicDocs": course["docs"],
            "topicK": course["K"],
            "topicScoreVsLda": course["method_agreement_cosine"]["Topic-SCORE vs LDA"],
        },
    }

    output = ROOT / "site" / "data.js"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("window.DREAM_ATLAS = " + json.dumps(payload, separators=(",", ":")) + ";\n")
    print(f"Wrote {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
