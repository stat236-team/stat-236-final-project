"""Pilot B addendum: Topic-SCORE sensitivity to vocabulary size (min_df)."""
import os, sys, json, warnings
os.environ.setdefault("END_MONTH", "6")
sys.argv = ["pilot_b.py", "none"]
warnings.filterwarnings("ignore")
exec(open("pilot_b.py").read().split("if STAGE in (\"all\", \"hc\"):")[0])  # load data + helpers only
from topicscore import topic_score, match_topics
out = {}
X0, v0 = vectorize(clean.text)
lda_A = None
for min_df in [200, 500]:
    X, vocab = vectorize(clean.text, min_df=min_df)
    keep = np.asarray(X.sum(1)).ravel() >= 10
    D = X[keep].T.tocsc().astype(float)
    for K in [10, 20]:
        ts = topic_score(D, K, n_clusters=10 * K, return_all=True)
        A = ts["A"]
        tw = [" ".join(vocab[np.argsort(-A[:, k])[:10]]) for k in range(K)]
        pw = [w for w in ["covid", "coronavirus", "virus", "pandemic", "quarantine", "lockdown", "mask", "masks"] if w in vocab]
        idx = [list(vocab).index(w) for w in pw]
        lift = A[idx].sum(0) / A[idx].sum(0).mean()
        out[f"min_df{min_df}_K{K}"] = {"vocab": len(vocab), "docs": int(keep.sum()), "top_words": tw,
                                       "pandemic_topic": tw[int(np.argmax(lift))], "pandemic_lift": float(lift.max())}
json.dump(out, open(os.path.join(OUT, "B_ts_vocab_sensitivity.json"), "w"), indent=1)
for k, v in out.items():
    print(k, "vocab", v["vocab"], "pandemic lift %.1f" % v["pandemic_lift"], "->", v["pandemic_topic"])
    for t in v["top_words"]: print("    ", t)
