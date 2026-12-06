"""Higher Criticism (Donoho & Jin 2004) and per-word two-sample tests."""
import numpy as np
from scipy.stats import norm


def hc_stat(pvals, alpha0=0.5, plus=True):
    """HC = max_{i <= alpha0*N} sqrt(N) (i/N - p_(i)) / sqrt(p_(i)(1-p_(i))).
    HC+ restricts to p_(i) >= 1/N (avoids blow-up from tiny p-values).
    Returns (HC, index i* attaining the max, threshold p_(i*))."""
    p = np.sort(np.clip(pvals, 1e-300, 1 - 1e-15))
    N = len(p)
    i = np.arange(1, N + 1)
    z = np.sqrt(N) * (i / N - p) / np.sqrt(p * (1 - p))
    mask = i <= max(1, int(alpha0 * N))
    if plus:
        mask &= p >= 1.0 / N
    if not mask.any():
        return np.nan, None, None
    zz = np.where(mask, z, -np.inf)
    k = int(np.argmax(zz))
    return zz[k], k + 1, p[k]


def two_prop_z(x1, n1, x2, n2):
    """Per-word two-proportion z-test on document frequencies.
    x1, x2: number of documents containing word in group 1/2; n1, n2: #docs.
    Returns z (positive = more common in group 1) and two-sided p-values."""
    p1, p2 = x1 / n1, x2 / n2
    pp = (x1 + x2) / (n1 + n2)
    se = np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    se[se == 0] = np.inf
    z = (p1 - p2) / se
    return z, 2 * norm.sf(np.abs(z))
