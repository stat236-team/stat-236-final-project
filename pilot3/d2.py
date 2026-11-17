"""Direction 2: did the world dream alike?

(a) Monthly "how different are dreams from each other", at three levels:
    words   - DELVE with every post its own group (K=n): average squared distance of each
              dream's word mix from the month's average, with random word-sampling noise removed.
              Posts are thinned to exactly L counted words so months are comparable.
    themes  - average squared distance of each post's theme mix from the month's average
    meaning - 1 - average cosine similarity between pairs of post embeddings
    Same number of posts every month (one per author), averaged over repeats.
    Calibration: change Mar-Jun 2020 vs same months 2019, compared with ordinary
    year-over-year changes (2019 vs 2018).

(b) Same people before vs during COVID: authors who posted in Mar-Jun 2019 AND Mar-Jun 2020,
    compared with authors who posted in Mar-Jun 2018 AND Mar-Jun 2019 (normal one-year drift).
    Change score = distance between a person's two dreams / distance between two strangers' dreams.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import OUT, WORK, in_lex, lex_union, load_clean, ts  # noqa: E402

N_PER_MONTH, REPEATS, L = 600, 10, 30
rng = np.random.default_rng(236)
df = load_clean()
df["month"] = df.date.dt.strftime("%Y-%m")
X_all = sp.load_npz(os.path.join(WORK, "X_words.npz")).tocsr()
vocab = np.load(os.path.join(WORK, "vocab.npy"), allow_pickle=True)
TH = np.load(os.path.join(WORK, "themes.npz"), allow_pickle=True)
VERSIONS = {"as is": "none", "covid words removed": "covid"}
cols = {"none": np.ones(len(vocab), bool),
        "covid": np.array([not in_lex(w, lex_union(["covid"])) for w in vocab])}
EMB = {k: np.load(os.path.join(WORK, f"emb_{k}.npy")).astype(np.float32) for k in VERSIONS.values()}
Xv = {k: X_all[:, c].tocsr() for k, c in cols.items()}
ntok = {k: np.asarray(x.sum(1)).ravel() for k, x in Xv.items()}


def thin(row, L, rng):
    """Sample exactly L word tokens from a post's counts (without replacement)."""
    toks = np.repeat(row.indices, row.data)
    pick = rng.choice(toks, L, replace=False)
    return np.bincount(pick, minlength=row.shape[1])


def word_diversity(X, idx, rng):
    """DELVE, K=n, equal lengths L: T/(nL) = mean_i ||Omega_i - mean Omega||^2 (unbiased)."""
    Y = np.vstack([thin(X[i], L, rng) for i in idx]).astype(float)
    n = len(idx)
    d = Y / L
    T0 = L * np.sum((d - d.mean(0)) ** 2)
    c = (L ** 2 - (Y ** 2).sum(1)) / (L - 1)
    T = T0 - (1 / L - 1 / (n * L)) * c.sum()
    return T / (n * L)


def theme_spread(W):
    return float(np.mean(np.sum((W - W.mean(0)) ** 2, 1)))


def meaning_spread(E):
    n = len(E)
    s = E.sum(0)
    avg_cos = (s @ s - np.sum(E * E)) / (n * (n - 1))
    return float(1 - avg_cos)


months = sorted(df.month.unique())
rows = []
for m in months:
    for vname, vk in VERSIONS.items():
        pool = df[(df.month == m) & (ntok[vk][df.index] >= L)]
        vals = {"words": [], "themes": [], "meaning": []}
        for r in range(REPEATS):
            s = pool.sample(frac=1, random_state=int(rng.integers(1 << 31))).drop_duplicates("author_key")
            idx = s.index.values[:N_PER_MONTH]
            vals["words"].append(word_diversity(Xv[vk], idx, rng))
            vals["themes"].append(theme_spread(TH[f"W_{vk}"][idx]))
            vals["meaning"].append(meaning_spread(EMB[vk][idx]))
        rows.append(dict(month=m, version=vname, **{k: float(np.mean(v)) for k, v in vals.items()}))
    print(m, flush=True)
mon = pd.DataFrame(rows)
mon.to_csv(os.path.join(OUT, "d2_monthly_diversity.csv"), index=False)


def yoy(series, start_year, start_month):
    """Mean change over a 4-month window vs the same 4 months one year earlier."""
    a = [f"{start_year}-{m:02d}" for m in range(start_month, start_month + 4)]
    b = [f"{start_year-1}-{m:02d}" for m in range(start_month, start_month + 4)]
    return float(series.loc[a].mean() - series.loc[b].mean())


