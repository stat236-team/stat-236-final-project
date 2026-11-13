"""Power check for the flair-filtered placebo: subsample the flair-filtered COVID
comparison to the placebo's sizes (2,328 vs 780) and recompute HC+ (5 reps)."""
import os, sys, json, warnings
os.environ["FLAIR_FILTER"] = "dream"
warnings.filterwarnings("ignore")
exec(open("pilot_b_placebo.py").read().split("have = set(clean.month)")[0])
full = clean
out = []
for rep in range(5):
    a = full[(full.date >= "2020-03-01") & (full.date < "2020-07-01")]
    b = full[(full.date >= "2019-03-01") & (full.date < "2019-07-01")]
    keep = set(a.sample(2328, random_state=rep).id) | set(b.sample(780, random_state=rep).id)
    clean = full[full.id.isin(keep)]
    r_ = hc_ranges("2020-03-01", "2019-03-01", n_perm=200)
    out.append({k: r_[k] for k in ["n1", "n0", "HC+", "null_max", "perm_p", "bonferroni_hits", "top_words"]})
    print(out[-1], flush=True)
summ = {"covid_flair_at_placebo_sizes_HC": [o["HC+"] for o in out],
        "share_reps_perm_p<0.05": float(np.mean([o["perm_p"] < 0.05 for o in out])),
        "flair_placebo_HC": 2.62, "flair_placebo_perm_p": 0.48}
json.dump({"reps": out, "summary": summ}, open(os.path.join(OUT, "B_flair_power_check.json"), "w"), indent=1)
print(summ)
