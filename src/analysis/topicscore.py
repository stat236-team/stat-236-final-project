"""Topic-SCORE (Ke & Wang, "Using SVD for topic modeling", JASA 2024).

D is p x n (words x documents) of raw counts (dense or scipy.sparse).
Steps:
  1. column-normalize D to word frequencies, M = diag(mean frequency per word)
  2. top-K left singular vectors xi_1..xi_K of M^{-1/2} D
  3. R(j, k) = xi_{k+1}(j) / xi_1(j)                     (p x (K-1))
  4. vertex hunting on rows of R (successive projection, optionally after
     k-means denoising = a light version of sketched vertex search)
  5. barycentric coordinates pi_j of r_j wrt the vertices (clip, renormalize)
  6. A*(j, :) = M(j,j)^{1/2} xi_1(j) pi_j ; column-normalize -> A_hat
"""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import svds
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans


def col_normalize(D):
    if sp.issparse(D):
        D = sp.csc_matrix(D, dtype=float)
        s = np.asarray(D.sum(axis=0)).ravel()
        s[s == 0] = 1
        return D @ sp.diags(1.0 / s)
    D = np.asarray(D, float)
    s = D.sum(0)
    s[s == 0] = 1
    return D / s


def top_left_singular(X, K):
    """Top-K left singular vectors and singular values of X (p x n)."""
    p = X.shape[0]
    if p <= 3000:
        G = X @ X.T
        G = G.toarray() if sp.issparse(G) else G
        vals, vecs = np.linalg.eigh(G)
        idx = np.argsort(vals)[::-1][:K]
        return vecs[:, idx], np.sqrt(np.clip(vals[idx], 0, None)), np.sqrt(np.clip(np.sort(vals)[::-1], 0, None))
    U, s, _ = svds(sp.csr_matrix(X), k=K)
    idx = np.argsort(s)[::-1]
    return U[:, idx], s[idx], s[idx]


def successive_projection(X, K):
    """SP on rows of X (n x d). Returns indices of K rows chosen as vertices."""
    Y = np.hstack([np.ones((X.shape[0], 1)), X])
    idx = []
    for _ in range(K):
        j = int(np.argmax((Y ** 2).sum(1)))
        idx.append(j)
        u = Y[j] / np.linalg.norm(Y[j])
        Y = Y - np.outer(Y @ u, u)
    return idx


def vertex_hunt(R, K, n_clusters=None, seed=0, weights=None):
    """SP after optional k-means denoising (centers used as candidate points)."""
    if n_clusters is None or n_clusters >= R.shape[0]:
        return R[successive_projection(R, K)]
    km = KMeans(n_clusters=n_clusters, n_init=10, random_state=seed).fit(R, sample_weight=weights)
    C = km.cluster_centers_
    return C[successive_projection(C, K)]


def barycentric(R, V):
    """Rows of R (p x K-1) in barycentric coords wrt vertices V (K x K-1)."""
    K = V.shape[0]
    Q = np.vstack([np.ones(K), V.T])            # K x K
    rhs = np.vstack([np.ones(R.shape[0]), R.T])  # K x p
    Pi = np.linalg.solve(Q, rhs).T
    Pi = np.clip(Pi, 0, None)
    Pi /= Pi.sum(1, keepdims=True)
    return Pi


def topic_score(D, K, n_clusters=None, seed=0, return_all=False):
    F = col_normalize(D)
    n = F.shape[1]
    m = np.asarray(F.sum(axis=1)).ravel() / n
    m[m == 0] = 1e-12
    X = sp.diags(1 / np.sqrt(m)) @ F if sp.issparse(F) else F / np.sqrt(m)[:, None]
    Xi, s, s_all = top_left_singular(X, K)
    if Xi[:, 0].sum() < 0:
        Xi[:, 0] *= -1
    xi1 = Xi[:, 0]
    # words with xi1 <= 0 are numerically degenerate (very rare words); floor them
    xi1_safe = np.where(xi1 > 1e-12, xi1, 1e-12)
    R = Xi[:, 1:] / xi1_safe[:, None]
    V = vertex_hunt(R, K, n_clusters=n_clusters, seed=seed)
    Pi = barycentric(R, V)
    Astar = (np.sqrt(m) * xi1_safe)[:, None] * Pi
    A = Astar / Astar.sum(0, keepdims=True)
    out = dict(A=A, R=R, V=V, Pi=Pi, xi=Xi, sing=s_all, m=m)
    return out if return_all else A


def estimate_W(D, A):
    """Per-document topic weights by least squares, clipped and renormalized."""
    F = col_normalize(D)
    P = np.linalg.solve(A.T @ A, A.T)      # K x p
    W = np.asarray(P @ F) if not sp.issparse(F) else np.asarray((sp.csr_matrix(P) @ F).todense())
    W = np.clip(W, 0, None)
    s = W.sum(0)
    s[s == 0] = 1
    return W / s


def match_topics(A1, A2):
    """Hungarian matching of columns by cosine similarity. Returns perm, sims."""
    a1 = A1 / np.linalg.norm(A1, axis=0)
    a2 = A2 / np.linalg.norm(A2, axis=0)
    S = a1.T @ a2
    r, c = linear_sum_assignment(-S)
    return c, S[r, c]


def match_sets(sets1, sets2):
    """Hungarian matching of two lists of sets by Jaccard. Returns jaccards."""
    J = np.array([[len(a & b) / len(a | b) for b in sets2] for a in sets1])
    r, c = linear_sum_assignment(-J)
    return J[r, c]
