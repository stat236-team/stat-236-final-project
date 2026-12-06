"""Section 6 figure (aggregates only): calibrated rolling cutoff, matched headline split, excess vocabulary.

Reads results/ai/{ai_calibration,ai_excess_vocab}.json and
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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "ai")


def load(f):
    with open(os.path.join(OUT, f)) as fh:
        return json.load(fh)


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


fig = plt.figure(figsize=(7.2, 2.95))
gs = fig.add_gridspec(1, 3, width_ratios=[1.35, 1.0, 1.15], wspace=0.42)
a, b, c = (fig.add_subplot(gs[0, i]) for i in range(3))

# (a) rolling cutoff, relative to the pre-ChatGPT reference ------------------------------------
cal = load("ai_calibration.json")
R = cal["rolling"]
V = [("full", "All posts", PURPLE, "-"), ("no_em_dash_posts", "Posts without an em dash", ORANGE, "-"),
     ("restricted", "Restricted posts*", PINK, (0, (4, 1.5)))]
cuts = [r["cutoff"] for r in R["full"]["period_b"]]
x = np.arange(len(cuts))
tgt = cuts.index(cal["rolling"]["full"]["target"]["cutoff"])
late = [i for i, cc in enumerate(cuts) if cc >= "2025-11"]
a.axvspan(late[0] - 0.5, late[-1] + 0.5, color="#f4f3ef", lw=0, zorder=0)
a.text(np.mean(late), 0.985, "moderation\nchange", transform=a.get_xaxis_transform(),
       ha="center", va="top", fontsize=6, color=INK2)
a.axhspan(0, 1, color="#f0f0f0", lw=0, zorder=0)
a.axhline(1, color=GREY, lw=0.8, zorder=1)
a.text(0.2, 0.43, f"below 1 = ordinary drift (inside all\n{R['full']['reference']['hc_plus']['n']} pre-ChatGPT placebo pairs)", fontsize=6,
       color=INK2, va="bottom", zorder=4, bbox=dict(facecolor="#f0f0f0", edgecolor="none", pad=0.6))
for key, lab, col, ls in V:
    ref = R[key]["reference"]["hc_plus"]["max"]
    y = [r["hc_plus"] / ref for r in R[key]["period_b"]]
    a.plot(x, y, color=col, lw=1.6, ls=ls, solid_capstyle="round", zorder=3, label=lab)
a.axvline(tgt, color=INK, ls=(0, (3, 2)), lw=0.8, zorder=2)
a.text(tgt + 0.4, 0.62, "Nov 2024", transform=a.get_xaxis_transform(), ha="left", va="top", fontsize=6.5)
a.set_xlim(-0.6, len(cuts) - 0.4)
a.set_ylim(0.4, 1.66)
ticks = [i for i, cc in enumerate(cuts) if cc[5:] in ("02", "08")]
a.set_xticks(ticks, [f"{'Feb' if cuts[i][5:] == '02' else 'Aug'} {cuts[i][2:4]}" for i in ticks])
a.set_ylabel("Broad-shift score (HC+)\n/ largest pre-ChatGPT placebo")
a.set_xlabel("Break date tested (7 months before vs. 7 after)")
a.set_title("a   Broad shift at every possible break date", loc="left", fontweight="bold")
leg = a.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=6.0, handlelength=1.6, labelspacing=0.3,
               frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, borderpad=0.3)
leg.set_zorder(5)
style(a)

# (b) headline split vs 45 matched-length pre-ChatGPT placebos ----------------------------------
H = cal["headline_length"]
rows = [("full", "All posts", PURPLE), ("no_style_ai_words", "Without style features and AI words", AQUA),
        ("no_em_dash_posts", "Posts without an em dash", ORANGE), ("restricted", "Restricted posts*", PINK)]
yy = np.arange(len(rows))[::-1]
jit = np.random.default_rng(0)
for yi, (key, lab, col) in zip(yy, rows):
    ref = [r["hc_plus"] for r in H[key]["rows"]]
    b.scatter(ref, yi + jit.uniform(-0.17, 0.17, len(ref)), s=7, color="#c8c8c8", edgecolor="none", zorder=1)
    ev = H[key]["event"]["hc_plus"]
    b.scatter([ev], [yi], s=46, color=col, edgecolor="white", linewidth=0.9, zorder=3)
    b.text(ev + 0.35, yi, f"{ev:.1f}", va="center", fontsize=6.5, color=INK)
    b.text(2.05, yi + 0.24, lab, va="bottom", fontsize=6.3, color=INK2)
b.set_yticks([])
b.spines["left"].set_visible(False)
b.set_xlim(2, 10.5)
b.set_ylim(-0.5, len(rows) - 0.05)
b.set_xlabel("Broad-shift score (HC+), 6,000 posts per window")
b.text(10.45, len(rows) - 0.1, f"grey: {len(H['full']['rows'])} ordinary splits\nbefore ChatGPT, same\nwindow lengths", ha="right", va="top",
       fontsize=6, color=INK2)
b.set_title("b   Before vs. after Nov 2024", loc="left", fontweight="bold")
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
c.plot(m.date, m.em_dash_share_s, color=ORANGE, lw=1.6, label="posts with an em dash")
c.plot(m.date, m.linked_words_share_s, color=PURPLE, lw=1.6, label="posts without an em dash that\nuse AI-style words (held-out\nauthors)")
c.plot(m.date, m.random_words_share_s, color=GREY, lw=1.3, ls=(0, (1, 1.4)), label="same, random words of\nsimilar frequency")
c.set_ylabel("Change since before Nov 2024\n(percentage points of posts)")
c.set_ylim(-2.5, 12.5)
c.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1]))
c.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
c.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=6.0, handlelength=1.4, labelspacing=0.3,
         frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, borderpad=0.3).set_zorder(5)
c.set_title("c   AI-style words spread further", loc="left", fontweight="bold")
style(c)
for ax in (a, c):
    plt.setp(ax.get_xticklabels(), rotation=0, fontsize=6.3)

fig.subplots_adjust(left=0.075, right=0.995, bottom=0.2, top=0.91)
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_ai_section5.{ext}"), dpi=300, facecolor="white")
print("wrote", os.path.join(OUT, "fig_ai_section5.pdf"))
