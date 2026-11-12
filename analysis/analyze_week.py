#!/usr/bin/env python3
"""Exploratory week-level analysis of public r/Dreams archive data.

The script never writes post text, usernames, or post IDs to processed outputs.
Raw archive files are used only to compute aggregate statistics.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

WEEKS = {
    "2021 comparison": RAW / "week_2021-02-24",
    "Preceding week": RAW / "week_2022-02-17",
    "Selected week": RAW / "week_2022-02-24",
    "Following week": RAW / "week_2022-03-03",
}

DREAM_FLAIRS = {"Short Dream", "Medium Dream", "Long Dream", "Nightmare", "Recurring Dream", "Lucid Dream"}
TOKEN_RE = re.compile(r"[a-z][a-z'-]{1,}")
URL_RE = re.compile(r"https?://\S+|www\.\S+")

# Explicit, auditable dictionaries for a first-pass event study. These are not
# intended to be a final psychological taxonomy.
THEMES = {
    "War and geopolitics": {
        "war", "wars", "soldier", "soldiers", "nuclear", "bomb", "bombs", "bombing",
        "missile", "missiles", "army", "military", "invasion", "invaded", "russia",
        "russian", "ukraine", "ukrainian", "putin", "ww3",
    },
    "Indoor and home settings": {
        "home", "house", "room", "inside", "indoors", "bedroom", "apartment", "door",
        "kitchen", "bathroom", "toilet", "shower",
    },
    "Body and health": {
        "body", "blood", "teeth", "tooth", "sick", "illness", "disease", "hospital",
        "doctor", "pain", "breath", "breathing", "fever", "chest",
    },
    "Threat and death": {
        "death", "dead", "die", "died", "dying", "kill", "killed", "murder", "attack",
        "attacked", "chase", "chased", "trapped", "escape", "apocalypse",
    },
    "School and work": {
        "school", "class", "teacher", "office", "work", "job", "college", "university",
    },
    "Outdoor and travel": {
        "outside", "outdoors", "beach", "forest", "park", "road", "train", "plane",
        "airport", "travel", "vacation",
    },
    "Family and relationships": {
        "family", "mother", "mom", "father", "dad", "friend", "friends", "boyfriend",
        "girlfriend", "husband", "wife", "partner",
    },
}

DOMAIN_STOP = {
    "dream", "dreams", "dreamed", "dreamt", "dreaming", "wake", "woke", "waking",
    "sleep", "asleep", "night", "remember", "remembered", "really", "like", "felt",
    "feel", "thing", "things", "time", "just", "know", "think", "dont", "didnt",
    "wasnt", "im", "ive", "id", "couldnt", "wouldnt", "people", "someone", "ve",
    "don", "didn", "doesn", "isn", "aren", "weren", "won", "ll", "re", "went",
    "came", "started", "looked", "saw", "said", "made", "happened", "trying", "got",
    "getting", "i'm", "it's", "that's", "there's",
}
STOP_WORDS = set(ENGLISH_STOP_WORDS) | DOMAIN_STOP
EVENT_TERMS = [
    "war", "soldier", "soldiers", "nuclear", "bomb", "bombing", "missile", "army",
    "military", "invasion", "russia", "russian", "ukraine", "ukrainian", "putin", "gun",
]


def load_week(label: str, directory: Path) -> list[dict]:
    posts: dict[str, dict] = {}
    for path in sorted(directory.glob("*.json")):
        payload = json.loads(path.read_text())
        for post in payload.get("data") or []:
            post_id = str(post.get("id", ""))
            if post_id:
                posts[post_id] = post

    rows = []
    for post in posts.values():
        if post.get("link_flair_text") not in DREAM_FLAIRS:
            continue
        title = post.get("title") or ""
        body = post.get("selftext") or ""
        if body.strip().lower() in {"[deleted]", "[removed]"}:
            body = ""
        text = URL_RE.sub(" ", f"{title} {body}")
        tokens = TOKEN_RE.findall(text.lower())
        if len(tokens) < 5:
            continue
        rows.append(
            {
                "week": label,
                "text": text,
                "tokens": tokens,
                "author": post.get("author") or "[unknown]",
                "word_count": len(tokens),
            }
        )
    return rows


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return (math.nan, math.nan)
    p = successes / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (centre - spread, centre + spread)


def theme_table(docs: pd.DataFrame) -> pd.DataFrame:
    records = []
    for week in WEEKS:
        subset = docs[docs.week == week]
        token_sets = [set(tokens) for tokens in subset.tokens]
        for theme, words in THEMES.items():
            hits = sum(bool(tokens & words) for tokens in token_sets)
            lo, hi = wilson_interval(hits, len(token_sets))
            records.append(
                {
                    "week": week,
                    "theme": theme,
                    "documents": len(token_sets),
                    "hits": hits,
                    "prevalence": hits / len(token_sets) if token_sets else math.nan,
                    "ci_low": lo,
                    "ci_high": hi,
                }
            )
    result = pd.DataFrame(records)

    # Exploratory tests compare the selected week to the immediately preceding
    # week. BH adjustment is applied across the seven transparent theme tests.
    pvals = []
    target_n = int((docs.week == "Selected week").sum())
    prior_n = int((docs.week == "Preceding week").sum())
    for theme in THEMES:
        target_hits = int(result[(result.week == "Selected week") & (result.theme == theme)].hits.iloc[0])
        prior_hits = int(result[(result.week == "Preceding week") & (result.theme == theme)].hits.iloc[0])
        odds_ratio, pvalue = fisher_exact(
            [[target_hits, target_n - target_hits], [prior_hits, prior_n - prior_hits]],
            alternative="two-sided",
        )
        pvals.append((theme, odds_ratio, pvalue))

    ordered = sorted(pvals, key=lambda row: row[2])
    adjusted: dict[str, float] = {}
    running = 1.0
    m = len(ordered)
    for rank_from_end, (theme, _, pvalue) in enumerate(reversed(ordered), start=1):
        rank = m - rank_from_end + 1
        running = min(running, pvalue * m / rank)
        adjusted[theme] = running
    odds = {theme: value for theme, value, _ in pvals}
    raw_p = {theme: value for theme, _, value in pvals}
    result["selected_vs_prior_odds_ratio"] = result.theme.map(odds)
    result["selected_vs_prior_p"] = result.theme.map(raw_p)
    result["selected_vs_prior_bh"] = result.theme.map(adjusted)
    return result


def nmf_topics(docs: pd.DataFrame, n_topics: int = 8) -> tuple[pd.DataFrame, list[dict]]:
    stop_words = sorted(STOP_WORDS)
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words=stop_words,
        min_df=5,
        max_df=0.8,
        max_features=5000,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(docs.text)
    model = NMF(n_components=n_topics, init="random", random_state=236, max_iter=600)
    weights = model.fit_transform(matrix)
    weights = weights / np.maximum(weights.sum(axis=1, keepdims=True), 1e-12)
    terms = np.array(vectorizer.get_feature_names_out())

    topics = []
    for idx, component in enumerate(model.components_):
        top = terms[np.argsort(component)[-8:][::-1]].tolist()
        topics.append({"topic": idx + 1, "label": " · ".join(top[:4]), "terms": top})

    topic_records = []
    rng = np.random.default_rng(236)
    for week in WEEKS:
        positions = np.flatnonzero(docs.week.to_numpy() == week)
        for idx, topic in enumerate(topics):
            values = weights[positions, idx]
            boot = np.array(
                [rng.choice(values, size=len(values), replace=True).mean() for _ in range(500)]
            )
            topic_records.append(
                {
                    "week": week,
                    "topic": idx + 1,
                    "label": topic["label"],
                    "mean_weight": float(values.mean()),
                    "ci_low": float(np.quantile(boot, 0.025)),
                    "ci_high": float(np.quantile(boot, 0.975)),
                }
            )
    return pd.DataFrame(topic_records), topics


def nmf_stability(docs: pd.DataFrame, n_topics: int = 8) -> dict:
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words=sorted(STOP_WORDS),
        min_df=5,
        max_df=0.8,
        max_features=5000,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(docs.text)
    components = []
    for seed in range(236, 241):
        model = NMF(n_components=n_topics, init="random", random_state=seed, max_iter=600)
        model.fit(matrix)
        components.append(model.components_)
    reference = components[0]
    scores = []
    for candidate in components[1:]:
        similarities = 1 - cdist(reference, candidate, metric="cosine")
        rows, cols = linear_sum_assignment(-similarities)
        scores.append(float(similarities[rows, cols].mean()))
    return {
        "mean_matched_topic_cosine": float(np.mean(scores)),
        "seed_scores": scores,
        "interpretation": "1.0 means identical word profiles after optimal topic matching; lower values indicate seed sensitivity.",
    }


def event_term_table(docs: pd.DataFrame) -> pd.DataFrame:
    records = []
    for week in WEEKS:
        token_sets = [set(tokens) for tokens in docs.loc[docs.week == week, "tokens"]]
        for term in EVENT_TERMS:
            hits = sum(term in tokens for tokens in token_sets)
            lo, hi = wilson_interval(hits, len(token_sets))
            records.append(
                {
                    "week": week,
                    "term": term,
                    "hits": hits,
                    "documents": len(token_sets),
                    "prevalence": hits / len(token_sets),
                    "ci_low": lo,
                    "ci_high": hi,
                }
            )
    result = pd.DataFrame(records)

    pvals = []
    target_n = int((docs.week == "Selected week").sum())
    prior_n = int((docs.week == "Preceding week").sum())
    for term in EVENT_TERMS:
        target_hits = int(result[(result.week == "Selected week") & (result.term == term)].hits.iloc[0])
        prior_hits = int(result[(result.week == "Preceding week") & (result.term == term)].hits.iloc[0])
        odds_ratio, pvalue = fisher_exact(
            [[target_hits, target_n - target_hits], [prior_hits, prior_n - prior_hits]],
            alternative="two-sided",
        )
        pvals.append((term, odds_ratio, pvalue))

    ordered = sorted(pvals, key=lambda row: row[2])
    adjusted: dict[str, float] = {}
    running = 1.0
    m = len(ordered)
    for rank_from_end, (term, _, pvalue) in enumerate(reversed(ordered), start=1):
        rank = m - rank_from_end + 1
        running = min(running, pvalue * m / rank)
        adjusted[term] = running
    result["selected_vs_prior_odds_ratio"] = result.term.map({t: o for t, o, _ in pvals})
    result["selected_vs_prior_p"] = result.term.map({t: p for t, _, p in pvals})
    result["selected_vs_prior_bh"] = result.term.map(adjusted)
    return result


def distinctive_terms(docs: pd.DataFrame) -> pd.DataFrame:
    target = docs[docs.week == "Selected week"]
    reference = docs[docs.week.isin(["2021 comparison", "Preceding week"])]

    def df_counts(frame: pd.DataFrame) -> Counter:
        counts: Counter = Counter()
        for tokens in frame.tokens:
            clean = [token for token in tokens if token not in STOP_WORDS]
            features = set(clean)
            features.update(f"{a} {b}" for a, b in zip(clean, clean[1:]))
            counts.update(features)
        return counts

    a_counts = df_counts(target)
    b_counts = df_counts(reference)
    n_a, n_b = len(target), len(reference)
    rows = []
    for term in a_counts.keys() | b_counts.keys():
        a = a_counts[term]
        b = b_counts[term]
        if a + b < 6:
            continue
        # Smoothed document-presence log odds and approximate standard error.
        log_odds = math.log((a + 0.5) / (n_a - a + 0.5)) - math.log(
            (b + 0.5) / (n_b - b + 0.5)
        )
        se = math.sqrt(1 / (a + 0.5) + 1 / (b + 0.5))
        rows.append(
            {
                "term": term,
                "target_documents": a,
                "reference_documents": b,
                "target_prevalence": a / n_a,
                "reference_prevalence": b / n_b,
                "log_odds": log_odds,
                "z": log_odds / se,
            }
        )
    return pd.DataFrame(rows).sort_values("z", ascending=False)


def separability_auc(docs: pd.DataFrame) -> float:
    frame = docs[docs.week.isin(["Preceding week", "Selected week"])].copy()
    y = (frame.week == "Selected week").astype(int).to_numpy()
    vectorizer = TfidfVectorizer(
        stop_words=sorted(STOP_WORDS), min_df=4, max_df=0.85, ngram_range=(1, 2), max_features=6000
    )
    x = vectorizer.fit_transform(frame.text)
    model = LogisticRegression(max_iter=1000, C=0.5, class_weight="balanced", solver="liblinear")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=236)
    probabilities = cross_val_predict(model, x, y, cv=cv, method="predict_proba")[:, 1]
    return float(roc_auc_score(y, probabilities))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, directory in WEEKS.items():
        rows.extend(load_week(label, directory))
    docs = pd.DataFrame(rows)

    counts = (
        docs.groupby("week", sort=False)
        .agg(documents=("text", "size"), unique_authors=("author", "nunique"), median_words=("word_count", "median"))
        .reset_index()
    )
    counts.to_csv(OUT / "week_counts.csv", index=False)

    themes = theme_table(docs)
    themes.to_csv(OUT / "theme_prevalence.csv", index=False)

    topic_table, topics = nmf_topics(docs)
    topic_table.to_csv(OUT / "topic_prevalence.csv", index=False)

    event_terms = event_term_table(docs)
    event_terms.to_csv(OUT / "event_term_prevalence.csv", index=False)

    terms = distinctive_terms(docs)
    terms.to_csv(OUT / "distinctive_terms.csv", index=False)

    target_topics = topic_table[topic_table.week == "Selected week"].copy()
    baseline = (
        topic_table[topic_table.week.isin(["2021 comparison", "Preceding week"])]
        .groupby("topic", as_index=False).mean(numeric_only=True)
        .rename(columns={"mean_weight": "baseline_weight"})
    )
    target_topics = target_topics.merge(baseline[["topic", "baseline_weight"]], on="topic")
    target_topics["delta"] = target_topics.mean_weight - target_topics.baseline_weight
    strongest_topic = target_topics.sort_values("delta", ascending=False).iloc[0]

    summary = {
        "selected_week": "2022-02-24 through 2022-03-02 (UTC)",
        "comparison_design": [
            "2021-02-24 through 2021-03-02",
            "2022-02-17 through 2022-02-23",
            "2022-03-03 through 2022-03-09",
        ],
        "filter": "Posts flaired Short Dream, Medium Dream, Long Dream, Nightmare, Recurring Dream, or Lucid Dream; at least five tokens.",
        "counts": counts.to_dict(orient="records"),
        "classifier_auc_selected_vs_prior": separability_auc(docs),
        "strongest_selected_week_topic": {
            "topic": int(strongest_topic.topic),
            "label": strongest_topic.label,
            "selected_weight": float(strongest_topic.mean_weight),
            "baseline_weight": float(strongest_topic.baseline_weight),
            "delta": float(strongest_topic.delta),
        },
        "topics": topics,
        "nmf_stability": nmf_stability(docs),
        "top_distinctive_terms": terms.head(20).to_dict(orient="records"),
        "theme_rows": themes.to_dict(orient="records"),
        "topic_rows": topic_table.to_dict(orient="records"),
        "event_term_rows": event_terms.to_dict(orient="records"),
        "caveats": [
            "Exploratory comparison of public posts, not a representative sample of dreams.",
            "Flair definitions and posting behavior can change over time.",
            "Theme dictionaries are transparent first-pass measurements, not validated psychological scales.",
            "The archive is independently maintained and may have coverage gaps.",
            "Raw post text is not redistributed in processed outputs.",
        ],
    }
    (OUT / "dream_week_analysis.json").write_text(json.dumps(summary, indent=2))

    print(counts.to_string(index=False))
    print(f"\nCross-validated selected-vs-prior AUC: {summary['classifier_auc_selected_vs_prior']:.3f}")
    print("\nLargest NMF topic increase:")
    print(json.dumps(summary["strongest_selected_week_topic"], indent=2))
    print("\nTop distinctive terms:")
    print(terms.head(12)[["term", "target_prevalence", "reference_prevalence", "z"]].to_string(index=False))


if __name__ == "__main__":
    main()
