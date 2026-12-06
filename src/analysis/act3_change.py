"""Act 3: did COVID (and the Ukraine invasion) change what people dream, beyond normal drift?

    python act3_change.py              # full run on Period A (Jan 2016 - Jun 2023)
    python act3_change.py --selftest   # checks that the per-word z-scores are N(0, 1) on random splits

Design (aggregates only; no post text, authors or IDs are written):
  * Period A only (Jan 2016 - Jun 2023), clean posts (not removed, >= 30 words).
  * One post per author per month (random, seeded), so heavy posters don't dominate.
  * Fixed vocabulary: presence of each word in a post; words in >= 100 posts and <= 50% of posts.
  * Comparisons: every 4-month window vs. the same calendar window k years earlier.
  * Per-word test: two-proportion z-test on the share of posts containing the word,
    directly standardized to the pooled distribution of post length (10 bins), because
    posts got shorter over time.
  * Higher Criticism (HC+) over the vocabulary, calibrated three ways:
      1. placebo distribution: the same statistic on all pre-COVID year-pairs;
      2. empirical null (Efron): standardize each comparison's z-scores by their central
         peak, then HC+ (src/analysis/hc_adjusted.py);
      3. PC-adjusted HC: remove the top drift directions learned from the placebo z-vectors,
         with a leave-one-out placebo reference (src/analysis/hc_adjusted.py).
  * Events are fixed in advance (EVENTS below). Each is also run with its event vocabulary
    removed, and on dream-narrative posts / with question posts excluded (composition).
Outputs: results/act3/act3_results.json, results/act3/act3_by_window.csv, results/act3/*.png
"""
import argparse
import json
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import norm
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
from check_data import NARRATIVE, QUESTION  # noqa: E402
from course_methods_check import GENERIC, tokens  # noqa: E402
from explore import load_clean  # noqa: E402
from hc import hc_stat  # noqa: E402
from hc_adjusted import DriftModel, hc_empirical_null, leave_one_out_placebo_hc, two_sided  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "results", "act3")
PERIOD_A_END = "2023-07-01"
WIN = 4            # window length in months
N_BINS = 10        # post-length bins for standardization
MIN_DF, MAX_DF = 100, 0.5
SEED = 236
K_DRIFT = [1, 3, 5]

# Events are fixed before looking at results: (label, event window start, baseline window start).
EVENTS = [
    ("COVID onset: Mar-Jun 2020 vs 2019", "2020-03", "2019-03"),
    ("COVID, two years on: Mar-Jun 2021 vs 2019", "2021-03", "2019-03"),
    ("Ukraine invasion: Mar-Jun 2022 vs 2021", "2022-03", "2021-03"),
    ("Ukraine invasion: Mar-Jun 2022 vs 2019 (skips COVID years)", "2022-03", "2019-03"),
]
EVENT_WORDS = {
    "pandemic": {"covid", "coronavirus", "corona", "virus", "pandemic", "quarantine", "quarantined", "lockdown",
                 "lockdowns", "distancing", "social", "mask", "masks", "vaccine", "vaccinated", "vaccines", "outbreak",
                 "infected", "symptoms", "isolation", "sick", "hospital", "disease", "epidemic", "apocalypse",
                 "zombie", "zombies", "toilet", "paper", "ventilator", "positive", "tested"},
    "war": {"war", "wars", "soldier", "soldiers", "nuclear", "nukes", "nuke", "missile", "missiles", "bomb", "bombs",
            "bombing", "invasion", "invaded", "russia", "russian", "russians", "ukraine", "ukrainian", "putin",
            "army", "tank", "tanks", "military", "troops", "refugees"},
}
FILTERS = {
    "all clean posts": None,
    "dream-narrative posts only": "narrative",
    "question-style posts excluded": "not_question",
}


def months_between(a, b):
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def add_months(m, k):
    y, mo = int(m[:4]), int(m[5:7]) - 1 + k
    return f"{y + mo // 12:04d}-{mo % 12 + 1:02d}"


