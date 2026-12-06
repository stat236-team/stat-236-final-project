"""Appendix Tables B.1-B.7 (Section on COVID, Period A) as LaTeX, from results/act3/.

Writes results/act3/B_tables_sumin.tex, the block that goes into B_tables.tex in Overleaf.
Placebo counts are "k of n placebos at least as large", not p-values: neighbouring placebo
windows overlap, so a rank among them is not a valid 1/(n+1) p-value.

    python src/analysis/act3_latex_tables.py
"""
import json
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RES = os.path.join(ROOT, "results", "act3")
OUT = os.path.join(ROOT, "results", "act3", "B_tables_sumin.tex")

SHORT = {"COVID onset: Mar-Jun 2020 vs 2019": "COVID onset, 2020 vs.\\ 2019",
         "COVID, two years on: Mar-Jun 2021 vs 2019": "Two years on, 2021 vs.\\ 2019",
         "Ukraine invasion: Mar-Jun 2022 vs 2021": "Ukraine, 2022 vs.\\ 2021",
         "Ukraine invasion: Mar-Jun 2022 vs 2019 (skips COVID years)": "Ukraine, 2022 vs.\\ 2019"}
SAMPLES = {"all clean posts": "All posts", "dream-narrative posts only": "Dream-narrative posts only",
           "question-style posts excluded": "Question-style posts excluded"}
LAG = {"COVID onset: Mar-Jun 2020 vs 2019": 1, "COVID, two years on: Mar-Jun 2021 vs 2019": 2,
       "Ukraine invasion: Mar-Jun 2022 vs 2021": 1, "Ukraine invasion: Mar-Jun 2022 vs 2019 (skips COVID years)": 3}


def load(name):
    with open(os.path.join(RES, name)) as f:
        return json.load(f)


def k_of(p, n):
    """Number of placebos at least as large, from p = (1 + k) / (1 + n)."""
    return int(round(p * (n + 1))) - 1


def f2(x):
    return f"{x:.2f}"


