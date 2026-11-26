"""Direction 1: did dream content change during events? Tested at three levels,
with and without the obvious event words, and calibrated against placebo dates.

Level 1 words   - Higher Criticism (a FEW words changed a lot?)
                - DELVE, K=2 (the overall word mix changed, summed over ALL words?)
Level 2 themes  - change in the average Topic-SCORE theme mix
Level 3 meaning - change in the average sentence embedding (unbiased squared distance)

DELVE, theme and meaning scores are z-scores against a label-shuffling null. Every
event score is then compared with the same score on placebo date pairs.
"""
import json
import os
import sys
import zlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from common import EVENTS, EXTRA_EVENTS, OUT, WORK, in_lex, lex_union, load_clean, placebo_windows, window_idx  # noqa: E402
from hc import hc_stat, two_prop_z  # noqa: E402

N_PERM = 200
EXTRA = os.environ.get("PILOT_EVENTS") == "extra"
RUN_EVENTS = EXTRA_EVENTS if EXTRA else EVENTS
SFX = "_extra" if EXTRA else ""
df = load_clean()
X_all = sp.load_npz(os.path.join(WORK, "X_words.npz")).tocsr()
vocab = np.load(os.path.join(WORK, "vocab.npy"), allow_pickle=True)
TH = np.load(os.path.join(WORK, "themes.npz"), allow_pickle=True)
_emb = {}


def emb(key):
    if key not in _emb:
        _emb[key] = np.load(os.path.join(WORK, f"emb_{key}.npy")).astype(np.float32)
    return _emb[key]


def rkey(r):
    return "+".join(r) if r else "none"


def perm_z(stat_fn, g, rng):
    obs = stat_fn(g)
    null = np.array([stat_fn(rng.permutation(g)) for _ in range(N_PERM)])
    return float((obs - null.mean()) / null.std()), float(obs)


def higher_criticism(X, g):
    Xb = (X > 0).astype(np.float64)
    x1 = np.asarray(Xb[g == 1].sum(0)).ravel(); n1 = (g == 1).sum()
    x0 = np.asarray(Xb[g == 0].sum(0)).ravel(); n0 = (g == 0).sum()
    ok = (x1 + x0) >= 5
    z, p = two_prop_z(x1[ok], n1, x0[ok], n0)
    H, istar, _ = hc_stat(p)
    Hs, _, _ = hc_stat(p, alpha0=0.01, plus=False)       # sparse version: only the top 1% of p-values
    words = vocab_cur[ok]
    order = np.argsort(p)
    up = [str(words[j]) for j in order if z[j] > 0][:10]
    down = [str(words[j]) for j in order if z[j] < 0][:10]
    return float(H), int(istar), up, down, float(Hs)


def delve_stat_fn(X):
    """DELVE (Cai, Ke & Turner 2024) for K=2 groups: debiased, length-adjusted
    between-group variability of word frequencies."""
    N = np.asarray(X.sum(1)).ravel().astype(float)
    sq = np.asarray(X.multiply(X).sum(1)).ravel().astype(float)
    c = (N ** 2 - sq) / np.maximum(N - 1, 1)          # unbiased estimate of N_i * sum_j W_ij(1-W_ij)
    XT = X.T.tocsr().astype(float)
    S = np.asarray(XT.sum(1)).ravel()
    M = N.sum()

    def T(g):
        S1 = XT @ g.astype(float)
        S0 = S - S1
        M1 = N @ g
        M0 = M - M1
        mu = S / M
        T0 = M1 * np.sum((S1 / M1 - mu) ** 2) + M0 * np.sum((S0 / M0 - mu) ** 2)
        bias = (1 / M1 - 1 / M) * (c @ g) + (1 / M0 - 1 / M) * (c @ (1 - g))
        return T0 - bias
    return T


def theme_stat_fn(W):
    def T(g):
        return float(np.sum((W[g == 1].mean(0) - W[g == 0].mean(0)) ** 2))
    return T


def meaning_stat_fn(E):
    """Unbiased squared distance between the two mean embeddings."""
    sq = np.sum(E ** 2, 1)

    def T(g):
        a, b = E[g == 1], E[g == 0]
        na, nb = len(a), len(b)
        ma, mb = a.mean(0), b.mean(0)
        tra = (sq[g == 1].sum() - na * ma @ ma) / (na - 1)
        trb = (sq[g == 0].sum() - nb * mb @ mb) / (nb - 1)
        return float(np.sum((ma - mb) ** 2) - tra / na - trb / nb)
    return T


cache = {}


