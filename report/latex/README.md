# Keyu's LaTeX sections (mirror of the Overleaf project)

Snapshot of the sections Keyu owns in the team Overleaf project, kept here so the paper text
can be reviewed alongside the code that produces every number in it. Overleaf is the source
of truth for the full paper.

- `05_ai_platform.tex`: the AI and platform section (`\label{sec:ai}`), with its takeaway box
  and Figure `fig:ai` (`results/ai/fig_ai_section5.pdf`, uploaded to the Overleaf root).
- `B_tables_keyu.tex`: appendix Tables B.7 (`tab:ai-markers`) and B.8 (`tab:ai-eerie`).
- `01b_related.tex`: the related-work section; its BibTeX entries are in the Overleaf
  `references.bib`.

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
