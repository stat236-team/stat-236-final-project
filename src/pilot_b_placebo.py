"""Placebo distribution for HC: compare every 4-month pre-COVID window with the
same calendar window one year earlier, and compare the COVID window against both
its year-earlier and immediately-preceding windows. Aggregate output only."""
import json
import os
import sys
import warnings

os.environ.setdefault("END_MONTH", "7")
sys.argv = ["pilot_b.py", "none"]
warnings.filterwarnings("ignore")
exec(open(os.path.join(os.path.dirname(__file__), "pilot_b.py")).read().split('if STAGE in ("all", "hc"):')[0])

import pandas as pd  # noqa: E402

N_PERM = 200


def rng_window(start, months=4):
    s = pd.Timestamp(start, tz="UTC")
    e = s + pd.DateOffset(months=months)
    return clean[(clean.date >= s) & (clean.date < e)]


def hc_ranges(s1, s0, n_perm=N_PERM):
    a, b = rng_window(s1), rng_window(s0)
    both = pd.concat([a.assign(g=1), b.assign(g=0)], ignore_index=True)
    X, vocab = vectorize(both.text, binary=True)
    g = both.g.values
    codes, uniq = pd.factorize(both.block_author + "_" + both.g.astype(str))
    Bm = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(len(uniq), len(codes)))
    BX, bn = (Bm @ X).tocsr(), np.asarray(Bm.sum(1)).ravel()
    bg = np.zeros(len(uniq), int); bg[codes] = g

    def stat(lab):
        x1 = np.asarray(BX[lab == 1].sum(0)).ravel(); x0 = np.asarray(BX[lab == 0].sum(0)).ravel()
        z, p = two_prop_z(x1, bn[lab == 1].sum(), x0, bn[lab == 0].sum())
        return z, p, hc_stat(p)[0]

    z, p, H = stat(bg)
    null = np.array([stat(rng.permutation(bg))[2] for _ in range(n_perm)])
    order = np.argsort(p)
    return {"w1": s1, "w0": s0, "n1": len(a), "n0": len(b), "HC+": round(float(H), 2),
            "null_mean": round(float(null.mean()), 2), "null_max": round(float(null.max()), 2),
            "perm_p": round(float((1 + (null >= H).sum()) / (1 + n_perm)), 4),
            "bonferroni_hits": int((p < 0.05 / len(vocab)).sum()),
            "top_words": [f"{vocab[j]}{'+' if z[j] > 0 else '-'}" for j in order[:8]]}


have = set(clean.month)
if FLAIR_FILTER:  # only months whose flair has been backfilled
    have = {m for m in have if flair_cov.get(m, 0) > 0.95}
print("months usable:", sorted(have), flush=True)
rows = []
for start in pd.date_range("2019-01-01", "2019-11-01", freq="MS"):
    s1, s0 = start.strftime("%Y-%m-%d"), (start - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
    need = {(start + pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(4)} | \
           {(start - pd.DateOffset(years=1) + pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(4)}
    if need <= have:
        rows.append({"type": "placebo_year_lag", **hc_ranges(s1, s0)})
        print(rows[-1], flush=True)
rows.append({"type": "covid_year_lag", **hc_ranges("2020-03-01", "2019-03-01")})
rows.append({"type": "covid_vs_preceding", **hc_ranges("2020-03-01", "2019-11-01")})
for r in rows[-2:]:
    print(r, flush=True)
pl = [r["HC+"] for r in rows if r["type"] == "placebo_year_lag"]
summary = {"n_placebos": len(pl), "placebo_HC_min_median_max": [min(pl), float(np.median(pl)), max(pl)],
           "placebo_share_perm_p<0.05": float(np.mean([r["perm_p"] < 0.05 for r in rows if r["type"] == "placebo_year_lag"])),
           "covid_year_lag_HC": rows[-2]["HC+"], "covid_vs_preceding_HC": rows[-1]["HC+"],
           "covid_over_max_placebo": rows[-2]["HC+"] / max(pl)}
json.dump({"rows": rows, "summary": summary}, open(os.path.join(OUT, f"B_placebo_distribution{OUT_TAG}.json"), "w"), indent=1)
print(json.dumps(summary, indent=1))

fig, ax = plt.subplots(figsize=(8, 3.5))
lab = [r["w1"][:7] for r in rows]
col = ["grey" if r["type"].startswith("placebo") else "red" for r in rows]
ax.bar(range(len(rows)), [r["HC+"] for r in rows], color=col)
ax.plot(range(len(rows)), [r["null_max"] for r in rows], "k_", ms=14, label="max of permutation null")
ax.set_xticks(range(len(rows)))
ax.set_xticklabels([f"{r['w1'][:7]}\nvs {r['w0'][:7]}" for r in rows], fontsize=6)
ax.set_ylabel("HC+ (4-month windows)"); ax.legend(fontsize=7)
ax.set_title(f"HC+ for placebo windows (grey) vs COVID window (red){OUT_TAG}")
plt.tight_layout(); plt.savefig(os.path.join(FIG, f"B_placebo_distribution{OUT_TAG}.png"), dpi=130); plt.close()
