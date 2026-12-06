"""Composition checks and an excess-vocabulary bound for the post-2023 writing shift.

Aggregate output only (results/ai/ai_composition.json, results/ai/ai_excess_vocab.json).

Part 1, composition: monthly Period-B shares of question posts, likely-Spanish posts,
dream-narrative phrasing, paragraph breaks, median length and author turnover, compared
between Jul 2023-Oct 2024 and Nov 2024-Sep 2026.

Part 2, restricted detector: the Nov-2024 HC comparison and its adjacent placebos on
English, non-question posts without an em dash and without the 12 style features or five AI
words. If a broad shift survives here, it is not explained by post type, language or the
explicit markers.

Part 3, excess vocabulary (in the spirit of Kobak et al., 2025): authors are split at random
into a selection half and an evaluation half. On the selection half we pick words whose use
after Nov 2024 is concentrated in em-dash posts (lift >= 2) and that rose after the cutoff
(ratio >= 1.3). On the evaluation half we measure, among posts WITHOUT an em dash, the
length-adjusted rise in the share of posts using at least one such word, against (i) the same
rise for prevalence-matched random word sets and (ii) the pre-cutoff placebo split. The
excess is a rough lower bound on AI-style text that the em dash does not flag.
"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
import act3_change as A  # noqa: E402
import ai_hc_detector as D  # noqa: E402

OUT = os.path.join(A.ROOT, "results", "ai")
QUESTION = r"what does .{0,40}mean|anyone else|does anyone|is it normal|why do i|interpret"
NARRATIVE = r"\bi (?:had|have) (?:a|this|the) dream|\bi dreamt|\bi dreamed|\bin my dream|\blast night\b"
SPANISH = ["que", "los", "las", "una", "pero", "por", "con", "para", "del", "estaba", "sueño", "muy"]
BEFORE = ("2023-07", "2024-10")
AFTER = ("2024-11", "2026-09")
PLACEBO = ("2023-07", "2024-01", "2024-02", "2024-08")


def spanish_flag(low):
    pat = re.compile(r"\b(?:" + "|".join(SPANISH) + r")\b")
    return low.map(lambda s: len(set(pat.findall(s))) >= 3)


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
    word_vec = CountVectorizer(tokenizer=A.tokens, lowercase=False, token_pattern=None, binary=True,
                               vocabulary={w: i for i, w in enumerate(vocab)})
    W = word_vec.transform(pb.low).tocsr().astype(np.float32)
    S = D.style_matrix(pb)
    bins = pd.qcut(pb.n_words, A.N_BINS, labels=False, duplicates="drop").to_numpy()
    return clean, pb, vocab, W, S, bins


def in_window(m, w):
    return (m >= w[0]) & (m <= w[1])


def adj_share(flag, idx, bins):
    """Length-adjusted share: within-bin shares averaged with pooled bin weights."""
    f, b = flag[idx], bins[idx]
    return f, b


def length_adjusted_pair(flag, i0, i1, bins):
    levels = np.unique(bins)
    n0 = np.array([(bins[i0] == b).sum() for b in levels], float)
    n1 = np.array([(bins[i1] == b).sum() for b in levels], float)
    ok = (n0 > 0) & (n1 > 0)
    w = (n0 + n1) * ok
    w = w / w.sum()
    r0 = np.array([flag[i0][bins[i0] == b].mean() if n0[k] else 0 for k, b in enumerate(levels)])
    r1 = np.array([flag[i1][bins[i1] == b].mean() if n1[k] else 0 for k, b in enumerate(levels)])
    return float((w * r0).sum()), float((w * r1).sum())


def part1(pb, S):
    raw = pb.title.fillna("") + " " + pb.selftext.fillna("")
    df = pd.DataFrame({
        "month": pb.month.values,
        "question": pb.low.str.contains(QUESTION).values,
        "narrative": pb.low.str.contains(NARRATIVE).values,
        "spanish": spanish_flag(pb.low).values,
        "paragraphs": raw.str.count(r"\n\s*\n").values + 1,
        "n_words": pb.n_words.values,
        "em_dash": np.asarray(S[:, 0].todense()).ravel().astype(bool),
        "author": pb.author.values,
    })
    first = df.sort_values("month").drop_duplicates("author").set_index("author").month
    df["new_author"] = df.author.map(first).values == df.month.values
    monthly = df.groupby("month").agg(posts=("question", "size"), question=("question", "mean"),
                                      narrative=("narrative", "mean"), spanish=("spanish", "mean"),
                                      median_words=("n_words", "median"),
                                      mean_paragraphs=("paragraphs", "mean"),
                                      em_dash=("em_dash", "mean"), new_author=("new_author", "mean"))
    b = monthly[in_window(monthly.index, BEFORE)]
    a = monthly[in_window(monthly.index, AFTER)]
    comp = {}
    for col in ["question", "narrative", "spanish", "median_words", "mean_paragraphs", "em_dash", "new_author"]:
        comp[col] = {"before_mean": round(float(b[col].mean()), 4), "after_mean": round(float(a[col].mean()), 4),
                     "ratio": round(float(a[col].mean() / b[col].mean()), 3) if b[col].mean() else None}
    monthly.round(4).to_csv(os.path.join(OUT, "ai_composition_monthly.csv"))
    return df, comp


def part2(pb, W, S, vocab, bins, df):
    names = np.r_[vocab, ["STYLE_" + x for x in D.STYLE_NAMES]]
    X = sp.hstack([W, S], format="csr")
    keep_feat = np.array([(n not in D.AI_WORDS) and not str(n).startswith("STYLE_") for n in names])
    mask = (~df.question.values) & (~df.spanish.values) & (~df.em_dash.values)
    res = D.summarize_variant(pb, X[:, keep_feat], names[keep_feat], bins, mask, 3000)
    res["restriction"] = "English, non-question posts without an em dash; style features and five AI words removed"
    res["posts_kept_share"] = round(float(mask.mean()), 4)
    # Same event shrunk to the smallest placebo size, so event and placebos share n
    Xr = X[:, keep_feat]
    n_small = min(p["equal_n_per_group"] for p in res["period_b_adjacent_placebos"])
    hb = np.flatnonzero(mask & in_window(pb.month.values, BEFORE))
    ha = np.flatnonzero(mask & in_window(pb.month.values, AFTER))
    rng = np.random.default_rng(A.SEED + 8000)
    hs = [D.scores(D.strat_z(Xr, rng.choice(ha, n_small, replace=False), rng.choice(hb, n_small, replace=False), bins))
          for _ in range(20)]
    res["event_at_smallest_placebo_n"] = {"equal_n_per_group": int(n_small),
                                          **{k: round(float(np.median([h[k] for h in hs])), 3) for k in hs[0]}}
    return res


def part3(pb, W, S, vocab, bins, df, min_lift=2.0, min_ratio=1.3, n_rand=200, write_monthly=False):
    rng = np.random.default_rng(A.SEED + 11)
    authors = pb.author.fillna("_na").unique()
    sel_auth = set(rng.choice(authors, len(authors) // 2, replace=False))
    sel = pb.author.fillna("_na").isin(sel_auth).values
    em = df.em_dash.values
    m = pb.month.values
    bef, aft = in_window(m, BEFORE), in_window(m, AFTER)
    Wc = W.tocsc()

    def rate(rows):
        return np.asarray(W[np.flatnonzero(rows)].mean(0)).ravel()

    p_em = rate(sel & aft & em)
    p_non = rate(sel & aft & ~em)
    p_b = rate(sel & bef)
    p_a = rate(sel & aft)
    prev = rate(sel)
    lift = np.divide(p_em, p_non, out=np.zeros_like(p_em), where=p_non > 0)
    ratio = np.divide(p_a, p_b, out=np.zeros_like(p_a), where=p_b > 0)
    chosen = np.flatnonzero((lift >= min_lift) & (ratio >= min_ratio) & (prev >= 0.002))
    words = [str(vocab[j]) for j in chosen[np.argsort(-lift[chosen])]]

    ev = ~sel & ~em

    def any_of(cols):
        return np.asarray((Wc[:, cols].sum(1) > 0)).ravel()

    def gap(flag, w0, w1):
        i0 = np.flatnonzero(ev & w0)
        i1 = np.flatnonzero(ev & w1)
        s0, s1 = length_adjusted_pair(flag, i0, i1, bins)
        return s0, s1

    flag = any_of(chosen)
    s0, s1 = gap(flag, bef, aft)
    pl0, pl1 = gap(flag, in_window(m, PLACEBO[:2]), in_window(m, PLACEBO[2:]))
    # Prevalence-matched random word sets (same size, each word matched within a 10% prevalence band)
    order = np.argsort(prev)
    rank = np.empty_like(order); rank[order] = np.arange(len(order))
    rand_gaps, rand_flags = [], []
    for _ in range(n_rand):
        cols = []
        for j in chosen:
            lo, hi = max(0, rank[j] - 40), min(len(order), rank[j] + 40)
            cand = order[lo:hi]
            cand = cand[~np.isin(cand, chosen)]
            cols.append(rng.choice(cand))
        f = any_of(np.array(cols))
        if len(rand_flags) < 20:
            rand_flags.append(f)
        r0, r1 = gap(f, bef, aft)
        rand_gaps.append(r1 - r0)
    # Post-level bootstrap of the main gap on the evaluation half
    i0 = np.flatnonzero(ev & bef); i1 = np.flatnonzero(ev & aft)
    boot = []
    for _ in range(500):
        k0 = rng.choice(i0, len(i0)); k1 = rng.choice(i1, len(i1))
        b0, b1 = length_adjusted_pair(flag, k0, k1, bins)
        boot.append(b1 - b0)
    em_ev0, em_ev1 = length_adjusted_pair(em.astype(float), np.flatnonzero(~sel & bef), np.flatnonzero(~sel & aft), bins)
    if write_monthly:
        mm = pd.DataFrame({"month": m, "ev": ev, "evall": ~sel, "em": em, "linked": flag,
                           "random_mean": np.mean(np.vstack(rand_flags), axis=0)})
        g1 = mm[mm.ev].groupby("month").agg(linked_words_share=("linked", "mean"),
                                           random_words_share=("random_mean", "mean"), posts=("linked", "size"))
        g2 = mm[mm.evall].groupby("month").agg(em_dash_share=("em", "mean"))
        g1.join(g2).round(4).to_csv(os.path.join(OUT, "ai_excess_vocab_monthly.csv"))
    excess = s1 - s0 - float(np.median(rand_gaps))
    combined = (em_ev1 - em_ev0) + excess * (1 - em_ev1)
    return {
        "thresholds": {"min_lift": min_lift, "min_ratio": min_ratio, "min_prevalence": 0.002},
        "combined_lower_bound_pp_all_posts": round(100 * combined, 2),
        "combined_reading": "em-dash excess (all posts) + excess of em-dash-linked words among non-em-dash posts x their share",
        "design": ("Authors split at random (seed 247) into selection and evaluation halves. Selection: words with "
                   "lift >= 2 in em-dash vs other posts after Nov 2024, after/before ratio >= 1.3 and prevalence >= 0.2%. "
                   "Evaluation: posts without an em dash; length-adjusted share using >= 1 selected word, "
                   "Jul 2023-Oct 2024 vs Nov 2024-Sep 2026. Posts resampled with replacement for the CI."),
        "n_selected_words": int(len(chosen)),
        "selected_words_by_lift": words[:40],
        "share_non_em_dash_posts_using_selected_words": {"before": round(s0, 4), "after": round(s1, 4),
                                                         "gap_pp": round(100 * (s1 - s0), 2),
                                                         "bootstrap_95_ci_pp": [round(100 * x, 2) for x in np.quantile(boot, [.025, .975])]},
        "placebo_split_gap_pp": round(100 * (pl1 - pl0), 2),
        "random_matched_sets_gap_pp": {"median": round(100 * float(np.median(rand_gaps)), 2),
                                       "p95": round(100 * float(np.quantile(rand_gaps, .95)), 2),
                                       "max": round(100 * float(np.max(rand_gaps)), 2)},
        "excess_beyond_random_median_pp": round(100 * (s1 - s0 - float(np.median(rand_gaps))), 2),
        "em_dash_share_evaluation_half": {"before": round(em_ev0, 4), "after": round(em_ev1, 4),
                                          "gap_pp": round(100 * (em_ev1 - em_ev0), 2)},
        "reading": ("A rise in em-dash-linked words among posts that have no em dash, beyond matched random words, "
                    "indicates AI-style writing that the em dash misses. It is a population-level estimate, not a label "
                    "for any post, and selected words can also rise for other reasons."),
    }


def main():
    clean, pb, vocab, W, S, bins = build()
    df, comp = part1(pb, S)
    out = {"design": "Period B, one post per author/month; before Jul 2023-Oct 2024, after Nov 2024-Sep 2026.",
           "period_b_posts": int(len(pb)), "composition_monthly_means": comp,
           "restricted_detector": part2(pb, W, S, vocab, bins, df),
           "privacy": "Aggregate statistics and word lists only."}
    with open(os.path.join(OUT, "ai_composition.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps({"composition": comp,
                      "restricted": {k: out["restricted_detector"][k] for k in ["event_median", "empirical_null_hc_event_over_max_placebo", "posts_kept_share"]},
                      "restricted_placebos": [p["empirical_null_hc"] for p in out["restricted_detector"]["period_b_adjacent_placebos"]],
                      "restricted_top_up": [(t["feature"], t["median_z"]) for t in out["restricted_detector"]["top30_up"][:15]],
                      "restricted_top_down": [(t["feature"], t["median_z"]) for t in out["restricted_detector"]["top30_down"][:10]]}, indent=1))
    ex = part3(pb, W, S, vocab, bins, df, write_monthly=True)
    ex["sensitivity"] = {}
    for lift_t, ratio_t in [(3.0, 1.5), (1.5, 1.2)]:
        v = part3(pb, W, S, vocab, bins, df, lift_t, ratio_t, n_rand=100)
        ex["sensitivity"][f"lift>={lift_t},ratio>={ratio_t}"] = {k: v[k] for k in [
            "n_selected_words", "share_non_em_dash_posts_using_selected_words", "placebo_split_gap_pp",
            "random_matched_sets_gap_pp", "excess_beyond_random_median_pp", "combined_lower_bound_pp_all_posts"]}
    with open(os.path.join(OUT, "ai_excess_vocab.json"), "w") as f:
        json.dump(ex, f, indent=2)
    print(json.dumps(ex, indent=1))


if __name__ == "__main__":
    main()
