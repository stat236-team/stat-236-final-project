"""Do the course methods work on r/Dreams 2016-2022? (aggregates only)

    python course_methods_check.py

1. Topic models (Lec 13-14): scree plot for K; Topic-SCORE, NMF anchor words and LDA at
   the same K. Useful if topics are interpretable, stable when the authors are split in
   two halves, and roughly agree across methods.
2. Topic prevalence by year: does the darker / more-family shift from explore.py show up
   in data-driven topics?
3. Higher Criticism (Lec 2-4): word-level change between years. Useful if year-to-year
   drift is small enough that the null is calibrated; the empirical-null width sigma0
   says how far the z-scores are from N(0, 1).
Writes results/course_methods/summary.json and topic tables.
"""
import json
import os
import re
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
from explore import load_clean  # noqa: E402
from hc import hc_stat, two_prop_z  # noqa: E402
from hc_adjusted import empirical_null, hc_empirical_null  # noqa: E402
from topic_methods import describe, nmf_anchor  # noqa: E402
from topicscore import estimate_W, match_topics, topic_score  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "results", "course_methods")
K = 12
SEED = 0
GENERIC = {"dream", "dreams", "dreamt", "dreamed", "dreaming", "like", "just", "know", "really", "got", "get", "went",
           "going", "said", "told", "thing", "things", "im", "dont", "didnt", "remember", "woke", "felt", "feel",
           "think", "time", "one", "also", "could", "would", "back", "way", "saw", "see", "something", "someone",
           "around", "started", "even", "us", "ive", "wasnt", "couldnt", "wanted", "want", "say", "looked", "look",
           "came", "come", "make", "made", "knew", "tell", "trying", "tried", "kind", "lot", "bit", "actually",
           "pretty", "point", "maybe", "right", "thought", "seemed", "goes", "says", "happened", "decided"}


def tokens(text):
    return re.findall(r"[a-z]{3,}", text.replace("'", ""))


