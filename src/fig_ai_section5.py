"""Section 5 figure (aggregates only): rolling cutoff, size-matched tests, excess vocabulary.

Reads results/ai/{ai_hc_detector,ai_rolling_cutoff,ai_composition,ai_excess_vocab}.json and
results/ai/ai_excess_vocab_monthly.csv; writes results/ai/fig_ai_section5.{pdf,png}.
Palette: categorical hues checked with the dataviz validator (CVD dE >= 12.8 for the three
line colours); grey is a neutral reference, not a series colour.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "ai")


def load(f):
    with open(os.path.join(OUT, f)) as fh:
        return json.load(fh)


det, roll, comp = load("ai_hc_detector.json"), load("ai_rolling_cutoff.json"), load("ai_composition.json")
monthly = pd.read_csv(os.path.join(OUT, "ai_excess_vocab_monthly.csv"))

PURPLE, AQUA, ORANGE, PINK = "#6b5ce7", "#00a888", "#e76624", "#ee7fac"
GREY, INK, INK2, GRID = "#a6a6a6", "#191919", "#666666", "#ebebeb"
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"], "axes.unicode_minus": False, "pdf.use14corefonts": True, "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
    "axes.edgecolor": "#bdbdbd", "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.labelcolor": INK2, "text.color": INK,
    "legend.frameon": False, "pdf.fonttype": 42})


def style(ax, axis="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis=axis, color=GRID, lw=0.6)
    ax.set_axisbelow(True)


fig = plt.figure(figsize=(7.2, 2.55))
gs = fig.add_gridspec(1, 3, width_ratios=[1.35, 1.0, 1.15], wspace=0.42)
a, b, c = (fig.add_subplot(gs[0, i]) for i in range(3))

# (a) rolling cutoff ------------------------------------------------------------------------
V = [("full", "All features", PURPLE), ("drop_style_and_five_ai_words", "No style/AI words", AQUA),
     ("drop_em_dash_posts", "No em-dash posts", ORANGE)]
cuts = [r["cutoff"] for r in roll["variants"]["full"]["rows"]]
x = np.arange(len(cuts))
tgt = cuts.index(roll["target_cutoff"])
late = [i for i, cc in enumerate(cuts) if cc >= "2025-11"]
a.axvspan(late[0] - 0.5, late[-1] + 0.5, color="#f4f3ef", lw=0, zorder=0)
a.text(np.mean(late), 0.03, "moderation\nchange", transform=a.get_xaxis_transform(),
       ha="center", va="bottom", fontsize=6, color=INK2)
pre_max = max(r["empirical_null_hc"] for r in roll["variants"]["full"]["rows"] if r["cutoff"] < roll["target_cutoff"])
a.axhspan(0, pre_max, color="#f0f0f0", lw=0, zorder=0)
for key, lab, col in V:
    y = [r["empirical_null_hc"] for r in roll["variants"][key]["rows"]]
    a.plot(x, y, color=col, lw=1.6, solid_capstyle="round", zorder=3, label=lab)
    a.scatter([tgt], [y[tgt]], s=16, color=col, edgecolor="white", linewidth=0.8, zorder=4)
a.axvline(tgt, color=INK, ls=(0, (3, 2)), lw=0.8, zorder=2)
a.text(tgt + 0.4, 0.985, "Nov 2024", transform=a.get_xaxis_transform(), ha="left", va="top", fontsize=6.5)
a.set_xlim(-0.6, len(cuts) - 0.4)
a.set_ylim(0, 25)
ticks = [i for i, cc in enumerate(cuts) if cc[5:] in ("02", "08")]
a.set_xticks(ticks, [f"{'Feb' if cuts[i][5:] == '02' else 'Aug'} {cuts[i][2:4]}" for i in ticks])
a.set_ylabel("Empirical-null HC")
a.set_title("a   Rolling cutoff, 7 months each side", loc="left", fontweight="bold")
leg = a.legend(loc="upper left", bbox_to_anchor=(0.0, 0.9), fontsize=6.0, handlelength=1.2, labelspacing=0.3,
               frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, borderpad=0.3)
leg.set_zorder(5)
style(a)

# (b) size-matched event vs largest adjacent placebo (dumbbell) -----------------------------
def headline(key):
    return roll["variants"][key]["headline_windows_at_smallest_placebo_n"]["empirical_null_hc"]


def placebo_max(res):
    return max(p["empirical_null_hc"] for p in res["period_b_adjacent_placebos"])


rows = [
    ("All features", headline("full"), placebo_max(det["full"]), PURPLE),
    ("No style/AI words", headline("drop_style_and_five_ai_words"), placebo_max(det["drop_style_and_five_ai_words"]), AQUA),
    ("No em-dash posts", headline("drop_em_dash_posts"), placebo_max(det["drop_em_dash_posts"]), ORANGE),
    ("Restricted*", comp["restricted_detector"]["event_at_smallest_placebo_n"]["empirical_null_hc"],
     placebo_max(comp["restricted_detector"]), PINK),
]
yy = np.arange(len(rows))[::-1]
for yi, (lab, ev, pl, col) in zip(yy, rows):
    b.plot([pl, ev], [yi, yi], color="#d9d9d9", lw=2.2, solid_capstyle="round", zorder=1)
    b.scatter([pl], [yi], s=34, color="white", edgecolor=GREY, linewidth=1.4, zorder=2)
    b.scatter([ev], [yi], s=42, color=col, edgecolor="white", linewidth=0.9, zorder=3)
    b.text(max(ev, pl) + 1.2, yi, f"{ev:.1f}", va="center", fontsize=6.5, color=INK)
    b.text(0.4, yi + 0.18, lab, va="bottom", fontsize=6.3, color=INK2)
b.set_yticks([])
b.spines["left"].set_visible(False)
b.set_xlim(0, 32)
b.set_ylim(-0.5, len(rows) - 0.2)
b.set_xlabel("Empirical-null HC at equal n")
b.scatter([], [], s=34, color="white", edgecolor=GREY, linewidth=1.4, label="largest placebo")
b.scatter([], [], s=42, color=INK2, edgecolor="white", label="Nov 2024 split")
b.legend(loc="lower right", fontsize=6.2, handletextpad=0.2, borderaxespad=0.1)
b.set_title("b   Size-matched split", loc="left", fontweight="bold")
style(b, "x")

# (c) excess vocabulary in posts WITHOUT an em dash -----------------------------------------
m = monthly.copy()
m["date"] = pd.to_datetime(m.month)
pre = m.month <= "2024-10"
for col in ["linked_words_share", "random_words_share", "em_dash_share"]:
    d = 100 * (m[col] - m.loc[pre, col].mean())
    m[col + "_s"] = d.rolling(3, center=True, min_periods=2).mean()
c.axhline(0, color="#bdbdbd", lw=0.6)
c.axvline(pd.Timestamp("2024-11-01"), color=INK, ls=(0, (3, 2)), lw=0.8)
c.plot(m.date, m.em_dash_share_s, color=ORANGE, lw=1.6, label="em dash (all posts)")
c.plot(m.date, m.linked_words_share_s, color=PURPLE, lw=1.6, label="em-dash-linked words,\nposts without em dash")
c.plot(m.date, m.random_words_share_s, color=GREY, lw=1.3, ls=(0, (1, 1.4)), label="matched random words")
c.set_ylabel("Change vs. pre-cutoff mean (pp)")
c.set_ylim(-2.5, 10.5)
c.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1]))
c.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
c.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=6.0, handlelength=1.4, labelspacing=0.3,
         frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, borderpad=0.3).set_zorder(5)
c.set_title("c   Beyond the em dash", loc="left", fontweight="bold")
style(c)
for ax in (a, c):
    plt.setp(ax.get_xticklabels(), rotation=0, fontsize=6.3)

fig.subplots_adjust(left=0.06, right=0.995, bottom=0.17, top=0.9)
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_ai_section5.{ext}"), dpi=300, facecolor="white")
print("wrote", os.path.join(OUT, "fig_ai_section5.pdf"))
