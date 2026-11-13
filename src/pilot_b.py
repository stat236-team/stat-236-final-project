"""Pilot B: r/Dreams 2018-2021. HC test for COVID-period shifts + LDA vs Topic-SCORE.

Outputs only aggregate statistics and word lists (no post text, no authors).
"""
import glob
import gzip
import json
import os
import re
import sys
import time
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

from hc import hc_stat, two_prop_z
from topicscore import topic_score, estimate_W, match_topics

warnings.filterwarnings("ignore", category=RuntimeWarning)
ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "dreams", "raw")
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "results")
rng = np.random.default_rng(236)
STAGE = sys.argv[1] if len(sys.argv) > 1 else "all"
_tag = "_flair" if os.environ.get("FLAIR_FILTER") else ""
res_path = os.path.join(OUT, f"B_results{_tag}.json")
res = json.load(open(res_path)) if os.path.exists(res_path) else {}

# ---------------- load ----------------
rows = []
for f in sorted(glob.glob(os.path.join(RAW, "*.jsonl.gz"))):
    with gzip.open(f, "rt") as fh:
        rows += [json.loads(l) for l in fh]
df = pd.DataFrame(rows)
# flair: stored inline for later fetches, or in <month>.flair.json backfills
fl = {}
for f in glob.glob(os.path.join(RAW, "*.flair.json")):
    fl.update(json.load(open(f)))
if "flair" not in df:
    df["flair"] = None
df["flair"] = df["flair"].where(df["flair"].notna(), df["id"].map(fl))
df["has_flair_info"] = df["id"].isin(fl.keys()) | df["flair"].notna()
_m = pd.to_datetime(df.created_utc, unit="s", utc=True).dt.strftime("%Y-%m")
flair_cov = df.groupby(_m).has_flair_info.mean().to_dict()  # share of posts with flair info per month
flair_dist = df.assign(m=_m)[df.has_flair_info].groupby("flair", dropna=False).size().sort_values(ascending=False)
# FLAIR_FILTER=dream keeps only posts whose flair mentions "dream" (Short/Medium/Long Dream, ...),
# mirroring Das et al.'s restriction to dream-type flairs
FLAIR_FILTER = os.environ.get("FLAIR_FILTER", "")
if FLAIR_FILTER:
    pat = os.environ.get("FLAIR_PATTERN", r"dream|nightmare")
    df = df[df.flair.fillna("").str.contains(pat, case=False, regex=True)
            & ~df.flair.fillna("").str.contains(r"help|question|discussion|meta|article|art\b|video", case=False)].copy()
    OUT_TAG = "_flair"
else:
    OUT_TAG = ""
df["date"] = pd.to_datetime(df.created_utc, unit="s", utc=True)
df["month"] = df.date.dt.strftime("%Y-%m")
URL = re.compile(r"https?://\S+|www\.\S+")
df["text"] = (df.title + " " + df.selftext).str.replace(URL, " ", regex=True)
df["n_words"] = df.text.str.count(r"\S+")
n_raw = len(df)
df["dropped_removed"] = df.removed | df.selftext.str.strip().isin(["[removed]", "[deleted]"])
clean = df[~df.dropped_removed & (df.n_words >= 30)].copy()
clean["block_author"] = clean.author.fillna("anon_" + clean.id)  # deleted authors: own block
res["data"] = {"months_fetched": sorted(df.month.unique().tolist()), "raw_posts": n_raw,
               "removed_or_deleted": int(df.dropped_removed.sum()),
               "short_<30_words": int((~df.dropped_removed & (df.n_words < 30)).sum()),
               "clean_posts": len(clean), "unique_authors(clean, non-deleted)": int(clean.author.nunique()),
               "deleted_author_share": float(clean.author.isna().mean()),
               "median_words": float(clean.n_words.median())}
ac = clean.dropna(subset=["author"]).groupby("author").size()
res["data"]["share_authors_posting_more_than_once"] = float((ac > 1).mean())
res["data"]["share_posts_by_repeat_authors"] = float(ac[ac > 1].sum() / ac.sum())
monthly = clean.groupby("month").agg(posts=("id", "size"), authors=("author", "nunique"))
monthly["raw_posts"] = df.groupby("month").size()
monthly.to_csv(os.path.join(OUT, f"B_monthly_counts{OUT_TAG}.csv"))
res["data"]["monthly"] = monthly.reset_index().to_dict("records")

STOP = set(ENGLISH_STOP_WORDS) | {"dream", "dreams", "dreamt", "dreamed", "like", "just", "im", "don", "didn",
                                  "know", "really", "got", "went", "said", "remember", "felt", "feel", "think",
                                  "thing", "things", "time", "did", "going", "was", "ve", "ll", "re", "s", "t",
                                  "m", "d", "it's", "i'm", "don't", "didn't"}
