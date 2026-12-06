"""Section 4: which words changed? Efron local false discovery rate (Lecture 2) for each event.

    python act3_lfdr.py --selftest   # synthetic check: planted N(4, 1) words among N(0.1, 1.1^2) nulls
    python act3_lfdr.py              # events and placebos in Period A -> results/act3/act3_lfdr.json, fig_lfdr.png

Design (aggregates only; word lists and counts, no post text, authors or IDs):
  * Inputs: per-word length-standardized z-scores from act3_change.py (Period A, clean posts,
    one post per author per month, fixed 7,909-word vocabulary), for the four pre-registered
    events and for every placebo pair with the same year lag (both windows before March 2020).
  * Null density f0 = N(delta, sigma^2) from Efron's central matching (hc_adjusted.empirical_null).
  * Mixture density f by Lindsey's method: 120 equal bins on [-8, 8], Poisson regression of the
    bin counts on a cubic B-spline basis (6 knots, i.e. about 7 degrees of freedom);
    f = fitted count / (number of words x bin width). z beyond +-8 is evaluated at the boundary.
  * pi0 by central matching: share of z within delta +- sigma divided by its N(0, 1) share, capped at 1.
  * lfdr(z) = min(1, pi0 f0(z) / f(z)); a word is a discovery when lfdr < 0.2.
  * Calibration: the number of discoveries in each placebo pair; event p = (1 + #placebos with at
    least as many) / (1 + #placebos). Repeated with the event vocabulary removed (refit on the rest).
  * Equal size: COVID onset subsampled to the median placebo window sizes (20 draws).
"""
import argparse
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import SplineTransformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
import act3_change as A  # noqa: E402
import act3_extensions as E  # noqa: E402
from hc_adjusted import empirical_null  # noqa: E402

LO, HI, NBIN = -8.0, 8.0, 120
THRESH = 0.2
EDGES = np.linspace(LO, HI, NBIN + 1)
MIDS = (EDGES[:-1] + EDGES[1:]) / 2
WIDTH = EDGES[1] - EDGES[0]


def lfdr(z):
    """Local fdr for each z. Returns lfdr, and a dict with delta, sigma, pi0 and the fitted curves."""
    z = np.asarray(z, float)
    n = len(z)
    delta, sigma = empirical_null(z)
    counts = np.histogram(np.clip(z, LO, HI - 1e-9), bins=EDGES)[0]
    spl = SplineTransformer(n_knots=6, degree=3, extrapolation="constant").fit(MIDS[:, None])
    with warnings.catch_warnings():   # spurious matmul RuntimeWarnings from the macOS BLAS; fit is unaffected
        warnings.simplefilter("ignore", RuntimeWarning)
        reg = PoissonRegressor(alpha=1e-4, max_iter=3000).fit(spl.transform(MIDS[:, None]), counts)
    f = lambda x: reg.predict(spl.transform(np.clip(x, LO, HI)[:, None])) / (n * WIDTH)
    pi0 = min(1.0, float(np.mean(np.abs(z - delta) < sigma)) / (norm.cdf(1) - norm.cdf(-1)))
    f0 = norm.pdf(z, delta, sigma)
    lf = np.minimum(1.0, pi0 * f0 / np.maximum(f(z), 1e-300))
    return lf, {"delta": delta, "sigma": sigma, "pi0": pi0, "f": f, "counts": counts}


