"""Community detection (course Ch 3) on r/Dreams 2018-2021.

  posts - Network of posts: each post linked to its 15 nearest posts in meaning (sentence embeddings).
          SCORE (Jin 2015; ratios of eigenvectors remove degree heterogeneity, DCBM) finds communities
          = dream types. Compared with a normalized-spectral baseline (modularity) and with Topic-SCORE
          themes (ARI / NMI). COVID test: did community shares shift in Mar-Jun 2020 vs 2019 more than in
          the 11 placebo year-pairs?
  mixed - Mixed-SCORE (Jin, Ke & Luo; DCMM): each post is a mix of K pure dream types (vertex hunting on
          the SCORE ratio simplex). Compared with Topic-SCORE; COVID test on memberships; and a
          Direction-2 check: did posts become purer (lower membership entropy) in 2020?
  words - Network of words: linked when they co-occur more than chance (positive PMI, 20 nearest).
          SCORE word communities vs Topic-SCORE themes; which links strengthened in 2020?

Set PILOT_EMB=covid to build the post network on embeddings with COVID words masked.
Outputs (aggregates only) go to results/community_*.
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
from scipy.optimize import linear_sum_assignment
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import eigsh
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ARI
from sklearn.metrics import normalized_mutual_info_score as NMI

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, HERE)
from common import LEX, OUT, SEED, WORK, load_clean, placebo_windows, window_idx  # noqa: E402
from topicscore import barycentric, successive_projection  # noqa: E402

K = 12
KNN = 15
N_PERM = 200
EMB = os.environ.get("PILOT_EMB", "none")
SFX = "" if EMB == "none" else f"_{EMB}"
COVID = (("2020-03-01", "2020-07-01"), ("2019-03-01", "2019-07-01"))

df = load_clean()
month = df.date.dt.tz_localize(None).dt.to_period("M").values
X = sp.load_npz(os.path.join(WORK, "X_words.npz")).tocsr()
vocab = np.load(os.path.join(WORK, "vocab.npy"), allow_pickle=True)
TH = np.load(os.path.join(WORK, "themes.npz"), allow_pickle=True)
W_theme = TH["W_none"]
theme_names = [t["name"] for t in json.load(open(os.path.join(OUT, "themes.json")))["themes"]]
covid_words = LEX["covid"]


# ---------------- network tools ----------------
def knn_graph(F, k, chunk=1024):
    """Symmetric 0/1 kNN graph on cosine similarity of rows of F (rows L2-normalized)."""
    n = len(F)
    r, c = [], []
    for s in range(0, n, chunk):
        S = F[s:s + chunk] @ F.T
        idx = np.arange(s, min(s + chunk, n))
        S[np.arange(len(idx)), idx] = -np.inf
        r.append(np.repeat(idx, k))
        c.append(np.argpartition(-S, k, axis=1)[:, :k].ravel())
    A = sp.csr_matrix((np.ones(n * k), (np.concatenate(r), np.concatenate(c))), shape=(n, n))
    return ((A + A.T) > 0).astype(np.float64).tocsr()


def top_eigs(A, k):
    vals, vecs = eigsh(A, k=k, which="LA")
    o = np.argsort(-vals)
    vecs = vecs[:, o]
    if vecs[:, 0].sum() < 0:
        vecs[:, 0] *= -1
    return vals[o], vecs


def score_ratios(vecs, K):
    """SCORE: divide eigenvectors 2..K by the leading one (cancels each node's degree), truncate at log n."""
    xi1 = np.where(vecs[:, 0] > 1e-12, vecs[:, 0], 1e-12)
    T = np.log(len(xi1))
    return np.clip(vecs[:, 1:K] / xi1[:, None], -T, T)


def kmeans(R, K):
    return KMeans(K, n_init=10, random_state=SEED).fit_predict(R)


def modularity(A, lab):
    Z = sp.csr_matrix((np.ones(len(lab)), (np.arange(len(lab)), lab)))
    two_m = A.sum()
    within = (Z.T @ A @ Z).diagonal().sum()
    d = np.asarray(Z.T @ np.asarray(A.sum(1)).ravel()).ravel()
    return float(within / two_m - ((d / two_m) ** 2).sum())


def ncut_spectral(A, K):
    """Baseline: normalized adjacency D^-1/2 A D^-1/2, row-normalized eigenvectors, k-means (Ng-Jordan-Weiss)."""
    d = np.asarray(A.sum(1)).ravel()
    Dm = sp.diags(1 / np.sqrt(d))
    _, U = top_eigs(Dm @ A @ Dm, K)
    U /= np.linalg.norm(U, axis=1, keepdims=True)
    return kmeans(U, K)


def distinctive_words(Xb, mask, n=8, exclude=()):
    p = np.asarray(Xb.mean(0)).ravel()
    q = np.asarray(Xb[mask].mean(0)).ravel()
    z = (q - p) / np.sqrt(p * (1 - p) / mask.sum() + 1e-12)
    z[p < 0.003] = -np.inf
    for i, w in enumerate(vocab):
        if w in exclude:
            z[i] = -np.inf
    return [str(vocab[i]) for i in np.argsort(-z)[:n]]


# ---------------- COVID test with placebos ----------------
def shift_z(Z, idxA, idxB, rng):
    """z-score of ||mean Z_A - mean Z_B||^2 against label shuffling; also the raw share difference."""
    Zc = np.vstack([Z[idxA], Z[idxB]])
    g = np.r_[np.ones(len(idxA)), np.zeros(len(idxB))].astype(bool)

    def T(g):
        return ((Zc[g].mean(0) - Zc[~g].mean(0)) ** 2).sum()

    obs = T(g)
    null = np.array([T(rng.permutation(g)) for _ in range(N_PERM)])
    return float((obs - null.mean()) / null.std()), Zc[g].mean(0) - Zc[~g].mean(0)


def event_vs_placebos(Z, ok):
    """Z: n x K memberships (rows with ok=False are dropped). Returns event z, placebo zs, share diffs."""
    rng = np.random.default_rng(SEED)

    def pair(A, B):
        ia = window_idx(df, A, rng); ib = window_idx(df, B, rng)
        return shift_z(Z, ia[ok[ia]], ib[ok[ib]], rng)

    ez, ed = pair(*COVID)
    pl = [pair(w["A"], w["B"]) for w in placebo_windows("yearlag")]
    pz = [p[0] for p in pl]
    pd_ = np.array([p[1] for p in pl])
    return dict(event=ez, placebo_values=pz, beats_n_placebos=int(sum(ez > v for v in pz)), n_placebos=len(pz),
                ratio_to_max_placebo=float(ez / max(pz))), ed, pd_


def scalar_vs_placebos(s, ok):
    """Mean of a per-post number (e.g. entropy): event difference vs placebo differences."""
    rng = np.random.default_rng(SEED)

    def d(A, B):
        ia = window_idx(df, A, rng); ib = window_idx(df, B, rng)
        return float(s[ia[ok[ia]]].mean() - s[ib[ok[ib]]].mean())

    e = d(*COVID)
    pl = [d(w["A"], w["B"]) for w in placebo_windows("yearlag")]
    return dict(event=e, placebo_values=pl, n_lower_than_event=int(sum(v < e for v in pl)), n_placebos=len(pl))


def monthly(Z, ok):
    return pd.DataFrame(Z[ok]).groupby(month[ok]).mean()


# ---------------- 1. post network ----------------
def post_graph():
    path = os.path.join(WORK, f"post_knn{SFX}.npz")
    if os.path.exists(path):
        return sp.load_npz(path).tocsr()
    E = np.load(os.path.join(WORK, f"emb_{EMB}.npy")).astype(np.float32)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    A = knn_graph(E, KNN)
    sp.save_npz(path, A)
    return A


def posts_and_mixed():
    A_full = post_graph()
    ncomp, comp = connected_components(A_full, directed=False)
    big = comp == np.bincount(comp).argmax()
    ok = big.copy()
    A = A_full[big][:, big]
    deg = np.asarray(A.sum(1)).ravel()
    vals, vecs = top_eigs(A, 25)
    gaps = -np.diff(vals[1:21])
    out = dict(network=dict(nodes=int(big.sum()), dropped_small_components=int((~big).sum()), knn=KNN,
                            edges=int(A.nnz // 2), degree_median=float(np.median(deg)),
                            degree_p99=float(np.percentile(deg, 99)), degree_max=float(deg.max()),
                            top_eigenvalues=vals[:20].round(2).tolist(),
                            eigengap_K=int(np.argmax(gaps[2:]) + 4)))

    # --- SCORE hard communities ---
    R = score_ratios(vecs, K)
    lab = kmeans(R, K)
    lab_nc = ncut_spectral(A, K)
    th = W_theme[big].argmax(1)
    order = np.argsort(-np.bincount(lab))                 # community 0 = largest
    lab = np.argsort(order)[lab]
    Xb = (X[big] > 0).astype(np.float64).tocsr()
    flair = df.flair.values[big]
    comms = []
    for c in range(K):
        m = lab == c
        ct = np.bincount(th[m], minlength=K) / m.sum()
        comms.append(dict(id=c, share=float(m.mean()), words=distinctive_words(Xb, m, 10, covid_words),
                          top_theme=theme_names[int(ct.argmax())], top_theme_share=float(ct.max()),
                          question_share=float(np.isin(flair[m], ["Question", "Dream Help", "Discussion"]).mean()),
                          nightmare_share=float((flair[m] == "Nightmare").mean())))
    out["score"] = dict(K=K, modularity=modularity(A, lab), communities=comms)
    out["baseline_spectral"] = dict(modularity=modularity(A, lab_nc), ari_vs_score=float(ARI(lab, lab_nc)))
    out["vs_themes"] = dict(ari=float(ARI(lab, th)), nmi=float(NMI(lab, th)),
                            ari_baseline_vs_themes=float(ARI(lab_nc, th)),
                            note="themes = each post's largest Topic-SCORE theme")
    rng = np.random.default_rng(SEED)
    out["vs_themes"]["ari_random_split_check"] = float(ARI(lab, rng.permutation(th)))

    # memberships on the full index (rows outside the big component are ignored)
    n = len(df)
    Zh = np.zeros((n, K)); Zh[np.where(big)[0], lab] = 1
    res, ed, pdiff = event_vs_placebos(Zh, ok)
    out["covid_test_hard"] = res
    out["covid_share_change_pts"] = [dict(community=c, change=float(100 * ed[c]),
                                          placebo_max_abs=float(100 * np.abs(pdiff[:, c]).max()),
                                          beyond_all_placebos=bool(abs(ed[c]) > np.abs(pdiff[:, c]).max()))
                                     for c in range(K)]

    # --- Mixed-SCORE ---
    keep = np.linalg.norm(R, axis=1) <= np.quantile(np.linalg.norm(R, axis=1), 0.98)
    km = KMeans(10 * K, n_init=4, random_state=SEED).fit(R[keep])
    V = km.cluster_centers_[successive_projection(km.cluster_centers_, K)]
    Wb = barycentric(R, V)
    b1 = 1 / np.sqrt(vals[0] + ((V ** 2) * vals[1:K]).sum(1))   # Mixed-SCORE: b1(k) = [l1 + v_k' diag(l2..lK) v_k]^-1/2
    Pi = Wb / b1
    Pi /= Pi.sum(1, keepdims=True)
    # name each vertex after the hard community it overlaps most (Hungarian on mean membership)
    M = np.vstack([Pi[lab == c].mean(0) for c in range(K)])
    rr, cc = linear_sum_assignment(-M)
    Pi = Pi[:, cc]
    purity = Pi.max(1)
    ent = -(Pi * np.log(np.clip(Pi, 1e-12, None))).sum(1)
    # compare with Topic-SCORE: correlate membership columns with theme weights, Hungarian match
    Wt = W_theme[big]
    Cm = np.corrcoef(Pi.T, Wt.T)[:K, K:]
    r2, c2 = linear_sum_assignment(-Cm)
    out["mixed"] = dict(mean_purity=float(purity.mean()), share_pure_over_0_8=float((purity > .8).mean()),
                        share_mixed_under_0_5=float((purity < .5).mean()),
                        agrees_with_hard_label=float((Pi.argmax(1) == lab).mean()),
                        vertex_to_community_overlap=M[rr, cc].round(3).tolist(),
                        matched_theme_corr=[dict(community=int(a), theme=theme_names[b], r=float(Cm[a, b]))
                                            for a, b in zip(r2, c2)],
                        theme_ent_corr=float(np.corrcoef(ent, -(Wt * np.log(np.clip(Wt, 1e-12, None))).sum(1))[0, 1]))
    Zm = np.zeros((n, K)); Zm[big] = Pi
    out["covid_test_mixed"] = event_vs_placebos(Zm, ok)[0]
    E_full = np.zeros(n); E_full[big] = ent
    out["covid_entropy_change"] = scalar_vs_placebos(E_full, ok)
    out["covid_entropy_change"]["note"] = "negative = posts purer (more single-type) in spring 2020 than 2019"

    json.dump(out, open(os.path.join(OUT, f"community_posts{SFX}.json"), "w"), indent=1)
    pd.DataFrame(dict(month=[str(m) for m in monthly(Zh, ok).index]))  # noqa: B018
    tl = monthly(Zh, ok); tl.index = tl.index.astype(str)
    tl.columns = [f"c{c}" for c in range(K)]
    tl["mix_entropy"] = pd.Series(E_full[ok]).groupby(month[ok]).mean().values
    tl.to_csv(os.path.join(OUT, f"community_monthly{SFX}.csv"))
    figures(out, tl, lab, th, M, Cm)
    print(json.dumps({k: out[k] for k in ("network", "baseline_spectral", "vs_themes", "covid_test_hard",
                                          "covid_test_mixed", "covid_entropy_change")}, indent=1)[:4000])
    for c in comms:
        print(c["id"], f"{100*c['share']:.1f}%", c["top_theme"], f"{c['top_theme_share']:.2f}",
              f"Q={c['question_share']:.2f}", c["words"])
    print(out["covid_share_change_pts"])
    print({k: v for k, v in out["mixed"].items() if k != "vertex_to_community_overlap"})


def label(c):
    return f"C{c['id']}: " + ", ".join(c["words"][:3])


def figures(out, tl, lab, th, M, Cm):
    comms = out["score"]["communities"]
    # timeline
    fig, axes = plt.subplots(3, 4, figsize=(16, 9), sharex=True)
    x = pd.PeriodIndex(tl.index, freq="M").to_timestamp()
    for c, ax in enumerate(axes.ravel()):
        y = 100 * tl[f"c{c}"]
        ax.plot(x, y, color="#2a7f62", lw=.7, alpha=.35)
        ax.plot(x, y.rolling(3, center=True).mean(), color="#2a7f62", lw=2)
        ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2020-07-01"), color="crimson", alpha=.08)
        ch = out["covid_share_change_pts"][c]
        ax.set_title(f"{label(comms[c])}\n{ch['change']:+.1f} pts" + (" *" if ch["beyond_all_placebos"] else ""),
                     fontsize=9)
        ax.xaxis.set_major_locator(matplotlib.dates.YearLocator())
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
        ax.grid(alpha=.3)
    fig.suptitle("Dream-type communities (SCORE on the post network): monthly share, %. "
                 "Red = Mar-Jun 2020. * = change beyond all 11 placebo years", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"community_timeline{SFX}.png"), dpi=130); plt.close(fig)

    # communities vs themes
    ct = pd.crosstab(lab, th, normalize="index").reindex(columns=range(K), fill_value=0)
    fig, axes = plt.subplots(1, 2, figsize=(17, 6.5))
    for ax, mat, ttl in [(axes[0], ct.values, f"Hard communities vs largest theme (ARI {out['vs_themes']['ari']:.2f})"),
                         (axes[1], Cm, "Mixed-SCORE memberships vs theme weights (correlation)")]:
        im = ax.imshow(mat, cmap="Greens" if ax is axes[0] else "RdBu_r",
                       vmin=0 if ax is axes[0] else -.6, vmax=None if ax is axes[0] else .6, aspect="auto")
        ax.set_yticks(range(K)); ax.set_yticklabels([label(c) for c in comms], fontsize=8)
        ax.set_xticks(range(K)); ax.set_xticklabels(theme_names, rotation=60, ha="right", fontsize=8)
        ax.set_title(ttl, fontsize=10); fig.colorbar(im, ax=ax, shrink=.7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"community_vs_themes{SFX}.png"), dpi=130); plt.close(fig)

    # COVID vs placebos
    tests = [("covid_test_hard", "Community shares\n(hard SCORE)"), ("covid_test_mixed", "Mixed memberships\n(Mixed-SCORE)")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))
    for ax, (k, t) in zip(axes, tests):
        r = out[k]
        ax.scatter(np.zeros(len(r["placebo_values"])) + np.random.default_rng(0).uniform(-.1, .1, len(r["placebo_values"])),
                   r["placebo_values"], color="#888", label="placebo years")
        ax.scatter([0], [r["event"]], color="crimson", s=80, marker="D", label="COVID spring 2020")
        ax.set_xticks([]); ax.set_title(f"{t}: beats {r['beats_n_placebos']}/{r['n_placebos']}", fontsize=10)
        ax.set_ylabel("shift z-score"); ax.grid(alpha=.3)
    r = out["covid_entropy_change"]
    ax = axes[2]
    ax.scatter(np.random.default_rng(0).uniform(-.1, .1, len(r["placebo_values"])), r["placebo_values"], color="#888")
    ax.scatter([0], [r["event"]], color="crimson", s=80, marker="D")
    ax.axhline(0, color="k", lw=.5); ax.set_xticks([])
    ax.set_title(f"Mixedness change (entropy)\nlower than {r['n_lower_than_event']}/{r['n_placebos']} placebos",
                 fontsize=10)
    axes[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"community_covid{SFX}.png"), dpi=130); plt.close(fig)