def compare(A, B, removal):
    global vocab_cur
    key = (A, B, rkey(removal))
    if key in cache:
        return cache[key]
    rng = np.random.default_rng(zlib.crc32(repr((A, B)).encode()))   # same posts for every removal version
    ia, ib = window_idx(df, A, rng), window_idx(df, B, rng)
    idx = np.concatenate([ia, ib])
    g = np.r_[np.ones(len(ia), int), np.zeros(len(ib), int)]
    drop = lex_union(removal)
    cols = np.array([not in_lex(w, drop) for w in vocab])
    vocab_cur = vocab[cols]
    X = X_all[idx][:, cols].tocsr()
    keep = np.asarray(X.sum(1)).ravel() >= 2                 # DELVE needs >= 2 counted words per post
    H, istar, up, down, Hs = higher_criticism(X, g)
    dz, _ = perm_z(delve_stat_fn(X[keep]), g[keep], rng)
    W = TH[f"W_{rkey(removal)}"][idx]
    tz, _ = perm_z(theme_stat_fn(W), g, rng)
    theme_diff = (W[g == 1].mean(0) - W[g == 0].mean(0)).tolist()
    E = emb(rkey(removal))[idx]
    mz, _ = perm_z(meaning_stat_fn(E), g, rng)
    out = dict(nA=len(ia), nB=len(ib), HC=H, HC_sparse=Hs, HC_istar=istar, DELVE_z=dz, themes_z=tz, meaning_z=mz,
               words_up=up, words_down=down, theme_diff=theme_diff)
    cache[key] = out
    return out


LEVELS = [("HC", "Words: a few words (Higher Criticism)"),
          ("HC_sparse", "Words: very few words (sparse HC, top 1%)"), ("DELVE_z", "Words: overall mix (DELVE)"),
          ("themes_z", "Themes (Topic-SCORE)"), ("meaning_z", "Meaning (embeddings)")]
results, rows = [], []
for ev in RUN_EVENTS:
    plac = placebo_windows(ev["design"])
    for version, removal in [("as is", tuple(ev["base"])), ("obvious words removed", tuple(ev["base"] + ev["event"]))]:
        r = compare(ev["A"], ev["B"], removal)
        pl = [compare(p["A"], p["B"], removal) for p in plac]
        entry = dict(event=ev["name"], role=ev["role"], design=ev["design"], version=version,
                     removed=list(removal), n_placebos=len(pl), event_result=r, levels={})
        for lv, label in LEVELS:
            vals = np.array([p[lv] for p in pl])
            entry["levels"][lv] = dict(event=r[lv], placebo_median=float(np.median(vals)),
                                       placebo_max=float(vals.max()), placebo_values=vals.round(3).tolist(),
                                       beats_n_placebos=int((r[lv] > vals).sum()),
                                       times_largest_placebo=float(r[lv] / vals.max()) if vals.max() > 0 else None)
            rows.append(dict(event=ev["name"], version=version, level=label, event_score=round(r[lv], 2),
                             placebo_median=round(float(np.median(vals)), 2),
                             placebo_max=round(float(vals.max()), 2),
                             beats=f"{int((r[lv] > vals).sum())}/{len(vals)}"))
        results.append(entry)
        print(ev["name"], version, {lv: round(r[lv], 2) for lv, _ in LEVELS},
              {lv: round(entry["levels"][lv]["placebo_max"], 2) for lv, _ in LEVELS}, flush=True)

json.dump(results, open(os.path.join(OUT, f"d1_results{SFX}.json"), "w"), indent=1)
pd.DataFrame(rows).to_csv(os.path.join(OUT, f"d1_table{SFX}.csv"), index=False)

# figure: each panel = one level; each row = event x version; grey = placebos, red = event
fig, axes = plt.subplots(1, len(LEVELS), figsize=(20, 6), sharey=True)
labels = [f"{e['event']} ({e['version']})" for e in results]
for ax, (lv, label) in zip(axes, LEVELS):
    for i, e in enumerate(results):
        L = e["levels"][lv]
        ax.scatter(L["placebo_values"], [i] * len(L["placebo_values"]), color="grey", alpha=.35, s=12)
        ax.scatter([L["event"]], [i], color="crimson", s=45, zorder=3)
    ax.set_title(label, fontsize=10)
    ax.set_xscale("symlog")
    ax.grid(axis="x", alpha=.3)
axes[0].set_yticks(range(len(labels)))
axes[0].set_yticklabels(labels, fontsize=8)
axes[0].invert_yaxis()
fig.suptitle("Red = event, grey = placebo dates (normal change). Red far right of grey = real signal.", fontsize=11)
plt.tight_layout()
plt.savefig(os.path.join(OUT, f"d1_events_vs_placebos{SFX}.png"), dpi=130)
print("saved")
