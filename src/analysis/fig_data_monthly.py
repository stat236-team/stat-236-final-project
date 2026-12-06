"""Figure 1 (Section 3): monthly clean posts and the share of posts whose text was lost.

Aggregates only. Reads results/data_check_monthly.csv (written by src/data/check_data.py) and writes
results/data/fig_data_monthly.{pdf,png}. Labels are written for readers outside the field:
each axis says what is counted, and the two shaded periods say what each one is used for.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "data")
os.makedirs(OUT, exist_ok=True)

BLUE, INK, INK2, GRID, SHADE = "#2a6fdb", "#191919", "#5f5f5f", "#ebebeb", "#efeee9"
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "pdf.use14corefonts": True, "axes.unicode_minus": False, "font.size": 7.5,
    "axes.edgecolor": "#bdbdbd", "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "axes.labelcolor": INK2, "text.color": INK, "legend.frameon": False})

d = pd.read_csv(os.path.join(ROOT, "results", "data_check_monthly.csv"))
d["date"] = pd.to_datetime(d.month + "-01")
brk = pd.Timestamp("2023-07-01")
end = d.date.max() + pd.offsets.MonthEnd(0)

fig, (top, bot) = plt.subplots(2, 1, figsize=(3.45, 3.1), sharex=True,
                               gridspec_kw={"height_ratios": [1, 1], "hspace": 0.12})
for ax in (top, bot):
    ax.axvspan(brk, end, color=SHADE, lw=0, zorder=0)
    ax.axvline(brk, color=INK, ls=(0, (3, 2)), lw=0.7, zorder=1)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)

top.plot(d.date, d.clean_posts, color=BLUE, lw=1.3, zorder=3)
top.set_ylabel("Clean posts\nper month")
top.set_ylim(0, 7300)
top.set_yticks([0, 2000, 4000, 6000])
top.text(pd.Timestamp("2016-02-01"), 7150, "Period A: Jan 2016-Jun 2023\nused for dream content (Sec. 4-5)",
         fontsize=6.2, va="top", color=INK)
top.text(pd.Timestamp("2023-09-01"), 7150, "Period B:\nJul 2023-Sep 2026,\nwriting style\nonly (Sec. 6)",
         fontsize=5.8, va="top", color=INK)

bot.plot(d.date, 100 * d.removed_share, color=BLUE, lw=1.3, zorder=3)
bot.set_ylabel("% of posts whose text\nwas deleted or removed")
bot.set_ylim(0, 36)
bot.annotate("July 2023: archive starts saving\nposts before authors delete them", xy=(brk, 1.5),
             xytext=(pd.Timestamp("2023-04-01"), 3.2), ha="right", va="center", fontsize=5.8, color=INK2,
             arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.5, mutation_scale=5))
bot.annotate("moderation\nwave, 2026", xy=(pd.Timestamp("2026-06-15"), 11.2), xytext=(pd.Timestamp("2024-02-01"), 14),
             fontsize=5.8, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.5))
bot.xaxis.set_major_locator(mdates.YearLocator(2))
bot.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
bot.set_xlim(d.date.min(), end)

fig.subplots_adjust(left=0.2, right=0.98, top=0.98, bottom=0.08)
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig_data_monthly.{ext}"), dpi=300, facecolor="white")
print("wrote", os.path.join(OUT, "fig_data_monthly.pdf"))
