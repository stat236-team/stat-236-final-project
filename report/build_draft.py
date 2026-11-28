"""Assemble the report sections into one draft and check the page budget.

    python report/build_draft.py

Writes report/full_draft.md. For each section file it takes the body only: the text between the
first two '---' lines (sections written in full), or the text under '## Draft' (sections that
still use the skeleton with a checklist). Prints words, estimated pages and budget per section,
and flags sections that are still empty. Estimate: about 500 words per page at 12 pt single
spacing, plus 0.35 page per figure callout ('> **Figure').
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
WORDS_PER_PAGE, FIG_PAGES, LIMIT = 500, 0.35, 8.0
ORDER = [  # file, budget in pages (None = not counted toward the 8 pages)
    ("00_abstract.md", 0.2), ("01_introduction.md", 0.9), ("02_act1_data.md", 1.2), ("03_act2_structure.md", 1.7),
    ("04_act3_change.md", 3.0), ("05_methods_lessons.md", 0.4), ("06_discussion.md", 0.6),
    ("A_appendix.md", None), ("A_act3_tables.md", None),
]


def body(text):
    if "\n## Draft" in text:
        part = text.split("\n## Draft", 1)[1]
        part = part.split("\n", 1)[1] if "\n" in part else ""
    else:
        chunks = re.split(r"\n---\n", text)
        part = chunks[1] if len(chunks) >= 3 else (chunks[1] if len(chunks) == 2 else text)
    part = part.strip()
    return "" if part in ("", "_(write here)_") else part


def main():
    out, rows, main_pages = [], [], 0.0
    for fn, budget in ORDER:
        path = os.path.join(HERE, fn)
        if not os.path.exists(path):
            rows.append((fn, 0, 0, budget, "missing file"))
            continue
        text = open(path).read()
        title = text.splitlines()[0].lstrip("# ").strip()
        b = body(text) if fn != "A_act3_tables.md" else text.split("\n", 1)[1].strip()
        words = len(re.sub(r"[#>*|`$\\-]", " ", b).split())
        figs = b.count("> **Figure")
        pages = words / WORDS_PER_PAGE + figs * FIG_PAGES
        status = "EMPTY" if not b else ("over budget" if budget and pages > budget * 1.1 else "ok")
        rows.append((fn, words, pages, budget, status))
        if budget:
            main_pages += pages
        out.append(f"# {title}\n\n{b if b else '*[not written yet]*'}\n")
    with open(os.path.join(HERE, "full_draft.md"), "w") as f:
        f.write("\n\n".join(out))
    print(f"{'section':26s} {'words':>6s} {'pages':>6s} {'budget':>7s}  status")
    for fn, w, p, bud, st in rows:
        print(f"{fn:26s} {w:6d} {p:6.2f} {('%.1f' % bud) if bud else '  -':>7s}  {st}")
    print(f"\nmain text: about {main_pages:.1f} of {LIMIT:.0f} pages (sections written so far)")
    print("wrote", os.path.join(HERE, "full_draft.md"))


if __name__ == "__main__":
    main()
