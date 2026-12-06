"""Act 3 extensions (aggregates only). Each part is a sub-command:

    python act3_extensions.py pcdiag    # why the PC-adjusted HC fails here (diagnostic)
    python act3_extensions.py recent    # post-2023 placebos at COVID's exact sample sizes
    python act3_extensions.py power     # detection-power simulation: rare/strong vs dense/weak shifts
    python act3_extensions.py robust    # robustness: window length, vocabulary threshold, alpha0; nightmare/flair check
    python act3_extensions.py web       # aggregate JSON for the website's COVID panel
    python act3_extensions.py control   # same COVID test on a control subreddit (r/Vent)
    python act3_extensions.py figure    # main report figure (Fig. 4.1, Period A only; run act3_lfdr.py first)
    python act3_extensions.py tables    # appendix tables: results/act3/A_act3_tables.md
    python act3_extensions.py context   # pandemic words: waking-life context or dream content?
    python act3_extensions.py ai_markers  # AI-writing markers 2016-2026, with alternative explanations
    python act3_extensions.py eerie     # would a naive 2025-26 analysis say dreams got eerier?
    python act3_extensions.py vent_ai   # AI-writing markers in r/Dreams vs r/Vent (Mar-Jun each year)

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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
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
    ai_m = os.path.join(OUT, "ai_markers_monthly.csv")
    if os.path.exists(ai_m):
        M = pd.read_csv(ai_m, index_col=0)
        panel["ai_markers_monthly"] = {"month": M.index.tolist(), **{k: M[k].round(4).tolist() for k in ["em_dash", "genuinely", "double_hyphen"]}}
        panel["ai_markers_note"] = "Share of posts with an em dash / 'genuinely' / typed '--' (length-adjusted). ChatGPT released 2022-11-30."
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
            res[lbl + " (placebo values)"] = {"HC": [round(r[0], 2) for r in ref], "HC_en": [round(r[1], 2) for r in ref],
                                              "maxz": [round(r[4], 2) for r in ref]}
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



# --------------------------------------------------------------------------------------
def figure():
    """Main Section 4 figure (results/act3/fig_act3_main.png), Period A only, from saved results only.
    Needs act3_results.json, act3_lfdr.json, act3_control_vent.json and web_covid_panel.json."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, MUTED, GRID, GREY = "#1b1d1c", "#686b66", "#e4e2dc", "#a3a39e"
    DREAMS, VENT = "#7b61e8", "#e0573f"          # validated pair (light surface)
    plt.rcParams.update({"font.size": 7.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                         "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})
    web = json.load(open(os.path.join(OUT, "web_covid_panel.json")))
    lf = json.load(open(os.path.join(OUT, "act3_lfdr.json")))
    res = json.load(open(os.path.join(OUT, "act3_results.json")))["events"]["all clean posts"]
    ctl = json.load(open(os.path.join(OUT, "act3_control_vent.json")))
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 4.9))
    ax = axs.ravel()

    # (a) share of posts naming the pandemic, Period A only
    mon = pd.Series(web["monthly"]["month"])
    keep = (mon < "2023-07").to_numpy()
    m = pd.to_datetime(mon[keep] + "-01").reset_index(drop=True)
    y = np.array(web["monthly"]["pandemic_share"])[keep] * 100
    a = ax[0]
    a.plot(m, y, color=DREAMS, lw=1.8)
    i = int(np.argmax(y))
    a.plot(m.iloc[i], y[i], "o", ms=5, color=DREAMS, mec="white", mew=1.2)
    a.annotate(f"{y[i]:.1f}% in {m.iloc[i]:%b %Y}", (m.iloc[i], y[i]), xytext=(7, -2), textcoords="offset points",
               fontsize=7, color=INK)
    a.annotate("0.1-0.5% every month,\n2016-2019", (pd.Timestamp("2017-07-01"), 0.4), xytext=(0, 20),
               textcoords="offset points", fontsize=7, color=MUTED, ha="center")
    a.set_ylabel("% of posts naming the pandemic")
    a.set_ylim(0, 6.8)
    a.grid(axis="y", color=GRID, lw=0.7); a.set_axisbelow(True)
    a.set_title("a  The pandemic entered dream posts as words", loc="left", fontsize=8, color=INK)

    # (b) COVID onset vs the 35 pre-COVID placebo pairs: largest single word vs broad shift
    b = ax[1]
    pl = pd.DataFrame(lf["placebos_lag1"])
    dr = pd.DataFrame(lf["covid_onset_at_placebo_size"]["per_draw"])
    b.scatter(pl.HC_plus, pl.max_abs_z, s=22, color=GREY, edgecolor="white", lw=0.8, zorder=2, label="35 placebo year-pairs")
    b.scatter(dr.HC_plus, dr.max_abs_z, s=18, facecolor="white", edgecolor=DREAMS, lw=1, zorder=3,
              label="COVID onset at placebo size (20 draws)")
    ev = res["COVID onset: Mar-Jun 2020 vs 2019"]
    cz = max(abs(w["z"]) for w in lf["events"]["COVID onset: Mar-Jun 2020 vs 2019"]["all_words"]["words"])
    b.scatter([ev["HC_plus"]], [cz], s=55, color=DREAMS, edgecolor="white", lw=1.2, zorder=4, label="COVID onset, full size")
    b.set_xlabel("broad shift across words (HC+)")
    b.set_ylabel("largest single-word change (|z|)")
    b.set_xlim(0, 12); b.set_ylim(0, 12)
    b.legend(frameon=False, fontsize=6.5, loc="upper left")
    b.grid(color=GRID, lw=0.7); b.set_axisbelow(True)
    b.set_title("b  Unique in its top words, not in its breadth", loc="left", fontsize=8, color=INK)

    # (c) words flagged by local FDR, each event vs its placebos, with and without the event vocabulary
    c = ax[2]
    labels = [("COVID onset\n2020 vs 2019", "COVID onset: Mar-Jun 2020 vs 2019"),
              ("COVID 2 yrs on\n2021 vs 2019", "COVID, two years on: Mar-Jun 2021 vs 2019"),
              ("Ukraine\n2022 vs 2021", "Ukraine invasion: Mar-Jun 2022 vs 2021"),
              ("Ukraine\n2022 vs 2019", "Ukraine invasion: Mar-Jun 2022 vs 2019 (skips COVID years)")]
    w = 0.36
    for k, (part, col, lab) in enumerate([("all_words", DREAMS, "all words"),
                                          ("event_words_removed", GREY, "event words removed")]):
        xs = np.arange(len(labels)) + (k - 0.5) * (w + 0.03)
        vals = [lf["events"][key][part]["n"] for _, key in labels]
        c.bar(xs, vals, width=w, color=col, label=lab, zorder=2)
        for x_, key in zip(xs, [key for _, key in labels]):
            pm = lf["events"][key][part]["placebo_n_median_max"][1]
            c.plot([x_ - w / 2, x_ + w / 2], [pm, pm], color=INK, lw=1.3, zorder=3)
    c.plot([], [], color=INK, lw=1.3, label="largest placebo")
    c.set_xticks(range(len(labels))); c.set_xticklabels([l for l, _ in labels], fontsize=6.5)
    c.set_ylabel("words with local fdr < 0.2")
    c.set_ylim(0, 14)
    c.legend(frameon=False, fontsize=6.5, loc="upper center", ncol=3, handlelength=1.2, columnspacing=1)
    c.grid(axis="y", color=GRID, lw=0.7); c.set_axisbelow(True)
    c.set_title("c  Which words changed (Efron local fdr)", loc="left", fontsize=8, color=INK)

    # (d) control subreddit: statistic / largest placebo (1 = beats every placebo)
    d = ax[3]
    groups = [("largest word\n(all)", "all words", "covid_maxz_median", "placebo_maxz_max"),
              ("HC+\n(all)", "all words", "covid_HC_median", "placebo_HC_max"),
              ("largest word\n(no pandemic)", "pandemic words removed", "covid_maxz_median", "placebo_maxz_max"),
              ("HC+\n(no pandemic)", "pandemic words removed", "covid_HC_median", "placebo_HC_max")]
    for k, (sub, col, lab) in enumerate([("Dreams", DREAMS, "r/Dreams"), ("vent", VENT, "r/Vent (control)")]):
        vals = [ctl[sub][g][num] / ctl[sub][g][den] for _, g, num, den in groups]
        xs = np.arange(len(groups)) + (k - 0.5) * (w + 0.03)
        d.bar(xs, vals, width=w, color=col, label=lab, zorder=2)
        for x_, v in zip(xs, vals):
            d.text(x_, max(v, 1.0) + 0.06, f"{v:.1f}", ha="center", fontsize=6, color=INK)
    d.axhline(1, color=INK, lw=1, ls=(0, (3, 2)), zorder=3, label="largest placebo (= 1)")
    d.set_xticks(range(len(groups))); d.set_xticklabels([g[0] for g in groups], fontsize=6.3)
    d.set_ylabel("COVID onset / largest placebo")
    d.set_ylim(0, 3.8)
    d.legend(frameon=False, fontsize=6.5, loc="upper right")
    d.grid(axis="y", color=GRID, lw=0.7); d.set_axisbelow(True)
    d.set_title("d  A non-dream community shifted more broadly", loc="left", fontsize=8, color=INK)
    plt.tight_layout()
    path = os.path.join(OUT, "fig_act3_main.png")
    plt.savefig(path, dpi=250, facecolor="white")
    plt.close()
    print("wrote", path)