def window(start):
    return [add_months(start, i) for i in range(WIN)]


def build(c):
    """Binary post x word matrix, length bins, month index, and filter masks."""
    rng = np.random.default_rng(SEED)
    c = c.assign(_r=rng.random(len(c)))
    keep = c.author.isna() | ~c.sort_values("_r").duplicated(["author", "month"]).reindex(c.index)
    c = c[keep].drop(columns="_r").reset_index(drop=True)
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, binary=True,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC), min_df=MIN_DF, max_df=MAX_DF)
    X = vec.fit_transform(c.low).tocsr().astype(np.float32)
    vocab = np.array(vec.get_feature_names_out())
    bins = pd.qcut(c.n_words, N_BINS, labels=False, duplicates="drop").to_numpy()
    masks = {"narrative": c.low.str.contains(NARRATIVE).to_numpy(),
             "not_question": ~c.low.str.contains(QUESTION).to_numpy()}
    return c, X, vocab, bins, masks


def cell_counts(c, X, bins, mask=None):
    """Counts per (month, length bin): posts N[m, b] and posts containing each word C[m, b, :]."""
    months = sorted(c.month.unique())
    mi = {m: i for i, m in enumerate(months)}
    idx = np.ones(len(c), bool) if mask is None else mask
    mcode = c.month.map(mi).to_numpy()
    nb = bins.max() + 1
    cell = (mcode * nb + bins)[idx]
    G = sp.csr_matrix((np.ones(idx.sum()), (cell, np.arange(idx.sum()))), shape=(len(months) * nb, idx.sum()))
    C = np.asarray((G @ X[idx]).todense()).reshape(len(months), nb, -1)
    N = np.bincount(cell, minlength=len(months) * nb).reshape(len(months), nb).astype(float)
    return months, mi, C, N


def zscores(C, N, mi, w1, w0):
    """Length-standardized two-proportion z per word for window w1 (event) vs w0 (baseline)."""
    i1 = [mi[m] for m in w1]
    i0 = [mi[m] for m in w0]
    x1, n1 = C[i1].sum(0), N[i1].sum(0)
    x0, n0 = C[i0].sum(0), N[i0].sum(0)
    ok = (n1 > 0) & (n0 > 0)
    w = (n1 + n0) * ok
    w = w / w.sum()
    r1 = np.divide(x1, n1[:, None], out=np.zeros_like(x1), where=n1[:, None] > 0)
    r0 = np.divide(x0, n0[:, None], out=np.zeros_like(x0), where=n0[:, None] > 0)
    pb = np.divide(x1 + x0, (n1 + n0)[:, None], out=np.zeros_like(x1), where=(n1 + n0)[:, None] > 0)
    inv = np.divide(1, n1, out=np.zeros_like(n1), where=n1 > 0) + np.divide(1, n0, out=np.zeros_like(n0), where=n0 > 0)
    diff = (w[:, None] * (r1 - r0)).sum(0)
    var = ((w ** 2 * inv)[:, None] * pb * (1 - pb)).sum(0)
    z = np.divide(diff, np.sqrt(var), out=np.zeros_like(diff), where=var > 0)
    return z, int(n1.sum()), int(n0.sum())


def hc_plus(z):
    H, istar, pstar = hc_stat(two_sided(z))
    return float(H), int(istar) if istar else None


def emp_p(obs, ref):
    ref = np.asarray(ref)
    return float((1 + (ref >= obs).sum()) / (1 + len(ref)))


def top_words(z, vocab, k=12):
    o = np.argsort(-np.abs(z))
    up = [str(vocab[j]) for j in o if z[j] > 0][:k]
    down = [str(vocab[j]) for j in o if z[j] < 0][:k]
    return up, down


