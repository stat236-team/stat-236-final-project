"""Act 3 extensions (aggregates only). Each part is a sub-command:

    python act3_extensions.py pcdiag    # why the PC-adjusted HC fails here (diagnostic)
    python act3_extensions.py recent    # post-2023 placebos at COVID's exact sample sizes
    python act3_extensions.py power     # detection-power simulation: rare/strong vs dense/weak shifts
    python act3_extensions.py robust    # robustness: window length, vocabulary threshold, alpha0; nightmare/flair check
    python act3_extensions.py web       # aggregate JSON for the website's COVID panel
    python act3_extensions.py control   # same COVID test on a control subreddit (r/Vent)

Uses the design of act3_change.py (one post per author per month, fixed vocabulary, presence,
length-standardized per-word z-scores, HC+). Writes to results/act3/.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import act3_change as A  # noqa: E402
from hc import hc_stat  # noqa: E402
from hc_adjusted import DriftModel, hc_empirical_null, two_sided  # noqa: E402

OUT = A.OUT
COVID = ("2020-03", "2019-03")


def load_period(start=None, end=A.PERIOD_A_END, vocab=None, df=None):
    """Clean posts in [start, end), one per author per month; presence matrix on a fixed vocabulary."""
    c = A.load_clean() if df is None else df
    if start is not None:
        c = c[c.date >= pd.Timestamp(start, tz="UTC")]
    if end is not None:
        c = c[c.date < pd.Timestamp(end, tz="UTC")]
    c = c.copy()
    if vocab is None:
        return A.build(c)
    rng = np.random.default_rng(A.SEED)
    c = c.assign(_r=rng.random(len(c)))
    keep = c.author.isna() | ~c.sort_values("_r").duplicated(["author", "month"]).reindex(c.index)
    c = c[keep].drop(columns="_r").reset_index(drop=True)
    from sklearn.feature_extraction.text import CountVectorizer
    vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True, vocabulary=list(vocab))
    X = vec.transform(c.low).tocsr().astype(np.float32)
    bins = pd.qcut(c.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
    masks = {"narrative": c.low.str.contains(A.NARRATIVE).to_numpy(),
             "not_question": ~c.low.str.contains(A.QUESTION).to_numpy()}
    return c, X, np.asarray(vocab), bins, masks


def placebo_starts(months, lag=1, last_start="2019-11"):
    first, last = months[0], months[-1]
    return [s for s in months if A.add_months(s, -12 * lag) >= first and s <= last_start
            and A.months_between(s, last) >= A.WIN - 1]


def save(name, obj):
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)
    print("wrote", path)


# --------------------------------------------------------------------------------------
def pcdiag():
    """The PC-adjusted HC estimates each word's leftover variance (var0) from the placebo
    z-vectors. With overlapping 4-month windows the 35 placebos are strongly correlated,
    so after removing K directions var0 is underestimated (in-sample) and the residuals of
    a *new* comparison look extreme. Compare in-sample var0 with the out-of-sample
    (leave-one-out) residual variance."""
    c, X, vocab, bins, masks = A.build(A.load_clean().query("date < @pd.Timestamp(@A.PERIOD_A_END, tz='UTC')"))
    months, mi, C, N = A.cell_counts(c, X, bins)
    starts = placebo_starts(months)
    Z = np.array([A.zscores(C, N, mi, A.window(s), A.window(A.add_months(s, -12)))[0] for s in starts])
    corr = np.corrcoef(Z)
    off = corr[~np.eye(len(Z), dtype=bool)]
    # effective number of independent placebos from the eigenvalues of the correlation matrix
    ev = np.linalg.eigvalsh(corr)
    m_eff = float(ev.sum() ** 2 / (ev ** 2).sum())
    out = {"n_placebos": int(len(Z)), "mean_pairwise_corr": round(float(off.mean()), 3),
           "corr_lag1_window_starts": round(float(np.mean([corr[i, i + 1] for i in range(len(Z) - 1)])), 3),
           "effective_n_placebos": round(m_eff, 1), "by_K": {}}
    for K in A.K_DRIFT:
        ratios, floored = [], []
        for i in range(len(Z)):
            model = DriftModel(np.delete(Z, i, axis=0))
            V = model.eigvecs[:K]
            resid = Z[i] - V.T @ (V @ Z[i])
            var0 = model.diag - (model.eigvals[:K, None] * V ** 2).sum(0)
            floor = 1e-3 * np.median(model.diag)
            floored.append(float((var0 < floor).mean()))
            ratios.append(float(np.median(resid ** 2 / np.maximum(var0, floor))))
        med = float(np.median(ratios))
        out["by_K"][f"K={K}"] = {"median_out_of_sample_resid2_over_var0": round(med, 2),
                                 "expected_if_calibrated(chi2_1 median)": 0.455,
                                 "variance_inflation": round(med / 0.455, 2),
                                 "share_words_var0_floored": round(float(np.mean(floored)), 4)}
    # tails: standardized out-of-sample residuals of each placebo (what HC actually looks at)
    tails = {}
    for K in A.K_DRIFT:
        q999, frac5, top_words_ = [], [], {}
        for i in range(len(Z)):
            model = DriftModel(np.delete(Z, i, axis=0))
            zs = model.adjust(Z[i], K)
            q999.append(float(np.quantile(np.abs(zs), 0.999)))
            frac5.append(float((np.abs(zs) > 5).mean()))
            for j in np.argsort(-np.abs(zs))[:3]:
                top_words_[str(vocab[j])] = top_words_.get(str(vocab[j]), 0) + 1
        diag_all = DriftModel(Z).diag
        tails[f"K={K}"] = {"median_q999_abs_z": round(float(np.median(q999)), 1),
                           "median_share_abs_z_gt5": round(float(np.median(frac5)), 4),
                           "expected_share_abs_z_gt5_if_N01": 5.7e-07,
                           "most_frequent_extreme_words": sorted(top_words_, key=top_words_.get, reverse=True)[:10]}
    d = DriftModel(Z).diag
    out["tails"] = tails
    out["placebo_second_moment_diag_quantiles"] = {q: round(float(np.quantile(d, q)), 3) for q in (0.01, 0.1, 0.5, 0.9)}
    out["reading"] = ("Neighbouring placebo windows overlap (r about 0.75), so 35 placebos act like about 10. After removing "
                      "K drift directions estimated from them, the held-out residual variance is larger than the model's "
                      "estimate (variance_inflation > 1, growing with K) because the directions over-fit the few "
                      "independent placebos. Spread over about 8,000 words, z-scores that are 15-40% too wide give huge HC "
                      "values for every held-out comparison, placebo or event. Not a coding error: it needs many more "
                      "independent placebo comparisons (e.g. non-overlapping windows over many more years) or a shrunken variance estimate.")
    save("act3_pc_diagnostic.json", out)
    print(json.dumps(out, indent=1))



# --------------------------------------------------------------------------------------
def pair_stats(c, X, bins, s, b, n1=None, n0=None, rng=None, keepw=None, return_z=False):
    """HC+ (plain and empirical null) for window s vs window b, optionally subsampled to n1 / n0 posts."""
    w1, w0 = A.window(s), A.window(b)
    i1 = np.flatnonzero(c.month.isin(w1).to_numpy())
    i0 = np.flatnonzero(c.month.isin(w0).to_numpy())
    if n1 is not None:
        i1 = rng.choice(i1, min(n1, len(i1)), replace=False)
        i0 = rng.choice(i0, min(n0, len(i0)), replace=False)
    idx = np.r_[i1, i0]
    months, mi, C, N = A.cell_counts(c.iloc[idx].reset_index(drop=True), X[idx], bins[idx])
    z = A.zscores(C, N, mi, w1, w0)[0]
    if keepw is not None:
        z = z[keepw]
    if return_z:
        return z
    return A.hc_plus(z)[0], float(hc_empirical_null(z)[0]), len(i1), len(i0), float(np.abs(z).max()), int((np.abs(z) > 5).sum())


def recent():
    """(a) COVID shrunk to the typical pre-COVID placebo size vs the pre-COVID placebos;
    (b) post-2023 ordinary year-pairs (within Period B) subsampled to COVID's exact sizes vs COVID."""
    rng = np.random.default_rng(A.SEED + 7)
    full = A.load_clean()
    cA, XA, vocab, binsA, _ = A.build(full[full.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")].copy())
    pan = ~np.isin(vocab, list(A.EVENT_WORDS["pandemic"]))
    monthsA = sorted(cA.month.unique())
    # placebo sizes and statistics at natural size (Period A, pre-COVID)
    pl = []
    for s in placebo_starts(monthsA):
        H, He, n1, n0, mz, n5 = pair_stats(cA, XA, binsA, s, A.add_months(s, -12))
        Hr, Her = pair_stats(cA, XA, binsA, s, A.add_months(s, -12), keepw=pan)[:2]
        pl.append({"start": s, "n1": n1, "n0": n0, "HC": H, "HC_en": He, "HC_rm": Hr, "HC_en_rm": Her, "maxz": mz, "n_z_gt5": n5})
    pl = pd.DataFrame(pl)
    cov = pair_stats(cA, XA, binsA, *COVID)
    cov_rm = pair_stats(cA, XA, binsA, *COVID, keepw=pan)
    n1m, n0m = int(pl.n1.median()), int(pl.n0.median())
    shrunk = [pair_stats(cA, XA, binsA, *COVID, n1=n1m, n0=n0m, rng=rng) for _ in range(20)]
    shrunk_rm = [pair_stats(cA, XA, binsA, *COVID, n1=n1m, n0=n0m, rng=rng, keepw=pan) for _ in range(20)]
    beats = lambda v, ref: float((np.asarray(v)[:, None] > np.asarray(ref)[None, :]).all(1).mean())
    out = {"pre_covid_placebos": {"n": int(len(pl)), "median_sizes": [n1m, n0m],
                                  "size_range_event_window": [int(pl.n1.min()), int(pl.n1.max())],
                                  "HC_max": round(float(pl.HC.max()), 2), "HC_en_max": round(float(pl.HC_en.max()), 2),
                                  "HC_rm_max": round(float(pl.HC_rm.max()), 2), "HC_en_rm_max": round(float(pl.HC_en_rm.max()), 2)},
           "covid_natural_size": {"sizes": [cov[2], cov[3]], "HC": round(cov[0], 2), "HC_en": round(cov[1], 2),
                                  "HC_rm": round(cov_rm[0], 2), "HC_en_rm": round(cov_rm[1], 2)},
           "a_covid_shrunk_to_median_placebo_size": {
               "reps": 20, "HC_range": [round(min(x[0] for x in shrunk), 2), round(max(x[0] for x in shrunk), 2)],
               "HC_en_range": [round(min(x[1] for x in shrunk), 2), round(max(x[1] for x in shrunk), 2)],
               "share_reps_beating_all_placebos_HC": beats([x[0] for x in shrunk], pl.HC),
               "share_reps_beating_all_placebos_HC_en": beats([x[1] for x in shrunk], pl.HC_en),
               "pandemic_words_removed_share_beating_all_HC_en": beats([x[1] for x in shrunk_rm], pl.HC_en_rm),
               "largest_single_word_z_range": [round(min(x[4] for x in shrunk), 1), round(max(x[4] for x in shrunk), 1)],
               "share_reps_max_z_beating_all_placebos": beats([x[4] for x in shrunk], pl.maxz),
               "placebo_max_single_word_z": round(float(pl.maxz.max()), 1)}}
    # (b) Period B ordinary year-pairs at COVID's exact sizes (vocabulary fixed from Period A)
    cB, XB, _, binsB, _ = load_period(start=A.PERIOD_A_END, end=None, vocab=vocab, df=full)
    monthsB = sorted(cB.month.unique())
    lastB = monthsB[-1]
    startsB = [s for s in monthsB if A.add_months(s, -12) >= monthsB[0] and A.months_between(s, lastB) >= A.WIN - 1]
    rb = []
    for s in startsB:
        for rep in range(3):
            H, He, n1, n0, mz, n5 = pair_stats(cB, XB, binsB, s, A.add_months(s, -12), n1=cov[2], n0=cov[3], rng=rng)
            Hr, Her = pair_stats(cB, XB, binsB, s, A.add_months(s, -12), n1=cov[2], n0=cov[3], rng=rng, keepw=pan)[:2]
            rb.append({"start": s, "rep": rep, "n1": n1, "n0": n0, "HC": H, "HC_en": He, "HC_rm": Hr, "HC_en_rm": Her,
                       "maxz": mz, "n_z_gt5": n5})
    rb = pd.DataFrame(rb)
    agg = rb.groupby("start")[["HC", "HC_en", "HC_rm", "HC_en_rm", "maxz", "n_z_gt5"]].median()
    out["b_recent_placebos_at_covid_size"] = {
        "period": f"{startsB[0]} .. {startsB[-1]} vs a year earlier (Period B, Jul 2023 - Sep 2026)",
        "n_pairs": int(len(agg)), "reps_per_pair": 3, "sizes": [cov[2], cov[3]],
        "all_pairs_full_size": bool((rb.n1 == cov[2]).all() and (rb.n0 == cov[3]).all()),
        "HC_median_max": [round(float(agg.HC.median()), 2), round(float(agg.HC.max()), 2)],
        "HC_en_median_max": [round(float(agg.HC_en.median()), 2), round(float(agg.HC_en.max()), 2)],
        "covid_HC_rank_among_recent": int((agg.HC >= cov[0]).sum()) + 1,
        "covid_HC_en_rank_among_recent": int((agg.HC_en >= cov[1]).sum()) + 1,
        "pandemic_words_removed": {"HC_max": round(float(agg.HC_rm.max()), 2), "HC_en_max": round(float(agg.HC_en_rm.max()), 2),
                                   "covid_HC_rm": round(cov_rm[0], 2), "covid_HC_en_rm": round(cov_rm[1], 2),
                                   "covid_rm_rank_HC": int((agg.HC_rm >= cov_rm[0]).sum()) + 1,
                                   "covid_rm_rank_HC_en": int((agg.HC_en_rm >= cov_rm[1]).sum()) + 1},
        "largest_single_word_z": {"covid": round(cov[4], 1), "covid_words_z_gt5": cov[5],
                                  "recent_median_max": [round(float(agg.maxz.median()), 1), round(float(agg.maxz.max()), 1)],
                                  "recent_words_z_gt5_median_max": [float(agg.n_z_gt5.median()), float(agg.n_z_gt5.max())],
                                  "pre_covid_placebo_max": round(float(pl.maxz.max()), 1)},
        "strongest_recent_pairs": agg.sort_values("HC_en", ascending=False).head(3).round(2).reset_index().to_dict("records")}
    lead = {}
    for s0 in agg.sort_values("HC_en", ascending=False).head(3).index:
        z = pair_stats(cB, XB, binsB, s0, A.add_months(s0, -12), n1=cov[2], n0=cov[3], rng=rng, return_z=True)
        up, down = A.top_words(z, vocab, 10)
        lead[f"{s0} vs {A.add_months(s0, -12)}"] = {"up": up, "down": down}
    out["b_recent_placebos_at_covid_size"]["leading_words_strongest_recent"] = lead
    rb.round(3).to_csv(os.path.join(OUT, "act3_recent_placebos.csv"), index=False)
    save("act3_recent_placebos.json", out)
    print(json.dumps(out, indent=1))


# --------------------------------------------------------------------------------------
def power():
    """Plant shifts of known sparsity (k words) and strength (relative rise r in the share of posts
    containing each word) into a real placebo pair (Mar-Jun 2019 vs Mar-Jun 2018), and record how
    often each statistic beats every pre-COVID placebo: plain HC+, HC+ after the empirical null,
    and the largest single-word |z| (a max / Bonferroni-type test)."""
    rng = np.random.default_rng(A.SEED + 11)
    c, X, vocab, bins, _ = A.build(A.load_clean().query("date < @pd.Timestamp(@A.PERIOD_A_END, tz='UTC')"))
    months, mi, C, N = A.cell_counts(c, X, bins)
    starts = placebo_starts(months)
    ref = {"HC": [], "HC_en": [], "maxz": []}
    for s in starts:
        z = A.zscores(C, N, mi, A.window(s), A.window(A.add_months(s, -12)))[0]
        ref["HC"].append(A.hc_plus(z)[0]); ref["HC_en"].append(float(hc_empirical_null(z)[0])); ref["maxz"].append(float(np.abs(z).max()))
    thr = {k: max(v) for k, v in ref.items()}
    s, b = "2019-03", "2018-03"
    i1 = [mi[m] for m in A.window(s)]
    i0 = [mi[m] for m in A.window(b)]
    x1, n1 = C[i1].sum(0), N[i1].sum(0)
    x0, n0 = C[i0].sum(0), N[i0].sum(0)
    rate = (x1.sum(0) + x0.sum(0)) / (n1.sum() + n0.sum())
    eligible = np.flatnonzero((rate > 0.01) & (rate < 0.2))      # moderately common words
    mi2 = {"E": 0, "B": 1}
    Ks = [3, 10, 30, 100, 300, 1000]
    Rs = [0.1, 0.2, 0.35, 0.5, 1.0, 2.0]
    reps = 10
    rows = []
    for k in Ks:
        for r in Rs:
            hits = {"HC": 0, "HC_en": 0, "maxz": 0}
            for _ in range(reps):
                J = rng.choice(eligible, k, replace=False)
                xe = x1.copy()
                room = np.maximum(n1[:, None] - xe[:, J], 0)
                p_add = np.clip(r * xe[:, J] / np.maximum(room, 1), 0, 1)
                xe[:, J] = xe[:, J] + rng.binomial(room.astype(int), p_add)
                z = A.zscores(np.stack([xe, x0]), np.stack([n1, n0]), mi2, ["E"], ["B"])[0]
                hits["HC"] += A.hc_plus(z)[0] > thr["HC"]
                hits["HC_en"] += float(hc_empirical_null(z)[0]) > thr["HC_en"]
                hits["maxz"] += float(np.abs(z).max()) > thr["maxz"]
            rows.append({"k_words": k, "rel_increase": r, **{f"power_{m}": h / reps for m, h in hits.items()}})
    P = pd.DataFrame(rows)
    P.to_csv(os.path.join(OUT, "act3_power.csv"), index=False)
    out = {"base_pair": f"{s} vs {b} (placebo)", "sizes": [int(n1.sum()), int(n0.sum())],
           "thresholds_max_of_placebos": {k: round(v, 2) for k, v in thr.items()},
           "eligible_words(share of posts 1%-20%)": int(len(eligible)), "reps_per_cell": reps,
           "grid": rows}
    save("act3_power.json", out)
    for m in ["HC", "HC_en", "maxz"]:
        print(f"\npower of {m} (rows: k words, cols: relative increase)")
        print(P.pivot(index="k_words", columns="rel_increase", values=f"power_{m}").to_string())
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    for ax, m, t in zip(axes, ["HC", "HC_en", "maxz"], ["HC+ (plain)", "HC+ (empirical null)", "largest single-word |z|"]):
        M = P.pivot(index="k_words", columns="rel_increase", values=f"power_{m}")
        im = ax.imshow(M.values, origin="lower", cmap="Greys", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(M.columns))); ax.set_xticklabels([f"+{int(x * 100)}%" for x in M.columns], fontsize=7)
        ax.set_yticks(range(len(M.index))); ax.set_yticklabels(M.index, fontsize=7)
        ax.set_title(t, fontsize=9); ax.set_xlabel("rise in share of posts")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                ax.text(j, i, f"{M.values[i, j]:.1f}", ha="center", va="center", fontsize=6,
                        color="white" if M.values[i, j] > 0.5 else "black")
    axes[0].set_ylabel("number of words shifted")
    plt.tight_layout(); plt.savefig(os.path.join(OUT, "act3_power.png"), dpi=150); plt.close()


# --------------------------------------------------------------------------------------
def robust():
    """COVID onset vs pre-COVID placebos under alternative choices: window length, vocabulary
    threshold, HC alpha0; plus whether 'nightmare' / 'recurring' rose only because of new flairs."""
    full = A.load_clean()
    cA_all = full[full.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")].copy()
    pan_words = list(A.EVENT_WORDS["pandemic"])
    rows = []

    def run(label, win=4, min_df=100, alpha0=0.5):
        old = (A.WIN, A.MIN_DF)
        A.WIN, A.MIN_DF = win, min_df
        try:
            c, X, vocab, bins, _ = A.build(cA_all)
            months, mi, C, N = A.cell_counts(c, X, bins)
            keep = ~np.isin(vocab, pan_words)
            stat = lambda z: hc_stat(two_sided(z), alpha0=alpha0)[0]
            pl, ple, plr, pler = [], [], [], []
            for s in placebo_starts(months):
                z = A.zscores(C, N, mi, A.window(s), A.window(A.add_months(s, -12)))[0]
                pl.append(stat(z)); ple.append(float(hc_empirical_null(z, alpha0=alpha0)[0]))
                plr.append(stat(z[keep])); pler.append(float(hc_empirical_null(z[keep], alpha0=alpha0)[0]))
            z = A.zscores(C, N, mi, A.window(COVID[0]), A.window(COVID[1]))[0]
            ev, eve = stat(z), float(hc_empirical_null(z, alpha0=alpha0)[0])
            evr, ever = stat(z[keep]), float(hc_empirical_null(z[keep], alpha0=alpha0)[0])
            rows.append({"variant": label, "vocab": int(len(vocab)), "placebos": len(pl),
                         "HC": round(float(ev), 2), "placebo_max": round(float(max(pl)), 2), "beats_all": bool(ev > max(pl)),
                         "HC_en": round(eve, 2), "placebo_max_en": round(float(max(ple)), 2), "beats_all_en": bool(eve > max(ple)),
                         "rm_beats_all": bool(evr > max(plr)), "rm_beats_all_en": bool(ever > max(pler))})
            print(rows[-1], flush=True)
        finally:
            A.WIN, A.MIN_DF = old

    run("main (4-month windows, df>=100, alpha0=0.5)")
    for w in (2, 3, 6):
        run(f"{w}-month windows", win=w)
    for d in (50, 200):
        run(f"vocabulary df>={d}", min_df=d)
    for a0 in (0.25, 0.75):
        run(f"alpha0={a0}", alpha0=a0)
    out = {"covid_onset_robustness": rows}
    # nightmare / recurring: posts using the word, by flair, before vs after the Oct 2020 flair change
    c = cA_all.copy()
    fl = c.flair.fillna("")
    c["period"] = np.where(c.date < pd.Timestamp("2020-10-01", tz="UTC"), "2019-01..2020-09", "2020-10..2023-06")
    c = c[c.date >= pd.Timestamp("2019-01-01", tz="UTC")]
    fl = c.flair.fillna("")
    res = {}
    for word, flair in [("nightmare", "Nightmare"), ("recurring", "Recurring")]:
        has = c.low.str.contains(rf"\b{word}s?\b")
        tagged = fl.str.contains(flair, case=False)
        g = pd.DataFrame({"period": c.period, "has": has, "tagged": tagged})
        res[word] = {p: {"share_all_posts": round(float(d.has.mean()), 4),
                         "share_flair_tagged_posts": round(float(d.tagged.mean()), 4),
                         "share_among_posts_without_that_flair": round(float(d[~d.tagged].has.mean()), 4)}
                     for p, d in g.groupby("period")}
    out["nightmare_recurring_by_flair"] = res
    save("act3_robustness.json", out)
    print(json.dumps(res, indent=1))


# --------------------------------------------------------------------------------------
def web():
    """One aggregate JSON for the website's COVID panel (no post text, authors or IDs)."""
    full = A.load_clean()
    pats = {"pandemic": r"\b(?:covid|coronavirus|pandemic|quarantine\w*|lockdowns?|virus)\b",
            "war": r"\b(?:war|soldiers?|nuclear|bombs?|invasion|russian?|ukrain\w*|putin)\b"}
    m = full.groupby("month")
    monthly = {"month": sorted(full.month.unique()),
               "clean_posts": m.size().astype(int).tolist()}
    for k, p in pats.items():
        monthly[f"{k}_share"] = full.low.str.contains(p).groupby(full.month).mean().round(4).tolist()
    W = pd.read_csv(os.path.join(OUT, "act3_by_window.csv"))
    Wa = W[(W["filter"] == "all clean posts") & (W.lag_years == 1)].sort_values("start")
    res = json.load(open(os.path.join(OUT, "act3_results.json")))
    rec = json.load(open(os.path.join(OUT, "act3_recent_placebos.json")))
    pw = json.load(open(os.path.join(OUT, "act3_power.json")))
    ev = res["events"]["all clean posts"]["COVID onset: Mar-Jun 2020 vs 2019"]
    panel = {
        "note": "Aggregates only. Period A = Jan 2016 - Jun 2023; after July 2023 the archive keeps later-deleted posts, so compare directions only across that line.",
        "archive_change": "2023-07",
        "monthly": monthly,
        "hc_over_time": {"start": Wa.start.tolist(), "HC_plus": Wa.HC_plus.tolist(), "HC_empirical_null": Wa.HC_empirical_null.tolist(),
                         "placebo": Wa.placebo.tolist()},
        "covid_onset": {"HC_plus": ev["HC_plus"], "placebo_max": ev["placebo_HC_plus_median_max"][1],
                        "HC_empirical_null": ev["HC_empirical_null"], "placebo_max_empirical_null": ev["placebo_HC_empirical_null_max"],
                        "words_up": ev["top_up"][:8], "words_down": ev["top_down"][:8],
                        "without_pandemic_words": {"HC_empirical_null": ev["event_words_removed"]["HC_empirical_null"],
                                                   "p": ev["event_words_removed"]["placebo_p_empirical_null"]}},
        "spot_the_event_game": {
            "explain": "Each bar is one year-over-year comparison at the same sample size as COVID onset. One is COVID; the others are ordinary years (2024-2026). Largest single-word z picks COVID out; HC+ does not.",
            "covid": {"largest_single_word_z": rec["b_recent_placebos_at_covid_size"]["largest_single_word_z"]["covid"],
                      "HC_plus": rec["covid_natural_size"]["HC"]},
            "ordinary_years": pd.read_csv(os.path.join(OUT, "act3_recent_placebos.csv")).groupby("start")[["HC", "maxz"]]
                                .median().round(2).reset_index().rename(columns={"HC": "HC_plus", "maxz": "largest_single_word_z"}).to_dict("records")},
        "power_grid": pw["grid"],
    }
    save("web_covid_panel.json", panel)


# --------------------------------------------------------------------------------------
def control(sub="vent", n_common=2500):
    """Same COVID-onset test on a control subreddit (r/Vent: first-person emotional posts, no dreams).
    (1) Each subreddit at a common window size (n_common posts per window), event vs. its own pre-COVID
        placebos, with and without pandemic words.
    (2) Do the two subreddits shift together? Correlation of their word z-scores at COVID onset
        (pandemic words removed) vs. the same correlation for placebo year-pairs."""
    import check_data
    old_raw = check_data.RAW
    check_data.RAW = os.path.join(A.ROOT, "data", sub, "raw")
    try:
        df = check_data.load()
    finally:
        check_data.RAW = old_raw
    df = df[~df.removed & (df.n_words >= 30)].copy()
    df["low"] = df.text.str.lower().str.replace("\u2019", "'", regex=False)
    full = A.load_clean()
    _, _, vocab, _, _ = A.build(full[full.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")].copy())
    pan = ~np.isin(vocab, list(A.EVENT_WORDS["pandemic"]))
    subs = {"Dreams": load_period(start="2017-01-01", end="2021-07-01", vocab=vocab, df=full),
            sub: load_period(start="2017-01-01", end="2021-07-01", vocab=vocab, df=df)}
    size = {k: v[0].groupby("month").size() for k, v in subs.items()}
    wsize = lambda k, s0: int(sum(size[k].get(m, 0) for m in A.window(s0)))
    months = sorted(set(size["Dreams"].index) & set(size[sub].index))
    pl = [(s0, A.add_months(s0, -12)) for s0 in months
          if s0 <= "2019-11" and A.add_months(s0, -12) >= months[0]
          and min(wsize(k, s0) for k in subs) >= n_common and min(wsize(k, A.add_months(s0, -12)) for k in subs) >= n_common]
    rng = np.random.default_rng(A.SEED + 21)
    out = {"control": f"r/{sub}", "posts_control_clean_dedup": int(len(subs[sub][0])), "common_window_size": n_common,
           "placebos": [f"{x} vs {y}" for x, y in pl], "n_placebos": len(pl)}
    for name, (c, X, _, bins, _) in subs.items():
        res = {}
        for lbl, keepw in [("all words", None), ("pandemic words removed", pan)]:
            ev = [pair_stats(c, X, bins, *COVID, n1=n_common, n0=n_common, rng=rng, keepw=keepw) for _ in range(10)]
            ref = [pair_stats(c, X, bins, x, y, n1=n_common, n0=n_common, rng=rng, keepw=keepw) for x, y in pl]
            res[lbl] = {"covid_HC_median": round(float(np.median([e[0] for e in ev])), 2),
                        "covid_HC_en_median": round(float(np.median([e[1] for e in ev])), 2),
                        "covid_maxz_median": round(float(np.median([e[4] for e in ev])), 2),
                        "placebo_HC_max": round(float(max(r[0] for r in ref)), 2),
                        "placebo_HC_en_max": round(float(max(r[1] for r in ref)), 2),
                        "placebo_maxz_max": round(float(max(r[4] for r in ref)), 2),
                        "share_reps_beating_all_HC": float(np.mean([e[0] > max(r[0] for r in ref) for e in ev])),
                        "share_reps_beating_all_HC_en": float(np.mean([e[1] > max(r[1] for r in ref) for e in ev])),
                        "share_reps_beating_all_maxz": float(np.mean([e[4] > max(r[4] for r in ref) for e in ev]))}
        z = pair_stats(c, X, bins, *COVID, keepw=pan, return_z=True)
        res["leading_words_without_pandemic_words_natural_size"] = dict(zip(["up", "down"], A.top_words(z, vocab[pan], 10)))
        out[name] = res
    # (2) shared shift: correlation of word z-scores between subreddits, event vs placebos (natural sizes)
    zz = lambda k, x, y: pair_stats(subs[k][0], subs[k][1], subs[k][3], x, y, keepw=pan, return_z=True)
    corr = lambda x, y: float(np.corrcoef(zz("Dreams", x, y), zz(sub, x, y))[0, 1])
    c_ev = corr(*COVID)
    c_pl = [corr(x, y) for x, y in pl]
    zd, zv = zz("Dreams", *COVID), zz(sub, *COVID)
    both_up = [str(w) for w in vocab[pan][np.argsort(-(np.minimum(zd, zv)))][:10]]
    both_down = [str(w) for w in vocab[pan][np.argsort(np.maximum(zd, zv))][:10]]
    out["shared_shift"] = {"corr_covid_onset_pandemic_words_removed": round(c_ev, 3),
                           "corr_placebos_median_max": [round(float(np.median(c_pl)), 3), round(float(max(c_pl)), 3)],
                           "covid_corr_beats_all_placebos": bool(c_ev > max(c_pl)),
                           "words_rising_in_both": both_up, "words_falling_in_both": both_down}
    save("act3_control_vent.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pcdiag"
    t0 = time.time()
    globals()[cmd]()
    print(f"{cmd} done in {time.time() - t0:.0f}s")