summary = {}
for vname in VERSIONS:
    sub = mon[mon.version == vname].set_index("month")
    summary[vname] = {}
    for lv in ["words", "themes", "meaning"]:
        ev = yoy(sub[lv], 2020, 3)
        pl = np.array([yoy(sub[lv], 2019, s) for s in range(1, 10)])
        summary[vname][lv] = dict(change_MarJun2020_vs_2019=ev, pct_change=100 * ev / sub[lv].loc[
            [f"2019-{m:02d}" for m in range(3, 7)]].mean(), placebo_changes_2019_vs_2018=pl.round(6).tolist(),
            placebo_min=float(pl.min()), placebo_max=float(pl.max()),
            more_alike_than_all_placebos=bool(ev < pl.min()), more_different_than_all_placebos=bool(ev > pl.max()))

# ---------------- (b) same people ----------------


def in_win(a, b):
    return (df.date >= ts(a)) & (df.date < ts(b))


def cohort(w0, w1):
    a0 = set(df.loc[in_win(*w0), "author_key"])
    a1 = set(df.loc[in_win(*w1), "author_key"])
    authors = sorted(a for a in a0 & a1 if not a.startswith("anon_"))
    g0 = df[in_win(*w0) & df.author_key.isin(authors)].groupby("author_key").apply(
        lambda s: s.index.values[rng.integers(len(s))])
    g1 = df[in_win(*w1) & df.author_key.isin(authors)].groupby("author_key").apply(
        lambda s: s.index.values[rng.integers(len(s))])
    return g0.loc[authors].values.astype(int), g1.loc[authors].values.astype(int)


def cos_dist(U, V):
    U = U / np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
    V = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
    return 1 - np.sum(U * V, 1)


def pair_dist(i0, i1, vk):
    X = Xv[vk]
    words = cos_dist(X[i0].toarray().astype(float), X[i1].toarray().astype(float))
    W = TH[f"W_{vk}"]
    themes = 0.5 * np.abs(W[i0] - W[i1]).sum(1)
    meaning = cos_dist(EMB[vk][i0], EMB[vk][i1])
    return dict(words=words, themes=themes, meaning=meaning)


cohorts = {"COVID cohort (Mar-Jun 2019 & 2020)": (("2019-03-01", "2019-07-01"), ("2020-03-01", "2020-07-01")),
           "Normal cohort (Mar-Jun 2018 & 2019)": (("2018-03-01", "2018-07-01"), ("2019-03-01", "2019-07-01"))}
within = {}
scores = {}
for cname, (w0, w1) in cohorts.items():
    i0, i1 = cohort(w0, w1)
    within[cname] = {"people": int(len(i0))}
    for vname, vk in VERSIONS.items():
        self_d = pair_dist(i0, i1, vk)
        strangers = pair_dist(i0, rng.permutation(i1), vk)
        within[cname][vname] = {}
        for lv in self_d:
            ratio = self_d[lv] / strangers[lv].mean()
            scores[(cname, vname, lv)] = ratio
            within[cname][vname][lv] = dict(self_distance=float(self_d[lv].mean()),
                                            stranger_distance=float(strangers[lv].mean()),
                                            change_score=float(ratio.mean()))
cn = list(cohorts)
for vname in VERSIONS:
    for lv in ["words", "themes", "meaning"]:
        a, b = scores[(cn[0], vname, lv)], scores[(cn[1], vname, lv)]
        boot = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(2000)]
        within.setdefault("difference_COVID_minus_normal", {}).setdefault(vname, {})[lv] = dict(
            diff=float(a.mean() - b.mean()), ci95=[float(np.quantile(boot, .025)), float(np.quantile(boot, .975))])

json.dump(dict(monthly_summary=summary, same_people=within), open(os.path.join(OUT, "d2_results.json"), "w"), indent=1)

# ---------------- figure ----------------
fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
titles = {"words": "Words: how different dreams are from each other (DELVE, K=n)",
          "themes": "Themes: spread of theme mixes (Topic-SCORE)",
          "meaning": "Meaning: 1 - average similarity between dreams (embeddings)"}
x = np.arange(len(months))
for ax, lv in zip(axes, ["words", "themes", "meaning"]):
    for vname, style in [("as is", "-o"), ("covid words removed", "--")]:
        sub = mon[mon.version == vname].set_index("month").loc[months]
        ax.plot(x, sub[lv].values, style, ms=3, label=vname)
    ax.axvspan(months.index("2020-03") - .5, months.index("2020-06") + .5, color="crimson", alpha=.12)
    ax.set_title(titles[lv], fontsize=10)
    ax.grid(alpha=.3)
axes[0].legend(fontsize=8)
axes[-1].set_xticks(x[::3])
axes[-1].set_xticklabels(months[::3], rotation=60, fontsize=8)
fig.suptitle("Lower = dreams more alike. Red band = Mar-Jun 2020 (lockdowns).", fontsize=11)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "d2_monthly_diversity.png"), dpi=130)
print(json.dumps(summary, indent=1)[:3000])
print(json.dumps(within, indent=1))
