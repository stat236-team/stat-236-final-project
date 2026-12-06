"""Rolling-cutoff falsification for the Nov-2024 writing shift (aggregate output only).

The headline Period-B comparison splits at November 2024, a month chosen partly because
the em-dash share first doubled its pre-ChatGPT maximum then. This script asks whether
that cutoff is special: it slides a cutoff over every eligible month of Period B, compares
the W months before it with the W months after it (equal-length adjacent blocks, the same
block length as the detector's placebos), and reports the rank of November 2024.

Same corpus, vocabulary, author/month sampling, length standardization and statistics as
src/analysis/ai_hc_detector.py. The first three cutoffs (Feb-Apr 2024) reproduce that script's
adjacent Period-B placebo windows.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
import act3_change as A  # noqa: E402
import ai_hc_detector as D  # noqa: E402

OUT = os.path.join(A.ROOT, "results", "ai")
W = 7            # months per block (matches the detector's adjacent placebos)
N_DRAWS = 10     # seeded equal-n resamples per cutoff
FIRST, LAST = "2023-07", "2026-09"
TARGET = "2024-11"


def build():
    clean = A.load_clean()
    pa = D.author_month_sample(clean[clean.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")])
    vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                          stop_words=sorted(A.ENGLISH_STOP_WORDS | A.GENERIC),
                          min_df=A.MIN_DF, max_df=A.MAX_DF)
    vec.fit(pa.low)
    vocab = vec.get_feature_names_out()
    pb = D.author_month_sample(clean[(clean.date >= pd.Timestamp("2023-07-01", tz="UTC")) &
                                     (clean.date < pd.Timestamp("2026-10-01", tz="UTC"))])
    word_vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                               vocabulary={w: i for i, w in enumerate(vocab)})
    Wm = word_vec.transform(pb.low).tocsr().astype(np.float32)
    S = D.style_matrix(pb)
    X = sp.hstack([Wm, S], format="csr")
    names = np.r_[vocab, ["STYLE_" + x for x in D.STYLE_NAMES]]
    bins = pd.qcut(pb.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
    emdash = np.asarray(S[:, 0].todense()).ravel().astype(bool)
    return pb, X, names, bins, emdash, len(vocab)


def cutoffs():
    out = []
    m = A.add_months(FIRST, W)
    while A.add_months(m, W - 1) <= LAST:
        out.append(m)
        m = A.add_months(m, 1)
    return out


def rank_of(target, rows, key):
    vals = sorted(((r[key], r["cutoff"]) for r in rows), reverse=True)
    return 1 + [c for _, c in vals].index(target)


def main():
    t0 = time.time()
    pb, X, names, bins, emdash, n_vocab = build()
    keep = np.array([(n not in D.AI_WORDS) and not str(n).startswith("STYLE_") for n in names])
    allrows = np.ones(len(pb), bool)
    variants = {
        "full": (X, allrows),
        "drop_style_and_five_ai_words": (X[:, keep], allrows),
        "drop_em_dash_posts": (X, ~emdash),
    }
    cuts = cutoffs()
    print(f"built in {time.time() - t0:.0f}s; {len(cuts)} cutoffs {cuts[0]}..{cuts[-1]}", flush=True)

    out = {
        "design": (f"Period B ({FIRST}..{LAST}), one post per author/month. For each cutoff month c, "
                   f"the {W} months before c vs. the {W} months from c onward; both blocks subsampled "
                   f"to equal n, {N_DRAWS} seeded draws, median statistic reported. Same vocabulary, "
                   "style features, length standardization and statistics as ai_hc_detector.py."),
        "block_months": W, "n_draws": N_DRAWS, "target_cutoff": TARGET,
        "period_a_vocabulary_size": int(n_vocab), "n_cutoffs": len(cuts),
        "variants": {},
        "privacy": "Only aggregate test statistics are saved; no post text, quotes, usernames, or IDs.",
        "interpretation_guardrail": ("A peak near the target says the writing distribution changed fastest "
                                     "there; it does not identify AI use or classify posts."),
    }
    for vname, (Xv, mask) in variants.items():
        rows = []
        for j, c in enumerate(cuts):
            a, b = A.add_months(c, -W), A.add_months(c, -1)
            d, e = c, A.add_months(c, W - 1)
            left = np.flatnonzero(mask & (pb.month >= a) & (pb.month <= b))
            right = np.flatnonzero(mask & (pb.month >= d) & (pb.month <= e))
            _, n, sc = D.compare_draws(Xv, bins, left, right, n_draws=N_DRAWS, seed=A.SEED + 5000 + j)
            rows.append({"cutoff": c, "windows": [f"{a}..{b}", f"{d}..{e}"], "equal_n_per_group": int(n),
                         **{k: round(v, 3) for k, v in sc.items()}})
            print(f"{vname} {c} n={n} enHC={sc['empirical_null_hc']:.1f} HC+={sc['hc_plus']:.1f} "
                  f"max|z|={sc['max_abs_z']:.1f} ({time.time() - t0:.0f}s)", flush=True)
        # Headline windows (Jul 2023-Oct 2024 vs Nov 2024-Sep 2026) shrunk to the smallest
        # placebo block size, so the event and its placebos are compared at equal n.
        hb = np.flatnonzero(mask & (pb.month >= FIRST) & (pb.month <= "2024-10"))
        ha = np.flatnonzero(mask & (pb.month >= TARGET) & (pb.month <= LAST))
        n_small = min(r["equal_n_per_group"] for r in rows[:3])
        rng = np.random.default_rng(A.SEED + 7000)
        hs = [D.scores(D.strat_z(Xv, rng.choice(ha, n_small, replace=False),
                                 rng.choice(hb, n_small, replace=False), bins)) for _ in range(N_DRAWS)]
        headline_small = {k: round(float(np.median([h[k] for h in hs])), 3) for k in hs[0]}
        pre = [r for r in rows if r["cutoff"] < TARGET]
        tgt = next(r for r in rows if r["cutoff"] == TARGET)
        best = max(rows, key=lambda r: r["empirical_null_hc"])
        out["variants"][vname] = {
            "rows": rows,
            "target": tgt,
            "headline_windows_at_smallest_placebo_n": {"equal_n_per_group": int(n_small), **headline_small},
            "rank_of_target_empirical_null_hc": rank_of(TARGET, rows, "empirical_null_hc"),
            "rank_of_target_hc_plus": rank_of(TARGET, rows, "hc_plus"),
            "rank_of_target_max_abs_z": rank_of(TARGET, rows, "max_abs_z"),
            "argmax_cutoff_empirical_null_hc": best["cutoff"],
            "max_empirical_null_hc": best["empirical_null_hc"],
            "max_pre_target_empirical_null_hc": max(r["empirical_null_hc"] for r in pre),
            "median_all_cutoffs_empirical_null_hc": round(float(np.median([r["empirical_null_hc"] for r in rows])), 3),
        }
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "ai_rolling_cutoff.json"), "w") as f:
            json.dump(out, f, indent=2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = {"full": "All features", "drop_style_and_five_ai_words": "Without style + 5 AI words",
              "drop_em_dash_posts": "Without em-dash posts"}
    colors = {"full": "#6b5ce7", "drop_style_and_five_ai_words": "#2a9d8f", "drop_em_dash_posts": "#e76f51"}
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    x = np.arange(len(cuts))
    for v, res in out["variants"].items():
        ax.plot(x, [r["empirical_null_hc"] for r in res["rows"]], marker="o", ms=3, lw=1.4,
                color=colors[v], label=labels[v])
    ax.axvline(cuts.index(TARGET), color="#555", ls="--", lw=1)
    ax.text(cuts.index(TARGET) + 0.3, ax.get_ylim()[1] * 0.92, "Nov 2024", fontsize=8, color="#555")
    step = 3
    ax.set_xticks(x[::step], [cuts[i] for i in range(0, len(cuts), step)], rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("Empirical-null HC (median)")
    ax.set_xlabel(f"Cutoff month ({W} months before vs. {W} months after)")
    ax.legend(frameon=False, fontsize=7.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e6e4df"); ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_ai_rolling_cutoff.png"), dpi=200, facecolor="white")
    plt.close(fig)
    print(json.dumps({v: {k: r[k] for k in r if k not in ("rows",)} for v, r in out["variants"].items()}, indent=1))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