# ---------------- 3. word network ----------------
def ppmi(Xb, min_count):
    C = (Xb.T @ Xb).toarray().astype(np.float64)
    n = Xb.shape[0]
    d = np.diag(C).copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        P = np.log(C * n / np.outer(d, d))
    P[(C < min_count) | ~np.isfinite(P)] = 0
    np.fill_diagonal(P, 0)
    return np.clip(P, 0, None), C


def words_net(V=2000, k=20):
    Xb = (X > 0).astype(np.float64).tocsr()
    dfreq = np.asarray(Xb.sum(0)).ravel()
    cols = np.argsort(-dfreq)[:V]
    vv = vocab[cols]
    Xv = Xb[:, cols].tocsr()
    P, _ = ppmi(Xv, 60)
    nb = np.argsort(-P, axis=1)[:, :k]
    A = sp.csr_matrix((np.ones(V * k), (np.repeat(np.arange(V), k), nb.ravel())), shape=(V, V))
    A = ((A + A.T) > 0).astype(np.float64)
    big = connected_components(A, directed=False)[1]
    big = big == np.bincount(big).argmax()
    Ab = A[big][:, big].tocsr()
    vals, vecs = top_eigs(Ab, K)
    lab = kmeans(score_ratios(vecs, K), K)
    words_b = vv[big]
    deg = np.asarray(Ab.sum(1)).ravel()
    # Topic-SCORE theme of each word: theme with largest (column-normalized) weight on it
    tv = {str(w): i for i, w in enumerate(TH["vocab"])}
    At = TH["A"]
    tlab = np.array([int((At[tv[str(w)]] / At.sum(0)).argmax()) if str(w) in tv else -1 for w in words_b])
    has = tlab >= 0
    comms = []
    for c in np.argsort(-np.bincount(lab)):
        m = lab == c
        tc = np.bincount(tlab[m & has], minlength=K)
        comms.append(dict(size=int(m.sum()), hub_words=[str(w) for w in words_b[m][np.argsort(-dfreq[cols][big][m])[:12]]],
                          top_theme=theme_names[int(tc.argmax())], top_theme_share=float(tc.max() / max(tc.sum(), 1))))
    # yearly link strength: PMI per year among the same words
    years = df.date.dt.year.values
    Py = {y: ppmi(Xv[years == y], 15) for y in (2018, 2019, 2020, 2021)}
    vb = np.where(big)[0]
    within = {}
    for i, c in enumerate(np.argsort(-np.bincount(lab))):
        idx = vb[lab == c]
        within[i] = {y: float(Py[y][0][np.ix_(idx, idx)][Py[y][1][np.ix_(idx, idx)] >= 15].mean()) for y in Py}
    for i, c in enumerate(comms):
        w = within[i]
        c["within_pmi_by_year"] = {str(y): round(v, 3) for y, v in w.items()}
        c["change_2019_2020"] = round(w[2020] - w[2019], 3)
        c["change_2018_2019"] = round(w[2019] - w[2018], 3)
    # links that strengthened: PMI averaged over 2020-21 minus 2018-19 (two years each side, so one odd
    # year cannot drive it), vs the normal-year change 2018 -> 2019
    with np.errstate(divide="ignore", invalid="ignore"):
        L = {y: np.log(Py[y][1] * (years == y).sum() / np.outer(np.diag(Py[y][1]), np.diag(Py[y][1]))) for y in Py}
    D = (L[2020] + L[2021]) / 2 - (L[2018] + L[2019]) / 2
    D0 = L[2019] - L[2018]
    okp = np.all([Py[y][1] >= 30 for y in Py], axis=0)
    covid_cols = np.array([str(w) in covid_words for w in vv])
    okp &= ~covid_cols[:, None] & ~covid_cols[None, :]
    iu = np.where(np.triu(okp, 1))
    dd = D[iu]
    top = np.argsort(-dd)[:20]
    gained = [dict(pair=f"{vv[iu[0][t]]} + {vv[iu[1][t]]}", pmi_change_2020_21_vs_2018_19=round(float(dd[t]), 3),
                   pmi_change_18_19=round(float(D0[iu[0][t], iu[1][t]]), 3)) for t in top]
    dd0 = (L[2019] - L[2018])[iu]
    out = dict(V=int(big.sum()), k=k, edges=int(Ab.nnz // 2), modularity=modularity(Ab, lab),
               ari_vs_topic_score=float(ARI(lab[has], tlab[has])), nmi_vs_topic_score=float(NMI(lab[has], tlab[has])),
               sd_pair_change_2yr=float(np.nanstd(dd)), sd_pair_change_18_19=float(np.nanstd(dd0)),
               n_pairs=int(len(dd)),
               communities=comms, strongest_new_links_2020=gained)
    json.dump(out, open(os.path.join(OUT, "community_words.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("communities", "strongest_new_links_2020")}, indent=1))
    for c in comms:
        print(c["size"], c["top_theme"], f"{c['top_theme_share']:.2f}", c["change_2018_2019"], c["change_2019_2020"],
              c["hub_words"][:8])
    for g in gained[:12]:
        print(g)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("posts", "all"):
        posts_and_mixed()
    if stage in ("words", "all"):
        words_net()