# --------------------------------------------------------------------------------------
def tables():
    """Appendix tables for Act 3, generated from the saved results (results/act3/A_act3_tables.md)."""
    L = lambda f: json.load(open(os.path.join(OUT, f)))
    res, rec, pw, rob, ctl, pc = (L("act3_results.json"), L("act3_recent_placebos.json"), L("act3_power.json"),
                                  L("act3_robustness.json"), L("act3_control_vent.json"), L("act3_pc_diagnostic.json"))
    md = ["# Appendix A3: Section 4 tables (and Period B tables for Section 5)", "",
          "*Generated by `python src/analysis/act3_extensions.py tables` from `results/act3/`. Don't edit by hand; rerun instead.*", "",
          "Empirical p-values are (1 + number of placebos at least as large) / (1 + number of placebos); the smallest possible "
          "value is 1/36 = 0.028 with 35 placebos, 1/24 = 0.042 with 23, and 1/12 = 0.083 with 11.", "",
          "**Which section uses which table:** A3.0–A3.7 and A3.11 are Section 4 (COVID and other events; Period A only). "
          "A3.2b and A3.8–A3.10 use Period B (July 2023 onward) and belong to Section 5 only.", "",
          "## A3.0 Design details", "",
          "- **Posts:** Period A clean posts (not removed, at least 30 words), one randomly chosen post per author per month (seed 236).",
          "- **Vocabulary:** words of at least 3 letters (apostrophes removed), excluding English stopwords and generic dream-report words; "
          "kept if in at least 100 posts and at most 50% of posts; presence/absence per post.",
          "- **Per-word z-score:** for window W1 vs. the same calendar months a year earlier (W0), posts are split into 10 length bins (deciles of "
          "word count). The standardized share is the sum over bins of w_b times the within-bin share, with w_b the pooled bin share of the two windows. "
          "The variance uses the pooled within-bin rate. On random half-splits of the same months, the z-scores have mean 0.00 and SD 0.99–1.01 "
          "(`python src/analysis/act3_change.py --selftest`).",
          "- **HC+:** over the two-sided p-values, alpha0 = 0.5, restricted to p at least 1/N. **Empirical null:** Efron's central matching "
          "(`src/analysis/hc_adjusted.py`).",
          "- **Event words removed:** 24 pandemic words (covid, coronavirus, corona, virus, pandemic, quarantine, lockdown, distancing, mask, vaccine, "
          "sick, hospital, …) or 23 war words (war, russia, ukraine, putin, …), listed in `src/analysis/act3_change.py`.",
          "- **Extra figures:** `results/act3/act3_hc_over_time.png` (HC+ for every year-over-year window, 2017–2023) and "
          "`results/act3/act3_power.png` (power grid).", ""]
    md += ["## A3.1 Events against pre-COVID placebos (natural sample sizes)", "",
           "| Post sample | Event | Posts (event / base) | HC+ | Placebo max | p | Empirical-null HC+ | Placebo max | p | Without event words: empirical-null HC+ (p) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for f, evs in res["events"].items():
        for lab, e in evs.items():
            r = e["event_words_removed"]
            md.append(f"| {f} | {lab} | {e['n_event']:,} / {e['n_base']:,} | {e['HC_plus']} | {e['placebo_HC_plus_median_max'][1]} | "
                      f"{e['placebo_p_HC_plus']:.3f} | {e['HC_empirical_null']} | {e['placebo_HC_empirical_null_max']} | "
                      f"{e['placebo_p_empirical_null']:.3f} | {r['HC_empirical_null']} ({r['placebo_p_empirical_null']:.3f}) |")
    a, b = rec["a_covid_shrunk_to_median_placebo_size"], rec["b_recent_placebos_at_covid_size"]
    md += ["", "## A3.2 Equal sample sizes", "",
           f"Pre-COVID placebo windows have a median of {rec['pre_covid_placebos']['median_sizes'][0]:,} vs. "
           f"{rec['pre_covid_placebos']['median_sizes'][1]:,} posts; COVID onset has {rec['covid_natural_size']['sizes'][0]:,} vs. "
           f"{rec['covid_natural_size']['sizes'][1]:,}.", "",
           "| Comparison | HC+ | Empirical-null HC+ | Largest single-word z |", "|---|---|---|---|",
           f"| (a) COVID shrunk to placebo size, 20 draws: share beating every pre-COVID placebo | {a['share_reps_beating_all_placebos_HC']:.0%} | "
           f"{a['share_reps_beating_all_placebos_HC_en']:.0%} | {a['share_reps_max_z_beating_all_placebos']:.0%} |",
           f"| (a) same, pandemic words removed | — | {a['pandemic_words_removed_share_beating_all_HC_en']:.0%} | — |"]
    md += ["", "## A3.2b Period B is noisier (Section 5 only; Period B is never used as evidence about dream content)", "",
           "| Comparison | HC+ | Empirical-null HC+ | Largest single-word z |", "|---|---|---|---|",
           f"| (b) COVID onset at natural size | {rec['covid_natural_size']['HC']} | {rec['covid_natural_size']['HC_en']} | "
           f"{b['largest_single_word_z']['covid']} |",
           f"| (b) {b['n_pairs']} ordinary year-pairs 2024–26 at COVID's size: median / max | {b['HC_median_max'][0]} / {b['HC_median_max'][1]} | "
           f"{b['HC_en_median_max'][0]} / {b['HC_en_median_max'][1]} | {b['largest_single_word_z']['recent_median_max'][0]} / "
           f"{b['largest_single_word_z']['recent_median_max'][1]} |",
           f"| (b) COVID's rank among {b['n_pairs'] + 1} | {b['covid_HC_rank_among_recent']} | {b['covid_HC_en_rank_among_recent']} | 1 |",
           f"| (b) COVID's rank, pandemic words removed | {b['pandemic_words_removed']['covid_rm_rank_HC']} | "
           f"{b['pandemic_words_removed']['covid_rm_rank_HC_en']} | — |"]
    md += ["", "## A3.3 Robustness of the COVID-onset result", "",
           "| Variant | Vocabulary | HC+ (placebo max) | Beats all | Empirical-null HC+ (placebo max) | Beats all | Without pandemic words: beats all (plain / empirical null) |",
           "|---|---|---|---|---|---|---|"]
    yn = lambda v: "yes" if v else "no"
    for r in rob["covid_onset_robustness"]:
        md.append(f"| {r['variant']} | {r['vocab']:,} | {r['HC']} ({r['placebo_max']}) | {yn(r['beats_all'])} | {r['HC_en']} ({r['placebo_max_en']}) | "
                  f"{yn(r['beats_all_en'])} | {yn(r['rm_beats_all'])} / {yn(r['rm_beats_all_en'])} |")
    nr = rob["nightmare_recurring_by_flair"]
    md += ["", "**Nightmare and recurring, before vs. after the new flairs (Oct 2020):**", "",
           "| Word | Period | Share of all posts | Share of posts with that flair | Share among posts without that flair |", "|---|---|---|---|---|"]
    for w, d in nr.items():
        for per, v in d.items():
            md.append(f"| {w} | {per} | {v['share_all_posts']:.1%} | {v['share_flair_tagged_posts']:.1%} | {v['share_among_posts_without_that_flair']:.1%} |")
    P = pd.DataFrame(pw["grid"])
    md += ["", "## A3.4 Detection power", "",
           f"Shifts planted into {pw['base_pair']} ({pw['sizes'][0]:,} vs. {pw['sizes'][1]:,} posts) among the "
           f"{pw['eligible_words(share of posts 1%-20%)']:,} words used in 1–20% of posts; {pw['reps_per_cell']} draws per cell. "
           "Detection = beats every pre-COVID placebo. Rows: number of words shifted; columns: relative rise in the share of posts using each word.", ""]
    for m_, t in [("power_HC", "HC+"), ("power_HC_en", "HC+ after empirical null"), ("power_maxz", "Largest single-word |z|")]:
        T = P.pivot(index="k_words", columns="rel_increase", values=m_)
        md += [f"**{t}**", "", "| words \\ rise | " + " | ".join(f"+{int(c * 100)}%" for c in T.columns) + " |",
               "|---|" + "---|" * len(T.columns)]
        md += [f"| {k} | " + " | ".join(f"{v:.1f}" for v in row) + " |" for k, row in zip(T.index, T.values)]
        md.append("")
    md += ["## A3.5 Control subreddit (r/Vent)", "",
           f"Both subreddits at {ctl['common_window_size']:,} posts per window; {ctl['n_placebos']} pre-COVID placebos with enough posts in both "
           f"({', '.join(ctl['placebos'])}); 10 draws for the event. Values are the median event statistic, the largest placebo, and the share of draws beating every placebo.", "",
           "| Subreddit | Words | Largest single-word z | HC+ | Empirical-null HC+ |", "|---|---|---|---|---|"]
    for sub, name in [("Dreams", "r/Dreams"), ("vent", "r/Vent")]:
        for g in ["all words", "pandemic words removed"]:
            d = ctl[sub][g]
            md.append(f"| {name} | {g} | {d['covid_maxz_median']} vs. {d['placebo_maxz_max']} ({d['share_reps_beating_all_maxz']:.0%}) | "
                      f"{d['covid_HC_median']} vs. {d['placebo_HC_max']} ({d['share_reps_beating_all_HC']:.0%}) | "
                      f"{d['covid_HC_en_median']} vs. {d['placebo_HC_en_max']} ({d['share_reps_beating_all_HC_en']:.0%}) |")
    sh = ctl["shared_shift"]
    md += ["", f"Correlation of the two subreddits' word z-scores (pandemic words removed): {sh['corr_covid_onset_pandemic_words_removed']} at COVID onset vs. "
           f"{sh['corr_placebos_median_max'][0]} (median) and {sh['corr_placebos_median_max'][1]} (max) in placebo years. Rising in both: "
           f"{', '.join(sh['words_rising_in_both'][:6])}.", "",
           "## A3.6 Why the PC-adjusted HC was not used", "",
           f"The {pc['n_placebos']} pre-COVID placebo windows overlap (neighbor correlation {pc['corr_lag1_window_starts']}), so they act like about "
           f"{pc['effective_n_placebos']:.0f} independent placebos. After removing K drift directions estimated from them, the held-out residual variance is "
           + ", ".join(f"{v['variance_inflation']}× (K={k.split('=')[1]})" for k, v in pc["by_K"].items())
           + " the model's estimate, which inflates HC for every held-out comparison."]
    cx_path = os.path.join(OUT, "act3_context_vs_dream.json")
    if os.path.exists(cx_path):
        cx = json.load(open(cx_path))
        md += ["", "## A3.7 Pandemic words: waking-life context or dream content?", "",
               f"Posts from {cx['window']} that use a pandemic word: {cx['posts_with_pandemic_word']:,} ({cx['share_of_all_posts']:.1%} of clean posts).", "",
               "| Classified as | Share |", "|---|---|",
               f"| Waking-life context only | {cx['share_context_only']:.0%} |", f"| Inside the dream only | {cx['share_inside_dream_only']:.0%} |",
               f"| Both | {cx['share_both']:.0%} |", f"| Neither pattern (ambiguous) | {cx['share_neither_pattern']:.0%} |", "",
               cx["note"]]
    ai_path = os.path.join(OUT, "ai_markers.json")
    if os.path.exists(ai_path):
        ai = json.load(open(ai_path))
        per = ai["periods"]
        keys = ["em_dash", "genuinely", "incredibly", "unsettling", "lingering", "double_hyphen", "spaced_hyphen", "curly_apostrophe", "slang_lol_idk"]
        md += ["", "## A3.8 AI-writing markers", "",
               "Share of posts containing each marker (one post per author per month, length-adjusted). The ratio compares 2025–26 with the "
               "pre-ChatGPT baseline (Jul 2021 – Nov 2022, Period A).", "",
               "| Marker | " + " | ".join(per.keys()) + " | Ratio |", "|---|" + "---|" * (len(per) + 1)]
        for k in keys:
            md.append(f"| {k} | " + " | ".join(f"{v[k]:.2%}" for v in per.values()) + f" | {ai['ratio_late_to_pre'][k]}× |")
        co = ai["late_cooccurrence_with_em_dash"]
        md += ["", f"First month the em-dash share exceeded twice its pre-ChatGPT maximum: {ai['first_month_em_dash_above_2x_pre_max']}. "
               f"Em-dash posts in 2025–26: {ai['em_dash_posts_2025_26']:,} from {ai['em_dash_distinct_authors_2025_26']:,} authors "
               f"(top 10 authors: {ai['em_dash_top10_author_share']:.1%}). Excess share over baseline: {ai['em_dash_excess_share_2025_26']:.1%} of posts.", "",
               "In 2025–26, share in em-dash posts vs. other posts: " + "; ".join(f"{k} {v['in_em_dash_posts']:.1%} vs. {v['in_other_posts']:.1%} ({v['ratio']}×)" for k, v in co.items()) + ".", "",
               "Length-standardized z at COVID's sample size (5 draws, median): " + "; ".join(f"{k}: em dash {v['em_dash_z']}, genuinely {v['genuinely_z']}" for k, v in ai["z_at_covid_sample_size"].items())
               + f". COVID onset's largest word z at the same size: {ai['covid_onset_largest_word_z_same_size']}.", "", ai["reading"]]
    ep = os.path.join(OUT, "ai_eerie_check.json")
    if os.path.exists(ep):
        e = json.load(open(ep))
        ls = e["eerie_lexicon_share"]
        rows = e["top30_rising_words_naive"]
        drop = lambda k: np.mean([1 - r[k] / r["z_all"] for r in rows])
        md += ["", "## A3.9 Would a naive analysis say dreams got eerier?", "",
               f"{e['design']}: {e['posts_early']:,} vs. {e['posts_late']:,} posts. The test is repeated without the "
               f"{e['late_em_dash_posts_removed']:,} late (and {e['early_em_dash_posts_removed']:,} early) posts with an em dash, and, as a "
               "control for the smaller sample, after removing the same number of random late posts.", "",
               f"Eerie/uneasy lexicon (`{e['eerie_lexicon']}`): {ls['all_posts']['early']:.1%} → {ls['all_posts']['late']:.1%} of posts "
               f"({ls['rise_all']}×); without em-dash posts {ls['without_em_dash_posts']['early']:.1%} → {ls['without_em_dash_posts']['late']:.1%} "
               f"({ls['rise_without_em_dash']}×).", "",
               "| Word | z, all posts | z, em-dash posts removed | z, random posts removed |", "|---|---|---|---|"]
        for k, v in e["focus_words"].items():
            md.append(f"| {k.replace('EERIE_LEXICON', '*eerie lexicon*')} | {v['z_all']} | {v['z_without_em_dash_posts']} | {v['z_random_posts_removed']} |")
        md += ["", f"Top 30 rising words in the naive comparison: " + ", ".join(r["word"].replace("EERIE_LEXICON", "*(eerie lexicon)*") for r in rows) + ". "
               f"Removing em-dash posts lowers their z by {round(100 * drop('z_without_em_dash_posts')) + 0:d}% on average; removing random posts, by "
               f"{round(100 * drop('z_random_posts_removed')) + 0:d}%.", "", e["reading"]]
    vp = os.path.join(OUT, "ai_markers_vent.json")
    if os.path.exists(vp):
        va = json.load(open(vp))
        subs = [k for k in va if isinstance(va[k], dict) and "mar_jun_shares" in va[k]]
        yrs = sorted({y for k in subs for y in va[k]["mar_jun_shares"]})
        md += ["", "## A3.10 Is the AI-writing shift specific to dream reports?", "",
               f"{va['design']}. Em-dash share of posts in Mar–Jun of each year:", "",
               "| Subreddit | " + " | ".join(yrs) + " |", "|---|" + "---|" * len(yrs)]
        for k in subs:
            t = va[k]["mar_jun_shares"]
            md.append(f"| r/{k} | " + " | ".join(f"{t[y]['em_dash']:.2%}" if y in t else "–" for y in yrs) + " |")
        md += ["", "| Comparison | " + " | ".join(f"r/{k} em dash z" for k in subs) + " | " + " | ".join(f"r/{k} genuinely z" for k in subs) + " |",
               "|---|" + "---|" * (2 * len(subs))]
        cmp_ = sorted({p for k in subs for p in va[k]["z_common_size"]})
        for p_ in cmp_:
            g = lambda k, m: str(va[k]["z_common_size"].get(p_, {}).get(m, "–"))
            md.append(f"| {p_} | " + " | ".join(g(k, "em_dash") for k in subs) + " | " + " | ".join(g(k, "genuinely") for k in subs) + " |")
        md += ["", va["note"]]
    lp = os.path.join(OUT, "act3_lfdr.json")
    if os.path.exists(lp):
        lf = json.load(open(lp))
        st, cs = lf["selftest"], lf["covid_onset_at_placebo_size"]
        md += ["", "## A3.11 Which words changed: local false discovery rate (Section 4)", "",
               "Efron's local fdr, lfdr(z) = pi0 f0(z) / f(z), with f0 = N(delta, sigma^2) from central matching, f from Lindsey's method "
               "(120 bins on [-8, 8], Poisson regression on a cubic B-spline basis with 6 knots) and pi0 by central matching (capped at 1). "
               "A word is flagged when lfdr < 0.2. Placebos: the same count on every pre-COVID pair with the same year lag. "
               f"Self-test (5,000 N(0.1, 1.1^2) nulls, 50 planted N(4, 1)): {st['planted_share_found']:.0%} of planted words flagged "
               f"(oracle lfdr: {st['oracle_planted_share_found']:.0%}), {st['null_share_flagged']:.2%} of nulls. "
               "Generated by `python src/analysis/act3_lfdr.py`.", "",
               "| Event | Words flagged (placebo max), p | Flagged words | Event words removed: flagged (placebo max), p | Remaining flagged words |",
               "|---|---|---|---|---|"]
        for lab, e in lf["events"].items():
            al, rm = e["all_words"], e["event_words_removed"]
            fmt = lambda d: ", ".join(f"{w['word']} ({w['z']:+.1f})" for w in d["words"]) or "–"
            md.append(f"| {lab} | {al['n']} ({al['placebo_n_median_max'][1]}), {al['placebo_p']:.3f} | {fmt(al)} | "
                      f"{rm['n']} ({rm['placebo_n_median_max'][1]}), {rm['placebo_p']:.3f} | {fmt(rm)} |")
        md += ["", f"COVID onset subsampled to the median placebo size ({cs['sizes'][0]:,} vs. {cs['sizes'][1]:,} posts, {cs['draws']} draws): "
               f"{cs['n_disc_median_range'][1]}–{cs['n_disc_median_range'][2]} words flagged; more than every placebo in "
               f"{cs['share_draws_more_disc_than_every_placebo']:.0%} of draws. Without pandemic words: {cs['removed_n_disc_median_range'][1]}–"
               f"{cs['removed_n_disc_median_range'][2]} words; more than every placebo in {cs['removed_share_draws_more_than_every_placebo']:.0%} of draws. "
               "Figure: `results/act3/fig_lfdr.png`."]
    path = os.path.join(A.ROOT, "results", "act3", "A_act3_tables.md")
    open(path, "w").write("\n".join(md) + "\n")
    print("wrote", path)


# --------------------------------------------------------------------------------------
def context():
    """Do pandemic words appear as waking-life CONTEXT ("since quarantine I've had weird dreams")
    or INSIDE the dream ("I dreamt I was in quarantine")? Sentence-level pattern heuristic on posts
    from Mar 2020 - Jun 2021 that use a pandemic word. Aggregate shares only; no text is written."""
    import re
    c = A.load_clean()
    c = c[(c.date >= pd.Timestamp("2020-03-01", tz="UTC")) & (c.date < pd.Timestamp("2021-07-01", tz="UTC"))]
    PAN = r"(?:covid\w*|coronavirus|corona|pandemic|quarantin\w*|lockdowns?|virus|social distancing|masks?|vaccin\w*)"
    pan = re.compile(rf"\b{PAN}\b")
    ctx = re.compile(rf"\b(?:since|during|because of|due to|thanks to|with (?:the|all the|this)|in (?:this|the)|ever since|throughout|amid)\b[^.!?]{{0,25}}\b{PAN}\b"
                     rf"|\b{PAN}\b[^.!?]{{0,40}}\b(?:started|began|hit|has been|have been|is making|made me|i've been|i have been)\b"
                     rf"|\b(?:lately|recently|these days|this year|nowadays)\b[^.!?]{{0,60}}\b{PAN}\b")
    inside = re.compile(rf"\b(?:dream(?:t|ed)?|nightmare)\b[^.!?]{{0,25}}\b(?:about|that|of|where|in which)\b[^.!?]{{0,80}}\b{PAN}\b"
                        rf"|\bin (?:my|the|this) (?:dream|nightmare)\b[^.!?]{{0,80}}\b{PAN}\b"
                        rf"|\b{PAN}\b[^.!?]{{0,60}}\bin (?:my|the|this) (?:dream|nightmare)\b"
                        rf"|\b(?:i was|we were|there was|everyone was|people were)\b[^.!?]{{0,40}}\b(?:wearing (?:a |face )?masks?|in (?:a )?quarantine|infected|sick with)\b")
    sents = c.low.str.split(r"(?<=[.!?])\s+")
    rows = []
    for post in sents:
        ss = [x for x in post if pan.search(x)]
        if not ss:
            continue
        has_ctx = any(ctx.search(x) for x in ss)
        has_in = any(inside.search(x) for x in ss)
        rows.append((has_ctx, has_in, len(ss)))
    R = pd.DataFrame(rows, columns=["context", "inside", "n_sent"])
    out = {"window": "2020-03 .. 2021-06", "posts_with_pandemic_word": int(len(R)),
           "share_of_all_posts": round(len(R) / len(c), 4),
           "share_context_only": round(float((R.context & ~R.inside).mean()), 3),
           "share_inside_dream_only": round(float((R.inside & ~R.context).mean()), 3),
           "share_both": round(float((R.context & R.inside).mean()), 3),
           "share_neither_pattern": round(float((~R.context & ~R.inside).mean()), 3),
           "note": ("Heuristic sentence patterns, not validated by hand: 'context' = since/during/because of/lately + pandemic word, "
                    "or pandemic word + started/has been; 'inside' = dreamt about/that ... pandemic word, 'in my dream' near it, or "
                    "'I was / we were' + wearing masks / in quarantine / infected. 'Neither' is the largest group and is ambiguous.")}
    save("act3_context_vs_dream.json", out)
    print(json.dumps(out, indent=1))


# --------------------------------------------------------------------------------------
def ai_markers():
    """Has AI writing assistance reached dream reports? Track markers of AI-polished text
    (em dash, 'genuinely', other intensifiers) by month 2016-2026, one post per author per
    month, length-adjusted. Checks: keyboard autocorrect (does '--' fall as the em dash rises?),
    concentration in few authors, post length, and young-speech slang as an alternative.
    Estimates the excess share of posts with an em dash over the pre-ChatGPT baseline.
    Aggregates only."""
    c = A.load_clean().copy()
    rng = np.random.default_rng(A.SEED)
    c["_r"] = rng.random(len(c))
    c = c[c.author.isna() | ~c.sort_values("_r").duplicated(["author", "month"]).reindex(c.index)].copy()
    raw = c.title + " " + c.selftext
    marks = {"em_dash": raw.str.contains("\u2014"),
             "double_hyphen": raw.str.contains(r"\w ?-- ?\w"),
             "spaced_hyphen": raw.str.contains(r"\w - \w"),
             "genuinely": c.low.str.contains(r"\bgenuinely\b"),
             "incredibly": c.low.str.contains(r"\bincredibly\b"),
             "completely": c.low.str.contains(r"\bcompletely\b"),
             "unsettling": c.low.str.contains(r"\bunsettl"),
             "lingering": c.low.str.contains(r"\blinger"),
             "slang_lol_idk": c.low.str.contains(r"\b(?:lol|idk|lmao|ngl|tbh)\b"),
             "curly_apostrophe": raw.str.contains("\u2019")}
    F = pd.DataFrame(marks)
    # length adjustment: reweight every month to the pooled distribution of post length (10 bins)
    F["_b"] = pd.qcut(c.n_words, 10, labels=False, duplicates="drop").to_numpy()
    F["_m"] = c.month.to_numpy()
    w = F._b.value_counts(normalize=True).sort_index()
    cell = F.groupby(["_m", "_b"]).mean()
    adj = {m: cell.loc[m].reindex(w.index).fillna(0).mul(w, axis=0).sum() for m in sorted(F._m.unique())}
    M = pd.DataFrame(adj).T[list(marks)]
    M.round(4).to_csv(os.path.join(OUT, "ai_markers_monthly.csv"))
    per = lambda a, b: M.loc[(M.index >= a) & (M.index <= b)].mean()
    base = per("2021-07", "2022-11")      # pre-ChatGPT, within Period A
    late = per("2025-01", "2026-09")
    out = {"posts": int(len(c)), "periods": {"pre_ChatGPT_2021-07..2022-11": base.round(4).to_dict(),
                                             "2023-01..2023-06 (Period A, after launch)": per("2023-01", "2023-06").round(4).to_dict(),
                                             "2024-01..2024-06": per("2024-01", "2024-06").round(4).to_dict(),
                                             "2024-07..2024-12": per("2024-07", "2024-12").round(4).to_dict(),
                                             "2025-01..2026-09": late.round(4).to_dict()},
           "ratio_late_to_pre": (late / base).round(2).to_dict()}
    # first month the em dash share exceeds 2x the highest pre-ChatGPT month
    pre_max = M.loc[M.index <= "2022-11", "em_dash"].max()
    above = M.index[(M.index > "2022-11") & (M.em_dash > 2 * pre_max)]
    out["em_dash_pre_ChatGPT_max_month"] = round(float(pre_max), 4)
    out["first_month_em_dash_above_2x_pre_max"] = str(above[0]) if len(above) else None
    # concentration: how many distinct authors use em dashes in 2025-26, and the top-10 share
    late_mask = (c.month >= "2025-01").to_numpy() & marks["em_dash"].to_numpy()
    au = c.loc[late_mask, "author"].value_counts()
    out["em_dash_posts_2025_26"] = int(late_mask.sum())
    out["em_dash_distinct_authors_2025_26"] = int(au.size)
    out["em_dash_top10_author_share"] = round(float(au.head(10).sum() / max(au.sum(), 1)), 4)
    # co-occurrence: are AI-style intensifiers more common in em-dash posts (late period)?
    L = c.month >= "2025-01"
    co = {}
    for k in ["genuinely", "incredibly", "unsettling", "lingering", "slang_lol_idk"]:
        a_ = marks[k][L & marks["em_dash"]].mean()
        b_ = marks[k][L & ~marks["em_dash"]].mean()
        co[k] = {"in_em_dash_posts": round(float(a_), 4), "in_other_posts": round(float(b_), 4), "ratio": round(float(a_ / b_), 2)}
    out["late_cooccurrence_with_em_dash"] = co
    ex = float(late["em_dash"] - base["em_dash"])
    out["em_dash_excess_share_2025_26"] = round(ex, 4)
    out["reading"] = ("Excess share = rise in the share of posts with an em dash over the pre-ChatGPT baseline, a lower bound on "
                      "the share of posts touched by AI writing tools if every such post contains an em dash; if only a third of AI-polished "
                      "posts do, the share is about three times larger. Not proof of AI use for any single post.")
    # (1) put the AI shift on COVID's scale: length-standardized z for em dash and 'genuinely',
    #     year-pairs within Period B at exactly COVID's sample sizes (5 draws), vs. COVID's largest word z
    rec = json.load(open(os.path.join(OUT, "act3_recent_placebos.json")))
    n1, n0 = rec["covid_natural_size"]["sizes"]
    Xm = sp.csr_matrix(np.column_stack([marks["em_dash"].to_numpy(), marks["genuinely"].to_numpy()]).astype(np.float32))
    bins = F["_b"].to_numpy()
    cc = c.reset_index(drop=True)
    zs = {}
    for s0, b0 in [("2025-03", "2024-03"), ("2026-03", "2025-03"), ("2026-03", "2024-03")]:
        vals = []
        for _ in range(5):
            i1 = np.flatnonzero(cc.month.isin(A.window(s0)).to_numpy())
            i0 = np.flatnonzero(cc.month.isin(A.window(b0)).to_numpy())
            i1 = rng.choice(i1, min(n1, len(i1)), replace=False)
            i0 = rng.choice(i0, min(n0, len(i0)), replace=False)
            idx = np.r_[i1, i0]
            months, mi, C, N = A.cell_counts(cc.iloc[idx].reset_index(drop=True), Xm[idx], bins[idx])
            vals.append(A.zscores(C, N, mi, A.window(s0), A.window(b0))[0])
        v = np.median(np.array(vals), 0)
        zs[f"Mar-Jun {s0[:4]} vs {b0[:4]}"] = {"em_dash_z": round(float(v[0]), 1), "genuinely_z": round(float(v[1]), 1)}
    out["z_at_covid_sample_size"] = zs
    out["covid_onset_largest_word_z_same_size"] = rec["b_recent_placebos_at_covid_size"]["largest_single_word_z"]["covid"]
    save("ai_markers.json", out)
    print(json.dumps({k: out[k] for k in ["z_at_covid_sample_size", "covid_onset_largest_word_z_same_size"]}, indent=1))
    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, MUTED, GRID = "#1b1d1c", "#686b66", "#e4e2dc"
    fig, ax = plt.subplots(figsize=(6.8, 3.2))
    x = pd.to_datetime(pd.Series(M.index) + "-01")
    sm = M.rolling(3, center=True, min_periods=1).mean() * 100
    ax.axvspan(pd.Timestamp("2023-07-01"), x.iloc[-1], color=GRID, alpha=0.5, lw=0)
    ax.axvline(pd.Timestamp("2022-11-30"), color=INK, lw=1, ls=(0, (3, 2)))
    ax.text(pd.Timestamp("2022-10-15"), 6.7, "ChatGPT\nreleased", fontsize=7.5, color=INK, va="top", ha="right")
    ax.plot(x, sm.em_dash.values, color="#7b61e8", lw=2)
    ax.plot(x, sm.genuinely.values, color="#e0573f", lw=2)
    ax.plot(x, sm.double_hyphen.values, color="#a3a39e", lw=1.5)
    ax.text(x.iloc[-1], sm.em_dash.values[-1] + 0.35, "  em dash \u2014", color=INK, fontsize=7.5, va="center")
    ax.text(x.iloc[-1], sm.genuinely.values[-1] - 0.35, "  'genuinely'", color=INK, fontsize=7.5, va="center")
    ax.text(pd.Timestamp("2023-08-01"), 6.7, "archive change\n(Period B)", fontsize=7, color=MUTED, va="top")
    ax.text(x.iloc[-1], sm.double_hyphen.values[-1], "  '--'", color=MUTED, fontsize=7.5, va="center")
    ax.set_ylabel("% of posts (length-adjusted)")
    ax.set_ylim(0, 7)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.set_title("AI-writing markers in r/Dreams posts", loc="left", fontsize=9, color=INK)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "fig_ai_markers.png"), dpi=200, facecolor="white")
    plt.close()


