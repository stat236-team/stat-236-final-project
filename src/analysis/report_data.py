"""Aggregates for the findings page (no post text, no authors, no IDs).

    python report_data.py

Writes results/data/report_data.json. Main window 2016-2022; later years are reported
separately because the archive stopped recording removals in July 2023.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
from check_data import DREAM_FLAIRS, NARRATIVE, NOT_DREAM_FLAIRS, QUESTION, load  # noqa: E402
from course_methods_check import GENERIC, fit_lda, tokens  # noqa: E402
from explore import MOTIFS, PEOPLE, TONE, flags, load_clean  # noqa: E402
from topic_methods import describe, nmf_anchor  # noqa: E402
from topicscore import estimate_W, match_topics, topic_score  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "results", "data")
SLANG = r"\b(?:idk|lmao|lol|irl|tho|cuz|wanna|kinda|yall|ppl|pov|bruh|ngl)\b"
THERAPY = r"\b(?:trauma\w*|toxic|ptsd|anxiety)\b"
K_GRID = [6, 8, 10, 12, 15]


def r(x, d=4):
    return round(float(x), d)


def length_adjusted(F, group, n_words):
    """Share of posts per group, reweighted to the pooled distribution of post length (10 bins)."""
    F = F.astype(float).copy()
    F["_g"] = np.asarray(group)
    F["_b"] = pd.qcut(n_words, 10, labels=False).to_numpy()
    w = F._b.value_counts(normalize=True).sort_index()
    cell = F.groupby(["_g", "_b"]).mean()
    return pd.DataFrame({g: cell.loc[g].mul(w, axis=0).sum() for g in sorted(F._g.unique())}).T


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    rep = {}

    # --- volume, removals, flair vs text, by month and year (all posts) ---
    raw = load()
    raw["year"] = raw.month.str[:4]
    st = raw.selftext.str.strip()
    pre = raw[raw.date < "2023-01-01"]
    rep["deleted_breakdown_2016_2022"] = {"removed_or_deleted": int(pre.removed.sum()),
                                          "deleted_by_author": int((pre.removed & st[pre.index].eq("[deleted]")).sum()),
                                          "removed_by_moderators": int((pre.removed & st[pre.index].eq("[removed]")).sum()),
                                          "with_text_left": int((pre.removed & ~st[pre.index].isin(["[deleted]", "[removed]", ""])).sum())}
    m = raw.groupby("month").agg(posts=("id", "size"), removed=("removed", "mean"), clean=("clean", "sum"))
    rep["monthly"] = {"month": m.index.tolist(), "posts": m.posts.tolist(), "clean": m.clean.astype(int).tolist(),
                      "removed_share": m.removed.round(4).tolist()}
    del raw, pre

    c = load_clean()
    year = c.month.str[:4]
    fl = c.flair.fillna("")
    c["dream_flair"] = fl.str.contains(DREAM_FLAIRS, case=False) & ~fl.str.contains(NOT_DREAM_FLAIRS, case=False)
    c["no_flair"] = fl.eq("")
    c["narrative"] = c.low.str.contains(NARRATIVE)
    c["question"] = c.low.str.contains(QUESTION)
    y = c.groupby(year).agg(clean=("id", "size"), dream_text=("narrative", "sum"), question_text=("question", "sum"),
                            dream_flair=("dream_flair", "sum"), no_flair=("no_flair", "mean"),
                            authors=("author", "nunique"), median_words=("n_words", "median"))
    rep["yearly"] = {k: [r(v, 4) if isinstance(v, float) else int(v) for v in y[k]] for k in y}
    rep["yearly"]["year"] = y.index.tolist()
    main_win = c.date < "2023-01-01"
    cm = c[main_win]
    rep["main_window"] = {"clean_posts": int(len(cm)), "authors": int(cm.author.nunique()),
                          "dream_text": int(cm.narrative.sum()), "dream_flair": int(cm.dream_flair.sum()),
                          "one_post_authors": r((cm.author.value_counts() == 1).mean(), 3)}
    print(f"volume done {time.time() - t0:.0f}s")

    # --- motifs, people, tone (2016-2022), length-adjusted trends, co-occurrence ---
    pats = {**{f"motif:{k}": v for k, v in MOTIFS.items()}, **{f"person:{k}": v for k, v in PEOPLE.items()},
            **{f"tone:{k}": v for k, v in TONE.items()}, "style:internet slang": SLANG, "style:therapy words": THERAPY}
    F = flags(c, pats)
    Fm = F[main_win]
    rep["share_2016_2022"] = Fm.mean().round(4).to_dict()
    # group = calendar year up to 2022, then halves around the July 2023 archive change
    grp = np.where(c.date < "2023-07-01", year, year + "*")
    grp = pd.Series(grp, index=c.index).replace({"2023": "2023 H1", "2023*": "2023 H2"})
    adj = length_adjusted(F, grp, c.n_words)
    rep["length_adjusted"] = {"groups": adj.index.tolist(), **{k: adj[k].round(4).tolist() for k in adj}}
    a16, a22 = adj.loc["2016"], adj.loc["2022"]
    rep["change_2016_to_2022_adjusted"] = (a22 / a16).round(3).to_dict()
    X = Fm[[k for k in Fm if k.startswith("motif:")]].to_numpy(float)
    p = X.mean(0)
    lift = (X.T @ X / len(X)) / np.outer(p, p)
    names = [k[6:] for k in Fm if k.startswith("motif:")]
    pairs = sorted(((lift[i, j], names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))
                    if X[:, i].sum() >= 300 and X[:, j].sum() >= 300), reverse=True)
    rep["motif_pairs"] = [[a, b, r(v, 2)] for v, a, b in pairs[:14]]
    rep["motifs_per_post"] = Fm[[k for k in Fm if k.startswith("motif:")]].sum(1).clip(upper=5).value_counts(normalize=True).sort_index().round(4).to_dict()
    hours = cm.date.dt.hour.value_counts(normalize=True).sort_index()
    rep["posts_by_hour_utc"] = hours.round(4).tolist()
    by_month = Fm.groupby(cm.date.dt.month).mean()
    rep["seasonality_peak_ratio"] = (by_month.max() / by_month.mean()).round(3).to_dict()
    print(f"motifs done {time.time() - t0:.0f}s")

    # --- topic models on 2016-2022 ---
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC), min_df=100, max_df=0.3, max_features=3000)
    Xd = vec.fit_transform(cm.low)
    vocab = vec.get_feature_names_out()
    D = sp.csc_matrix(Xd.T, dtype=float)
    keep = np.asarray(D.sum(0)).ravel() >= 10
    D, years_d, auth = D[:, keep], year[main_win].to_numpy()[keep], cm.author.to_numpy()[keep]
    half = pd.Series(auth).fillna("0").map(lambda a: int(a[:8], 16) % 2).to_numpy()
    halves = [np.where(half == 0)[0], np.where(half == 1)[0]]
    full = topic_score(D, 20, n_clusters=200, return_all=True)
    rep["topic_docs"] = int(D.shape[1])
    rep["scree"] = [r(s, 2) for s in np.asarray(full["sing"])[:20]]

    def fit(method, Dm, K, seed=0):
        if method == "Topic-SCORE":
            return topic_score(Dm, K, n_clusters=10 * K, seed=seed)
        if method == "NMF anchor words":
            return nmf_anchor(Dm, K)
        sub = np.random.default_rng(seed).choice(Dm.shape[1], min(40000, Dm.shape[1]), replace=False)
        return fit_lda(Dm[:, sub], K, seed)[0]

    sweep = {}
    for method in ["Topic-SCORE", "NMF anchor words", "LDA"]:
        sweep[method] = {}
        for K in K_GRID:
            A0, A1 = fit(method, D[:, halves[0]], K), fit(method, D[:, halves[1]], K)
            _, sims = match_topics(A0, A1)
            sweep[method][K] = {"mean": r(sims.mean(), 3), "stable_share": r((sims >= 0.8).mean(), 3),
                                "stable_count": int((sims >= 0.8).sum())}
            print(f"  sweep {method} K={K}: mean {sims.mean():.2f}, stable {int((sims >= 0.8).sum())}/{K} ({time.time() - t0:.0f}s)")
    rep["k_sweep"] = sweep

    # K with the most topics that reappear (cosine >= 0.8) in both halves, summed over methods
    K = max(K_GRID, key=lambda k: (sum(sweep[mth][k]["stable_count"] for mth in sweep), -k))
    rep["topic_K"] = K
    topics = {}
    full_fits = {mth: fit(mth, D, K) for mth in ["Topic-SCORE", "NMF anchor words", "LDA"]}
    for method, A in full_fits.items():
        # per-topic stability: best match of each full-data topic in each half fit
        stab = []
        for h in halves:
            Ah = fit(method, D[:, h], K)
            S = (A / np.linalg.norm(A, axis=0)).T @ (Ah / np.linalg.norm(Ah, axis=0))
            stab.append(S.max(1))
        stab = np.minimum(*stab)
        others = [o for o in full_fits if o != method]
        agree = np.max([((A / np.linalg.norm(A, axis=0)).T @ (full_fits[o] / np.linalg.norm(full_fits[o], axis=0))).max(1)
                        for o in others], axis=0)
        topics[method] = [{"words": w, "stability": r(s, 2), "agrees_with_other_method": r(g, 2)}
                          for w, s, g in zip(describe(A, vocab, n=8), stab, agree)]
    W = estimate_W(D, full_fits["Topic-SCORE"])
    prev = pd.DataFrame(W.T).groupby(years_d).mean()
    for k, t in enumerate(topics["Topic-SCORE"]):
        t["prevalence_by_year"] = prev[k].round(4).tolist()
    rep["topics"] = topics
    rep["topic_years"] = prev.index.tolist()
    print(f"topics done {time.time() - t0:.0f}s")

    # copy HC results computed by course_methods_check.py
    cmc = json.load(open(os.path.join(ROOT, "results", "course_methods", "summary.json")))
    rep["hc"] = cmc["hc_by_year_pair"]
    rep["words_up_2016_2022"] = cmc["words_up_2016_to_2022"]
    rep["words_down_2016_2022"] = cmc["words_down_2016_to_2022"]
    json.dump(rep, open(os.path.join(OUT, "report_data.json"), "w"), indent=1, default=str)
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
