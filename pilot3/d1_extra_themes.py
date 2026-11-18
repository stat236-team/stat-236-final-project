"""For the follow-up events: does each later phase push themes the same way as the 2020 onset,
or reverse it? Correlates each event's theme-mix change with the onset's change."""
import json
import os

import numpy as np

from common import OUT

res = [r for r in json.load(open(os.path.join(OUT, "d1_results_extra.json"))) if r["version"] == "as is"]
names = [t.get("name", f"theme {t['theme']}") for t in json.load(open(os.path.join(OUT, "themes.json")))["themes"]]
onset = np.array(res[0]["event_result"]["theme_diff"])
out = []
for r in res:
    d = np.array(r["event_result"]["theme_diff"])
    order = np.argsort(d)
    out.append(dict(event=r["event"], corr_with_onset=round(float(np.corrcoef(d, onset)[0, 1]), 2),
                    up={names[i]: round(100 * d[i], 2) for i in order[::-1][:3]},
                    down={names[i]: round(100 * d[i], 2) for i in order[:3]}))
json.dump(out, open(os.path.join(OUT, "d1_extra_themes.json"), "w"), indent=1)
for o in out:
    print(o)
