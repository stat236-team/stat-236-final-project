"""Topic emergence: which themes and words rose, fell, or appeared after COVID?

  1. Theme timeline: monthly share of each of the 12 Topic-SCORE themes (all posts / dream posts only).
  2. New themes: refit Topic-SCORE on 2018-19 and on 2020-21 (K+1 themes after) and match.
     A 2020-21 theme with no good partner before = emerged. Placebo: 2018 vs 2019 refits,
     which tells us how well themes match when nothing happened.
  3. Emerging words: words whose share rose most from 2019 to 2020 (vs. 2018 -> 2019 as normal change),
     shown month by month as a heatmap.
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
from build import topic_matrix  # noqa: E402  (also installs trimmed vertex hunting)
from common import OUT, WORK, load_clean  # noqa: E402
from topicscore import match_topics, topic_score  # noqa: E402

K = 12
NON_DREAM = {"Question", "Discussion", "Dream Help", "Article", "Video", "Dream Art",
             "Video Lessons on Dream Interpretation"}
df = load_clean()
month = df.date.dt.tz_localize(None).dt.to_period("M")
dream = ~df.flair.isin(NON_DREAM).values
TH = np.load(os.path.join(WORK, "themes.npz"), allow_pickle=True)
W = TH["W_none"]
names = [t["name"] for t in json.load(open(os.path.join(OUT, "themes.json")))["themes"]]


# ---------- 1. theme timeline ----------
def timeline():
    tab_all = pd.DataFrame(W, columns=names).groupby(month.values).mean()
    tab_dream = pd.DataFrame(W[dream], columns=names).groupby(month.values[dream]).mean()
    base = tab_all.loc[(tab_all.index >= pd.Period("2019-03", "M")) & (tab_all.index < pd.Period("2019-07", "M"))].mean()
    cov = tab_all.loc[(tab_all.index >= pd.Period("2020-03", "M")) & (tab_all.index < pd.Period("2020-07", "M"))].mean()
    order = np.argsort(-(cov - base).values)
    fig, axes = plt.subplots(3, 4, figsize=(16, 9), sharex=True)
    x = tab_all.index.to_timestamp()
    for ax, k in zip(axes.ravel(), order):
        ax.plot(x, 100 * tab_all.iloc[:, k], color="#3b6fb6", lw=.7, alpha=.35)
        ax.plot(x, 100 * tab_all.iloc[:, k].rolling(3, center=True).mean(), color="#3b6fb6", lw=2,
                label="all posts (3-month avg)")
        ax.plot(tab_dream.index.to_timestamp(), 100 * tab_dream.iloc[:, k].rolling(3, center=True).mean(),
                color="#999", lw=1.2, ls="--", label="dream posts only (3-month avg)")
        ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2020-07-01"), color="crimson", alpha=.08)
        d = 100 * (cov - base).iloc[k]
        ax.set_title(f"{names[k]}  ({d:+.1f} pts spring 2020 vs 2019)", fontsize=9)
        ax.grid(alpha=.3)
        ax.xaxis.set_major_locator(matplotlib.dates.YearLocator())
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
    axes[0, 0].legend(fontsize=7)
    fig.suptitle("Share of each dream theme by month (%). Red band = first lockdown, Mar-Jun 2020", fontsize=12)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "emergence_theme_timeline.png"), dpi=130)
    out = pd.DataFrame({"all": tab_all.stack(), "dream_only": tab_dream.stack()}).round(5)
    out.index.names = ["month", "theme"]
    out.to_csv(os.path.join(OUT, "emergence_theme_timeline.csv"))
    print("timeline done")


# ---------- 2. new themes ----------
def top_words(A, v, k, n=10):
    share = A / A.sum(1, keepdims=True)
    return " ".join(v[np.argsort(-(share[:, k] * np.sqrt(A[:, k])))[:n]])


def new_themes():
    Xt, v = topic_matrix()
    D = Xt.T.tocsc().astype(float)
    y = df.date.dt.year.values

    def fit(mask, k, seed):
        return topic_score(D[:, np.where(mask)[0]], k, n_clusters=10 * k, seed=seed)

    res = {}
    for label, before, after in [("placebo: 2018 -> 2019", y == 2018, y == 2019),
                                 ("COVID: 2018-19 -> 2020-21", y <= 2019, y >= 2020)]:
        A0 = fit(before, K, 0)
        A1 = fit(after, K + 1, 1)          # one extra slot so a genuinely new theme can appear
        perm, sims = match_topics(A0, A1)  # matches K of the K+1 'after' themes
        unmatched = [j for j in range(K + 1) if j not in set(perm)]
        a0 = A0 / np.linalg.norm(A0, axis=0)
        a1 = A1 / np.linalg.norm(A1, axis=0)
        best_prev = {j: float((a0.T @ a1[:, j]).max()) for j in unmatched}
        res[label] = dict(
            matched=[dict(before=top_words(A0, v, i), after=top_words(A1, v, int(perm[i])),
                          similarity=round(float(sims[i]), 3)) for i in range(K)],
            unmatched=[dict(after=top_words(A1, v, j), best_similarity_to_any_before=round(best_prev[j], 3))
                       for j in unmatched],
            median_match=round(float(np.median(sims)), 3))
        print(label, "median match", res[label]["median_match"], "| new:", res[label]["unmatched"], flush=True)
    json.dump(res, open(os.path.join(OUT, "emergence_new_themes.json"), "w"), indent=1)


# ---------- 3. emerging words ----------
def emerging_words(n_show=30):
    X = sp.load_npz(os.path.join(WORK, "X_words.npz")).tocsr()
    v = np.load(os.path.join(WORK, "vocab.npy"), allow_pickle=True)
    B = (X > 0).astype(np.float32)                         # does the post use the word?
    y = df.date.dt.year.values

    def share(mask):
        return np.asarray(B[mask].mean(0)).ravel()

    s18, s19, s20 = share(y == 2018), share(y == 2019), share(y == 2020)
    n19, n20 = (y == 2019).sum(), (y == 2020).sum()
    p = (s19 * n19 + s20 * n20) / (n19 + n20)
    z = (s20 - s19) / np.sqrt(p * (1 - p) * (1 / n19 + 1 / n20) + 1e-12)
    normal = np.log((s19 + 1e-4) / (s18 + 1e-4))
    ratio = np.log((s20 + 1e-4) / (s19 + 1e-4))
    # "haven’t" (curly apostrophe, more common on phones over time) tokenizes as "haven": not a real word change
    contraction_stems = {"haven", "wasn", "didn", "don", "isn", "doesn", "couldn", "wouldn", "shouldn", "aren",
                         "weren", "hasn", "hadn", "won", "can", "ain", "mustn", "needn"}
    ok = (s20 > 0.002) & np.array([w not in contraction_stems for w in v])
    risers = np.where(ok)[0][np.argsort(-z[ok])][:n_show]
    tab = pd.DataFrame(B[:, risers].toarray(), columns=v[risers]).groupby(month.values).mean()
    fig, ax = plt.subplots(figsize=(15, 9))
    floor = 0.002                                                         # words absent before 2020 still show
    rel = (tab + floor) / (tab.loc[tab.index < pd.Period("2020-01", "M")].mean() + floor)   # 1 = pre-COVID level
    im = ax.imshow(np.log2(rel.T), aspect="auto", cmap="RdBu_r", vmin=-3, vmax=3)
    ax.set_yticks(range(len(risers)))
    ax.set_yticklabels(v[risers], fontsize=8)
    xt = [i for i, m in enumerate(tab.index) if m.month in (1, 7)]
    ax.set_xticks(xt)
    ax.set_xticklabels([str(tab.index[i]) for i in xt], fontsize=8)
    ax.axvline(list(tab.index).index(pd.Period("2020-03", "M")) - .5, color="k", lw=1)
    plt.colorbar(im, ax=ax, label="change vs. pre-2020 level (log2: +1 = doubled, +3 = 8x)")
    ax.set_title("Words that rose most in 2020 vs 2019: monthly use relative to before COVID", fontsize=12)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "emergence_words_heatmap.png"), dpi=130)
    out = [dict(word=str(v[j]), share_2018=round(float(s18[j]), 4), share_2019=round(float(s19[j]), 4),
                share_2020=round(float(s20[j]), 4), z_2020_vs_2019=round(float(z[j]), 1),
                log_ratio_2020=round(float(ratio[j]), 2), log_ratio_2019_normal=round(float(normal[j]), 2))
           for j in risers]
    json.dump(out, open(os.path.join(OUT, "emergence_words.json"), "w"), indent=1)
    print([o["word"] for o in out])


if __name__ == "__main__":
    steps = sys.argv[1:] or ["timeline", "words", "themes"]
    for s in steps:
        {"timeline": timeline, "words": emerging_words, "themes": new_themes}[s]()
