"""Figure 5 (Section 5): COVID in r/Dreams, Period A, redrawn for readers outside the field.

Same data and panels as the Section 5 figure built by `act3_extensions.py figure` (Sumin's
branch); only titles, axis labels, legends and annotations are rewritten in plain language, and
the output is a vector PDF. Aggregates only.

Reads act3_results.json, act3_lfdr.json, act3_control_vent.json and web_covid_panel.json from
the directory given as the first argument (default results/act3) and writes
results/act3/fig_covid_main.{pdf,png}.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results", "act3")
OUT = os.path.join(ROOT, "results", "act3")

INK, MUTED, GRID, GREY = "#1b1d1c", "#5f625d", "#e4e2dc", "#a3a39e"
DREAMS, VENT = "#7b61e8", "#e0573f"          # validated pair (light surface), as in the original
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
                     "pdf.use14corefonts": True, "axes.unicode_minus": False, "font.size": 7.2,
                     "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})


def load(f):
    with open(os.path.join(SRC, f)) as fh:
        return json.load(fh)


web, lf = load("web_covid_panel.json"), load("act3_lfdr.json")
res = load("act3_results.json")["events"]["all clean posts"]
ctl = load("act3_control_vent.json")
fig, axs = plt.subplots(2, 2, figsize=(7.2, 5.3))
a, b, c, d = axs.ravel()

# (a) share of posts naming the pandemic, Period A only
mon = pd.Series(web["monthly"]["month"])
keep = (mon < "2023-07").to_numpy()
m = pd.to_datetime(mon[keep] + "-01").reset_index(drop=True)
y = np.array(web["monthly"]["pandemic_share"])[keep] * 100
a.plot(m, y, color=DREAMS, lw=1.6)
i = int(np.argmax(y))
a.plot(m.iloc[i], y[i], "o", ms=5, color=DREAMS, mec="white", mew=1.2)
a.annotate(f"{y[i]:.1f}% in {m.iloc[i]:%b %Y}", (m.iloc[i], y[i]), xytext=(7, -2), textcoords="offset points",
           fontsize=6.8, color=INK)
pre_max = y[(m < pd.Timestamp("2020-01-01")).to_numpy()].max()
a.annotate(f"At most {pre_max:.1f}% of any month\nin 2016-2019 (words such as\n\"virus\" also appear in\nother contexts)",
           (pd.Timestamp("2017-07-01"), 0.4), xytext=(0, 22), textcoords="offset points", fontsize=6.3,
           color=MUTED, ha="center")
a.set_ylabel("% of posts that name the pandemic\n(covid, coronavirus, lockdown, ...)")
a.set_ylim(0, 6.8)
a.grid(axis="y", color=GRID, lw=0.7); a.set_axisbelow(True)
a.set_title("a  The pandemic entered dream posts by name", loc="left", fontsize=7.8, color=INK, fontweight="bold")

# (b) COVID onset vs the 35 pre-COVID placebo pairs: largest single word vs broad shift
pl = pd.DataFrame(lf["placebos_lag1"])
dr = pd.DataFrame(lf["covid_onset_at_placebo_size"]["per_draw"])
b.scatter(pl.HC_plus, pl.max_abs_z, s=20, color=GREY, edgecolor="white", lw=0.8, zorder=2,
          label="35 ordinary year-pairs before 2020 (placebos)")
b.scatter(dr.HC_plus, dr.max_abs_z, s=17, facecolor="white", edgecolor=DREAMS, lw=1, zorder=3,
          label="COVID onset, shrunk to placebo size (20 draws)")
ev = res["COVID onset: Mar-Jun 2020 vs 2019"]
cz = max(abs(w["z"]) for w in lf["events"]["COVID onset: Mar-Jun 2020 vs 2019"]["all_words"]["words"])
b.scatter([ev["HC_plus"]], [cz], s=50, color=DREAMS, edgecolor="white", lw=1.2, zorder=4,
          label="COVID onset, all posts")
b.axhline(pl.max_abs_z.max(), color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=1)
b.axvline(pl.HC_plus.max(), color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=1)
b.text(0.3, pl.max_abs_z.max() + 0.2, "dashed: largest value in any placebo", fontsize=6, color=MUTED)
b.set_xlabel("Aggregate evidence of word-frequency change (HC+)")
b.set_ylabel("Largest change in any single word (|z|)")
b.set_xlim(0, 12); b.set_ylim(0, 12.5)
b.legend(fontsize=6.2, loc="upper left", handletextpad=0.3)
b.grid(color=GRID, lw=0.7); b.set_axisbelow(True)
b.set_title("b  COVID's top word beats every placebo, at any size", loc="left", fontsize=7.8, color=INK,
            fontweight="bold")

# (c) words flagged by local fdr, each event vs its placebos, with and without the event vocabulary
labels = [("COVID onset\n2020 vs 2019", "COVID onset: Mar-Jun 2020 vs 2019"),
          ("COVID 2 years on\n2021 vs 2019", "COVID, two years on: Mar-Jun 2021 vs 2019"),
          ("Ukraine war\n2022 vs 2021", "Ukraine invasion: Mar-Jun 2022 vs 2021"),
          ("Ukraine war\n2022 vs 2019", "Ukraine invasion: Mar-Jun 2022 vs 2019 (skips COVID years)")]
w = 0.36
for k, (part, col, lab) in enumerate([("all_words", DREAMS, "all words"),
                                      ("event_words_removed", GREY, "pandemic or war words removed")]):
    xs = np.arange(len(labels)) + (k - 0.5) * (w + 0.03)
    vals = [lf["events"][key][part]["n"] for _, key in labels]
    c.bar(xs, vals, width=w, color=col, label=lab, zorder=2)
    for x_, key in zip(xs, [key for _, key in labels]):
        pm = lf["events"][key][part]["placebo_n_median_max"][1]
        c.plot([x_ - w / 2, x_ + w / 2], [pm, pm], color=INK, lw=1.3, zorder=3)
c.plot([], [], color=INK, lw=1.3, label="most in any placebo")
c.set_xticks(range(len(labels))); c.set_xticklabels([l for l, _ in labels], fontsize=6.3)
c.set_ylabel("Words flagged as changed\n(local false discovery rate < 0.2)")
c.set_ylim(0, 14.5)
c.legend(fontsize=6.2, loc="upper left", ncol=1, handlelength=1.2)
c.grid(axis="y", color=GRID, lw=0.7); c.set_axisbelow(True)
c.set_title("c  How many words changed, event by event", loc="left", fontsize=7.8, color=INK, fontweight="bold")

# (d) control subreddit: statistic / largest placebo (above 1 = beats every placebo)
groups = [("Largest single-\nword change", "all words", "covid_maxz_median", "placebo_maxz_max"),
          ("Aggregate\nevidence (HC+)", "all words", "covid_HC_median", "placebo_HC_max"),
          ("Largest word,\npandemic words\nremoved", "pandemic words removed", "covid_maxz_median", "placebo_maxz_max"),
          ("HC+, pandemic\nwords\nremoved", "pandemic words removed", "covid_HC_median", "placebo_HC_max")]
for k, (sub, col, lab) in enumerate([("Dreams", DREAMS, "r/Dreams"), ("vent", VENT, "r/Vent (waking-life control)")]):
    vals = [ctl[sub][g][num] / ctl[sub][g][den] for _, g, num, den in groups]
    xs = np.arange(len(groups)) + (k - 0.5) * (w + 0.03)
    d.bar(xs, vals, width=w, color=col, label=lab, zorder=2)
    for x_, v in zip(xs, vals):
        d.text(x_, max(v, 1.0) + 0.06, f"{v:.1f}", ha="center", fontsize=6, color=INK)
d.axhline(1, color=INK, lw=1, ls=(0, (3, 2)), zorder=3, label="largest placebo (= 1)")
d.set_xticks(range(len(groups))); d.set_xticklabels([g[0] for g in groups], fontsize=6.1)
d.set_ylabel("COVID onset / largest placebo\n(above 1 = beats every placebo)")
d.set_ylim(0, 3.8)
d.legend(fontsize=6.2, loc="upper right")
d.grid(axis="y", color=GRID, lw=0.7); d.set_axisbelow(True)
d.set_title("d  r/Vent, a waking-life subreddit, for comparison", loc="left", fontsize=7.8, color=INK,
            fontweight="bold")
plt.tight_layout(h_pad=1.6, w_pad=2.0)
for ext in ("pdf", "png"):
    plt.savefig(os.path.join(OUT, f"fig_covid_main.{ext}"), dpi=250, facecolor="white", bbox_inches="tight", pad_inches=0.03)
plt.close()
print("wrote", os.path.join(OUT, "fig_covid_main.pdf"))
