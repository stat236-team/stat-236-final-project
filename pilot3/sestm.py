"""SESTM nightmare index (Lec 15: Sentiment Extraction via Screening and Topic Modeling).

Label: the subreddit's "Nightmare" flair (exists from Oct 2020) vs ordinary dream flairs.
  Step 1  screening: keep words whose share of nightmare-labelled posts is far from the base rate
  Step 2  two-topic model on the screened words: O+ (nightmare profile), O- (calm profile)
  Step 3  score every post: p_hat = argmax_p  sum_j d_j log(p O+_j + (1-p) O-_j) + lam*log(p(1-p))
The words "nightmare(s)", COVID words and contraction fragments are excluded, so the score
reads dream content rather than the label itself. Tuning (screening threshold) uses a validation
split; the final quality check is a held-out test split, plus an out-of-period check on 2018-19.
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
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import LEX, OUT, SEED, WORK, in_lex, load_clean, placebo_windows, window_idx  # noqa: E402

DREAM_FLAIRS = {"Short Dream", "Medium Dream", "Long Dream", "Recurring Dream"}
NON_DREAM = {"Question", "Discussion", "Dream Help", "Article", "Video", "Dream Art",
             "Video Lessons on Dream Interpretation"}
EXCLUDE = {"nightmare", "nightmares", "nightmarish", "haven", "wasn", "didn", "don", "isn", "doesn", "couldn",
           "wouldn", "shouldn", "aren", "weren", "hasn", "hadn", "won", "can", "ain"}
MIN_DOCS = 30
LAM = 1.0
rng = np.random.default_rng(SEED)

df = load_clean()
X = sp.load_npz(os.path.join(WORK, "X_words.npz")).tocsr()
vocab = np.load(os.path.join(WORK, "vocab.npy"), allow_pickle=True)
cols = np.array([w not in EXCLUDE and not in_lex(w, LEX["covid"]) for w in vocab])
X, vocab = X[:, cols], vocab[cols]

# ---------- labelled data ----------
lab_mask = (df.date >= "2020-10-01") & (df.flair.isin(DREAM_FLAIRS | {"Nightmare"}))
lab = np.where(lab_mask)[0]
y_lab = (df.flair.values[lab] == "Nightmare").astype(int)
split = rng.permutation(len(lab))
n = len(lab)
tr, va, te = split[: int(.6 * n)], split[int(.6 * n): int(.8 * n)], split[int(.8 * n):]


def fit(idx, z_thr):
    D, y = X[lab[idx]], y_lab[idx]
    B = (D > 0).astype(float)
    k = np.asarray(B.sum(0)).ravel()
    kpos = np.asarray(B[y == 1].sum(0)).ravel()
    pi = y.mean()
    f = kpos / np.maximum(k, 1)
    z = (f - pi) / np.sqrt(pi * (1 - pi) / np.maximum(k, 1))
    S = np.where((k >= MIN_DOCS) & (np.abs(z) >= z_thr))[0]           # step 1: screening
    Ds = D[:, S].astype(float)
    s = np.asarray(Ds.sum(1)).ravel()
    keep = s > 0
    H = sp.diags(1 / np.where(keep, s, 1)) @ Ds                        # each post's word shares
    Op = np.asarray(H[(y == 1) & keep].mean(0)).ravel() + 1e-6         # step 2: two topics
    Om = np.asarray(H[(y == 0) & keep].mean(0)).ravel() + 1e-6
    return dict(S=S, Op=Op / Op.sum(), Om=Om / Om.sum(), z=z[S], f=f[S], pi=pi)


GRID = np.linspace(0.005, 0.995, 199)


def score(model, rows):
    D = X[rows][:, model["S"]].astype(float)
    logmix = np.log(np.outer(model["Op"], GRID) + np.outer(model["Om"], 1 - GRID))   # |S| x grid
    L = D @ logmix + LAM * np.log(GRID * (1 - GRID))                                 # step 3
    p = GRID[np.argmax(L, axis=1)]
    p[np.asarray(D.sum(1)).ravel() == 0] = np.nan                       # no sentiment words: no score
    return p


def auc(model, idx):
    p = score(model, lab[idx])
    ok = ~np.isnan(p)
    return roc_auc_score(y_lab[idx][ok], p[ok]), ok.mean()


tune = {}
for zt in [2, 3, 4, 5, 6]:
    tune[zt] = auc(fit(tr, zt), va)
    print("z threshold", zt, "val AUC %.3f coverage %.3f" % tune[zt], flush=True)
z_best = max(tune, key=lambda k: tune[k][0])
model = fit(np.r_[tr, va], z_best)
test_auc, test_cov = auc(model, te)
print("chosen z", z_best, "| words kept", len(model["S"]), "| TEST AUC %.3f" % test_auc, flush=True)

# ---------- score everything ----------
p_all = score(model, np.arange(len(df)))
dream = ~df.flair.isin(NON_DREAM).values

# out-of-period check: in 2018-19 (no Nightmare flair existed), do posts whose text says
# "nightmare" score higher? (that word is excluded from the model)
pre = (df.date < "2020-01-01").values & dream & ~np.isnan(p_all)
says_nm = df.text.str.contains(r"\bnightmares?\b", case=False, regex=True).values
oop_auc = roc_auc_score(says_nm[pre], p_all[pre])
print("out-of-period AUC (2018-19, text mentions nightmare)", round(oop_auc, 3), flush=True)

# ---------- monthly index ----------
month = df.date.dt.tz_localize(None).dt.to_period("M").values
ok = dream & ~np.isnan(p_all)
mon = pd.DataFrame(dict(m=month[ok], p=p_all[ok], hi=p_all[ok] > 0.5, says=says_nm[ok])).groupby("m").mean()
mon.to_csv(os.path.join(OUT, "sestm_monthly.csv"))


# ---------- COVID test with yearlag placebos (one post per author, dream posts only) ----------
def diff(w):
    r = np.random.default_rng(zlib.crc32(str(w).encode()))
    a = np.intersect1d(window_idx(df, w["A"], r), np.where(ok)[0])
    b = np.intersect1d(window_idx(df, w["B"], r), np.where(ok)[0])
    return float(np.mean(p_all[a]) - np.mean(p_all[b])), len(a), len(b)


cov_w = dict(A=("2020-03-01", "2020-07-01"), B=("2019-03-01", "2019-07-01"))
cov, na, nb = diff(cov_w)
plac = [diff(w)[0] for w in placebo_windows("yearlag")]
beats = int(sum(cov > x for x in plac))
print(f"COVID diff {cov:+.4f} (n {na} vs {nb}); placebos {np.round(plac, 4)}; beats {beats}/{len(plac)}", flush=True)

# ---------- words ----------
zs = model["z"]                      # screening strength: how reliably the word leans one way
o = np.argsort(zs)
nm_words = [(str(vocab[model["S"][j]]), round(float(zs[j]), 1)) for j in o[::-1][:25]]
calm_words = [(str(vocab[model["S"][j]]), round(float(zs[j]), 1)) for j in o[:25]]

json.dump(dict(train_period="2020-10..2021-12", n_labelled=int(n), nightmare_rate=round(float(y_lab.mean()), 3),
               tuning={str(k): [round(a, 3), round(c, 3)] for k, (a, c) in tune.items()}, z_threshold=z_best,
               n_sentiment_words=int(len(model["S"])), test_auc=round(test_auc, 3),
               test_coverage=round(test_cov, 3), out_of_period_auc_2018_19=round(oop_auc, 3),
               covid_spring_2020_vs_2019=dict(diff=round(cov, 4), nA=na, nB=nb, placebo_diffs=np.round(plac, 4).tolist(),
                                              beats=f"{beats}/{len(plac)}"),
               nightmare_words=nm_words, calm_words=calm_words),
          open(os.path.join(OUT, "sestm_results.json"), "w"), indent=1)

# ---------- figure ----------
fig = plt.figure(figsize=(16, 8))
ax = fig.add_subplot(2, 3, (1, 2))
x = mon.index.to_timestamp()
ax.plot(x, mon.p, color="#7a3fb6", lw=.8, alpha=.4)
ax.plot(x, mon.p.rolling(3, center=True).mean(), color="#7a3fb6", lw=2.2, label="SESTM nightmare score (3-month avg)")
ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2020-07-01"), color="crimson", alpha=.08)
ax.axvspan(pd.Timestamp("2020-10-01"), pd.Timestamp("2022-01-01"), color="grey", alpha=.06)
ax.text(pd.Timestamp("2020-10-15"), ax.get_ylim()[1], "training period", va="top", fontsize=8, color="grey")
ax.set_title("How nightmarish are r/Dreams posts? Average score by month (dream posts only)", fontsize=11)
ax.set_ylabel("avg nightmare score (0-1)")
ax.grid(alpha=.3)
ax.legend(fontsize=8)
ax2 = fig.add_subplot(2, 3, 3)
ax2.scatter(plac, np.zeros(len(plac)), color="grey", s=40, alpha=.6, label="placebo years (2019 vs 2018)")
ax2.scatter([cov], [0], color="crimson", s=90, zorder=3, label="Mar-Jun 2020 vs 2019")
ax2.axvline(0, color="k", lw=.6)
ax2.set_yticks([])
ax2.set_title(f"COVID change in nightmare score\nbeats {beats}/{len(plac)} placebos", fontsize=10)
ax2.legend(fontsize=7, loc="lower center", bbox_to_anchor=(.5, -.5))
for i, (words, title, col) in enumerate([(nm_words[:15], "Words that mark a NIGHTMARE", "#b63f3f"),
                                         (calm_words[:15], "Words that mark a CALM dream", "#3f7ab6")]):
    a = fig.add_subplot(2, 3, 4 + i)
    w, r = zip(*words)
    a.barh(range(len(w)), np.abs(r), color=col)
    a.set_yticks(range(len(w)))
    a.set_yticklabels(w, fontsize=8)
    a.invert_yaxis()
    a.set_title(title, fontsize=10)
    a.set_xlabel("how reliably (screening z-score)")
a = fig.add_subplot(2, 3, 6)
a.axis("off")
a.text(0, .9, f"Trained on {n:,} flaired posts (Oct 2020-2021)\n"
              f"{len(model['S'])} sentiment words kept by screening\n\n"
              f"Test accuracy (AUC): {test_auc:.2f}\n"
              f"Check on 2018-19 (before flair existed): {oop_auc:.2f}\n"
              f"  (do posts that say 'nightmare' score higher?)\n\n"
              f"AUC: 0.5 = coin flip, 1.0 = perfect", va="top", fontsize=10)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "sestm_nightmare_index.png"), dpi=130)
print("saved")
