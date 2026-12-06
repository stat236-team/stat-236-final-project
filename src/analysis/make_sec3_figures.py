"""Section 3 figures (K = 5, two-layer design). Reads aggregates from results/act2 and, for the network map
only, embeddings and bin labels under data/ (no post text). Writes PDF + PNG to results/act2/figures/.

    .venv/bin/python src/analysis/make_sec3_figures.py [k|map|treeB|treeA|flowB|flowA|flowcol|all]
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results", "act2")
FIG = os.path.join(ROOT, "results", "act2", "figures")
os.makedirs(FIG, exist_ok=True)

# Categorical palette (validated, fixed order). Colour follows the theme across both trees:
# blue = adventure / places, orange = lucid & everyday / media, aqua = nightmares / sleep,
# yellow = romance, magenta = teeth / teeth & animals. Mixed is neutral grey.
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
GREY, INK, INK2, GRID = "#b9b9b9", "#191919", "#666666", "#e4e4e4"
COL_B = {"Adventure & sci-fi stories": BLUE, "Lucid dreams & everyday places": ORANGE,
         "Nightmares & sleep paralysis": AQUA, "Romance": YELLOW, "Teeth": MAGENTA}
COL_A = {"Places, travel & chases": BLUE, "Music, games & media": ORANGE, "Sleep problems": AQUA,
         "Romance & relationships": YELLOW, "Teeth & animals": MAGENTA}

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "pdf.fonttype": 42})


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def fig_k():
    s = json.load(open(os.path.join(RES, "stage3_score.json")))
    ev = np.array(s["eigenvalues"][:20])
    st = s["stability"]
    K, mu, se = np.array(st["K"]), np.array(st["mean"]), np.array(st["se"])
    fig, ax = plt.subplots(2, 1, figsize=(3.4, 3.7), gridspec_kw=dict(hspace=0.55))
    a = ax[0]
    x = np.arange(1, len(ev) + 1)
    a.plot(x, ev, color=BLUE, lw=1.5, zorder=2)
    a.scatter(x, ev, s=14, color=[BLUE if i < 5 else "white" for i in range(len(ev))], edgecolor=BLUE,
              lw=1, zorder=3)
    a.axvspan(5.5, 20.5, color=GRID, alpha=0.5, lw=0, zorder=0)
    a.text(13, ev[0] - 1.5, "flat after the 5th value", ha="center", color=INK2, fontsize=7)
    a.annotate("largest single drop\n(after the 4th)", xy=(4.5, (ev[3] + ev[4]) / 2), xytext=(8.2, 59),
               fontsize=7, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    a.set(xlabel="eigenvalue position", ylabel="eigenvalue", xticks=[1, 5, 10, 15, 20], xlim=(0.3, 20.7))
    a.set_title("(a) Eigenvalues of the post network", loc="left", fontsize=8, color=INK)
    a = ax[1]
    a.errorbar(K, mu, yerr=2 * se, fmt="none", ecolor=INK2, elinewidth=0.7, capsize=0, zorder=1)
    a.scatter(K, mu, s=14, color="white", edgecolor=BLUE, lw=1, zorder=2)
    for k_, lab, dx in ((4, "K = 4: 0.86", 0.5), (5, "K = 5: 0.66", 0.5)):
        i = list(K).index(k_)
        a.scatter([k_], [mu[i]], s=22, color=BLUE, zorder=3)
        if k_ == 4:
            a.text(k_ + dx, mu[i], lab, fontsize=7, color=INK, va="center", ha="left")
        else:
            a.text(k_, mu[i] - 2 * se[i] - 0.012, lab, fontsize=7, color=INK, va="top", ha="center")
    a.set(xlabel="number of communities K", ylabel="reproducibility (ARI)", xticks=[4, 8, 12, 16, 20],
          ylim=(0.5, 0.95))
    a.set_title("(b) Split-sample reproducibility ($\\pm$2 SE)", loc="left", fontsize=8, color=INK)
    for a in ax:
        a.grid(axis="y", color=GRID, lw=0.5)
        a.set_axisbelow(True)
    save(fig, "sec3_fig1_choosing_k")


def fig_map(n_per=420, n_mixed=420, k=8, seed=236):
    """Network map: a stratified sample of posts, linked to their k nearest sampled neighbours (cosine),
    drawn with a force-directed layout. Small types are oversampled, so area does not show size."""
    import networkx as nx
    keep = np.load(os.path.join(ROOT, "data", "act2", "l1_keep.npy"))
    z = np.load(os.path.join(ROOT, "data", "act2", "partB_assign_K5.npz"))
    tree = json.load(open(os.path.join(RES, "stage9_partB_tree_K5.json")))
    names = {g["group"]: g["name"] for g in tree["groups"]}
    bins = z["bin"]
    rng = np.random.default_rng(seed)
    idx = []
    for t in sorted(names):
        pool = np.where(bins == t)[0]
        idx.append(rng.choice(pool, min(n_per, len(pool)), replace=False))
    idx.append(rng.choice(np.where(bins < 0)[0], n_mixed, replace=False))
    idx = np.concatenate(idx)
    rows = np.where(keep)[0][idx]                                  # corpus rows of the sampled posts
    E = np.load(os.path.join(ROOT, "data", "act2_full", "emb.npy"), mmap_mode="r")
    X = np.asarray(E[np.sort(rows)], np.float32)
    order = np.argsort(rows)
    idx = idx[order]
    S = X @ X.T
    np.fill_diagonal(S, -np.inf)
    nb = np.argsort(-S, axis=1)[:, :k]
    G = nx.Graph()
    G.add_nodes_from(range(len(idx)))
    G.add_edges_from((i, int(j)) for i in range(len(idx)) for j in nb[i])
    pos = nx.spring_layout(G, k=0.6 / np.sqrt(len(idx)), iterations=200, seed=seed)
    P = np.array([pos[i] for i in range(len(idx))])
    b = bins[idx]
    fig, ax = plt.subplots(figsize=(3.4, 2.75))                     # between the square original and the squashed version
    segs = np.array([[P[u], P[v]] for u, v in G.edges()])
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(segs, colors=GRID, linewidths=0.25, zorder=1))
    m = b < 0
    ax.scatter(P[m, 0], P[m, 1], s=4, color=GREY, lw=0, zorder=2, label="Mixed")
    for t in sorted(names):
        mm = b == t
        ax.scatter(P[mm, 0], P[mm, 1], s=5, color=COL_B[names[t]], lw=0.25, edgecolor="white", zorder=3,
                   label=names[t])
    ax.margins(0.01)
    ax.axis("off")
    h, l = ax.get_legend_handles_labels()
    order_l = [l.index(n) for n in list(COL_B) + ["Mixed"]]
    ax.legend([h[i] for i in order_l], [l[i] for i in order_l], loc="upper center", bbox_to_anchor=(0.5, 0.02),
              ncol=2, frameon=False, fontsize=6.5, markerscale=2.2, handletextpad=0.3, columnspacing=1.0,
              labelspacing=0.3)
    save(fig, "sec3_fig2_network_map")


def fig_tree(tree_file, colours, name, title_top, short):
    """Left-to-right tree: each layer-1 group (bar = share of posts) linked to its layer-2 subthemes
    (bar = share of the group's topic weight). Mixed posts are shown last, in grey."""
    t = json.load(open(os.path.join(RES, tree_file)))
    n, mixed = t["n_posts"], t["mixed_posts"]
    groups = sorted(t["groups"], key=lambda g: -g["posts"])
    rows = []                                                      # (group, subtheme or None)
    for g in groups:
        for s_ in (sorted(g.get("subtopics") or [], key=lambda s: -s["weight"]) or [None]):
            rows.append((g, s_))
    rows.append((None, None))                                      # mixed
    gap_g = 0.45                                                   # extra space between groups
    ys, y = [], 0.0
    prev = None
    for g, s_ in rows:
        if prev is not None and g is not prev:
            y += gap_g
        ys.append(y)
        y += 1.0
        prev = g
    H = y - 1.0
    fig, ax = plt.subplots(figsize=(7.0, 0.24 * (H + 2)))
    ax.set_xlim(0, 10)
    ax.set_ylim(H + 0.9, -1.1)
    ax.axis("off")
    x_glab, x_gbar, gbar_max = 0.0, 2.8, 1.6                      # group label and post-share bar
    x_slab, x_sbar, sbar_max = 5.0, 8.15, 1.5                      # subtheme label and weight bar
    ax.text(x_glab, -0.9, "Layer 1: group (share of all posts)", fontsize=7, color=INK2, va="center")
    ax.text(x_slab, -0.9, "Layer 2: subtheme (share of the group)", fontsize=7, color=INK2, va="center")
    k = 0
    for g in groups + [None]:
        mine = [ys[i_] for i_, (gg, _) in enumerate(rows) if gg is g]
        yc = float(np.mean(mine))
        if g is None:
            c, label, share = GREY, "Mixed", mixed / n
        else:
            c, label, share = colours[g["name"]], short.get(g["name"], g["name"]), g["share_of_posts"]
        ax.text(x_glab, yc, label, fontsize=7.5, color=INK, va="center")
        ax.add_patch(Rectangle((x_gbar, yc - 0.32), gbar_max * share / 0.4, 0.64, color=c, lw=0))
        ax.text(x_gbar + gbar_max * share / 0.4 + 0.06, yc, f"{share:.0%}", fontsize=7, color=INK, va="center")
        x0 = x_gbar + gbar_max + 0.35
        for yy in mine:                                            # connectors
            ax.plot([x0, x0 + 0.25, x0 + 0.25, x_slab - 0.12], [yc, yc, yy, yy], color=GRID, lw=0.8,
                    solid_joinstyle="miter")
        subs = sorted(g.get("subtopics") or [], key=lambda s: -s["weight"]) if g is not None else []
        if not subs:
            note = "set aside" if g is None else "not split"
            ax.text(x_slab, mine[0], note, fontsize=7, color=INK2, va="center", style="italic")
        for s_, yy in zip(subs, mine):
            ax.text(x_slab, yy, s_["name"], fontsize=7, color=INK, va="center")
            ax.add_patch(Rectangle((x_sbar, yy - 0.32), sbar_max * s_["weight"], 0.64, color=c, lw=0))
            ax.text(x_sbar + sbar_max * s_["weight"] + 0.06, yy, f"{s_['weight']:.0%}", fontsize=7, color=INK,
                    va="center")
    save(fig, name)


def _tint(hex_, a):
    """Mix a colour with white (a = share of the colour)."""
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(int(255 - a * (255 - v)) for v in (r, g, b))


def _ribbon(ax, x0, y0a, y0b, x1, y1a, y1b, color, alpha):
    """Filled S-shaped band from [y0a, y0b] at x0 to [y1a, y1b] at x1."""
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    xm = (x0 + x1) / 2
    verts = [(x0, y0a), (xm, y0a), (xm, y1a), (x1, y1a), (x1, y1b), (xm, y1b), (xm, y0b), (x0, y0b), (x0, y0a)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4,
             Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=color, edgecolor="none", alpha=alpha))


