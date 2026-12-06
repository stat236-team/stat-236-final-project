"""Bootstrap intervals for the 2018 -> 2022 length-adjusted changes (aggregates only).

    python src/analysis/sensitivity_bootstrap.py

Uses the same 14 features, clean posts and length adjustment as robustness_samples.py (all clean
posts, Table B.11 "adjusted" column). Posts are resampled with replacement within each year; the
ten post-length bins are fixed at their full-sample cut points, and the pooled bin weights are
recomputed in each replicate. Reports the point estimate, the 2.5% and 97.5% percentiles of the
relative change, and whether the interval excludes zero.
Writes results/data/sensitivity_bootstrap.json.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
from explore import flags, load_clean  # noqa: E402
from report_data import length_adjusted  # noqa: E402
from robustness_samples import ITEMS  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
B = 1000
SEED = 236


def adjusted_change(F, year, bins):
    """Relative change 2018 -> 2022 in length-adjusted shares; F is posts x features (0/1)."""
    w = np.bincount(bins, minlength=10) / len(bins)
    out = []
    for y in ("2018", "2022"):
        m = year == y
        cnt = np.bincount(bins[m], minlength=10)
        sums = np.vstack([np.bincount(bins[m], weights=F[m, j], minlength=10) for j in range(F.shape[1])])
        out.append((sums / np.maximum(cnt, 1)) @ w)
    return out[1] / out[0] - 1


def main():
    c = load_clean()
    c = c[c.month.str[:4].isin(["2018", "2022"])].reset_index(drop=True)
    year = c.month.str[:4].to_numpy()
    F = flags(c, ITEMS).to_numpy().astype(float)
    bins = pd.qcut(c.n_words, 10, labels=False).to_numpy()

    point = adjusted_change(F, year, bins)
    check = length_adjusted(pd.DataFrame(F, columns=list(ITEMS)), year, c.n_words)
    check = (check.loc["2022"] / check.loc["2018"] - 1).to_numpy()
    assert np.allclose(point, check), "bootstrap point estimate differs from report_data.length_adjusted"

    rng = np.random.default_rng(SEED)
    idx = {y: np.flatnonzero(year == y) for y in ("2018", "2022")}
    reps = np.empty((B, F.shape[1]))
    for b in range(B):
        s = np.concatenate([rng.choice(idx[y], size=len(idx[y]), replace=True) for y in ("2018", "2022")])
        reps[b] = adjusted_change(F[s], year[s], bins[s])
    lo, hi = np.percentile(reps, [2.5, 97.5], axis=0)

    out = {"design": "all clean posts, 2018 vs 2022, length-adjusted relative change; posts resampled within year",
           "replicates": B, "seed": SEED,
           "posts_2018": int(len(idx["2018"])), "posts_2022": int(len(idx["2022"])),
           "features": {k: {"change": round(float(p), 3), "ci95": [round(float(a), 3), round(float(z), 3)],
                            "excludes_zero": bool(a > 0 or z < 0)}
                        for k, p, a, z in zip(ITEMS, point, lo, hi)}}
    out["n_excluding_zero"] = int(sum(v["excludes_zero"] for v in out["features"].values()))
    os.makedirs(os.path.join(ROOT, "results", "data"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "results", "data", "sensitivity_bootstrap.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