def table_events(res, W):
    rows = []
    for fkey, flab in SAMPLES.items():
        rows.append(f"\\multicolumn{{7}}{{@{{}}l}}{{\\emph{{{flab}}}}} \\\\")
        for ev, e in res["events"][fkey].items():
            n = e["n_placebos"]
            rm = e["event_words_removed"]
            rows.append(" & ".join([
                SHORT[ev],
                f"{e['n_event']:,}/{e['n_base']:,}".replace(",", "{,}"),
                f"{e['HC_plus']:.2f} [{e['placebo_HC_plus_median_max'][1]:.2f}]",
                f"{e['HC_empirical_null']:.2f} [{e['placebo_HC_empirical_null_max']:.2f}]",
                f"{e['empirical_null_delta_sigma'][1]:.2f}",
                f"{rm['HC_plus']:.2f} ({k_of(rm['placebo_p_HC_plus'], n)})",
                f"{rm['HC_empirical_null']:.2f} ({k_of(rm['placebo_p_empirical_null'], n)})",
            ]) + " \\\\")
    sig = []
    for fkey, flab in SAMPLES.items():
        r = W[(W["filter"] == fkey) & (W.lag_years == 1) & (W.start <= "2019-11")]
        sig.append(f"{r.null_sigma.min():.2f}--{r.null_sigma.max():.2f}")
    cap = ("Every pre-specified event in each post sample (Period~A). Posts: event/baseline window. "
           "HC$^+$ and empirical-null HC with the largest placebo in brackets; $\\hat\\sigma$ is the "
           "empirical-null width (lag-1 placebo range: "
           f"{sig[0]} for all posts, {sig[1]} for dream narratives, {sig[2]} without question-style "
           "posts). Last two columns: the same statistics with 24 pandemic or 23 war words removed, "
           "with the number of placebos at least as large in parentheses (35, 23 and 11 placebos at "
           "lags 1, 2 and 3; neighbouring placebos overlap, so these counts are not $p$-values).")
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n\\setlength{\\tabcolsep}{3pt}\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-events}}\n"
            "\\begin{tabular}{@{}lcccccc@{}}\n\\toprule\n"
            " & & & & & \\multicolumn{2}{c}{Event words removed} \\\\\n\\cmidrule(l){6-7}\n"
            "Event & Posts & HC$^+$ [max] & Emp.-null HC [max] & $\\hat\\sigma$ & HC$^+$ & Emp.-null HC \\\\\n"
            "\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def table_lfdr(lf):
    rows = []
    for ev, e in lf["events"].items():
        a, r = e["all_words"], e["event_words_removed"]
        wa = ", ".join(f"\\emph{{{w['word']}}} (${w['z']:+.1f}$)" for w in a["words"])
        wr = ", ".join(f"\\emph{{{w['word']}}}" for w in r["words"]) or "none"
        rows.append(f"{SHORT[ev]} & {a['n']} [{a['placebo_n_median_max'][1]}] & {wa} & "
                    f"{r['n']} [{r['placebo_n_median_max'][1]}] & {wr} \\\\")
    st = lf["selftest"]
    cap = ("Words flagged by local fdr $<0.2$ for each event, with $z$ in parentheses and the most "
           "flagged in any placebo of the same lag in brackets; right: event words removed. "
           "$f_0=N(\\delta,\\sigma^2)$ and $\\pi_0$ by central matching, $f$ by Lindsey's method "
           "(120 bins on $[-8,8]$, cubic spline with 6 knots). Self-test with 5{,}000 null "
           "$z\\sim N(0.1,1.1^2)$ and 50 planted $z\\sim N(4,1)$: "
           f"{st['planted_share_found']:.0%} of planted words flagged (oracle lfdr "
           f"{st['oracle_planted_share_found']:.0%}), {st['null_share_flagged']:.1%} of nulls.").replace("%", "\\%")
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n\\setlength{\\tabcolsep}{3pt}\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-lfdr}}\n"
            "\\begin{tabular}{@{}p{2.6cm}cp{5.6cm}cp{3.6cm}@{}}\n\\toprule\n"
            "Event & $n$ [max] & Flagged words & $n$ [max] & Without event words \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def table_equal(rp):
    a, b, pc = rp["a_covid_shrunk_to_median_placebo_size"], rp["b_recent_placebos_at_covid_size"], rp["pre_covid_placebos"]
    pct = lambda x: f"{x:.0%}".replace("%", "\\%")
    rows = [
        "\\multicolumn{4}{@{}l}{\\emph{(a) COVID onset subsampled to the median placebo size "
        f"({pc['median_sizes'][0]:,}/{pc['median_sizes'][1]:,} posts), {a['reps']} draws}}}} \\\\".replace(",", "{,}", 2),
        f"Range over draws & {a['HC_range'][0]:.2f}--{a['HC_range'][1]:.2f} & "
        f"{a['HC_en_range'][0]:.2f}--{a['HC_en_range'][1]:.2f} & "
        f"{a['largest_single_word_z_range'][0]:.1f}--{a['largest_single_word_z_range'][1]:.1f} \\\\",
        f"Largest of 35 placebos & {pc['HC_max']:.2f} & {pc['HC_en_max']:.2f} & {a['placebo_max_single_word_z']:.1f} \\\\",
        f"Draws beating every placebo & {pct(a['share_reps_beating_all_placebos_HC'])} & "
        f"{pct(a['share_reps_beating_all_placebos_HC_en'])} & {pct(a['share_reps_max_z_beating_all_placebos'])} \\\\",
        f"\\quad pandemic words removed & --- & {pct(a['pandemic_words_removed_share_beating_all_HC_en'])} & --- \\\\",
        "\\midrule",
        "\\multicolumn{4}{@{}l}{\\emph{(b) 24 year-pairs in Period~B (2024--26) at COVID's size, 3 draws each}} \\\\",
        f"COVID onset, natural size & {rp['covid_natural_size']['HC']:.2f} & {rp['covid_natural_size']['HC_en']:.2f} & "
        f"{b['largest_single_word_z']['covid']:.1f} \\\\",
        f"Period-B pairs: median / max & {b['HC_median_max'][0]:.2f} / {b['HC_median_max'][1]:.2f} & "
        f"{b['HC_en_median_max'][0]:.2f} / {b['HC_en_median_max'][1]:.2f} & "
        f"{b['largest_single_word_z']['recent_median_max'][0]:.1f} / {b['largest_single_word_z']['recent_median_max'][1]:.1f} \\\\",
        f"COVID's rank among 25 & {b['covid_HC_rank_among_recent']} & {b['covid_HC_en_rank_among_recent']} & 1 \\\\",
        f"\\quad pandemic words removed & {b['pandemic_words_removed']['covid_rm_rank_HC']} & "
        f"{b['pandemic_words_removed']['covid_rm_rank_HC_en']} & --- \\\\",
    ]
    cap = ("Sample size. (a) At placebo size COVID onset's largest single-word change still beats "
           "every placebo, but its broad shift (HC) does not. (b) Ordinary year-pairs in the noisier "
           "Period~B, at COVID's size, often exceed COVID onset; Period~B is not used as evidence "
           "about dream content.")
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-equal}}\n"
            "\\begin{tabular}{@{}lccc@{}}\n\\toprule\n"
            " & HC$^+$ & Emp.-null HC & Largest $|z|$ \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def table_robust(rb):
    yn = lambda x: "yes" if x else "no"
    lab = {"main (4-month windows, df>=100, alpha0=0.5)": "Main (4 months, $\\ge$100 posts, $\\alpha_0=0.5$)",
           "2-month windows": "2-month windows", "3-month windows": "3-month windows",
           "6-month windows": "6-month windows", "vocabulary df>=50": "Words in $\\ge$50 posts",
           "vocabulary df>=200": "Words in $\\ge$200 posts", "alpha0=0.25": "$\\alpha_0=0.25$",
           "alpha0=0.75": "$\\alpha_0=0.75$"}
    rows = [f"{lab[r['variant']]} & " + f"{r['vocab']:,}".replace(",", "{,}") + f" & {r['HC']:.2f} [{r['placebo_max']:.2f}] & "
            f"{r['HC_en']:.2f} [{r['placebo_max_en']:.2f}] & {yn(r['rm_beats_all'])} / {yn(r['rm_beats_all_en'])} \\\\"
            for r in rb["covid_onset_robustness"]]
    cap = ("Robustness of the COVID-onset result (35 lag-1 placebos). HC$^+$ and empirical-null HC "
           "with the largest placebo in brackets. Last column: whether the event still beats every "
           "placebo with the 24 pandemic words removed (HC$^+$ / empirical-null HC). $\\alpha_0$ does "
           "not change COVID's HC$^+$, which is attained at the 12th smallest $p$-value.")
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-robust}}\n"
            "\\begin{tabular}{@{}lcccc@{}}\n\\toprule\n"
            "Variant & Words & HC$^+$ [max] & Emp.-null HC [max] & Without pandemic words \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def table_power(pw):
    g = pd.DataFrame(pw["grid"])
    rises = sorted(g.rel_increase.unique())
    ks = sorted(g.k_words.unique())
    head = " & ".join(f"+{int(r * 100)}\\%" for r in rises)
    blocks = []
    for col, lab in [("power_HC", "HC$^+$"), ("power_HC_en", "Empirical-null HC"), ("power_maxz", "Largest single-word $|z|$")]:
        blocks.append(f"\\multicolumn{{{len(rises) + 1}}}{{@{{}}l}}{{\\emph{{{lab}}}}} \\\\")
        for k in ks:
            v = g[g.k_words == k].set_index("rel_increase")[col]
            blocks.append(f"{k:,} words & ".replace(",", "{,}") + " & ".join(f"{v[r]:.1f}" for r in rises) + " \\\\")
    cap = ("Power: share of 10 draws in which a planted rise beats every pre-COVID placebo. Rises are "
           f"planted into the placebo pair 2019 vs.\\ 2018 ({pw['sizes'][0]:,} vs.\\ {pw['sizes'][1]:,} posts) "
           f"among the {pw['eligible_words(share of posts 1%-20%)']:,} words used in 1--20\\% of posts; "
           "columns give the relative rise in the share of posts using each word.").replace(",", "{,}")
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-power}}\n"
            f"\\begin{{tabular}}{{@{{}}l{'c' * len(rises)}@{{}}}}\n\\toprule\n"
            f"Words shifted & {head} \\\\\n\\midrule\n" + "\n".join(blocks)
            + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def table_pc(pc):
    rows = [f"{k.split('=')[1]} & {v['median_out_of_sample_resid2_over_var0']:.2f} & "
            f"{v['expected_if_calibrated(chi2_1 median)']:.3f} & {v['variance_inflation']:.2f} \\\\"
            for k, v in pc["by_K"].items()]
    cap = ("Why the PC-adjusted HC was not used. After $K$ drift directions estimated from the "
           "placebo $z$-vectors are removed, held-out residuals are larger than the model predicts, "
           "which inflates HC for every held-out comparison. Neighbouring placebo windows have "
           f"correlation {pc['corr_lag1_window_starts']:.2f}, so the {pc['n_placebos']} placebos act like "
           f"about {pc['effective_n_placebos']:.0f} independent ones.")
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-pc}}\n"
            "\\begin{tabular}{@{}cccc@{}}\n\\toprule\n"
            "$K$ & Median residual$^2$/variance & If calibrated & Variance inflation \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def table_context(cx):
    pct = lambda x: f"{x * 100:.0f}\\%"
    rows = [f"Waking-life context only & {pct(cx['share_context_only'])} \\\\",
            f"Inside the dream only & {pct(cx['share_inside_dream_only'])} \\\\",
            f"Both & {pct(cx['share_both'])} \\\\",
            f"Neither pattern (ambiguous) & {pct(cx['share_neither_pattern'])} \\\\"]
    cap = ("Where the pandemic appears in the "
           f"{cx['posts_with_pandemic_word']:,} posts from March 2020 to June 2021 that name it "
           f"({cx['share_of_all_posts'] * 100:.1f}\\% of posts). Heuristic sentence patterns, not checked "
           "by hand: \\emph{context} = \\emph{since/during/because of/lately} + pandemic word, or "
           "pandemic word + \\emph{started/has been}; \\emph{inside} = \\emph{dreamt about/that} \\ldots\\ "
           "pandemic word, \\emph{in my dream} near it, or \\emph{I was/we were} + \\emph{wearing masks/in "
           "quarantine/infected}.").replace(",", "{,}", 1)
    return ("\\begin{table}[!htbp]\n\\centering\\footnotesize\n"
            f"\\caption{{{cap}}}\n\\label{{tab:b-context}}\n"
            "\\begin{tabular}{@{}lc@{}}\n\\toprule\nClassified as & Share \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def main():
    W = pd.read_csv(os.path.join(RES, "act3_by_window.csv"))
    parts = [
        "% ---- Tables B.1--B.7 (Sumin, COVID section); generated by src/analysis/act3_latex_tables.py ----",
        table_events(load("act3_results.json"), W),
        table_lfdr(load("act3_lfdr.json")),
        table_equal(load("act3_recent_placebos.json")),
        table_robust(load("act3_robustness.json")),
        table_power(load("act3_power.json")),
        table_pc(load("act3_pc_diagnostic.json")),
        table_context(load("act3_context_vs_dream.json")),
    ]
    with open(OUT, "w") as f:
        f.write("\n".join(parts))
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
