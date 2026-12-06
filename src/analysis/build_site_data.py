"""Build the voting website's data file from committed aggregate results.

Every number on the site comes from a committed result file. Section 3 (dream types) is read
from Ingrid's branch and Section 4 (COVID) from Sumin's branch, because those results are newer
there than on main. No post text, usernames or post IDs are read or written.

The word search reads results/site/word_trends.json (src/analysis/site_word_trends.py) and is written
to a separate words.js next to data.js, so the main page does not wait for it.

Usage (from the repository root):
    python src/analysis/build_site_data.py voting-site/data.js
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INGRID = "origin/ingrid-dream"
SUMIN = "origin/sumin-paper"


def local(path):
    return json.loads((ROOT / path).read_text())


def branch(ref, path):
    out = subprocess.check_output(["git", "show", f"{ref}:{path}"], cwd=ROOT)
    return json.loads(out)


def read_csv(path):
    with open(ROOT / path) as f:
        return list(csv.DictReader(f))


def r(x, d=4):
    return None if x is None else round(float(x), d)


def build():
    # ---------------------------------------------------------------- monthly series
    check = read_csv("results/data_check_monthly.csv")
    markers = {row[""]: row for row in read_csv("results/act3/ai_markers_monthly.csv")}
    months = [row["month"] for row in check]
    marker_cols = ["em_dash", "double_hyphen", "spaced_hyphen", "genuinely", "incredibly",
                   "completely", "unsettling", "lingering", "slang_lol_idk", "curly_apostrophe"]
    monthly = {
        "month": months,
        "raw": [int(row["raw_posts"]) for row in check],
        "clean": [int(row["clean_posts"]) for row in check],
        "authors": [int(row["authors"]) for row in check],
        "removed_share": [r(row["removed_share"]) for row in check],
        "median_words": [r(row["median_words"], 1) for row in check],
        "no_flair_share": [r(row["no_flair_share"]) for row in check],
        "pandemic_share": [r(row["pandemic_share"]) for row in check],
        "war_share": [r(row["war_share"]) for row in check],
        "markers": {c: [r(markers[m][c]) if m in markers else None for m in months]
                    for c in marker_cols},
    }
    data_check = local("results/data_check.json")

    # ---------------------------------------------------------------- Section 3: dream types
    tree = branch(INGRID, "results/act2/stage9_partB_tree_K5.json")
    two_layer = branch(INGRID, "results/act2/stage9c_embed_two_layer_K5.json")
    mixed = branch(INGRID, "results/act2/stage4_mixed.json")
    sens = branch(INGRID, "results/act2/stage4b_mixed_sensitivity.json")
    score = branch(INGRID, "results/act2/stage3_score.json")
    one_author = branch(INGRID, "results/act2/stage9e_one_per_author_K5.json")
    emb = branch(INGRID, "results/act2/stage1b_full_embeddings.json")
    k_net = branch(INGRID, "results/act2/stage2_k.json")

    groups = []
    for g in tree["groups"]:
        groups.append({
            "name": g["name"],
            "posts": g["posts"],
            "share": r(g["share_of_posts"]),
            "median_words": g["median_words"],
            "words": g["words"][:8],
            "subtopics": [{"name": s["name"], "weight": r(s["weight"], 3),
                           "words": s["words"][:8]} for s in g.get("subtopics", [])],
        })
    sens_by_k = {row["K"]: row["settings"] for row in sens["across_K"]}
    across_k = []
    for row in mixed["across_K"]:
        settings = sens_by_k.get(row["K"], [])
        across_k.append({
            "K": row["K"],
            "mixed": r(row["share_no_majority"]),
            "pure": r(row["share_nearly_pure"]),
            "mixed_lo": r(min(s["share_no_majority"] for s in settings)) if settings else None,
            "mixed_hi": r(max(s["share_no_majority"] for s in settings)) if settings else None,
        })
    stab = score["stability"]
    types = {
        "n_posts": tree["n_posts"],
        "mixed_posts": tree["mixed_posts"],
        "mixed_share": r(tree["mixed_share"]),
        "tau": tree["tau"],
        "groups": groups,
        "nearly_pure_share_K5": r(next(x["share_nearly_pure"] for x in mixed["across_K"]
                                       if x["K"] == 5)),
        "across_K": across_k,
        "network": {"k": k_net["chosen_k"], "nodes": score["nodes"], "edges": score["edges"],
                    "degree": score["degree"]},
        "eigenvalues": [r(e, 2) for e in score["eigenvalues"][:12]],
        "largest_gap_K": score["largest_gap_K"],
        "stability": {"K": stab["K"], "mean": [r(x, 3) for x in stab["mean"]],
                      "se": [r(x, 3) for x in stab["se"]]},
        "spectral_ari": r(score["baseline_spectral"]["ari_vs_score"], 2),
        "embedding": {"model": emb["model"], "window": emb["window"],
                      "median_tokens": emb["tokens"]["median"],
                      "neighbor_overlap_vs_minilm": r(emb["neighbor_overlap_15_vs_minilm"]["all"], 3)},
        "one_per_author": {"posts": one_author["n_posts"],
                           "largest_gap_K": one_author["B"]["largest_gap_K"],
                           "bin_ari": r(one_author["B"]["bin_ari_vs_full"], 2),
                           "mixed_share": r(one_author["B"]["mixed_share"], 3)},
        "mixed_by_tau": two_layer["mixed"],
    }

    # ---------------------------------------------------------------- Section 4: COVID
    panel = branch(SUMIN, "results/act3/web_covid_panel.json")
    act3 = branch(SUMIN, "results/act3/act3_results.json")
    recent = branch(SUMIN, "results/act3/act3_recent_placebos.json")
    lfdr = branch(SUMIN, "results/act3/act3_lfdr.json")
    vent = branch(SUMIN, "results/act3/act3_control_vent.json")
    ctx = branch(SUMIN, "results/act3/act3_context_vs_dream.json")
    ev = act3["events"]["all clean posts"]
    shrunk = recent["a_covid_shrunk_to_median_placebo_size"]
    covid = {
        "hc_over_time": panel["hc_over_time"],
        "onset": panel["covid_onset"],
        "events": [{"name": k, "HC_plus": v["HC_plus"],
                    "placebo_max": v["placebo_HC_plus_median_max"][1],
                    "n_placebos": v["n_placebos"]} for k, v in ev.items()],
        "natural_size": recent["covid_natural_size"],
        "placebo": recent["pre_covid_placebos"],
        "shrunk": {"HC_range": shrunk["HC_range"],
                   "maxz_range": shrunk["largest_single_word_z_range"],
                   "share_HC_beats": shrunk["share_reps_beating_all_placebos_HC"],
                   "share_maxz_beats": shrunk["share_reps_max_z_beating_all_placebos"],
                   "placebo_maxz": shrunk["placebo_max_single_word_z"]},
        "power_grid": panel["power_grid"],
        "placebos_lag1": lfdr["placebos_lag1"],
        "lfdr_covid": lfdr["events"]["COVID onset: Mar-Jun 2020 vs 2019"],
        "vent": {sub: {k: vent[key][k] for k in ("all words", "pandemic words removed")}
                 for sub, key in (("dreams", "Dreams"), ("vent", "vent"))},
        "vent_window": vent["common_window_size"],
        "vent_n_placebos": vent["n_placebos"],
        "context": {k: v for k, v in ctx.items() if k != "note"},
    }

    # ---------------------------------------------------------------- Section 6: writing / AI
    cal = local("results/ai/ai_calibration.json")
    same = local("results/ai/ai_same_author.json")
    mk = local("results/act3/ai_markers.json")
    xv = local("results/ai/ai_excess_vocab.json")
    xv_monthly = read_csv("results/ai/ai_excess_vocab_monthly.csv")
    vent_mk = local("results/act3/ai_markers_vent.json")

    def slim_rows(rows):
        return [{"cutoff": x["cutoff"], "hc": r(x["hc_plus"], 2),
                 "hc_en": r(x["empirical_null_hc"], 2),
                 "sigma": r(x["empirical_null_scale"], 4)} for x in rows]

    rolling = {}
    for key, v in cal["rolling"].items():
        rolling[key] = {"placebo": slim_rows(v["period_a"]), "period_b": slim_rows(v["period_b"]),
                        "reference_max": r(v["reference"]["hc_plus"]["max"], 2),
                        "post_above": v["period_b_post_target_above_reference_max"],
                        "pre_above": v["period_b_pre_target_above_reference_max"],
                        "n_post": v["n_post_target"], "n_pre": v["n_pre_target"]}
    headline = {}
    for key, v in cal["headline_length"].items():
        e = v["event"]
        headline[key] = {"event": {"hc": r(e["hc_plus"], 2), "hc_en": r(e["empirical_null_hc"], 2),
                                   "sigma": r(e["empirical_null_scale"], 4)},
                         "placebo": slim_rows(v["rows"])}
    writing = {
        "periods": mk["periods"],
        "ratio_late_to_pre": mk["ratio_late_to_pre"],
        "first_month_above_2x": mk["first_month_em_dash_above_2x_pre_max"],
        "pre_max_month": mk["em_dash_pre_ChatGPT_max_month"],
        "rolling": rolling,
        "headline": headline,
        "same_author": {"event": cal["same_author_em_dash"],
                        "n": same["n_paired_authors"],
                        "change_pp": r(same["mean_author_change_percentage_points"], 2),
                        "ci": [r(x, 2) for x in same["paired_bootstrap_95_ci_percentage_points"]]},
        "excess": {"n_words": xv["n_selected_words"], "words": xv["selected_words_by_lift"][:24],
                   "share": xv["share_non_em_dash_posts_using_selected_words"],
                   "combined_lower_bound_pp": xv["combined_lower_bound_pp_all_posts"],
                   "monthly": [{k: (v if k == "month" else r(v)) for k, v in row.items()}
                               for row in xv_monthly]},
        "flair": {"max_z": cal["flair_step"]["max_z"], "argmax": cal["flair_step"]["argmax_cutoff"],
                  "z_covid": cal["flair_step"]["z_at_2020-03"],
                  "rows": cal["flair_step"]["rows"]},
        "vent_em_dash": {sub: {yr: v["em_dash"] for yr, v in vent_mk[sub]["mar_jun_shares"].items()}
                         for sub in ("Dreams", "vent")},
        "cutoff_rule": cal["cutoff_rule"],
    }

    return {
        "meta": {
            "raw_posts": data_check.get("raw_posts"),
            "clean_posts": sum(monthly["clean"]),
            "months": len(months),
            "first": months[0], "last": months[-1],
            "vocab": act3["design"]["vocab_size"],
            "built_from": {"main": "results/", "types": f"{INGRID}:results/act2/",
                           "covid": f"{SUMIN}:results/act3/"},
        },
        "monthly": monthly,
        "types": types,
        "covid": covid,
        "writing": writing,
    }


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "voting-site/data.js")
    data = build()
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    out.write_text("// Generated by src/analysis/build_site_data.py from committed aggregate results.\n"
                   f"window.DREAM_DATA = {text};\n")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")

    wt = local("results/site/word_trends.json")
    words = {"years": wt["years"], "n_posts": wt["n_posts"], "words": wt["words"],
             "per_100k": wt["per_100k"]}
    wout = out.with_name("words.js")
    wout.write_text("// Generated by src/analysis/build_site_data.py from results/site/word_trends.json.\n"
                    "window.DREAM_WORDS = "
                    + json.dumps(words, separators=(",", ":"), ensure_ascii=False) + ";\n")
    print(f"wrote {wout} ({wout.stat().st_size // 1024} KB)")
