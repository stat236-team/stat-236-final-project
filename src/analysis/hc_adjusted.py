"""Higher Criticism with a corrected null, for word-level event tests under community drift.

Ordinary year-over-year drift on r/Dreams (new posters, posting style, recurring memes)
makes per-word z-scores wider than N(0, 1) and correlated across words, so plain HC
rejects for almost every pair of periods. Two corrections from the course:

  empirical null (Lec 2, Efron 2004): most words have no real effect, so the bulk of the
      z-scores follows N(delta0, sigma0^2). Estimate it from the central peak,
      standardize, and recompute p-values.

  PC-adjusted HC (Lec 4, Ke, Xue & Yang 2020): drift is low rank plus sparse. The
      z-score vectors of many placebo comparisons (ordinary dates) estimate the drift
      directions; remove the top K from the event's z-vector, rescale each word by its
      remaining null variance, and run HC on what is left.
"""
import numpy as np
from scipy.stats import norm

from hc import hc_stat


def empirical_null(z, half_width=1.5, bins=60):
    """Efron's central matching: fit a quadratic to the log histogram of the central
    z-scores; a N(delta, sigma^2) density has log f = c - (z - delta)^2 / (2 sigma^2).
    Falls back to median / IQR if the fit is not concave."""
    z = np.asarray(z, float)
    med = np.median(z)
    iqr_sigma = (np.quantile(z, 0.75) - np.quantile(z, 0.25)) / (2 * norm.ppf(0.75))
    lo, hi = med - half_width * iqr_sigma, med + half_width * iqr_sigma
    counts, edges = np.histogram(z[(z >= lo) & (z <= hi)], bins=bins, range=(lo, hi))
    mids = (edges[:-1] + edges[1:]) / 2
    ok = counts > 0
    if ok.sum() >= 10:
        a, b, _ = np.polyfit(mids[ok], np.log(counts[ok]), 2, w=np.sqrt(counts[ok]))
        if a < 0:
            return float(-b / (2 * a)), float(np.sqrt(-1 / (2 * a)))
    return float(med), float(iqr_sigma)


def two_sided(z):
    return 2 * norm.sf(np.abs(z))


def hc_empirical_null(z, alpha0=0.5):
    """HC+ after standardizing z by its empirical null. Returns HC, i*, (delta, sigma), adjusted z."""
    delta, sigma = empirical_null(z)
    zs = (np.asarray(z, float) - delta) / sigma
    H, istar, _ = hc_stat(two_sided(zs), alpha0=alpha0)
    return H, istar, (delta, sigma), zs


class DriftModel:
    """Low-rank drift estimated from placebo z-vectors (rows = placebo comparisons,
    columns = words, same vocabulary as the event).

    The second-moment matrix S = Z'Z / m is used rather than the covariance: drift that
    repeats in the same direction every year (e.g. a word rising steadily) sits in the
    mean of the placebo z-vectors, and removing it is the point."""

    def __init__(self, Z_placebo):
        Z = np.asarray(Z_placebo, float)
        self.m = Z.shape[0]
        _, s, Vt = np.linalg.svd(Z, full_matrices=False)
        self.eigvals = s ** 2 / self.m          # eigenvalues of S, largest first
        self.eigvecs = Vt                       # rows are eigenvectors of S
        self.diag = (Z ** 2).mean(0)            # S(j, j)

    def adjust(self, z, K):
        """Remove the top K drift directions; return standardized residual z-scores."""
        z = np.asarray(z, float)
        V = self.eigvecs[:K]
        resid = z - V.T @ (V @ z)
        var0 = self.diag - (self.eigvals[:K, None] * V ** 2).sum(0)
        var0 = np.maximum(var0, 1e-3 * np.median(self.diag))   # guard against tiny or negative estimates
        return resid / np.sqrt(var0)

    def hc(self, z, K, alpha0=0.5):
        zs = self.adjust(z, K)
        H, istar, _ = hc_stat(two_sided(zs), alpha0=alpha0)
        return H, istar, zs


def leave_one_out_placebo_hc(Z_placebo, K, alpha0=0.5):
    """PC-adjusted HC for each placebo, with the drift model fitted on the other placebos.
    This is the reference distribution for an event's PC-adjusted HC."""
    Z = np.asarray(Z_placebo, float)
    out = []
    for i in range(len(Z)):
        model = DriftModel(np.delete(Z, i, axis=0))
        out.append(model.hc(Z[i], K, alpha0)[0])
    return np.array(out)
