"""Website data for two new opening features (aggregates and word lists only).

1. "What are people dreaming about now?"  The latest three months (Jul-Sep 2026) and the
   latest month (Sep 2026) against the same months a year earlier: length-standardized z for
   each common word (the statistic of the COVID section), rising and falling words. Each word
   is also re-scored without em-dash posts; words whose rise mostly disappears are tagged
   "style" (they track AI-style writing, not dream content).

2. "Your birthday, every year."  For every calendar day and every year 2016-2026: the posts
   written within 3 days of that date, and the words most over-represented in them relative
   to the rest of that year (log-odds with an informative prior). Also the words that mark the
   date in every year pooled, and the share of nightmare-like posts that week.

Privacy: no post text, usernames or IDs are written. Only words used in at least 100 posts in
the corpus are scored, a listed word must appear in posts by at least MIN_AUTHORS different
authors in that window, and explicit words are never listed.

    python src/site_now_birthday.py                     # writes results/site/now.json, birthday.json
    python src/site_now_birthday.py --site ../stat236-team.github.io   # also writes the site's extras.js
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from course_methods_check import GENERIC, tokens  # noqa: E402
from explore import load_clean  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "results", "site")
SEED = 236
MIN_DF, MAX_DF = 100, 0.5
N_BINS = 10
HALF_WINDOW = 3          # days on each side of the birthday
MIN_POSTS_WITH_WORD = 10  # a listed word appears in at least this many posts around the date
MIN_AUTHORS = 10          # ... written by at least this many different authors
PRIOR_POSTS = 50         # strength of the corpus-share prior, in posts
Z_LIST, Z_STRONG = 2.5, 4.5
MAX_WORDS = 24
LAST_DAY = dt.date(2026, 9, 30)
NOW = {"label": "Jul-Sep 2026 vs Jul-Sep 2025", "now": ["2026-07", "2026-08", "2026-09"],
       "before": ["2025-07", "2025-08", "2025-09"]}
NOW_MONTH = {"label": "Sep 2026 vs Sep 2025", "now": ["2026-09"], "before": ["2025-09"]}
NIGHTMARE = r"\b(?:nightmares?|scary|scared|terrified|terrifying|horror|horrifying|creepy)\b"
EXPLICIT = {"sex", "sexual", "sexually", "sexy", "porn", "naked", "nude", "penis", "vagina", "dick", "cock",
            "pussy", "boobs", "breasts", "orgasm", "masturbating", "masturbate", "fuck", "fucking", "fucked",
            "shit", "rape", "raped", "raping", "cum", "horny", "kinky", "slut", "whore", "nsfw", "genitals",
            "erection", "boob", "tits", "nipples", "dildo", "bitch", "molested", "molest", "incest",
            "nigga", "nigger", "fag", "faggot", "retard", "retarded", "prostitute", "prostitutes", "hooker"}
# Never listed: link and markup residue, dates written in the post, and common non-English function words
# (the archive has more Spanish and Portuguese posts lately; their grammar words are not dream content).
JUNK = {"amp", "com", "www", "http", "https", "edit", "edited", "tldr", "request", "posted", "post", "posts",
        "reddit", "sub", "subreddit", "update", "thanks", "thank", "png", "jpg", "imgur", "gif"}
DATES = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
         "november", "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov",
         "dec", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "today",
         "yesterday", "tonight", "week", "weekend"}
FOREIGN = {"que", "por", "ser", "para", "sobre", "como", "todo", "toda", "dos", "recuerdo", "los", "las", "porque",
           "mais", "vez", "grande", "una", "uno", "ver", "hab", "este", "esta", "eso", "esa", "sonho", "sonhei",
           "muy", "lugar", "entre", "cosas", "cuando", "pero", "ado", "nunca", "mas", "bien", "uma", "tinha",
           "estava", "foi", "ele", "ela", "nao", "mim", "meu", "minha", "isso", "pra", "sue", "estaba", "hay",
           "solo", "tambien", "algo", "ella", "ese", "desde", "del", "con", "mucho", "casa", "estoy", "fue",
           "sus", "tengo", "tiene", "hace", "aqui", "eles", "elas", "num", "numa", "pela", "pelo", "nos", "sem",
           "tambem", "quando", "depois", "ainda", "sonhos", "sueno", "sueño", "mientras", "otra", "otro", "ent",
           "dijo", "puede", "despu", "aba", "ava", "ndo", "estar", "fazer", "muito", "tudo", "seu", "sua"}
# Kept in the data but flagged, so the opening screen does not headline religion or ethnicity.
SENSITIVE = {"islam", "islamic", "muslim", "muslims", "jewish", "jews", "jew", "hindu", "christian",
             "christians", "catholic", "arab", "arabs", "israel", "israeli", "palestine", "palestinian", "gaza"}
# Words that track AI-style writing in Period B (Section on writing; Tables B.8-B.9), plus any adverb in -ly.
STYLE = {"genuinely", "incredibly", "completely", "unsettling", "lingering", "deeply", "honestly", "symbolic",
         "psychological", "surreal", "simply", "naturally", "heavily", "afterward", "experienced", "appearing",
         "exactly", "exact", "necessarily", "actual", "eventually", "unbelievably", "supposedly", "roughly",
         "particularly", "essentially", "specific", "apparent", "extremely", "immediately", "unusually",
         "weirdest", "strangest", "bizarre", "especially", "fully", "clearly", "shifted", "moment", "feels",
         "intense", "vivid", "suddenly", "eerie", "uncanny", "liminal"}
NEVER = EXPLICIT | JUNK | DATES | FOREIGN


def is_style(w):
    return w in STYLE or (w.endswith("ly") and len(w) > 5)


def build():
    c = load_clean()
    rng = np.random.default_rng(SEED)
    c = c.assign(_r=rng.random(len(c)))
    keep = c.author.isna() | ~c.sort_values("_r").duplicated(["author", "month"]).reindex(c.index)
    c = c[keep].drop(columns="_r").reset_index(drop=True)
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, binary=True,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC), min_df=MIN_DF, max_df=MAX_DF)
    X = vec.fit_transform(c.low).tocsr().astype(np.float32)
    vocab = np.array(vec.get_feature_names_out())
    c["day"] = c.date.dt.tz_convert("UTC").dt.date
    c["bin"] = pd.qcut(c.n_words, N_BINS, labels=False, duplicates="drop")
    c["emdash"] = c.text.str.contains("—", regex=False)
    c["nightmare"] = c.low.str.contains(NIGHTMARE)
    return c, X, vocab


def length_z(X, c, now_mask, before_mask):
    """Length-standardized two-proportion z per word (same formula as the COVID section)."""
    nb = int(c["bin"].max()) + 1
    b = c["bin"].to_numpy()
    x1 = np.zeros((nb, X.shape[1])); x0 = np.zeros_like(x1)
    n1 = np.zeros(nb); n0 = np.zeros(nb)
    for k in range(nb):
        m1, m0 = now_mask & (b == k), before_mask & (b == k)
        x1[k], x0[k] = np.asarray(X[m1].sum(0)).ravel(), np.asarray(X[m0].sum(0)).ravel()
        n1[k], n0[k] = m1.sum(), m0.sum()
    w = (n1 + n0) / (n1 + n0).sum()
    r1, r0 = x1 / n1[:, None], x0 / n0[:, None]
    pb = (x1 + x0) / (n1 + n0)[:, None]
    diff = (w[:, None] * (r1 - r0)).sum(0)
    var = ((w ** 2 * (1 / n1 + 1 / n0))[:, None] * pb * (1 - pb)).sum(0)
    z = np.divide(diff, np.sqrt(var), out=np.zeros_like(diff), where=var > 0)
    return z, x1.sum(0) / n1.sum(), x0.sum(0) / n0.sum()


def now_block(c, X, vocab, spec):
    mon = c.month.to_numpy()
    m1, m0 = np.isin(mon, spec["now"]), np.isin(mon, spec["before"])
    z, s1, s0 = length_z(X, c, m1, m0)
    ne = ~c.emdash.to_numpy()
    z_ne, _, _ = length_z(X, c, m1 & ne, m0 & ne)
    authors = c.author.fillna("").to_numpy()

    def n_authors(j, mask):
        rows = X[:, j].nonzero()[0]
        rows = rows[mask[rows]]
        return len(set(authors[rows]))

    def pick(order, sign, want_style, k, zmin):
        out = []
        for j in order:
            w = vocab[j]
            if sign * z[j] < zmin:
                break
            if w in NEVER:
                continue
            style = bool(sign > 0 and (is_style(w) or z_ne[j] < 0.7 * z[j]))
            if style != want_style:
                continue
            if n_authors(j, m1 if sign > 0 else m0) < 20:
                continue
            out.append({"word": w, "z": round(float(z[j]), 1), "z_without_em_dash_posts": round(float(z_ne[j]), 1),
                        "pct_now": round(100 * float(s1[j]), 2), "pct_year_before": round(100 * float(s0[j]), 2),
                        "sensitive": w in SENSITIVE})
            if len(out) == k:
                break
        return out

    return {"label": spec["label"], "posts_now": int(m1.sum()), "posts_year_before": int(m0.sum()),
            "rising": pick(np.argsort(-z), 1, False, 18, 2.5), "rising_style": pick(np.argsort(-z), 1, True, 8, 3.0),
            "falling": pick(np.argsort(z), -1, False, 10, 2.5)}


def birthday(c, X, vocab):
    """Each calendar day, pooled over 2016-2026: the posts written within HALF_WINDOW days of that
    date in every year, against all other posts. Pooling the years gives about 1,500-9,000 posts
    per date, so the listed words are about the date itself (holidays, seasons, events), not one week."""
    days = c["day"].to_numpy()
    years = np.array([d.year for d in days])
    authors = c.author.fillna("").to_numpy()
    nightmare = c.nightmare.to_numpy()
    order = np.argsort(days, kind="stable")
    days_s = days[order]
    total = np.asarray(X.sum(0)).ravel()
    N = X.shape[0]
    a = PRIOR_POSTS * total / N

    def logit_var(k, n):
        p = (k + a) / (n + PRIOR_POSTS)
        return np.log(p / (1 - p)), 1 / (k + a) + 1 / (n - k + PRIOR_POSTS - a)

    cal = [dt.date(2016, 1, 1) + dt.timedelta(days=i) for i in range(366)]  # 2016 is a leap year
    word_ids, word_index, out = [], {}, []
    for d in cal:
        rows, by_year = [], []
        for y in range(2016, 2027):
            try:
                center = dt.date(y, d.month, d.day)
            except ValueError:                      # Feb 29 in a non-leap year
                center = dt.date(y, 2, 28)
            lo, hi = center - dt.timedelta(days=HALF_WINDOW), center + dt.timedelta(days=HALF_WINDOW)
            if hi > LAST_DAY or lo < dt.date(2016, 1, 1):
                by_year.append(0)
                continue
            i0, i1 = np.searchsorted(days_s, lo, "left"), np.searchsorted(days_s, hi, "right")
            rows.append(order[i0:i1])
            by_year.append(int(i1 - i0))
        r = np.concatenate(rows)
        n1 = len(r)
        Xa = X[r].tocsc()
        k1 = np.asarray(Xa.sum(0)).ravel()
        l1, v1 = logit_var(k1, n1)
        l0, v0 = logit_var(total - k1, N - n1)
        z = (l1 - l0) / np.sqrt(v1 + v0)
        words = []
        for j in np.argsort(-z)[:200]:
            if z[j] < Z_LIST or len(words) == MAX_WORDS:
                break
            w = vocab[j]
            if w in NEVER or w in SENSITIVE or k1[j] < MIN_POSTS_WITH_WORD:
                continue
            hit = r[Xa[:, j].nonzero()[0]]
            if len(set(authors[hit])) < MIN_AUTHORS:
                continue
            yrs, cnt = np.unique(years[hit], return_counts=True)
            if w not in word_index:
                word_index[w] = len(word_ids); word_ids.append(w)
            words.append([word_index[w], round(float(z[j]), 1), int((cnt >= 2).sum())])
        out.append({"posts": int(n1), "by_year": by_year, "years_covered": int(sum(b > 0 for b in by_year)),
                    "nightmare_pct": round(100 * float(nightmare[r].mean()), 1), "words": words})
    return {"days": [d.strftime("%m-%d") for d in cal], "years": list(range(2016, 2027)), "words": word_ids,
            "dates": out, "nightmare_pct_all": round(100 * float(nightmare.mean()), 1)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", help="website repository folder; writes extras.js there")
    args = ap.parse_args()
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    c, X, vocab = build()
    print(f"{len(c):,} posts (one per author per month), {len(vocab):,} words, {time.time() - t0:.0f}s")
    now = {"note": ("Length-standardized z for the share of posts using each word, latest months vs the same "
                    "months a year earlier (one post per author per month). 'style' = the rise falls by more "
                    "than 30% when posts with an em dash are dropped, or the word is a known AI-style word or an -ly "
                    "adverb; these are listed separately in rising_style. Explicit words, dates, link residue and "
                    "non-English function words are never listed; 'sensitive' marks religion or ethnicity words, "
                    "which the opening screen does not show."),
           "three_months": now_block(c, X, vocab, NOW), "last_month": now_block(c, X, vocab, NOW_MONTH)}
    with open(os.path.join(OUT, "now.json"), "w") as f:
        json.dump(now, f, indent=1)
    print(f"now.json, {time.time() - t0:.0f}s")
    b = birthday(c, X, vocab)
    b["note"] = (f"For each calendar day: all posts within {HALF_WINDOW} days of that date in every year 2016-2026, "
                 "pooled (one post per author per month), and up to 24 words most over-represented against all "
                 f"other posts (log-odds z with a {PRIOR_POSTS}-post corpus prior; listed if z >= {Z_LIST}, in >= "
                 f"{MIN_POSTS_WITH_WORD} posts by >= {MIN_AUTHORS} authors). words[k] = [word index, z, number of "
                 f"years in which the word appears in at least 2 posts around the date]. z >= {Z_STRONG} is a strong "
                 "signal; with about 11,000 words, z of 2.5-3.5 can appear by chance. by_year = posts per year "
                 "(0 outside Jan 2016-Sep 2026). Dates, link residue, non-English function words, explicit words and "
                 "religion or ethnicity words are never listed.")
    with open(os.path.join(OUT, "birthday.json"), "w") as f:
        json.dump(b, f, separators=(",", ":"))
    print(f"birthday.json, {time.time() - t0:.0f}s")
    if args.site:
        with open(os.path.join(args.site, "extras.js"), "w") as f:
            f.write("// Generated by src/site_now_birthday.py in the analysis repository. Aggregates and word lists only.\n")
            f.write("window.DREAM_EXTRAS = " + json.dumps({"now": now, "birthday": b}, separators=(",", ":")) + ";\n")
        print("wrote", os.path.join(args.site, "extras.js"))


if __name__ == "__main__":
    main()
