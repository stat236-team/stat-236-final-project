# Report drafts

One file per section. Each file lists its owner, page budget, reviewer, due date, what it must include, and which results files to use. Assignments and the timeline are in [`../DIRECTION.md`](../DIRECTION.md). **Main text: about 8 pages. Full draft: Wed Dec 2. Submit: Sun Dec 6.**

| File | Section | Owner | Pages | Status |
|---|---|---|---|---|
| [`00_abstract.md`](00_abstract.md) | Abstract | Keyu | 0.2 | ⬜ Write last |
| [`01_introduction.md`](01_introduction.md) | 1. Introduction | Sumin | 0.8 | 🟢 Draft at length (364 words) |
| [`02_act1_data.md`](02_act1_data.md) | 2. Act 1: Data and traps | Mert | 1.2 | ⬜ To write |
| [`03_act2_structure.md`](03_act2_structure.md) | 3. Act 2: Structure | Ingrid | 2.0 | ⬜ To write |
| [`04_act3_change.md`](04_act3_change.md) | 4. Act 3: Change | Sumin (4.1–4.5), Ingrid (4.6) | 2.5 (proposed 3.0) | 🟢 §4.1–4.5 drafted (incl. AI finding, 2×2 Fig. 4.1); §4.6 to write |
| [`A_act3_tables.md`](A_act3_tables.md) | Appendix A3: Act 3 tables (generated) | Sumin | — | 🟢 Generated from `results/act3/` |
| [`05_methods_lessons.md`](05_methods_lessons.md) | 5. Methods lessons | Mert | 0.5 | ⬜ To write |
| [`06_discussion.md`](06_discussion.md) | 6. Discussion and limitations | Keyu | 0.8 | ⬜ To write |
| [`A_appendix.md`](A_appendix.md) | Appendix | Mert | — | ⬜ To write |

**Tools:** `python report/build_draft.py` assembles all sections into `report/full_draft.md` (not committed) and checks page budgets. `REVIEW_CHECKLIST.md` is for the Dec 3 cross-review.

**Rules**
- Every number must come from a committed results file. Name the file while drafting.
- Use one main figure per act, with at most 5 figures in the main text.
- Explain implementation choices (K, windows, thresholds, defaults), not code.
- Aggregates only: no post quotes, usernames or post IDs.

## References (add as you cite)
- Das, A., et al. (2025). Dream content discovery from social media using natural language processing. *EPJ Data Science* 14, 40.
- Donoho, D. and Jin, J. (2004). Higher criticism for detecting sparse heterogeneous mixtures. *Annals of Statistics* 32(3).
- Efron, B. (2004). Large-scale simultaneous hypothesis testing: the choice of a null hypothesis. *JASA* 99(465).
- Jin, J. (2015). Fast community detection by SCORE. *Annals of Statistics* 43(1).
- Jin, J., Ke, Z. T. and Luo, S. (2024). Mixed membership estimation for social networks (Mixed-SCORE). *Journal of Econometrics* 239(2).
- Ke, Z. T. and Wang, M. (2024). Using SVD for topic modeling. *JASA* 119(545).
- Arctic Shift Reddit archive: https://github.com/ArthurHeitmann/arctic_shift