def vent_ai(sub="vent"):
    """Is the AI-writing shift specific to dream reports? The same markers in r/Dreams and a control
    subreddit (r/Vent) for Mar-Jun of each year, one post per author per month, length-adjusted within
    each subreddit. Then the year-over-year em-dash z in both at one common sample size (5 draws).
    Needs r/Vent Mar-Jun 2022, 2024, 2025, 2026 in data/vent/raw (fetch_archive.py). Aggregates only."""
    import check_data
    old_raw = check_data.RAW
    check_data.RAW = os.path.join(A.ROOT, "data", sub, "raw")
    try:
        v = check_data.load()
    finally:
        check_data.RAW = old_raw
    v = v[~v.removed & (v.n_words >= 30)].copy()
    v["low"] = v.text.str.lower().str.replace("’", "'", regex=False)
    years = [2019, 2021, 2022, 2024, 2025, 2026]
    win = {y: A.window(f"{y}-03") for y in years}
    allm = sorted(set(sum(win.values(), [])))
    rng = np.random.default_rng(A.SEED)
    res, frames = {}, {}
    for name, df in [("Dreams", A.load_clean()), (sub, v)]:
        df = df[df.month.isin(allm)].copy()
        df["_r"] = rng.random(len(df))
        df = df[df.author.isna() | ~df.sort_values("_r").duplicated(["author", "month"]).reindex(df.index)].reset_index(drop=True)
        raw = df.title.fillna("") + " " + df.selftext.fillna("")
        F = pd.DataFrame({"em_dash": raw.str.contains("—"), "double_hyphen": raw.str.contains(r"\w ?-- ?\w"),
                          "genuinely": df.low.str.contains(r"\bgenuinely\b"), "curly_apostrophe": raw.str.contains("’")})
        bins = pd.qcut(df.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
        wts = pd.Series(bins).value_counts(normalize=True).sort_index()
        tab = {}
        for y in years:
            m = df.month.isin(win[y]).to_numpy()
            if m.sum() < 500 or df.month[m].nunique() < len(win[y]):
                continue  # skip windows not fully fetched
            g = F[m].groupby(bins[m]).mean()
            tab[str(y)] = {"posts": int(m.sum()), **{k: round(float(g[k].reindex(wts.index).fillna(0).mul(wts).sum()), 4) for k in F}}
        res[name] = {"mar_jun_shares": tab}
        frames[name] = (df, sp.csr_matrix(F.to_numpy().astype(np.float32)), bins, list(F))
    # z at one common size for every subreddit and comparison
    pairs = [("2025", "2024"), ("2026", "2025"), ("2025", "2022"), ("2022", "2021")]  # 2022 vs 2021: an ordinary pre-ChatGPT pair
    n = min(res[k]["mar_jun_shares"][y]["posts"] for k in res for p in pairs for y in p if y in res[k]["mar_jun_shares"])
    for name, (df, X, bins, cols) in frames.items():
        zz = {}
        for a, b in pairs:
            if a not in res[name]["mar_jun_shares"] or b not in res[name]["mar_jun_shares"]:
                continue
            i1 = np.flatnonzero(df.month.isin(win[int(a)]).to_numpy())
            i0 = np.flatnonzero(df.month.isin(win[int(b)]).to_numpy())
            draws = []
            for _ in range(5):
                idx = np.r_[rng.choice(i1, n, replace=False), rng.choice(i0, n, replace=False)]
                ms, mi, C, N = A.cell_counts(df.iloc[idx].reset_index(drop=True), X[idx], bins[idx])
                draws.append(A.zscores(C, N, mi, [m for m in win[int(a)] if m in mi], [m for m in win[int(b)] if m in mi])[0])
            med = np.median(np.vstack(draws), axis=0)
            zz[f"{a} vs {b}"] = {k: round(float(med[j]), 1) for j, k in enumerate(cols)}
        res[name]["z_common_size"] = zz
    sh = lambda k, y: res[k]["mar_jun_shares"].get(y, {}).get("em_dash")
    out = {"design": "Mar-Jun of each year; one post per author per month; shares length-adjusted within each subreddit; "
                     "z at a common size of %d posts per window (median of 5 draws)" % n,
           "common_size": n, **res,
           "em_dash_ratio_2025_26_vs_2022": {k: round(float(np.mean([sh(k, "2025"), sh(k, "2026")]) / sh(k, "2022")), 2)
                                             for k in res if None not in (sh(k, "2022"), sh(k, "2025"), sh(k, "2026"))},
           "note": "After July 2023 the archive keeps later-deleted posts (Period B) in both subreddits; 2025 vs 2024 and "
                   "2026 vs 2025 are within Period B."}
    save("ai_markers_vent.json", out)
    print(json.dumps(out, indent=1))


EERIE = r"\b(?:unsettl\w*|eerie\w*|ominous\w*|haunting\w*|uneas\w*|dread\w*|surreal\w*|linger\w*|uncann\w*|disturbing\w*|creep\w*|liminal)\b"


def eerie():
    """Would a naive trend analysis say dreams got eerier in 2025-26? Compares Jul 2023-Jun 2024
    (Period B, before the em-dash rise) with Jan 2025-Sep 2026, one post per author per month,
    length-standardized z per word. Then repeats it on posts without an em dash, and, as a control
    for the smaller sample, after dropping the same number of random late posts. Also a fixed
    lexicon of eerie/uneasy words. Aggregates and word lists only."""
    vocab = load_period(None, A.PERIOD_A_END)[2]
    c, X, vocab, bins, _ = load_period("2023-07-01", None, vocab=vocab)
    raw = c.title + " " + c.selftext
    em = raw.str.contains("—").to_numpy()
    lex = c.low.str.contains(EERIE).to_numpy()
    late = (c.month >= "2025-01").to_numpy()
    early = (c.month <= "2024-06").to_numpy()
    w0 = [m for m in sorted(c.month.unique()) if "2023-07" <= m <= "2024-06"]
    w1 = [m for m in sorted(c.month.unique()) if "2025-01" <= m <= "2026-09"]
    Xl = sp.hstack([X, sp.csr_matrix(lex[:, None].astype(np.float32))]).tocsr()
    names = np.r_[vocab, ["EERIE_LEXICON"]]

    def z_for(mask):
        ms, mi, C, N = A.cell_counts(c, Xl, bins, mask)
        return A.zscores(C, N, mi, w1, w0)[0]

    wts = pd.Series(bins).value_counts(normalize=True).sort_index()

    def share(mask):  # length-adjusted share of posts using the lexicon, early vs late
        out = {}
        for name, per in [("early", early), ("late", late)]:
            m = mask & per
            g = pd.Series(lex[m]).groupby(bins[m]).mean()
            out[name] = round(float(g.reindex(wts.index).fillna(0).mul(wts).sum()), 4)
        return out

    rng = np.random.default_rng(A.SEED)
    allm = np.ones(len(c), bool)
    noem = ~em
    rand = allm.copy()
    drop = rng.choice(np.flatnonzero(late & ~em), int((late & em).sum()), replace=False)
    rand[drop] = False  # same late sample size as noem, but removing random posts
    z_all, z_no, z_rd = z_for(allm), z_for(noem), z_for(rand)
    top = np.argsort(-z_all)[:30]
    rows = [{"word": str(names[j]), "z_all": round(float(z_all[j]), 1), "z_without_em_dash_posts": round(float(z_no[j]), 1),
             "z_random_posts_removed": round(float(z_rd[j]), 1)} for j in top]
    focus = {}
    for wd in ["unsettling", "lingering", "genuinely", "incredibly", "eerie", "surreal", "vivid", "EERIE_LEXICON"]:
        j = np.flatnonzero(names == wd)
        if len(j):
            j = j[0]
            focus[wd] = {"z_all": round(float(z_all[j]), 1), "z_without_em_dash_posts": round(float(z_no[j]), 1),
                         "z_random_posts_removed": round(float(z_rd[j]), 1)}
    sh_all, sh_no = share(allm), share(noem)
    out = {"design": "Jul 2023-Jun 2024 vs Jan 2025-Sep 2026 (both Period B), one post per author per month, length-standardized z",
           "posts_early": int(early.sum()), "posts_late": int(late.sum()),
           "late_em_dash_posts_removed": int((late & em).sum()), "early_em_dash_posts_removed": int((early & em).sum()),
           "eerie_lexicon": EERIE,
           "eerie_lexicon_share": {"all_posts": sh_all, "without_em_dash_posts": sh_no,
                                   "rise_all": round(sh_all["late"] / sh_all["early"], 3),
                                   "rise_without_em_dash": round(sh_no["late"] / sh_no["early"], 3)},
           "focus_words": focus,
           "top30_rising_words_naive": rows,
           "share_of_top30_losing_half_their_z": round(float(np.mean([r["z_without_em_dash_posts"] < 0.5 * r["z_all"] for r in rows])), 2),
           "reading": ("Removing the ~5% of late posts with an em dash removes only part of AI-polished writing, so z without "
                       "them is an upper bound on the part not explained by that marker. The random-removal column shows "
                       "how much z would fall from the smaller sample alone.")}
    save("ai_eerie_check.json", out)
    print(json.dumps({k: out[k] for k in ["posts_early", "posts_late", "late_em_dash_posts_removed", "eerie_lexicon_share",
                                          "focus_words", "share_of_top30_losing_half_their_z"]}, indent=1))
    for r in rows:
        print(r)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pcdiag"
    t0 = time.time()
    globals()[cmd]()
    print(f"{cmd} done in {time.time() - t0:.0f}s")
