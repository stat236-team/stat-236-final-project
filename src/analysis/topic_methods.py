"""Topic-model variants from Lecture 13, alongside Sumin's topicscore.py.

  topic_score_lec13   Topic-SCORE with the pre-SVD normalization on the Lec 13 slide,
                      M = diag(n^-1 sum_i (Nbar / N_i) d_i), which accounts for documents
                      of very different lengths. topicscore.py uses M = diag(mean_i d_i).
  nmf_anchor          the separable-NMF / anchor-word method (Arora, Ge & Moitra 2012;
                      Arora et al. 2013; Lec 13 supplement): row-normalized word
                      co-occurrence matrix, successive projection for one anchor word per
                      topic, then A recovered from the anchor rows.
  anchor_scores       the Lec 13 topic description a_j(k) = A_k(j) / sum_l A_l(j);
                      anchor words score near 1.

D is p x n (words x documents) of raw counts, dense or scipy.sparse, as in topicscore.py.
"""
import numpy as np
import scipy.sparse as sp

from topicscore import barycentric, col_normalize, top_left_singular, vertex_hunt


def topic_score_lec13(D, K, n_clusters=None, seed=0, return_all=False):
    D = sp.csc_matrix(D, dtype=float)
    N = np.asarray(D.sum(axis=0)).ravel()
    N[N == 0] = 1
    F = col_normalize(D)                                   # d_i = X_i / N_i
    n = F.shape[1]
    m = np.asarray((F @ sp.diags(N.mean() / N)).sum(axis=1)).ravel() / n
    m[m <= 0] = 1e-12
    X = sp.diags(1 / np.sqrt(m)) @ F
    Xi, s, s_all = top_left_singular(X, K)
    if Xi[:, 0].sum() < 0:
        Xi[:, 0] *= -1
    xi1 = np.where(Xi[:, 0] > 1e-12, Xi[:, 0], 1e-12)
    R = Xi[:, 1:] / xi1[:, None]
    V = vertex_hunt(R, K, n_clusters=n_clusters, seed=seed)
    Pi = barycentric(R, V)
    A = (np.sqrt(m) * xi1)[:, None] * Pi
    A /= A.sum(0, keepdims=True)
    out = dict(A=A, R=R, V=V, Pi=Pi, sing=s_all, m=m)
    return out if return_all else A


def cooccurrence(D):
    """Unbiased word co-occurrence estimate (Arora et al. 2013):
    Q = n^-1 sum_i (X_i X_i' - diag(X_i)) / (N_i (N_i - 1)); E[Q] = A E[w w'] A'.
    The plain D D' of the slide has a diagonal bias that pulls rare words toward anchors."""
    D = sp.csc_matrix(D, dtype=float)
    N = np.asarray(D.sum(axis=0)).ravel()
    keep = N >= 2
    D, N = D[:, keep], N[keep]
    scale = 1 / (N * (N - 1))
    Ds = D @ sp.diags(np.sqrt(scale))
    Q = (Ds @ Ds.T).toarray()
    Q -= np.diag(np.asarray((D @ sp.diags(scale)).sum(axis=1)).ravel())
    return Q / D.shape[1]


def successive_projection(Y, K):
    """Plain SPA on the rows of Y: pick the largest row, project it out, repeat."""
    Y = np.array(Y, float)
    idx = []
    for _ in range(K):
        j = int(np.argmax((Y ** 2).sum(1)))
        idx.append(j)
        u = Y[j] / np.linalg.norm(Y[j])
        Y -= np.outer(Y @ u, u)
    return idx


def nmf_anchor(D, K, min_rowsum_quantile=0.5, return_all=False):
    Q = cooccurrence(D)
    rows = Q.sum(1)
    Qbar = Q / np.where(rows > 0, rows, 1)[:, None]
    # only the more frequent words are anchor candidates: rows of rare words are so noisy
    # that SPA picks them as extreme points (in simulation: 1/6 true anchors found with
    # all words, 6/6 with the top half), as in Arora et al. (2013)
    cand = np.where(rows > np.quantile(rows, min_rowsum_quantile))[0] if min_rowsum_quantile else np.arange(len(Q))
    S = cand[successive_projection(Qbar[cand], K)]
    Q_SS, Q_dS = Q[np.ix_(S, S)], Q[:, S]
    z = np.linalg.solve(Q_SS, Q_dS.sum(0))                 # Q_SS z = Q_.S' 1_p
    A = Q_dS @ np.linalg.solve(Q_SS, np.diag(z))           # A = Q_.S Q_SS^-1 diag(z)
    A = np.clip(A, 0, None)
    A /= A.sum(0, keepdims=True)
    out = dict(A=A, anchors=S)
    return out if return_all else A


def anchor_scores(A):
    """a_j(k) = A_k(j) / sum_l A_l(j); rank words by it to name topic k."""
    return A / np.maximum(A.sum(1, keepdims=True), 1e-300)


def describe(A, vocab, n=10, min_weight=None):
    """Top anchor-style words per topic. min_weight drops words with negligible A_k(j)
    (otherwise a rare word that appears in only one topic scores 1 by default); the
    default keeps words above the uniform weight 1/p."""
    a = anchor_scores(A)
    if min_weight is None:
        min_weight = 1 / A.shape[0]
    words = []
    for k in range(A.shape[1]):
        score = np.where(A[:, k] >= min_weight, a[:, k], -1)
        words.append([str(vocab[j]) for j in np.argsort(-score)[:n]])
    return words
