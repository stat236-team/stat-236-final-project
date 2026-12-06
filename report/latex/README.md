# Keyu's LaTeX sections (mirror of the Overleaf project)

Snapshot of the sections Keyu owns in the team Overleaf project, kept here so the paper text
can be reviewed alongside the code that produces every number in it. Overleaf is the source
of truth for the full paper.

- `05_ai_platform.tex`: the AI and platform section (§6, `\label{sec:ai}`), with its takeaway box
  and Figure `fig:ai` (`results/ai/fig_ai_section5.pdf`, uploaded to the Overleaf root).
- `B_tables_keyu.tex`: appendix Tables B.7 (`tab:ai-markers`), B.8 (`tab:ai-eerie`) and B.9
  (`tab:ai-calib`, from `results/ai/ai_calibration.json`).
- `00_abstract.tex`, `01_introduction.tex`: Abstract and §1, drafted by Keyu on Dec 6 (owners:
  all / Mert to approve). The introduction ends with three contributions, (i)--(iii).
- `06_discussion.tex`: Discussion and limitations (§7), drafted by Keyu on Dec 6 (all to approve).
- `01b_related.tex`: the related-work section (§2, no takeaway box); its BibTeX entries are in
  the Overleaf `references.bib`.

Layout (Dec 6): one column, 12pt, letter paper with 0.75in margins (`main.tex`, `macros.tex`), per
the course guidance of about 8 pages for the main body. In final mode the main body ends about
8.7 pages in; details cut from §3–§5 to reach that length are in Appendix C
(`\label{app:details}`, appended to the Overleaf `B_tables.tex`).

Takeaway boxes use this preamble (in Overleaf `macros.tex`):

```latex
\usepackage[most]{tcolorbox}
\newcounter{takeaway}
\newtcolorbox{takeawaybox}{enhanced, colback=black!5, colframe=black, coltitle=white,
  fonttitle=\footnotesize\bfseries, title={Takeaway~\thetakeaway}, boxrule=0.5pt, arc=2pt,
  left=4pt, right=4pt, top=2pt, bottom=3pt, toptitle=1pt, bottomtitle=1pt,
  fontupper=\small, before skip=6pt, after skip=8pt}
\newcommand{\takeaway}[1]{\refstepcounter{takeaway}\begin{takeawaybox}#1\end{takeawaybox}}
```

Every number in these files comes from a committed file named in the adjacent `\src{}` note.
The `\src{}` tags are kept in the source but no longer print; the repository link
(`\repourl`, defined in `macros.tex` with `\siteurl`) appears in §1 and Appendix A instead.

Reviewer notes to teammates use this macro (Overleaf `macros.tex`); they print in red only
while `\drafttrue` is set in `main.tex`:

```latex
\definecolor{reviewcolor}{HTML}{D00000}
\ifdraft
  \newcommand{\review}[1]{{\color{reviewcolor}\small\textbf{[Review:}~#1\textbf{]}}}
\else
  \newcommand{\review}[1]{}
\fi
```

The full referee report and the TODO list by owner are in `report/review_critique.md`.
