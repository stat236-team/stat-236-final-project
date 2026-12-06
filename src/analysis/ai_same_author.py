"""Paired-author check for the post-2023 em-dash shift (aggregate output only)."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
import act3_change as A  # noqa: E402

OUT = os.path.join(A.ROOT, "results", "ai")


def main():
    c = A.load_clean().copy()
    c = c[(c.date >= pd.Timestamp("2023-07-01", tz="UTC")) &
          (c.date < pd.Timestamp("2026-10-01", tz="UTC")) & c.author.notna()].copy()
    c["period"] = np.where(c.date < pd.Timestamp("2024-11-01", tz="UTC"), "before", "after")
    raw = c.title.fillna("") + " " + c.selftext.fillna("")
    c["em_dash"] = raw.str.contains("—").astype(float)

    g = c.groupby(["author", "period"]).em_dash.agg(["mean", "size"]).unstack("period")
    g = g.dropna(subset=[("mean", "before"), ("mean", "after")])
    d = (g[("mean", "after")] - g[("mean", "before")]).to_numpy()
    rng = np.random.default_rng(A.SEED)
    boot = np.empty(2000)
    for i in range(len(boot)):
        boot[i] = rng.choice(d, len(d), replace=True).mean()

    out = {
        "design": "Authors with at least one clean r/Dreams post in both Jul 2023–Oct 2024 and Nov 2024–Sep 2026; paired change in each author's share of posts containing an em dash.",
        "n_paired_authors": int(len(g)),
        "posts_before": int(g[("size", "before")].sum()),
        "posts_after": int(g[("size", "after")].sum()),
        "mean_author_change_percentage_points": round(float(100 * d.mean()), 3),
        "paired_bootstrap_95_ci_percentage_points": [round(float(x), 3) for x in 100 * np.quantile(boot, [0.025, 0.975])],
        "share_authors_zero_before_positive_after": round(float(((g[("mean", "before")] == 0) & (g[("mean", "after")] > 0)).mean()), 4),
        "underpowered_n_below_500": bool(len(g) < 500),
        "privacy": "Aggregate statistics only; no usernames or post identifiers are saved.",
        "limitation": "This conditions on returning authors and does not identify AI use; it tests whether author turnover alone explains the punctuation shift."
    }
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "ai_same_author.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    print("wrote", path)


if __name__ == "__main__":
    main()