def selftest():
    """5,000 null z ~ N(0.1, 1.1^2) plus 50 planted z ~ N(4, 1). The oracle lfdr (true f0, f1 and pi0)
    finds only about half of the planted words at 0.2, because a N(4, 1) word often lands where nulls
    with sd 1.1 are still common; so we require the estimate to match the oracle's share within 10
    points and to flag at most 1% of null words."""
    rng = np.random.default_rng(A.SEED)
    z = np.r_[rng.normal(0.1, 1.1, 5000), rng.normal(4, 1, 50)]
    lf, info = lfdr(z)
    f0, f1 = 5000 * norm.pdf(z, 0.1, 1.1), 50 * norm.pdf(z, 4, 1)
    oracle = f0 / (f0 + f1)
    hit, fa = float(np.mean(lf[5000:] < THRESH)), float(np.mean(lf[:5000] < THRESH))
    ohit = float(np.mean(oracle[5000:] < THRESH))
    ok = hit >= ohit - 0.10 and fa <= 0.01
    print(f"null N(0.1, 1.1^2) fitted as N({info['delta']:.2f}, {info['sigma']:.2f}^2), pi0 = {info['pi0']:.3f}")
    print(f"planted words with lfdr < {THRESH}: {hit:.0%} (oracle {ohit:.0%}); null words flagged: {fa:.2%} "
          f"(need <= 1%) -> {'PASS' if ok else 'FAIL'}")
    return {"planted_share_found": round(hit, 3), "oracle_planted_share_found": round(ohit, 3),
            "null_share_flagged": round(fa, 4), "fitted_null": [round(info["delta"], 3), round(info["sigma"], 3)],
            "pi0": round(info["pi0"], 3), "pass": ok}


