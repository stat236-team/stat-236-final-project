"""Does the COVID-window HC signal survive after removing explicit pandemic vocabulary?"""
import os, sys, json, warnings
os.environ.setdefault("END_MONTH", "7")
warnings.filterwarnings("ignore")
src = open("pilot_b_placebo.py").read().split("have = set(clean.month)")[0]
exec(src)
PAN = {"covid", "coronavirus", "corona", "virus", "pandemic", "quarantine", "quarantined", "lockdown",
       "distancing", "social", "mask", "masks", "vaccine", "outbreak", "infected", "symptoms", "isolation",
       "sick", "hospital", "disease", "epidemic", "apocalypse", "zombie", "zombies", "toilet", "paper"}
_vec = vectorize
def vectorize(texts, **kw):  # noqa: F811  drop pandemic words after fitting
    X, v = _vec(texts, **kw)
    keep = ~np.isin(v, list(PAN))
    return X[:, keep], v[keep]
out = {"dropped_words": sorted(PAN),
       "covid_year_lag_no_pandemic_words": hc_ranges("2020-03-01", "2019-03-01", n_perm=200),
       "placebo_2019_06_no_pandemic_words": hc_ranges("2019-06-01", "2018-06-01", n_perm=200)}
json.dump(out, open(os.path.join(OUT, f"B_residual_hc{OUT_TAG}.json"), "w"), indent=1)
for k, v in out.items(): print(k, v)
