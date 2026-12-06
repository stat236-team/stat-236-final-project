"""Simulation check: Topic-SCORE (topicscore.py vs the Lec 13 normalization) and the
NMF anchor-word method, on corpora with equal and with very unequal document lengths
(r/Dreams posts range from about 30 to 1,000+ words)."""
import time

import numpy as np
import scipy.sparse as sp

from topic_methods import nmf_anchor, topic_score_lec13
from topicscore import match_topics, topic_score

rng = np.random.default_rng(0)
p, n, K = 1500, 20000, 6
A = rng.gamma(0.3, size=(p, K))
A[: K * 8] = 0
for k in range(K):
    A[k * 8:(k + 1) * 8, k] = 2.0                      # 8 anchor words per topic
A /= A.sum(0)
W = rng.dirichlet(np.ones(K) * 0.4, size=n).T

for label, lengths in [("equal lengths (N = 170)", np.full(n, 170)),
                       ("unequal lengths (lognormal, 10th-90th pct ~ 55-520)", np.maximum(30, rng.lognormal(np.log(170), 0.85, n)).astype(int))]:
    P = A @ W
    X = np.column_stack([rng.multinomial(N, P[:, i]) for i, N in enumerate(lengths)])
    D = sp.csc_matrix(X)
    print(label, "| 10th/50th/90th pct length:", np.percentile(lengths, [10, 50, 90]).astype(int))
    for name, fit in [("Topic-SCORE (topicscore.py)", lambda: topic_score(D, K, n_clusters=10 * K)),
                      ("Topic-SCORE (Lec 13 normalization)", lambda: topic_score_lec13(D, K, n_clusters=10 * K)),
                      ("NMF anchor words", lambda: nmf_anchor(D, K))]:
        t0 = time.time()
        Ah = fit()
        perm, sims = match_topics(A, Ah)
        err = np.abs(Ah[:, perm] - A).sum(0).mean()
        print(f"  {name:36s} matched cosine min {sims.min():.3f} mean {sims.mean():.3f} | mean L1 error {err:.3f} | {time.time() - t0:.1f}s")
