"""Simulation check: Topic-SCORE should recover A when anchor words exist."""
import numpy as np, scipy.sparse as sp
from topicscore import topic_score, match_topics
rng = np.random.default_rng(0)
p, n, K, N = 500, 5000, 4, 200
A = rng.gamma(0.3, size=(p, K)); A[:K*5] = 0
for k in range(K): A[k*5:(k+1)*5, k] = 3.0     # 5 anchor words per topic
A /= A.sum(0)
W = rng.dirichlet(np.ones(K)*0.5, size=n).T
P = A @ W
D = np.column_stack([rng.multinomial(N, P[:, i]) for i in range(n)])
for nc in [None, 50]:
    Ah = topic_score(sp.csc_matrix(D), K, n_clusters=nc)
    perm, sims = match_topics(A, Ah)
    err = np.abs(Ah[:, perm] - A).sum(0).mean()
    print(f"n_clusters={nc}: cosine sims {np.round(sims,3)}, mean L1 col error {err:.3f}")
