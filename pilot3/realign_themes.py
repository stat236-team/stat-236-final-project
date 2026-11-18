"""After rebuilding themes, put them back in the old order so the names still apply.

  python realign_themes.py OLD_themes.npz OLD_themes.json
Matches new themes to old ones (cosine on shared words), reorders themes.npz and themes.json in place,
and copies the names over. Prints the match similarity for each theme.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, HERE)
from common import OUT, WORK  # noqa: E402
from topicscore import match_topics  # noqa: E402

old = np.load(sys.argv[1], allow_pickle=True)
old_names = [t["name"] for t in json.load(open(sys.argv[2]))["themes"]]
new_path = os.path.join(WORK, "themes.npz")
new = dict(np.load(new_path, allow_pickle=True))

shared = np.intersect1d(old["vocab"], new["vocab"])
io = {w: i for i, w in enumerate(old["vocab"])}
inn = {w: i for i, w in enumerate(new["vocab"])}
Ao = old["A"][[io[w] for w in shared]]
An = new["A"][[inn[w] for w in shared]]
perm, sims = match_topics(Ao, An)          # old theme k  <->  new theme perm[k]

new["A"] = new["A"][:, perm]
for k in list(new):
    if k.startswith("W_"):
        new[k] = new[k][:, perm]
np.savez(new_path, **new)

tj_path = os.path.join(OUT, "themes.json")
tj = json.load(open(tj_path))
themes = []
for k in range(len(perm)):
    t = dict(tj["themes"][int(perm[k])])
    t.update(theme=k, name=old_names[k], match_to_previous_version=round(float(sims[k]), 3))
    themes.append(t)
tj["themes"] = themes
json.dump(tj, open(tj_path, "w"), indent=1)
for t in themes:
    print(f"{t['match_to_previous_version']:.3f}  {t['name']:<30} {t['anchor_words'][:70]}")
