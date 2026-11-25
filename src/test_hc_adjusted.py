"""Simulation check for hc_adjusted.py.

Each comparison's word z-scores = steady trend (same every year) + low-rank drift
(3 random factors) + overdispersed noise. The event adds a sparse shift on a few words.
A good test should flag the event but not the placebos. Also checks that the empirical
null recovers a known N(delta, sigma^2).
"""
import numpy as np

from hc import hc_stat
from hc_adjusted import DriftModel, empirical_null, hc_empirical_null, leave_one_out_placebo_hc, two_sided

rng = np.random.default_rng(0)

# 1. empirical null recovers (delta, sigma) when 2% of z-scores are signals
z = np.r_[rng.normal(0.3, 1.6, 9800), rng.normal(6, 1, 200)]
print("empirical null: true (0.30, 1.60), estimated (%.2f, %.2f)" % empirical_null(z))

# 2. event vs placebos under drift
p, m, K_true = 5000, 80, 3
trend = rng.normal(0, 0.8, p)
L = rng.normal(0, 1, (p, K_true)) * np.array([1.5, 1.0, 0.7])


def comparison(signal=None):
    zz = trend + L @ rng.normal(0, 1, K_true) + rng.normal(0, 1.3, p)
    if signal is not None:
        zz = zz + signal
    return zz


placebos = np.array([comparison() for _ in range(m)])
model = DriftModel(placebos)
print("drift eigenvalues (top 6):", np.round(model.eigvals[:6], 1))

for n_words, mu in [(30, 6.0), (30, 4.0), (60, 3.0), (0, 0.0)]:
    signal = np.zeros(p)
    signal[rng.choice(p, n_words, replace=False)] = mu * rng.choice([-1, 1], n_words) if n_words else 0
    event = comparison(signal)
    rows = []
    plain_pl = [hc_stat(two_sided(x))[0] for x in placebos]
    rows.append(("plain HC", hc_stat(two_sided(event))[0], plain_pl))
    en_pl = [hc_empirical_null(x)[0] for x in placebos]
    rows.append(("empirical-null HC", hc_empirical_null(event)[0], en_pl))
    for K in (3, 6):
        rows.append((f"PC-adjusted HC, K={K}", model.hc(event, K)[0], leave_one_out_placebo_hc(placebos, K)))
    label = f"{n_words} words shifted by {mu}" if n_words else "no event (null check)"
    print(f"\n{label}")
    for name, ev, pl in rows:
        pl = np.asarray(pl)
        print(f"  {name:24s} event {ev:7.1f} | placebo median {np.median(pl):6.1f}, max {pl.max():6.1f} "
              f"| event beats {int((ev > pl).sum())}/{len(pl)}")
