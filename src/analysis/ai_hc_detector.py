"""Higher-Criticism test for the Nov-2024 writing shift (aggregate output only).

Uses the Period-A vocabulary, one post per author/month, equal-sized resamples,
length-standardized document-frequency z scores, Period-B adjacent-block placebos,
and sensitivity analyses that remove explicit style markers.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
import act3_change as A  # noqa: E402
from hc_adjusted import hc_empirical_null, two_sided  # noqa: E402
from hc import hc_stat  # noqa: E402

OUT = os.path.join(A.ROOT, "results", "ai")
STYLE_NAMES = ["em_dash", "en_dash", "double_hyphen", "spaced_hyphen", "curly_apostrophe",
               "curly_quote", "ellipsis_char", "three_dots", "semicolon", "colon",
               "genuinely_style", "paragraph_break"]
AI_WORDS = {"genuinely", "incredibly", "unsettling", "lingering", "delve"}


def author_month_sample(c):
    rng = np.random.default_rng(A.SEED)
    c = c.copy()
    c["_r"] = rng.random(len(c))
    keep = c.author.isna() | ~c.sort_values("_r").duplicated(["author", "month"]).reindex(c.index)
    return c[keep].drop(columns="_r").reset_index(drop=True)


def style_matrix(c):
    raw = (c.title.fillna("") + " " + c.selftext.fillna(""))
    low = c.low
    cols = [raw.str.contains("—"), raw.str.contains("–"), raw.str.contains(r"\w ?-- ?\w"),
            raw.str.contains(r"\w - \w"), raw.str.contains("’"), raw.str.contains("[“”]", regex=True),
            raw.str.contains("…"), raw.str.contains("...", regex=False), raw.str.contains(";", regex=False),
            raw.str.contains(":", regex=False), low.str.contains(r"\bgenuinely\b"),
            raw.str.contains(r"\n\s*\n", regex=True)]
    return sp.csr_matrix(np.column_stack(cols).astype(np.float32))


def strat_z(X, i1, i0, bins):
    """Length-standardized two-proportion z, matching act3_change.zscores."""
    levels = np.unique(bins)
    x1 = np.vstack([np.asarray(X[i1[bins[i1] == b]].sum(0)).ravel() for b in levels])
    x0 = np.vstack([np.asarray(X[i0[bins[i0] == b]].sum(0)).ravel() for b in levels])
    n1 = np.array([(bins[i1] == b).sum() for b in levels], float)
    n0 = np.array([(bins[i0] == b).sum() for b in levels], float)
    ok = (n1 > 0) & (n0 > 0)
    w = (n1 + n0) * ok
    w /= w.sum()
    r1 = np.divide(x1, n1[:, None], out=np.zeros_like(x1), where=n1[:, None] > 0)
    r0 = np.divide(x0, n0[:, None], out=np.zeros_like(x0), where=n0[:, None] > 0)
    pb = np.divide(x1 + x0, (n1 + n0)[:, None], out=np.zeros_like(x1), where=(n1 + n0)[:, None] > 0)
    inv = np.divide(1, n1, out=np.zeros_like(n1), where=n1 > 0) + np.divide(1, n0, out=np.zeros_like(n0), where=n0 > 0)
    diff = (w[:, None] * (r1 - r0)).sum(0)
    var = ((w ** 2 * inv)[:, None] * pb * (1 - pb)).sum(0)
    return np.divide(diff, np.sqrt(var), out=np.zeros_like(diff), where=var > 0)


def scores(z):
    h, _, _ = hc_stat(two_sided(z))
    he, _, null, _ = hc_empirical_null(z)
    return {"hc_plus": float(h), "empirical_null_hc": float(he), "max_abs_z": float(np.max(np.abs(z))),
            "empirical_null_center": float(null[0]), "empirical_null_scale": float(null[1])}


def compare_draws(X, bins, left, right, n_draws=20, seed=A.SEED):
    rng = np.random.default_rng(seed)
    n = min(len(left), len(right))
    zs = []
    for _ in range(n_draws):
        i0 = rng.choice(left, n, replace=False)
        i1 = rng.choice(right, n, replace=False)
        zs.append(strat_z(X, i1, i0, bins))
    Z = np.vstack(zs)
    keys = list(scores(Z[0]))
    return Z, n, {k: float(np.median([scores(z)[k] for z in Z])) for k in keys}


def summarize_variant(c, X, names, bins, mask, seed_offset=0):
    before = np.flatnonzero(mask & (c.month >= "2023-07") & (c.month <= "2024-10"))
    after = np.flatnonzero(mask & (c.month >= "2024-11") & (c.month <= "2026-09"))
    Z, n, event = compare_draws(X, bins, before, after, seed=A.SEED + seed_offset)
    placebo_windows = [("2023-07", "2024-01", "2024-02", "2024-08"),
                       ("2023-08", "2024-02", "2024-03", "2024-09"),
                       ("2023-09", "2024-03", "2024-04", "2024-10")]
    placebos = []
    for j, (a, b, d, e) in enumerate(placebo_windows):
        left = np.flatnonzero(mask & (c.month >= a) & (c.month <= b))
        right = np.flatnonzero(mask & (c.month >= d) & (c.month <= e))
        _, pn, sc = compare_draws(X, bins, left, right, seed=A.SEED + 100 + seed_offset + j)
        placebos.append({"windows": [f"{a}..{b}", f"{d}..{e}"], "equal_n_per_group": int(pn), **sc})
    medz = np.median(Z, axis=0)
    up = np.argsort(-medz)[:30]
    down = np.argsort(medz)[:30]
    top = lambda ii: [{"feature": str(names[j]), "median_z": round(float(medz[j]), 2),
                       "is_style_feature": bool(str(names[j]).startswith("STYLE_")),
                       "is_prespecified_ai_word": bool(str(names[j]) in AI_WORDS)} for j in ii]
    pmax = max(x["empirical_null_hc"] for x in placebos)
    return {"equal_n_per_group": int(n), "n_draws": 20,
            "event_median": {k: round(v, 3) for k, v in event.items()},
            "period_b_adjacent_placebos": placebos,
            "empirical_null_hc_event_over_max_placebo": round(event["empirical_null_hc"] / pmax, 3),
            "top30_up": top(up), "top30_down": top(down)}


def planted_self_test(c, W, vocab, bins):
    """Before/before negative control with ten features given an artificial 100% rise."""
    pool = np.flatnonzero((c.month >= "2023-07") & (c.month <= "2024-10"))
    rng = np.random.default_rng(A.SEED + 9000)
    n = min(20000, len(pool) // 2)
    draw = rng.choice(pool, 2 * n, replace=False)
    i0, i1 = draw[:n], draw[n:]
    prev = np.asarray(W[pool].mean(0)).ravel()
    candidates = np.flatnonzero((prev >= 0.005) & (prev <= 0.10))
    chosen = rng.choice(candidates, min(200, len(candidates)), replace=False)
    Y = W[:, chosen].toarray().astype(np.float32)
    z_null = strat_z(sp.csr_matrix(Y), i1, i0, bins)
    planted = np.argsort(prev[chosen])[:10]
    for j in planted:
        target = int(Y[i0, j].sum())
        zero = i1[Y[i1, j] == 0]
        if len(zero):
            Y[rng.choice(zero, min(target, len(zero)), replace=False), j] = 1
    z_plant = strat_z(sp.csr_matrix(Y), i1, i0, bins)
    null_score, plant_score = scores(z_null), scores(z_plant)
    return {"design": "Random split within Jul 2023–Oct 2024; 10 of 200 eligible words receive an artificial 100% document-frequency rise.",
            "n_per_group": int(n), "n_features": int(len(chosen)), "n_planted": int(len(planted)),
            "null_empirical_hc": round(null_score["empirical_null_hc"], 3),
            "planted_empirical_hc": round(plant_score["empirical_null_hc"], 3),
            "minimum_planted_z": round(float(np.min(z_plant[planted])), 3),
            "passed": bool(plant_score["empirical_null_hc"] > null_score["empirical_null_hc"] and
                           np.min(z_plant[planted]) > 3)}


def main():
    clean = A.load_clean()
    pa = author_month_sample(clean[clean.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")])
    # Match act3_change.build exactly so every section uses the same fixed vocabulary.
    vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                          stop_words=sorted(A.ENGLISH_STOP_WORDS | A.GENERIC),
                          min_df=A.MIN_DF, max_df=A.MAX_DF)
    vec.fit(pa.low)
    vocab = vec.get_feature_names_out()
    pb = author_month_sample(clean[(clean.date >= pd.Timestamp("2023-07-01", tz="UTC")) &
                                    (clean.date < pd.Timestamp("2026-10-01", tz="UTC"))])
    word_vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                               vocabulary={w: i for i, w in enumerate(vocab)})
    W = word_vec.transform(pb.low).tocsr().astype(np.float32)
    S = style_matrix(pb)
    X = sp.hstack([W, S], format="csr")
    names = np.r_[vocab, ["STYLE_" + x for x in STYLE_NAMES]]
    bins = pd.qcut(pb.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
    all_rows = np.ones(len(pb), bool)
    emdash = np.asarray(S[:, 0].todense()).ravel().astype(bool)
    keep_features = np.array([(n not in AI_WORDS) and not str(n).startswith("STYLE_") for n in names])

    out = {
        "design": "Period B only: Jul 2023–Oct 2024 versus Nov 2024–Sep 2026; one post per author/month; equal sample sizes over 20 seeded draws; Period-A fixed vocabulary plus 12 prespecified style features; post-length-standardized z scores.",
        "period_b_posts_after_author_month_sampling": int(len(pb)),
        "period_a_vocabulary_size": int(len(vocab)),
        "n_style_features": int(len(STYLE_NAMES)),
        "full": summarize_variant(pb, X, names, bins, all_rows),
        "drop_style_and_five_ai_words": summarize_variant(pb, X[:, keep_features], names[keep_features], bins, all_rows, 1000),
        "drop_em_dash_posts": summarize_variant(pb, X, names, bins, ~emdash, 2000),
        "planted_shift_self_test": planted_self_test(pb, W, vocab, bins),
        "privacy": "Only feature names and aggregate test statistics are saved; no post text, quotes, usernames, or IDs.",
        "interpretation_guardrail": "The test detects a broad distributional writing shift. It does not classify individual posts or establish that AI caused the shift."
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "ai_hc_detector.json"), "w") as f:
        json.dump(out, f, indent=2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = ["Full", "Remove style +\n5 AI words", "Remove em-dash\nposts"]
    variants = [out["full"], out["drop_style_and_five_ai_words"], out["drop_em_dash_posts"]]
    event = [v["event_median"]["empirical_null_hc"] for v in variants]
    pmax = [max(x["empirical_null_hc"] for x in v["period_b_adjacent_placebos"]) for v in variants]
    x = np.arange(3)
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    ax.bar(x - .18, event, .36, label="Nov 2024 split", color="#6b5ce7")
    ax.bar(x + .18, pmax, .36, label="largest Period-B placebo", color="#b9b6c9")
    ax.set_xticks(x, labels); ax.set_ylabel("Empirical-null HC (median)")
    ax.set_title("A broad writing shift remains after marker removal", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e6e4df"); ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_ai_hc.png"), dpi=200, facecolor="white")
    plt.close(fig)
    print(json.dumps({k: out[k]["event_median"] for k in ["full", "drop_style_and_five_ai_words", "drop_em_dash_posts"]}, indent=2))
    print("wrote", os.path.join(OUT, "ai_hc_detector.json"))


if __name__ == "__main__":
    main()
