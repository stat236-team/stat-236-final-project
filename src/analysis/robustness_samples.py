"""Do the 2018 -> 2022 changes depend on how dream posts are selected? (aggregates only)

    python robustness_samples.py

Three samples: all clean posts, clean posts with dream phrasing in the text, and
dream-flaired posts (the Das et al. filter). 2018 is the first year with enough
flaired posts. Changes are length-adjusted as in report_data.py.
Writes results/data/robustness_samples.json.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))  # shared loaders in src/data
from check_data import DREAM_FLAIRS, NARRATIVE, NOT_DREAM_FLAIRS  # noqa: E402
from explore import MOTIFS, PEOPLE, TONE, flags, load_clean  # noqa: E402
from report_data import SLANG, THERAPY, length_adjusted  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
ITEMS = {"internet slang": SLANG, "therapy words": THERAPY, "monsters / demons": MOTIFS["monsters / demons"],
         "'nightmare' named": TONE["'nightmare' named"], "sleep paralysis": MOTIFS["sleep paralysis"],
         "killing someone": MOTIFS["killing someone"], "mother": PEOPLE["mother"], "sibling": PEOPLE["sibling"],
         "fear words": TONE["fear words"], "sex": MOTIFS["sex"], "naked in public": MOTIFS["naked in public"],
         "cheating": MOTIFS["cheating"], "partner": PEOPLE["partner"], "flying": MOTIFS["flying"]}


def main():
    c = load_clean()
    c = c[c.month.str[:4].isin(["2018", "2022"])]
    flair = c.flair.fillna("")
    samples = {"all clean posts": np.ones(len(c), bool),
               "dream phrasing": c.low.str.contains(NARRATIVE).to_numpy(),
               "dream flair": (flair.str.contains(DREAM_FLAIRS, case=False)
                               & ~flair.str.contains(NOT_DREAM_FLAIRS, case=False)).to_numpy()}
    F = flags(c, ITEMS)
    out = {"items": list(ITEMS), "samples": {}}
    for name, mask in samples.items():
        s = c[mask]
        adj = length_adjusted(F[mask], s.month.str[:4], s.n_words)
        out["samples"][name] = {"posts_2018": int((s.month.str[:4] == "2018").sum()),
                                "posts_2022": int((s.month.str[:4] == "2022").sum()),
                                "change": (adj.loc["2022"] / adj.loc["2018"] - 1).round(3).tolist()}
    json.dump(out, open(os.path.join(ROOT, "results", "data", "robustness_samples.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