def selftest(c, X, vocab, bins):
    """Random half-splits of the same months should give z-scores close to N(0, 1)."""
    rng = np.random.default_rng(1)
    sub = c[c.month.isin(window("2019-03"))].index.to_numpy()
    out = []
    for rep in range(5):
        lab = rng.random(len(sub)) < 0.5
        cc = c.loc[sub].copy()
        cc["month"] = np.where(lab, "A", "B")
        months, mi, C, N = cell_counts(cc, X[sub], bins[sub])
        z, _, _ = zscores(C, N, mi, ["A"], ["B"])
        z = z[z != 0]
        out.append((round(float(z.mean()), 3), round(float(z.std()), 3), round(hc_plus(z)[0], 2)))
    print("random splits (z mean, z sd, HC+):", out)
    print("expect mean ~ 0, sd ~ 1, HC+ mostly below ~5")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    c = load_clean()
    c = c[c.date < pd.Timestamp(PERIOD_A_END, tz="UTC")].copy()
    c, X, vocab, bins, masks = build(c)
    print(f"Period A: {len(c):,} posts after one-per-author-per-month, vocab {len(vocab):,}, {time.time() - t0:.0f}s")
    if args.selftest:
        selftest(c, X, vocab, bins)
        return

    res = {"design": {"period": "2016-01 to 2023-06", "window_months": WIN, "length_bins": N_BINS,
                      "vocab_rule": f"presence; df >= {MIN_DF}, <= {MAX_DF:.0%} of posts", "vocab_size": int(len(vocab)),
                      "posts_after_one_per_author_month": int(len(c)), "events": EVENTS,
                      "seed": SEED}}
    rows, Z_by = [], {}
    for fname, fkey in FILTERS.items():
        mask = None if fkey is None else masks[fkey]
        months, mi, C, N = cell_counts(c, X, bins, mask)
        first, last = months[0], months[-1]
        # all year-lag comparisons (lag 1, 2, 3 years) whose windows sit inside Period A
        comps = []
        for lag in (1, 2, 3):
            for s in months:
                b = add_months(s, -12 * lag)
                if b >= first and months_between(s, last) >= WIN - 1:
                    comps.append((s, b, lag))
        Z = {}
        for s, b, lag in comps:
            z, n1, n0 = zscores(C, N, mi, window(s), window(b))
            Z[(s, b)] = z
            H, istar = hc_plus(z)
            He, ie, (dlt, sg), _ = hc_empirical_null(z)
            rows.append({"filter": fname, "start": s, "baseline": b, "lag_years": lag, "n_event": n1, "n_base": n0,
                         "HC_plus": round(H, 3), "i_star": istar, "HC_empirical_null": round(float(He), 3),
                         "null_delta": round(dlt, 3), "null_sigma": round(sg, 3),
                         "placebo": s <= "2019-11" and lag == 1})
        Z_by[fname] = Z
        print(f"{fname}: {len(comps)} comparisons, {time.time() - t0:.0f}s")
    W = pd.DataFrame(rows)
    W.to_csv(os.path.join(OUT, "act3_by_window.csv"), index=False)

    out_events = {}
    for fname in FILTERS:
        Wf = W[W["filter"] == fname]
        Z = Z_by[fname]
        ev_out = {}
        for label, s, b in EVENTS:
            lag = months_between(b, s) // 12
            # placebo reference: pre-COVID pairs with the same lag, both windows ending before Mar 2020
            ref = Wf[(Wf.lag_years == lag) & (Wf.start <= "2019-11")]
            refZ = np.array([Z[(r.start, r.baseline)] for r in ref.itertuples()])
            z = Z[(s, b)]
            H, istar = hc_plus(z)
            He, ie, (dlt, sg), _ = hc_empirical_null(z)
            ent = {"n_event": int(Wf[(Wf.start == s) & (Wf.baseline == b)].n_event.iloc[0]),
                   "n_base": int(Wf[(Wf.start == s) & (Wf.baseline == b)].n_base.iloc[0]),
                   "n_placebos": int(len(ref)),
                   "HC_plus": round(H, 2), "i_star": istar, "i_star_share": round(istar / len(vocab), 4) if istar else None,
                   "placebo_HC_plus_median_max": [round(float(ref.HC_plus.median()), 2), round(float(ref.HC_plus.max()), 2)],
                   "placebo_p_HC_plus": round(emp_p(H, ref.HC_plus), 4),
                   "ratio_to_max_placebo": round(H / float(ref.HC_plus.max()), 2),
                   "HC_empirical_null": round(float(He), 2), "empirical_null_delta_sigma": [round(dlt, 3), round(sg, 3)],
                   "placebo_HC_empirical_null_max": round(float(ref.HC_empirical_null.max()), 2),
                   "placebo_p_empirical_null": round(emp_p(He, ref.HC_empirical_null), 4)}
            pc = {}
            if len(refZ) >= 6:
                for K in K_DRIFT:
                    if K >= len(refZ) - 1:
                        continue
                    model = DriftModel(refZ)
                    Hk = float(model.hc(z, K)[0])
                    loo = leave_one_out_placebo_hc(refZ, K)
                    pc[f"K={K}"] = {"HC": round(Hk, 2), "placebo_max": round(float(loo.max()), 2),
                                    "placebo_p": round(emp_p(Hk, loo), 4)}
            ent["PC_adjusted_HC"] = pc
            ent["top_up"], ent["top_down"] = top_words(z, vocab)
            # event vocabulary removed
            ev_kind = "pandemic" if label.startswith("COVID") else "war"
            keepw = ~np.isin(vocab, list(EVENT_WORDS[ev_kind]))
            refZk = refZ[:, keepw] if len(refZ) else refZ
            Hr, ir = hc_plus(z[keepw])
            ref_r = [hc_plus(zz)[0] for zz in refZk]
            Her = float(hc_empirical_null(z[keepw])[0])
            ref_er = [float(hc_empirical_null(zz)[0]) for zz in refZk]
            ent["event_words_removed"] = {
                "words_removed": int((~keepw).sum()), "HC_plus": round(Hr, 2), "i_star": ir,
                "placebo_p_HC_plus": round(emp_p(Hr, ref_r), 4), "ratio_to_max_placebo": round(Hr / max(ref_r), 2),
                "HC_empirical_null": round(Her, 2), "placebo_p_empirical_null": round(emp_p(Her, ref_er), 4),
                "top_up": top_words(z[keepw], vocab[keepw])[0], "top_down": top_words(z[keepw], vocab[keepw])[1]}
            ev_out[label] = ent
        out_events[fname] = ev_out
    res["events"] = out_events

    # Power check: is a weaker result on dream-narrative posts just the smaller sample?
    # Draw random subsamples of ALL posts at the narrative share, rerun the COVID onset test
    # and its placebos on the same subsample, and compare.
    q = float(masks["narrative"].mean())
    rng = np.random.default_rng(SEED + 1)
    pw = []
    for rep in range(10):
        m_sub = rng.random(len(c)) < q
        months, mi, C, N = cell_counts(c, X, bins, m_sub)
        first, last = months[0], months[-1]
        pl, ple = [], []
        for s in months:
            b = add_months(s, -12)
            if b >= first and s <= "2019-11":
                zz = zscores(C, N, mi, window(s), window(b))[0]
                pl.append(hc_plus(zz)[0]); ple.append(float(hc_empirical_null(zz)[0]))
        z = zscores(C, N, mi, window("2020-03"), window("2019-03"))[0]
        keepw = ~np.isin(vocab, list(EVENT_WORDS["pandemic"]))
        pw.append({"HC_plus": round(hc_plus(z)[0], 2), "placebo_p": round(emp_p(hc_plus(z)[0], pl), 4),
                   "HC_empirical_null": round(float(hc_empirical_null(z)[0]), 2),
                   "placebo_p_empirical_null": round(emp_p(float(hc_empirical_null(z)[0]), ple), 4),
                   "removed_placebo_p_empirical_null": round(emp_p(float(hc_empirical_null(z[keepw])[0]),
                                                                  [float(hc_empirical_null(zz)[0]) for zz in [zscores(C, N, mi, window(s2), window(add_months(s2, -12)))[0][keepw] for s2 in months if add_months(s2, -12) >= first and s2 <= "2019-11"]]), 4)})
    res["power_check_random_subsample_at_narrative_share"] = {
        "share": round(q, 3), "reps": pw,
        "share_reps_beyond_all_placebos_plain": float(np.mean([r["placebo_p"] <= round(1 / 36, 4) for r in pw])),
        "share_reps_beyond_all_placebos_empirical_null": float(np.mean([r["placebo_p_empirical_null"] <= round(1 / 36, 4) for r in pw]))}

    # Rank of each 1-year comparison over the whole of Period A (all clean posts)
    Wa = W[(W["filter"] == "all clean posts") & (W.lag_years == 1)].copy()
    for col in ["HC_plus", "HC_empirical_null"]:
        Wa[col + "_rank"] = Wa[col].rank(ascending=False).astype(int)
    res["one_year_comparisons_ranked"] = {
        "n": int(len(Wa)),
        "top5_HC_plus": Wa.nlargest(5, "HC_plus")[["start", "baseline", "HC_plus"]].to_dict("records"),
        "top5_empirical_null": Wa.nlargest(5, "HC_empirical_null")[["start", "baseline", "HC_empirical_null"]].to_dict("records"),
        "covid_onset_rank": {col: int(Wa[Wa.start == "2020-03"][col + "_rank"].iloc[0]) for col in ["HC_plus", "HC_empirical_null"]},
        "ukraine_rank": {col: int(Wa[Wa.start == "2022-03"][col + "_rank"].iloc[0]) for col in ["HC_plus", "HC_empirical_null"]}}
    pl = Wa[Wa.placebo]
    Wa["year"] = Wa.start.str[:4]
    res["one_year_comparisons_ranked"]["windows_above_all_placebos_by_start_year"] = {
        col: Wa[~Wa.placebo].assign(above=Wa[col] > pl[col].max()).groupby("year").above.agg(["sum", "size"])
               .astype(int).to_dict("index") for col in ["HC_plus", "HC_empirical_null"]}
    # leading words for the strongest non-COVID windows (drift diagnostics)
    months, mi, C, N = cell_counts(c, X, bins, None)
    diag = {}
    for s0 in ["2022-07", "2022-08", "2021-02"]:
        z = zscores(C, N, mi, window(s0), window(add_months(s0, -12)))[0]
        up, down = top_words(z, vocab, 10)
        diag[f"{s0} vs {add_months(s0, -12)}"] = {"up": up, "down": down}
    res["one_year_comparisons_ranked"]["leading_words_other_strong_windows"] = diag
    with open(os.path.join(OUT, "act3_results.json"), "w") as f:
        json.dump(res, f, indent=1)

    # Figure: HC+ for every 1-year comparison over time, placebo band, events marked
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True)
    Wa = W[(W["filter"] == "all clean posts") & (W.lag_years == 1)].sort_values("start")
    x = pd.to_datetime(Wa.start + "-01")
    for ax, col, title in [(axes[0], "HC_plus", "HC+ (plain)"), (axes[1], "HC_empirical_null", "HC+ after empirical null")]:
        pl = Wa[Wa.placebo]
        ax.axhspan(pl[col].min(), pl[col].max(), color="grey", alpha=.2, label="placebo range (2017-2019)")
        ax.plot(x, Wa[col], "o-", ms=3, color="k", lw=1)
        for s, lab in [("2020-03", "COVID onset"), ("2022-03", "Ukraine")]:
            v = Wa[Wa.start == s][col]
            if len(v):
                ax.plot(pd.to_datetime(s + "-01"), v.iloc[0], "o", color="r", ms=7)
                ax.annotate(lab, (pd.to_datetime(s + "-01"), v.iloc[0]), xytext=(5, 5), textcoords="offset points", fontsize=8)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("start of 4-month window (vs. same months a year earlier)")
    axes[0].legend(fontsize=7)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "act3_hc_over_time.png"), dpi=150)
    plt.close()
    print(f"done in {time.time() - t0:.0f}s -> {OUT}")


if __name__ == "__main__":
    main()