TOKEN = r"(?u)\b[a-z][a-z']+[a-z]\b"


def vectorize(texts, min_df=20, max_df=0.5, binary=False):
    cv = CountVectorizer(lowercase=True, token_pattern=TOKEN, stop_words=list(STOP), min_df=min_df,
                         max_df=max_df, binary=binary)
    X = cv.fit_transform(texts)
    return X.tocsr(), np.array(cv.get_feature_names_out())


END_MONTH = int(os.environ.get("END_MONTH", "7"))  # window = Mar 1 .. END_MONTH 1 (exclusive)


def window(y):
    return clean[(clean.date >= f"{y}-03-01") & (clean.date < f"{y}-{END_MONTH:02d}-01")]


def hc_compare(y1, y0, n_perm=500):
    a, b = window(y1), window(y0)
    if len(a) == 0 or len(b) == 0:
        return {"error": f"missing data for {y1} or {y0}"}
    both = pd.concat([a.assign(g=1), b.assign(g=0)], ignore_index=True)
    X, vocab = vectorize(both.text, binary=True)
    g = both.g.values
    # blocks = (author, period); permute block labels (author-level permutation)
    blk_key = both.block_author + "_" + both.g.astype(str)
    codes, uniq = pd.factorize(blk_key)
    Bm = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(len(uniq), len(codes)))
    BX = (Bm @ X).tocsr()
    bn = np.asarray(Bm.sum(1)).ravel()
    bg = np.zeros(len(uniq), int); bg[codes] = g

    def stat(labels):
        x1 = np.asarray(BX[labels == 1].sum(0)).ravel(); n1 = bn[labels == 1].sum()
        x0 = np.asarray(BX[labels == 0].sum(0)).ravel(); n0 = bn[labels == 0].sum()
        z, p = two_prop_z(x1, n1, x0, n0)
        return z, p, hc_stat(p)

    z, p, (H, istar, pstar) = stat(bg)
    null = np.array([stat(rng.permutation(bg))[2][0] for _ in range(n_perm)])
    order = np.argsort(p)
    up = [vocab[j] for j in order if z[j] > 0][:15]
    down = [vocab[j] for j in order if z[j] < 0][:15]
    V = len(vocab)
    return {"posts_period1": int((g == 1).sum()), "posts_period0": int((g == 0).sum()),
            "authors_blocks": len(uniq), "vocab": V, "HC+": float(H), "i_star": int(istar),
            "i_star_share_of_vocab": float(istar / V), "p_threshold_at_i_star": float(pstar),
            "perm_null_mean": float(null.mean()), "perm_null_sd": float(null.std()),
            "perm_null_q95": float(np.quantile(null, .95)), "perm_null_max": float(null.max()),
            "perm_pvalue": float((1 + (null >= H).sum()) / (1 + n_perm)),
            "n_bonferroni_sig(0.05)": int((p < 0.05 / V).sum()), "n_p<0.001": int((p < 1e-3).sum()),
            "expected_p<0.001_under_null": V * 1e-3,
            "top_up_in_period1": up, "top_down_in_period1": down,
            "_null": null.tolist(), "_z": z.tolist()}


if STAGE in ("all", "hc"):
    t0 = time.time()
    main = hc_compare(2020, 2019)
    plac = hc_compare(2019, 2018)
    res["hc_window"] = f"Mar 1 - {END_MONTH:02d}/01 (exclusive)"
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
    for a_, (name, r) in zip(ax, [("Mar-Jun 2020 vs 2019", main), ("Placebo: Mar-Jun 2019 vs 2018", plac)]):
        if "error" in r:
            continue
        a_.hist(r["_null"], bins=40, color="grey", alpha=.7, label="author-level permutations")
        a_.axvline(r["HC+"], color="r", label=f"observed HC+ = {r['HC+']:.1f}")
        a_.set(title=name, xlabel="HC+"); a_.legend(fontsize=7)
    plt.tight_layout(); plt.savefig(os.path.join(FIG, f"B_hc_null{OUT_TAG}.png"), dpi=120); plt.close()
    for r in (main, plac):
        r.pop("_null", None); r.pop("_z", None)
    res["hc_2020_vs_2019"], res["hc_placebo_2019_vs_2018"] = main, plac
    res["hc_runtime_s"] = time.time() - t0