def fig_flow(tree_file, colours, name, mixed_label="Mixed"):
    """Two-layer flow (Sankey-style): layer-1 groups on the left, sized by posts; each flows into its
    layer-2 subthemes on the right (subtheme size = group posts x subtheme weight)."""
    t = json.load(open(os.path.join(RES, tree_file)))
    n, mixed = t["n_posts"], t["mixed_posts"]
    groups = sorted(t["groups"], key=lambda g: -g["posts"])
    nodes = []                                                     # (label, share, colour, subs)
    for g in groups:
        subs = sorted(g.get("subtopics") or [], key=lambda s: -s["weight"])
        nodes.append((g["name"], g["posts"] / n, colours[g["name"]],
                      [(s["name"], s["weight"]) for s in subs] or [("not split", 1.0)]))
    nodes.append((mixed_label, mixed / n, GREY, [("set aside", 1.0)]))
    n_right = sum(len(x[3]) for x in nodes)
    gapL, gapR, minh = 0.022, 0.012, 0.012                         # vertical gaps, min visible height
    hL = [max(s, minh) for _, s, _, _ in nodes]
    scale = (1 - gapL * (len(nodes) - 1)) / sum(hL)
    fig, ax = plt.subplots(figsize=(7.0, 3.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(1.02, -0.06)
    ax.axis("off")
    xL0, xL1, xR0, xR1 = 2.75, 2.95, 6.0, 6.2
    ax.text(xL1, -0.035, "Layer 1: groups (share of all posts)", ha="right", fontsize=7, color=INK2)
    ax.text(xR0, -0.035, "Layer 2: subthemes (share of the group)", ha="left", fontsize=7, color=INK2)
    # right-side heights: each subtheme's share of all posts, rescaled to fill the column
    rights = [(i, sname, w * hL[i]) for i, (_, _, _, subs) in enumerate(nodes) for sname, w in subs]
    rscale = (1 - gapR * (n_right - 1) - 0.035 * (len(nodes) - 1)) / sum(max(h, minh) for _, _, h in rights)
    yL, yR = 0.0, 0.0
    for i, (label, share, c, subs) in enumerate(nodes):
        h = hL[i] * scale
        ax.add_patch(Rectangle((xL0, yL), xL1 - xL0, h, color=c, lw=0))
        if h > 0.05:
            ax.text(xL0 - 0.1, yL + h / 2 - 0.016, label, ha="right", va="center", fontsize=7.5, color=INK,
                    fontweight="bold")
            ax.text(xL0 - 0.1, yL + h / 2 + 0.024, f"{share:.0%} of posts", ha="right", va="center",
                    fontsize=6.5, color=INK2)
        else:
            ax.text(xL0 - 0.1, yL + h / 2, f"{share:.0%} of posts", ha="right", va="center", fontsize=6.5,
                    color=INK2)
            ax.text(xL0 - 0.95, yL + h / 2, label, ha="right", va="center", fontsize=7.5, color=INK,
                    fontweight="bold")
        ya = yL
        for j, (sname, w) in enumerate(subs):
            hr = max(w * hL[i], minh) * rscale
            hs = h * w                                             # slice of the left node
            fc = c if c == GREY else _tint(c, [1.0, 0.7, 0.45][j % 3])
            _ribbon(ax, xL1, ya, ya + hs, xR0, yR, yR + hr, fc, 0.45 if c != GREY else 0.35)
            ax.add_patch(Rectangle((xR0, yR), xR1 - xR0, hr, color=fc, lw=0))
            tail = "" if sname in ("not split", "set aside") else f"  {w:.0%}"
            style = "italic" if not tail else "normal"
            ax.text(xR1 + 0.1, yR + hr / 2, sname, ha="left", va="center", fontsize=7, color=INK if tail else INK2,
                    style=style)
            if tail:
                ax.text(9.95, yR + hr / 2, f"{w:.0%}", ha="right", va="center", fontsize=7, color=INK2)
            ya += hs
            yR += hr + gapR
        yR += 0.035 - gapR
        yL += h + gapL
    save(fig, name)


def fig_flow_col(tree_file, colours, name, mixed_label="Mixed", W=3.4, H=3.1):
    """Single-column version of fig_flow: same encoding, labels wrapped, subtheme share inline."""
    import textwrap
    t = json.load(open(os.path.join(RES, tree_file)))
    n, mixed = t["n_posts"], t["mixed_posts"]
    groups = sorted(t["groups"], key=lambda g: -g["posts"])
    nodes = []
    for g in groups:
        subs = sorted(g.get("subtopics") or [], key=lambda s: -s["weight"])
        nodes.append((g["name"], g["posts"] / n, colours[g["name"]],
                      [(s["name"], s["weight"]) for s in subs] or [("not split", 1.0)]))
    nodes.append((mixed_label, mixed / n, GREY, [("set aside", 1.0)]))
    n_right = sum(len(x[3]) for x in nodes)
    gapL, gapR, gapG, minh = 0.025, 0.012, 0.03, 0.022
    hL = [max(s, minh) for _, s, _, _ in nodes]
    scale = (1 - gapL * (len(nodes) - 1)) / sum(hL)
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, 10)
    ax.set_ylim(1.01, -0.07)
    ax.axis("off")
    xL0, xL1, xR0, xR1 = 3.25, 3.5, 5.3, 5.55
    ax.text(xL1, -0.04, "Groups (% of posts)", ha="right", fontsize=6.5, color=INK2)
    ax.text(xR0, -0.04, "Subthemes (% of group)", ha="left", fontsize=6.5, color=INK2)
    rights = [(i, w * hL[i]) for i, (_, _, _, subs) in enumerate(nodes) for _, w in subs]
    rscale = (1 - gapR * (n_right - 1) - gapG * (len(nodes) - 1)) / sum(max(h, minh) for _, h in rights)
    yL = yR = 0.0
    for i, (label, share, c, subs) in enumerate(nodes):
        h = hL[i] * scale
        ax.add_patch(Rectangle((xL0, yL), xL1 - xL0, h, color=c, lw=0))
        if h > 0.09:  # wrapped name, share on the line below
            lines = textwrap.wrap(label, 16, break_on_hyphens=False)
            ax.text(xL0 - 0.12, yL + h / 2 - 0.014, "\n".join(lines), ha="right", va="center", fontsize=6.5,
                    color=INK, fontweight="bold", linespacing=1.05)
            ax.text(xL0 - 0.12, yL + h / 2 + 0.024 * len(lines) - 0.002, f"{share:.0%}", ha="right",
                    va="center", fontsize=6, color=INK2)
        else:  # one line: name, then share next to the bar
            ax.text(xL0 - 0.12, yL + h / 2, f"{share:.0%}", ha="right", va="center", fontsize=6, color=INK2)
            ax.text(xL0 - 0.62, yL + h / 2, label, ha="right", va="center", fontsize=6.5, color=INK,
                    fontweight="bold")
        ya = yL
        for j, (sname, w) in enumerate(subs):
            hr = max(w * hL[i], minh) * rscale
            hs = h * w
            fc = c if c == GREY else _tint(c, [1.0, 0.7, 0.45][j % 3])
            _ribbon(ax, xL1, ya, ya + hs, xR0, yR, yR + hr, fc, 0.45 if c != GREY else 0.35)
            ax.add_patch(Rectangle((xR0, yR), xR1 - xR0, hr, color=fc, lw=0))
            plain = sname in ("not split", "set aside")
            ax.text(xR1 + 0.1, yR + hr / 2, sname if plain else f"{sname}  {w:.0%}", ha="left", va="center",
                    fontsize=6, color=INK2 if plain else INK, style="italic" if plain else "normal")
            ya += hs
            yR += hr + gapR
        yR += gapG - gapR
        yL += h + gapL
    save(fig, name)


SHORT_B = {"Adventure & sci-fi stories": "Adventure & sci-fi stories",
           "Lucid dreams & everyday places": "Lucid dreams & everyday places",
           "Nightmares & sleep paralysis": "Nightmares & sleep paralysis"}

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("k", "all"):
        fig_k()
    if what in ("map", "all"):
        fig_map()
    if what in ("treeB", "all"):
        fig_tree("stage9_partB_tree_K5.json", COL_B, "sec3_fig3_tree_network", "", SHORT_B)
    if what in ("flowB", "all"):
        fig_flow("stage9_partB_tree_K5.json", COL_B, "sec3_fig3_flow_network_wide")
    if what in ("flowA", "all"):
        fig_flow("stage9_partA_tree_K5.json", COL_A, "sec3_fig4_flow_words_wide")
    if what in ("flowcol", "all"):
        fig_flow_col("stage9_partB_tree_K5.json", COL_B, "sec3_fig3_flow_network")
        fig_flow_col("stage9_partA_tree_K5.json", COL_A, "sec3_fig4_flow_words")
    if what in ("treeA", "all"):
        fig_tree("stage9_partA_tree_K5.json", COL_A, "sec3_fig4_tree_words", "", {})