def discoveries(z, vocab, k=40):
    lf, info = lfdr(z)
    d = np.flatnonzero(lf < THRESH)
    d = d[np.argsort(-np.abs(z[d]))]
    return {"n": int(len(d)), "n_up": int((z[d] > 0).sum()), "n_down": int((z[d] < 0).sum()),
            "words": [{"word": str(vocab[j]), "z": round(float(z[j]), 2), "lfdr": round(float(lf[j]), 3)} for j in d[:k]],
            "null_delta_sigma": [round(info["delta"], 3), round(info["sigma"], 3)], "pi0": round(info["pi0"], 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    st = selftest()
    if args.selftest:
        return
    t0 = time.time()
    c = A.load_clean()
    c, X, vocab, bins, _ = A.build(c[c.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")].copy())
    months, mi, C, N = A.cell_counts(c, X, bins)
    print(f"Period A: {len(c):,} posts, vocab {len(vocab):,}, {time.time() - t0:.0f}s")
    zs = lambda s, b: A.zscores(C, N, mi, A.window(s), A.window(b))[0]
    out = {"design": {"threshold": THRESH, "bins": [LO, HI, NBIN], "spline": "cubic B-spline, 6 knots",
                      "null": "Efron central matching (half-width 1.5, 60 bins)", "pi0": "central matching, capped at 1",
                      "vocab_size": int(len(vocab)), "posts": int(len(c))},
           "selftest": st, "events": {}}
    placebo_rows = []
    for label, s, b in A.EVENTS:
        lag = A.months_between(b, s) // 12
        kind = "pandemic" if label.startswith("COVID") else "war"
        keep = ~np.isin(vocab, list(A.EVENT_WORDS[kind]))
        starts = [p for p in E.placebo_starts(months, lag)]
        pl_all, pl_rm = [], []
        for p in starts:
            zp = zs(p, A.add_months(p, -12 * lag))
            na, nr = discoveries(zp, vocab, 0)["n"], discoveries(zp[keep], vocab[keep], 0)["n"]
            pl_all.append(na)
            pl_rm.append(nr)
            if lag == 1 and kind == "pandemic":
                placebo_rows.append({"start": p, "n_disc": na, "n_disc_pandemic_removed": nr,
                                     "HC_plus": round(A.hc_plus(zp)[0], 3), "max_abs_z": round(float(np.abs(zp).max()), 3)})
        z = zs(s, b)
        ev = discoveries(z, vocab)
        evr = discoveries(z[keep], vocab[keep])
        ev_words = sum(w["word"] in A.EVENT_WORDS[kind] for w in ev["words"])
        out["events"][label] = {
            "lag_years": lag, "n_placebos": len(starts),
            "all_words": {**ev, "event_words_among_listed": int(ev_words),
                          "placebo_n_median_max": [float(np.median(pl_all)), int(max(pl_all))],
                          "placebo_p": round(E.A.emp_p(ev["n"], pl_all), 4)},
            "event_words_removed": {**evr, "words_removed": int((~keep).sum()),
                                    "placebo_n_median_max": [float(np.median(pl_rm)), int(max(pl_rm))],
                                    "placebo_p": round(E.A.emp_p(evr["n"], pl_rm), 4)}}
        print(f"{label}: {ev['n']} discoveries (placebo max {max(pl_all)}), "
              f"without event words {evr['n']} (placebo max {max(pl_rm)}), {time.time() - t0:.0f}s")
    pl = pd.DataFrame(placebo_rows)
    out["placebos_lag1"] = pl.to_dict("records")
    # COVID onset at the median placebo size
    rng = np.random.default_rng(A.SEED + 31)
    pan = ~np.isin(vocab, list(A.EVENT_WORDS["pandemic"]))
    n1 = int(np.median([c.month.isin(A.window(p)).sum() for p in pl.start]))
    n0 = int(np.median([c.month.isin(A.window(A.add_months(p, -12))).sum() for p in pl.start]))
    draws = []
    for _ in range(20):
        z = E.pair_stats(c, X, bins, "2020-03", "2019-03", n1=n1, n0=n0, rng=rng, return_z=True)
        draws.append({"n_disc": discoveries(z, vocab, 0)["n"], "n_disc_pandemic_removed": discoveries(z[pan], vocab[pan], 0)["n"],
                      "HC_plus": round(A.hc_plus(z)[0], 3), "max_abs_z": round(float(np.abs(z).max()), 3)})
    dr = pd.DataFrame(draws)
    out["covid_onset_at_placebo_size"] = {
        "sizes": [n1, n0], "draws": 20, "per_draw": draws,
        "n_disc_median_range": [float(dr.n_disc.median()), int(dr.n_disc.min()), int(dr.n_disc.max())],
        "share_draws_more_disc_than_every_placebo": float((dr.n_disc > pl.n_disc.max()).mean()),
        "removed_n_disc_median_range": [float(dr.n_disc_pandemic_removed.median()), int(dr.n_disc_pandemic_removed.min()),
                                        int(dr.n_disc_pandemic_removed.max())],
        "removed_share_draws_more_than_every_placebo": float((dr.n_disc_pandemic_removed > pl.n_disc_pandemic_removed.max()).mean())}
    E.save("act3_lfdr.json", out)
    fig_lfdr(zs("2020-03", "2019-03"))
    print(json.dumps({k: v for k, v in out.items() if k != "placebos_lag1"}, indent=1)[:6000])


def fig_lfdr(z):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, MUTED, GRID, DREAMS, GREY = "#1b1d1c", "#686b66", "#e4e2dc", "#7b61e8", "#a3a39e"
    lf, info = lfdr(z)
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    ax.bar(MIDS, info["counts"], width=WIDTH * 0.9, color=GREY, lw=0)
    xs = np.linspace(LO, HI, 400)
    n = len(z)
    ax.plot(xs, info["f"](xs) * n * WIDTH, color=INK, lw=1.6, label="fitted mixture f (Lindsey)")
    ax.plot(xs, info["pi0"] * norm.pdf(xs, info["delta"], info["sigma"]) * n * WIDTH, color=DREAMS, lw=1.6,
            ls=(0, (4, 2)), label=r"$\pi_0 f_0$ (empirical null)")
    d = lf < THRESH
    ax.plot(np.clip(z[d], LO, HI), np.full(d.sum(), 2), "|", color=DREAMS, ms=10, mew=1.5, label=f"lfdr < {THRESH}")
    ax.set_yscale("log")
    ax.set_ylim(0.8, None)
    ax.set_xlabel("per-word z, COVID onset (Mar-Jun 2020 vs 2019); |z| > 8 shown at 8")
    ax.set_ylabel("words per bin (log)")
    ax.legend(frameon=False, fontsize=7.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    plt.tight_layout()
    path = os.path.join(A.OUT, "fig_lfdr.png")
    plt.savefig(path, dpi=200, facecolor="white")
    plt.close()
    print("wrote", path)


if __name__ == "__main__":
    main()