if STAGE in ("all", "topics"):
    t0 = time.time()
    X, vocab = vectorize(clean.text)
    res["topics"] = {"docs": X.shape[0], "vocab(min_df=20,max_df=0.5)": int(len(vocab))}
    K = 20
    lda = LatentDirichletAllocation(n_components=K, learning_method="online", batch_size=2048, max_iter=10,
                                    random_state=0, n_jobs=-1).fit(X)
    A_lda = (lda.components_ / lda.components_.sum(1, keepdims=True)).T  # p x K
    W_lda = lda.transform(X).T
    ts = topic_score(X.T.tocsc().astype(float), K, n_clusters=10 * K, return_all=True)
    A_ts = ts["A"]
    W_ts = estimate_W(X.T.tocsc().astype(float), A_ts)
    res["topics"]["runtime_s"] = time.time() - t0

    def top_words(A, n=10):
        return [" ".join(vocab[np.argsort(-A[:, k])[:n]]) for k in range(A.shape[1])]

    res["topics"]["lda_top_words"] = top_words(A_lda)
    res["topics"]["topicscore_top_words"] = top_words(A_ts)
    perm, sims = match_topics(A_lda, A_ts)
    res["topics"]["lda_vs_ts_matched_cosine"] = [round(float(s), 3) for s in sims]
    res["topics"]["topicscore_singular_values"] = [round(float(s), 2) for s in ts["sing"][:25]]
    pw = ["covid", "coronavirus", "virus", "pandemic", "quarantine", "lockdown", "mask", "masks", "corona",
          "vaccine", "social", "distancing", "sick", "hospital", "infected", "disease"]
    pw_idx = [np.where(vocab == w)[0][0] for w in pw if w in vocab]
    res["topics"]["pandemic_words_in_vocab"] = [vocab[i] for i in pw_idx]

    def pandemic_topic(A):
        # topic with highest lift on pandemic words relative to average topic
        lift = A[pw_idx].sum(0) / A[pw_idx].sum(0).mean()
        return int(np.argmax(lift)), float(lift.max())

    month = clean.month.values
    months = sorted(set(month))
    kw = np.asarray(X[:, pw_idx[:6]].sum(1)).ravel() > 0  # covid/coronavirus/virus/pandemic/quarantine/lockdown
    prev = {"keyword share (covid, virus, quarantine, ...)": [kw[month == m].mean() for m in months]}
    for name, A, W in [("LDA", A_lda, W_lda), ("Topic-SCORE", A_ts, W_ts)]:
        k, lift = pandemic_topic(A)
        res["topics"][f"{name}_pandemic_topic"] = {"topic": k, "lift": lift,
                                                   "top_words": " ".join(vocab[np.argsort(-A[:, k])[:12]])}
        prev[f"{name} topic {k}"] = [W[k, month == m].mean() for m in months]
    P = pd.DataFrame(prev, index=months)
    P.to_csv(os.path.join(OUT, "B_pandemic_prevalence.csv"))
    pre = P.loc[[m for m in months if "2019-03" <= m <= "2019-06"]].mean()
    post = P.loc[[m for m in months if "2020-03" <= m <= "2020-06"]].mean()
    res["topics"]["prevalence_MarJun2019_vs_2020"] = {c: [round(float(pre[c]), 4), round(float(post[c]), 4)] for c in P}
    fig, ax = plt.subplots(len(P.columns), 1, figsize=(9, 2.2 * len(P.columns)), sharex=True)
    for a_, c in zip(ax, P.columns):
        a_.plot(range(len(months)), P[c].values, "o-", ms=3)
        a_.set_title(c, fontsize=9)
        if "2020-03" in months:
            a_.axvline(months.index("2020-03"), color="r", ls="--")
    ax[-1].set_xticks(range(0, len(months), 3)); ax[-1].set_xticklabels(months[::3], rotation=60, fontsize=7)
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "B_pandemic_prevalence.png"), dpi=120); plt.close()
    plt.figure(figsize=(5, 3.5)); plt.plot(ts["sing"][:40], "o-"); plt.yscale("log")
    plt.title("r/Dreams scree (M^{-1/2}D)"); plt.tight_layout(); plt.savefig(os.path.join(FIG, "B_scree.png"), dpi=120); plt.close()

if FLAIR_FILTER:
    res["flair_filter"] = {"keep_pattern": os.environ.get("FLAIR_PATTERN", r"dream|nightmare"),
                           "exclude_pattern": "help|question|discussion|meta|article|art|video",
                           "flair_coverage_by_month": {m: round(c, 3) for m, c in sorted(flair_cov.items()) if c > 0}}
json.dump(res, open(res_path, "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k != "data"} | {"data": {k: v for k, v in res["data"].items() if k != "monthly"}},
                 indent=1, default=str))