def fit_lda(D, K, seed):
    lda = LatentDirichletAllocation(K, learning_method="online", batch_size=4096, max_iter=10,
                                    random_state=seed, n_jobs=-1)
    lda.fit(D.T)
    A = lda.components_.T
    return A / A.sum(0), lda


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    df = load_clean()
    df = df[df.date < "2023-01-01"].reset_index(drop=True)
    year = df.month.str[:4].to_numpy()
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC), min_df=100, max_df=0.3, max_features=3000)
    X = vec.fit_transform(df.low)                       # n x p
    vocab = vec.get_feature_names_out()
    D = sp.csc_matrix(X.T, dtype=float)                 # p x n, as in topicscore.py
    keep = np.asarray(D.sum(0)).ravel() >= 10           # documents with enough vocabulary words
    D, year, authors = D[:, keep], year[keep], df.author.to_numpy()[keep]
    summary = {"docs": int(D.shape[1]), "vocab": int(D.shape[0]), "K": K}
    print(f"docs {D.shape[1]}, vocab {D.shape[0]}  ({time.time() - t0:.0f}s)")

    # 1. scree: singular values of the Topic-SCORE normalized matrix
    full = topic_score(D, 20, n_clusters=200, seed=SEED, return_all=True)
    s = np.asarray(full["sing"])[:20]
    summary["scree_singular_values"] = np.round(s, 2).tolist()
    summary["scree_ratios_s_k_over_s_k+1"] = np.round(s[:-1] / s[1:], 3).tolist()

    # topics from each method on all documents
    fits = {}
    fits["Topic-SCORE"] = topic_score(D, K, n_clusters=10 * K, seed=SEED)
    fits["NMF anchor words"] = nmf_anchor(D, K)
    sample = np.random.default_rng(SEED).choice(D.shape[1], min(60000, D.shape[1]), replace=False)
    fits["LDA"], lda = fit_lda(D[:, sample], K, SEED)
    print(f"fits done ({time.time() - t0:.0f}s)")
    summary["topics"] = {name: [" ".join(w) for w in describe(A, vocab, n=10)] for name, A in fits.items()}

    # agreement between methods (matched cosine of topic-word columns)
    names = list(fits)
    summary["method_agreement_cosine"] = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            _, sims = match_topics(fits[names[i]], fits[names[j]])
            summary["method_agreement_cosine"][f"{names[i]} vs {names[j]}"] = np.round(np.sort(sims), 2).tolist()

    # stability: fit on two disjoint halves of the authors, match topics
    # authors are already salted hex hashes; posts with no author go to half 0
    u = pd.Series(authors).fillna("0").map(lambda a: int(a[:8], 16) % 2).to_numpy()
    halves = [np.where(u == 0)[0], np.where(u == 1)[0]]
    summary["split_half_stability_cosine"] = {}
    for name in names:
        Ah = []
        for h in halves:
            Dh = D[:, h]
            if name == "Topic-SCORE":
                Ah.append(topic_score(Dh, K, n_clusters=10 * K, seed=SEED))
            elif name == "NMF anchor words":
                Ah.append(nmf_anchor(Dh, K))
            else:
                sub = np.random.default_rng(SEED).choice(len(h), min(40000, len(h)), replace=False)
                Ah.append(fit_lda(Dh[:, sub], K, SEED)[0])
        _, sims = match_topics(Ah[0], Ah[1])
        summary["split_half_stability_cosine"][name] = np.round(np.sort(sims), 2).tolist()
        print(f"stability {name}: min {sims.min():.2f} mean {sims.mean():.2f} ({time.time() - t0:.0f}s)")

    # 2. topic prevalence by year (Topic-SCORE weights by least squares; LDA posterior)
    prevalence = {}
    W_ts = estimate_W(D, fits["Topic-SCORE"])          # K x n
    prevalence["Topic-SCORE"] = pd.DataFrame(W_ts.T).groupby(year).mean()
    prevalence["LDA"] = pd.DataFrame(lda.transform(D.T)).groupby(year).mean()
    for name, P in prevalence.items():
        P.columns = [", ".join(w[:4]) for w in describe(fits[name], vocab, n=4)]
        P.round(4).to_csv(os.path.join(OUT, f"topic_prevalence_{name.replace(' ', '_')}.csv"))
        ratio = (P.loc["2022"] / P.loc["2016"]).sort_values()
        summary[f"prevalence_2022_over_2016_{name}"] = ratio.round(2).to_dict()

    # 3. HC on word presence, consecutive years and 2016 vs 2022
    B = (D > 0).astype(float).tocsr()
    counts = {y: (np.asarray(B[:, year == y].sum(1)).ravel(), int((year == y).sum())) for y in sorted(set(year))}
    rare = np.asarray(B.sum(1)).ravel() < 50
    hc_rows = {}
    years = sorted(counts)
    pairs = [(a, b) for a, b in zip(years, years[1:])] + [(years[0], years[-1])]
    for a, b in pairs:
        (x1, n1), (x0, n0) = counts[b], counts[a]
        z, p = two_prop_z(x1, n1, x0, n0)
        z, p = z[~rare], p[~rare]
        delta, sigma = empirical_null(z)
        hc_rows[f"{a} vs {b}"] = {"plain_HC": round(float(hc_stat(p)[0]), 1),
                                  "share_|z|>3": round(float((np.abs(z) > 3).mean()), 3),
                                  "empirical_null_delta_sigma": [round(delta, 2), round(sigma, 2)],
                                  "empirical_null_HC": round(float(hc_empirical_null(z)[0]), 1)}
        if a == years[0] and b == years[-1]:
            order = np.argsort(z)
            v = vocab[~rare]
            summary["words_down_2016_to_2022"] = v[order[:20]].tolist()
            summary["words_up_2016_to_2022"] = v[order[::-1][:20]].tolist()
    summary["hc_by_year_pair"] = hc_rows
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summary, indent=1, default=str))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
