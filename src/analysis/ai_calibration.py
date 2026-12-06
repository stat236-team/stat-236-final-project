"""Calibration of the post-2023 writing shift against ordinary pre-ChatGPT drift (aggregates only).

Why this script exists. The detector in ai_hc_detector.py compared Nov 2024 with only three
Period-B placebos that share six of their seven months, and it used the empirical-null HC,
which re-centres and re-scales the z-scores. When many words move a little at once (a dense
shift), the empirical null absorbs it: the fitted null scale sigma rises above 1 and the
HC computed after standardization no longer sees it. This script therefore

  1. builds a reference distribution of ordinary drift from Period A (pre-ChatGPT,
     2016-01..2022-11): every pair of adjacent 7-month blocks, at a common sample size, with
     the same vocabulary, style features, length standardization and statistics, and compares
     every Period-B rolling cutoff with it. Four statistics are kept so that sparse and dense
     change are read separately: HC+ under the theoretical null, HC+ after the empirical null,
     max|z|, and the empirical-null scale sigma (a dense-shift index);
  2. calibrates the headline split (16 months before vs 23 months after Nov 2024) against
     Period-A placements of the same two window lengths, which matches both sample size and
     the time between windows;
  3. measures power: rises of r% planted in k words of real Period-A placebo pairs, scored
     against the reference distribution;
  4. repeats the returning-author em-dash check on two pre-ChatGPT placebo splits;
  5. checks how the cutoff month depends on the "twice the pre-ChatGPT maximum" rule;
  6. locates the step in the word "nightmare" around the October 2020 Nightmare flair.

Event words (the pandemic and war lists of act3_change.py) are dropped from every feature set,
so the COVID and Ukraine words do not inflate the Period-A reference.
Writes results/ai/ai_calibration.json.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
import act3_change as A  # noqa: E402
import ai_hc_detector as D  # noqa: E402
from ai_composition import QUESTION, spanish_flag  # noqa: E402
from hc import hc_stat  # noqa: E402
from hc_adjusted import hc_empirical_null, two_sided  # noqa: E402

OUT = os.path.join(A.ROOT, "results", "ai")
W7 = 7                    # block length (months) of the rolling comparisons
N7 = 6000                 # common posts per block for the 7-month comparisons
NH = 6000                 # common posts per window for the headline-length comparisons
N_DRAWS = 10
A_FIRST, A_LAST = "2016-01", "2022-11"      # pre-ChatGPT part of Period A
B_FIRST, B_LAST = "2023-07", "2026-09"
TARGET = "2024-11"
STATS = ["hc_plus", "empirical_null_hc", "max_abs_z", "empirical_null_scale", "empirical_null_center", "mean_z2"]


def scores(z):
    h, _, _ = hc_stat(two_sided(z))
    he, _, null, _ = hc_empirical_null(z)
    return {"hc_plus": float(h), "empirical_null_hc": float(he), "max_abs_z": float(np.max(np.abs(z))),
            "empirical_null_scale": float(null[1]), "empirical_null_center": float(null[0]),
            "mean_z2": float(np.mean(z ** 2))}


def compare(X, bins, left, right, n, seed, n_draws=N_DRAWS):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_draws):
        i0 = rng.choice(left, n, replace=False)
        i1 = rng.choice(right, n, replace=False)
        rows.append(scores(D.strat_z(X, i1, i0, bins)))
    return {k: round(float(np.median([r[k] for r in rows])), 4) for k in STATS}


def period_matrices(df, vec):
    Wm = vec.transform(df.low).tocsr().astype(np.float32)
    S = D.style_matrix(df)
    X = sp.hstack([Wm, S], format="csr")
    bins = pd.qcut(df.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
    em = np.asarray(S[:, 0].todense()).ravel().astype(bool)
    q = df.low.str.contains(QUESTION).to_numpy()
    es = spanish_flag(df.low).to_numpy()
    return X, bins, em, q, es


def build():
    clean = A.load_clean()
    pa = D.author_month_sample(clean[clean.date < pd.Timestamp(A.PERIOD_A_END, tz="UTC")])
    vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                          stop_words=sorted(A.ENGLISH_STOP_WORDS | A.GENERIC),
                          min_df=A.MIN_DF, max_df=A.MAX_DF)
    vec.fit(pa.low)
    vocab = vec.get_feature_names_out()
    pb = D.author_month_sample(clean[(clean.date >= pd.Timestamp("2023-07-01", tz="UTC")) &
                                     (clean.date < pd.Timestamp("2026-10-01", tz="UTC"))])
    wv = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                         vocabulary={w: i for i, w in enumerate(vocab)})
    names = np.r_[vocab, ["STYLE_" + x for x in D.STYLE_NAMES]]
    return clean, pa, pb, period_matrices(pa, wv), period_matrices(pb, wv), names


def cutoffs(first, last, before, after):
    out, m = [], A.add_months(first, before)
    while A.add_months(m, after - 1) <= last:
        out.append(m)
        m = A.add_months(m, 1)
    return out


def summarize(vals):
    v = np.asarray(vals, float)
    return {"n": int(len(v)), "median": round(float(np.median(v)), 3),
            "p95": round(float(np.quantile(v, 0.95)), 3), "max": round(float(v.max()), 3)}


def part_rolling(pa, pb, MA, MB, variants, t0):
    out = {}
    a_cuts = cutoffs(A_FIRST, A_LAST, W7, W7)
    b_cuts = cutoffs(B_FIRST, B_LAST, W7, W7)
    for vname, (feat, rowsel) in variants.items():
        res = {"period_a": [], "period_b": []}
        for per, df, M, cuts, key in [("A", pa, MA, a_cuts, "period_a"), ("B", pb, MB, b_cuts, "period_b")]:
            X, bins = M[0][:, feat], M[1]
            mask = rowsel(M)
            m = df.month.to_numpy()
            for j, c in enumerate(cuts):
                left = np.flatnonzero(mask & (m >= A.add_months(c, -W7)) & (m <= A.add_months(c, -1)))
                right = np.flatnonzero(mask & (m >= c) & (m <= A.add_months(c, W7 - 1)))
                if min(len(left), len(right)) < N7:
                    continue
                sc = compare(X, bins, left, right, N7, A.SEED + 20000 + 97 * j + (0 if per == "A" else 5000))
                res[key].append({"cutoff": c, **sc})
            print(f"rolling {vname} {per}: {len(res[key])} cutoffs ({time.time() - t0:.0f}s)", flush=True)
        ref = res["period_a"]
        res["reference"] = {s: summarize([r[s] for r in ref]) for s in STATS}
        res["reference_cutoff_range"] = [ref[0]["cutoff"], ref[-1]["cutoff"]]
        tgt = next(r for r in res["period_b"] if r["cutoff"] == TARGET)
        pre = [r for r in res["period_b"] if r["cutoff"] < TARGET]
        post = [r for r in res["period_b"] if r["cutoff"] >= TARGET]
        res["target"] = tgt
        res["placebo_p_target"] = {s: round((1 + sum(r[s] >= tgt[s] for r in ref)) / (1 + len(ref)), 3) for s in STATS}
        res["period_b_pre_target_above_reference_max"] = {s: int(sum(r[s] > res["reference"][s]["max"] for r in pre)) for s in STATS}
        res["period_b_post_target_above_reference_max"] = {s: int(sum(r[s] > res["reference"][s]["max"] for r in post)) for s in STATS}
        res["n_pre_target"], res["n_post_target"] = len(pre), len(post)
        res["period_b_post_target_median"] = {s: round(float(np.median([r[s] for r in post])), 3) for s in STATS}
        out[vname] = res
    return out


def part_headline(pa, pb, MA, MB, variants, t0):
    out = {}
    a_cuts = cutoffs(A_FIRST, A_LAST, 16, 23)
    for vname, (feat, rowsel) in variants.items():
        refs = []
        X, bins, mask, m = MA[0][:, feat], MA[1], rowsel(MA), pa.month.to_numpy()
        for j, c in enumerate(a_cuts):
            left = np.flatnonzero(mask & (m >= A.add_months(c, -16)) & (m <= A.add_months(c, -1)))
            right = np.flatnonzero(mask & (m >= c) & (m <= A.add_months(c, 22)))
            if min(len(left), len(right)) < NH:
                continue
            refs.append({"cutoff": c, **compare(X, bins, left, right, NH, A.SEED + 30000 + 31 * j)})
        Xb, binsb, maskb, mb = MB[0][:, feat], MB[1], rowsel(MB), pb.month.to_numpy()
        left = np.flatnonzero(maskb & (mb >= B_FIRST) & (mb <= "2024-10"))
        right = np.flatnonzero(maskb & (mb >= TARGET) & (mb <= B_LAST))
        ev = compare(Xb, binsb, left, right, NH, A.SEED + 39000)
        out[vname] = {"event": ev, "reference": {s: summarize([r[s] for r in refs]) for s in STATS},
                      "reference_cutoff_range": [refs[0]["cutoff"], refs[-1]["cutoff"]],
                      "placebo_p_event": {s: round((1 + sum(r[s] >= ev[s] for r in refs)) / (1 + len(refs)), 3) for s in STATS},
                      "rows": refs}
        print(f"headline {vname}: event enHC={ev['empirical_null_hc']:.1f} sigma={ev['empirical_null_scale']:.3f}; "
              f"ref max enHC={out[vname]['reference']['empirical_null_hc']['max']} ({time.time() - t0:.0f}s)", flush=True)
    return out


def part_power(pa, MA, feat, rowsel, ref, t0, reps=10, n_draws=N_DRAWS):
    """Plant rises in k words of real Period-A placebo pairs (restricted variant, N7 per block).
    Each pair is scored exactly like the reference: the planted words are fixed per pair, the rise is
    planted in each of n_draws equal-size draws, and the median statistic is compared with the
    maximum of the reference distribution (itself a set of medians over n_draws draws)."""
    X, bins, mask, m = MA[0][:, feat], MA[1], rowsel(MA), pa.month.to_numpy()
    cuts = [r["cutoff"] for r in ref]
    pick = [cuts[int(i)] for i in np.linspace(0, len(cuts) - 1, reps)]
    rng = np.random.default_rng(A.SEED + 40000)
    thr = {s: v["max"] for s, v in ref_summary_from(ref).items()}
    configs = [(k, r) for k in [3, 10, 30, 100, 300, 1000] for r in [0.1, 0.2, 0.35, 0.5, 1.0]]
    keys = ["hc_plus", "empirical_null_hc", "max_abs_z", "empirical_null_scale"]
    hits = {cf: {s: 0 for s in keys} for cf in configs}
    null_hits = {s: 0 for s in keys}
    for c in pick:
        left = np.flatnonzero(mask & (m >= A.add_months(c, -W7)) & (m <= A.add_months(c, -1)))
        right = np.flatnonzero(mask & (m >= c) & (m <= A.add_months(c, W7 - 1)))
        prev = np.asarray(X[np.r_[left, right]].mean(0)).ravel()
        elig = np.flatnonzero((prev >= 0.005) & (prev <= 0.2))
        cols_by = {cf: rng.choice(elig, min(cf[0], len(elig)), replace=False) for cf in configs}
        per = {cf: [] for cf in configs}
        base = []
        for _ in range(n_draws):
            i0, i1 = rng.choice(left, N7, replace=False), rng.choice(right, N7, replace=False)
            z0 = D.strat_z(X, i1, i0, bins)
            base.append(scores(z0))
            rows = np.r_[i0, i1]
            b = bins[rows]
            li0, li1 = np.arange(N7), np.arange(N7, 2 * N7)
            for cf in configs:
                k, r = cf
                cols = cols_by[cf]
                Y = X[rows][:, cols].toarray()
                for jj in range(len(cols)):
                    add = int(round(r * Y[li1, jj].sum()))
                    zero = li1[Y[li1, jj] == 0]
                    if add and len(zero):
                        Y[rng.choice(zero, min(add, len(zero)), replace=False), jj] = 1
                z = z0.copy()
                z[cols] = D.strat_z(sp.csr_matrix(Y), li1, li0, b)
                per[cf].append(scores(z))
        for s in keys:
            null_hits[s] += np.median([x[s] for x in base]) > thr[s]
        for cf in configs:
            for s in keys:
                hits[cf][s] += np.median([x[s] for x in per[cf]]) > thr[s]
        print(f"power pair {c} done ({time.time() - t0:.0f}s)", flush=True)
    grid = [{"k_words": k, "rise": r, **{f"power_{s}": round(hits[(k, r)][s] / len(pick), 2) for s in keys}}
            for (k, r) in configs]
    return {"design": (f"Rises of r (relative, in document frequency) planted in k random words with prevalence "
                       f"0.5-20% in the later block of {len(pick)} Period-A placebo pairs (restricted variant, "
                       f"{N7} posts per block, median over {n_draws} draws). Power = share of pairs whose "
                       f"statistic exceeds the maximum of the Period-A reference distribution."),
            "thresholds_reference_max": thr,
            "unplanted_exceedance_rate": {s: round(v / len(pick), 2) for s, v in null_hits.items()},
            "grid": grid}


def ref_summary_from(ref):
    return {s: summarize([r[s] for r in ref]) for s in ["hc_plus", "empirical_null_hc", "max_abs_z", "empirical_null_scale"]}


def part_same_author(clean):
    c = clean[clean.author.notna()].copy()
    raw = c.title.fillna("") + " " + c.selftext.fillna("")
    c["em"] = raw.str.contains("—").astype(float)
    splits = {"event_2023-07..2024-10_vs_2024-11..2026-09": ("2023-07", "2024-10", "2024-11", "2026-09"),
              "placebo_2019-07..2020-10_vs_2020-11..2022-09": ("2019-07", "2020-10", "2020-11", "2022-09"),
              "placebo_2017-07..2018-10_vs_2018-11..2020-09": ("2017-07", "2018-10", "2018-11", "2020-09")}
    rng = np.random.default_rng(A.SEED + 50000)
    out = {}
    for name, (a, b, d, e) in splits.items():
        x = c[(c.month >= a) & (c.month <= e)].copy()
        x["period"] = np.where(x.month <= b, "before", "after")
        g = x.groupby(["author", "period"]).em.mean().unstack("period").dropna()
        dd = (g["after"] - g["before"]).to_numpy()
        boot = np.array([rng.choice(dd, len(dd)).mean() for _ in range(2000)])
        out[name] = {"n_paired_authors": int(len(dd)), "mean_change_pp": round(100 * float(dd.mean()), 3),
                     "bootstrap_95_ci_pp": [round(100 * float(q), 3) for q in np.quantile(boot, [0.025, 0.975])]}
    return out


def part_cutoff_rule():
    M = pd.read_csv(os.path.join(A.ROOT, "results", "act3", "ai_markers_monthly.csv"), index_col=0)
    pre_max = M.loc[M.index <= "2022-11", "em_dash"].max()
    post = M.loc[M.index > "2022-11", "em_dash"]
    out = {"pre_chatgpt_max_month_share": round(float(pre_max), 4), "rules": {}}
    for mult in [1.5, 2.0, 2.5, 3.0]:
        above = post > mult * pre_max
        first = str(above.index[above.argmax()]) if above.any() else None
        run = above.rolling(3).sum() == 3
        first_run = str(run.index[run.argmax() - 2]) if run.any() else None
        out["rules"][f"{mult}x"] = {"first_month_above": first, "first_month_of_3_consecutive_above": first_run}
    return out


def part_flair(pa, t0):
    """Where does the word 'nightmare' step up? Rolling 7-month length-standardized z for the word,
    and the monthly share of posts carrying the Nightmare flair."""
    m = pa.month.to_numpy()
    bins = pd.qcut(pa.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
    word = sp.csr_matrix(pa.low.str.contains(r"\bnightmares?\b").to_numpy().astype(np.float32)[:, None])
    flair = (pa.flair.fillna("") == "Nightmare").to_numpy()
    rows = []
    for c in cutoffs("2018-07", "2022-11", W7, W7):
        left = np.flatnonzero((m >= A.add_months(c, -W7)) & (m <= A.add_months(c, -1)))
        right = np.flatnonzero((m >= c) & (m <= A.add_months(c, W7 - 1)))
        rng = np.random.default_rng(A.SEED + 60000)
        n = min(len(left), len(right), N7)
        z = float(np.median([D.strat_z(word, rng.choice(right, n, replace=False), rng.choice(left, n, replace=False), bins)[0]
                             for _ in range(N_DRAWS)]))
        rows.append({"cutoff": c, "z_nightmare_word": round(z, 2)})
    best = max(rows, key=lambda r: r["z_nightmare_word"])
    fm = pd.Series(flair).groupby(m).mean()
    first_flair = str(fm.index[(fm > 0.01).to_numpy().argmax()])
    srt = sorted(rows, key=lambda r: -r["z_nightmare_word"])
    sestm = {}
    path = os.path.join(A.ROOT, "results", "ai", "sestm_monthly.csv")
    if os.path.exists(path):
        S = pd.read_csv(path, index_col=0)
        for col, lab in [("p", "sestm_index_excluding_word"), ("says", "share_saying_nightmare")]:
            steps = []
            for c in cutoffs("2018-07", "2022-11", W7, W7):
                bef = S.loc[(S.index >= A.add_months(c, -W7)) & (S.index <= A.add_months(c, -1)), col]
                aft = S.loc[(S.index >= c) & (S.index <= A.add_months(c, W7 - 1)), col]
                if len(bef) == W7 and len(aft) == W7:
                    t = (aft.mean() - bef.mean()) / np.sqrt(bef.var() / W7 + aft.var() / W7)
                    steps.append((c, round(float(t), 2)))
            bst = max(steps, key=lambda x: abs(x[1]))
            sestm[lab] = {"welch_t_at_2020-11": dict(steps).get("2020-11"), "largest_abs_t_cutoff": bst[0],
                          "largest_abs_t": bst[1], "rows": steps}
    print(f"flair done ({time.time() - t0:.0f}s)", flush=True)
    return {"rows": rows, "argmax_cutoff": best["cutoff"], "max_z": best["z_nightmare_word"],
            "second_largest_z": srt[1]["z_nightmare_word"], "second_largest_cutoff": srt[1]["cutoff"],
            "z_at_2020-03": next(r["z_nightmare_word"] for r in rows if r["cutoff"] == "2020-03"),
            "first_month_nightmare_flair_above_1pct": first_flair,
            "monthly_step_t_from_sestm": sestm,
            "nightmare_flair_share_by_month": {k: round(float(v), 4) for k, v in fm.items() if "2020-06" <= k <= "2021-03"}}


def main():
    t0 = time.time()
    clean, pa, pb, MA, MB, names = build()
    print(f"built ({time.time() - t0:.0f}s): A {len(pa)} B {len(pb)}", flush=True)
    ew = set().union(*A.EVENT_WORDS.values())
    feat_full = ~np.isin(names, list(ew))
    feat_nostyle = feat_full & np.array([(n not in D.AI_WORDS) and not str(n).startswith("STYLE_") for n in names])
    variants = {
        "full": (feat_full, lambda M: np.ones(M[0].shape[0], bool)),
        "no_style_ai_words": (feat_nostyle, lambda M: np.ones(M[0].shape[0], bool)),
        "no_em_dash_posts": (feat_full, lambda M: ~M[2]),
        "restricted": (feat_nostyle, lambda M: ~M[2] & ~M[3] & ~M[4]),
    }
    out = {"design": ("Reference = Period A before ChatGPT (2016-01..2022-11), every adjacent pair of 7-month blocks "
                      f"with at least {N7} posts per block in the variant; Period B = every rolling cutoff "
                      f"2024-02..2026-03. One post per author per month; both blocks drawn to {N7} posts, "
                      f"{N_DRAWS} seeded draws, median reported. Same 7,909-word Period-A vocabulary plus 12 style "
                      "features, minus the pandemic and war word lists; ten-bin length-standardized z. "
                      "Variants: full; without style features and five AI words; without em-dash posts; restricted "
                      "(English, non-question posts without an em dash, without style features and AI words)."),
           "n_features": {"full": int(feat_full.sum()), "no_style_ai_words": int(feat_nostyle.sum())},
           "block_months": W7, "n_per_block": N7, "n_draws": N_DRAWS}
    out["rolling"] = part_rolling(pa, pb, MA, MB, variants, t0)
    out["headline_length"] = part_headline(pa, pb, MA, MB, variants, t0)
    # Robustness tier: larger common sample size, fewer (later) reference placebos
    n7, nh = N7, NH
    globals().update(N7=10000, NH=10000)
    out["robustness_n10000"] = {"rolling": part_rolling(pa, pb, MA, MB, variants, t0),
                                "headline_length": part_headline(pa, pb, MA, MB, variants, t0)}
    for v in out["robustness_n10000"]["rolling"].values():
        v.pop("period_a"); v.pop("period_b")
    for v in out["robustness_n10000"]["headline_length"].values():
        v.pop("rows")
    globals().update(N7=n7, NH=nh)
    out["power_restricted"] = part_power(pa, MA, variants["restricted"][0], variants["restricted"][1],
                                         out["rolling"]["restricted"]["period_a"], t0)
    out["same_author_em_dash"] = part_same_author(clean)
    out["cutoff_rule"] = part_cutoff_rule()
    out["flair_step"] = part_flair(pa, t0)
    out["privacy"] = "Aggregate statistics only; no post text, usernames or post IDs."
    with open(os.path.join(OUT, "ai_calibration.json"), "w") as f:
        json.dump(out, f, indent=1)
    for v, r in out["rolling"].items():
        print(v, "ref", {s: r["reference"][s] for s in ["hc_plus", "empirical_null_hc", "empirical_null_scale"]})
        print("   target", {s: r["target"][s] for s in ["hc_plus", "empirical_null_hc", "empirical_null_scale"]},
              "p", r["placebo_p_target"], "post>max", r["period_b_post_target_above_reference_max"],
              "pre>max", r["period_b_pre_target_above_reference_max"])
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
