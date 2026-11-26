"""Is the weaker flair-filtered HC just smaller n? Subsample ALL posts to the
flair-filtered window sizes (3,811 vs 2,328) and recompute HC+ (5 reps)."""
import os, sys, json, warnings
os.environ.pop("FLAIR_FILTER", None)
warnings.filterwarnings("ignore")
exec(open("pilot_b_placebo.py").read().split("have = set(clean.month)")[0])
full = clean
out = []
for rep in range(5):
    r = np.random.default_rng(100 + rep)
    a = full[(full.date >= "2020-03-01") & (full.date < "2020-07-01")]
    b = full[(full.date >= "2019-03-01") & (full.date < "2019-07-01")]
    keep = set(a.sample(3811, random_state=rep).id) | set(b.sample(2328, random_state=rep).id)
    clean = full[full.id.isin(keep)]
    res_ = hc_ranges("2020-03-01", "2019-03-01", n_perm=200)
    out.append({k: res_[k] for k in ["n1", "n0", "HC+", "null_max", "perm_p", "bonferroni_hits", "top_words"]})
    print(out[-1], flush=True)
summ = {"size_matched_HC_values": [o["HC+"] for o in out],
        "mean_HC": float(np.mean([o["HC+"] for o in out])),
        "flair_filtered_HC": 7.91, "all_posts_full_n_HC": 31.21}
json.dump({"reps": out, "summary": summ}, open(os.path.join(OUT, "B_sizematched_hc.json"), "w"), indent=1)
print(summ)
