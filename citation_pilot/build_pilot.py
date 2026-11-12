#!/usr/bin/env python3
"""Build a compact citation-intent pilot for influential Transformer/LLM papers.

Metadata and citation edges come from OpenAlex. Citation sentences are
extracted from open ar5iv HTML and assigned a deliberately simple, auditable
three-class intent label. The automatic labels are pilot measurements, not
ground truth; contexts are retained for human review.
"""

from __future__ import annotations

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
SITE = ROOT / "site"
THRESHOLD = 5_000

# A small, theory-driven seed list rather than a claim to exhaustively cover
# the field. The threshold is applied after metadata retrieval.
CANDIDATES = [
    ("attention", "Attention Is All You Need", "1706.03762"),
    ("bert", "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding", "1810.04805"),
    ("transformer-xl", "Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context", "1901.02860"),
    ("xlnet", "XLNet: Generalized Autoregressive Pretraining for Language Understanding", "1906.08237"),
    ("roberta", "RoBERTa: A Robustly Optimized BERT Pretraining Approach", "1907.11692"),
    ("t5", "Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer", "1910.10683"),
    ("gpt3", "Language Models are Few-Shot Learners", "2005.14165"),
    ("switch", "Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity", "2101.03961"),
    ("lora", "LoRA: Low-Rank Adaptation of Large Language Models", "2106.09685"),
    ("instructgpt", "Training language models to follow instructions with human feedback", "2203.02155"),
    ("chinchilla", "Training Compute-Optimal Large Language Models", "2203.15556"),
    ("palm", "PaLM: Scaling Language Modeling with Pathways", "2204.02311"),
    ("llama", "LLaMA: Open and Efficient Foundation Language Models", "2302.13971"),
    ("gpt4", "GPT-4 Technical Report", "2303.08774"),
    ("llama2", "Llama 2: Open Foundation and Fine-Tuned Chat Models", "2307.09288"),
]

INTENT_RULES = {
    "method/uses": [
        " based on ", "we use", "we adopt", "following ", "architecture", "implementation",
        "initialize", "pre-trained", "pretrained", "fine-tun", "tokeniz", "encoder", "decoder",
        "training objective", "attention mechanism", "build on", "built on", "derived from",
    ],
    "result/compare": [
        "compared", "comparison", "baseline", "outperform", "performance", "results", "score",
        "better than", "worse than", "larger than", "smaller than", "versus", " vs.", "state-of-the-art",
    ],
    "background/motivate": [
        "introduced", "recent work", "previous work", "prior work", "for example", "such as",
        "limitation", "restrict", "sub-optimal", "motivated", "shown", "demonstrated",
    ],
}


def fetch(url: str, path: Path, expect_json: bool = False):
    if path.exists():
        text = path.read_text()
        return json.loads(text) if expect_json else text
    request = urllib.request.Request(url, headers={"User-Agent": "stat236-citation-pilot/0.1"})
    last_error = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                text = response.read().decode("utf-8", errors="replace")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            return json.loads(text) if expect_json else text
        except OSError as exc:
            last_error = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Could not fetch {url}: {last_error}")


def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def label_intent(context: str) -> tuple[str, dict[str, int]]:
    padded = f" {normalize(context)} "
    scores = {
        label: sum(normalize(term) in padded for term in terms)
        for label, terms in INTENT_RULES.items()
    }
    if max(scores.values()) == 0:
        return "background/motivate", scores
    # Comparisons are more specific than method mentions; method is more
    # specific than a generic background phrase.
    priority = ["result/compare", "method/uses", "background/motivate"]
    return max(priority, key=lambda label: (scores[label], -priority.index(label))), scores


def extract_contexts(html: str, target_title: str, window_words=38) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    target = normalize(target_title)
    target_tokens = set(target.split())
    candidates = []
    for item in soup.select("li.ltx_bibitem[id]"):
        item_text = normalize(item.get_text(" ", strip=True))
        overlap = len(target_tokens & set(item_text.split())) / max(1, len(target_tokens))
        if target in item_text or overlap >= 0.72:
            candidates.append(item["id"])

    contexts = []
    for bib_id in candidates:
        for anchor in soup.select(f'a[href="#{bib_id}"]'):
            container = anchor.find_parent(["p", "li", "figcaption"])
            if not container:
                continue
            value = " ".join(container.get_text(" ", strip=True).split())
            if window_words is None:
                if 12 <= len(value.split()) and value not in contexts:
                    contexts.append(value)
                continue
            words = value.split()
            citation_words = anchor.get_text(" ", strip=True).split()
            citation_key = normalize(" ".join(citation_words))
            start_index = 0
            for index in range(len(words)):
                candidate = normalize(" ".join(words[index:index + len(citation_words)]))
                if candidate == citation_key:
                    start_index = index
                    break
            lo = max(0, start_index - window_words)
            hi = min(len(words), start_index + len(citation_words) + window_words)
            excerpt = " ".join(words[lo:hi])
            if lo > 0:
                excerpt = "…" + excerpt
            if hi < len(words):
                excerpt += "…"
            if 12 <= len(excerpt.split()) and excerpt not in contexts:
                contexts.append(excerpt)
    return contexts


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    SITE.mkdir(parents=True, exist_ok=True)

    papers = []
    by_openalex = {}
    for slug, title, arxiv in CANDIDATES:
        doi = f"https://doi.org/10.48550/arxiv.{arxiv}"
        encoded = urllib.parse.quote(doi, safe=":/.")
        url = (
            f"https://api.openalex.org/works/{encoded}"
            "?select=id,display_name,publication_year,cited_by_count,referenced_works,ids,authorships"
        )
        record = fetch(url, CACHE / f"openalex-{slug}.json", expect_json=True)
        authors = [x["author"]["display_name"] for x in record.get("authorships", [])[:3]]
        row = {
            "slug": slug,
            "title": record.get("display_name") or title,
            "curated_title": title,
            "arxiv": arxiv,
            "year": record["publication_year"],
            "citations": record["cited_by_count"],
            "openalex_id": record["id"],
            "authors": ", ".join(authors),
            "included": record["cited_by_count"] >= THRESHOLD,
            "references": record.get("referenced_works", []),
        }
        papers.append(row)
        by_openalex[row["openalex_id"]] = row

    included = [paper for paper in papers if paper["included"]]
    included_ids = {paper["openalex_id"] for paper in included}
    edges = []
    contexts = []
    for source in included:
        targets = [by_openalex[ref] for ref in source["references"] if ref in included_ids]
        if not targets:
            continue
        html = fetch(
            f"https://ar5iv.labs.arxiv.org/html/{source['arxiv']}",
            CACHE / f"ar5iv-{source['slug']}.html",
        )
        for target in targets:
            found = extract_contexts(html, target["curated_title"])
            full_found = extract_contexts(html, target["curated_title"], window_words=None)
            counts = Counter()
            full_counts = Counter(label_intent(context)[0] for context in full_found)
            for index, context in enumerate(found, start=1):
                intent, scores = label_intent(context)
                counts[intent] += 1
                contexts.append(
                    {
                        "source": source["slug"],
                        "target": target["slug"],
                        "context_no": index,
                        "intent_auto": intent,
                        "rule_scores": json.dumps(scores, sort_keys=True),
                        "context": context,
                    }
                )
            primary = counts.most_common(1)[0][0] if counts else "unresolved"
            full_primary = full_counts.most_common(1)[0][0] if full_counts else "unresolved"
            edges.append(
                {
                    "source": source["slug"],
                    "target": target["slug"],
                    "source_year": source["year"],
                    "target_year": target["year"],
                    "contexts_found": len(found),
                    "primary_intent_auto": primary,
                    "full_paragraph_intent_auto": full_primary,
                    "window_sensitive": primary != full_primary,
                    "background_contexts": counts["background/motivate"],
                    "method_contexts": counts["method/uses"],
                    "result_contexts": counts["result/compare"],
                }
            )

    paper_fields = ["slug", "title", "arxiv", "year", "citations", "openalex_id", "authors", "included"]
    with (DATA / "papers.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=paper_fields)
        writer.writeheader()
        writer.writerows({key: row[key] for key in paper_fields} for row in papers)
    with (DATA / "edges.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(edges[0]) if edges else ["source", "target"])
        writer.writeheader()
        writer.writerows(edges)
    with (DATA / "contexts.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(contexts[0]) if contexts else ["source", "target"])
        writer.writeheader()
        writer.writerows(contexts)

    intent_counts = Counter(edge["primary_intent_auto"] for edge in edges)
    summary = {
        "domain": "Transformer-based foundation language models",
        "retrieval_design": "Curated canonical seed list; retain papers with at least 5,000 OpenAlex citations.",
        "threshold": THRESHOLD,
        "candidate_papers": len(papers),
        "included_papers": len(included),
        "internal_citation_edges": len(edges),
        "edges_with_context": sum(edge["contexts_found"] > 0 for edge in edges),
        "citation_contexts": len(contexts),
        "primary_intent_counts": intent_counts,
        "window_sensitive_edges": sum(edge["window_sensitive"] for edge in edges),
        "papers": [{key: row[key] for key in paper_fields} for row in included],
        "excluded_papers": [{key: row[key] for key in paper_fields} for row in papers if not row["included"]],
        "edges": edges,
        "contexts": contexts,
        "limitations": [
            "The seed list is curated and not an exhaustive field sample.",
            "Citation counts are live OpenAlex values and will drift.",
            "ar5iv may fail to render some papers or may omit citation anchors.",
            "Intent labels are transparent keyword rules and require human validation.",
            "One paper-to-paper edge can contain multiple citation contexts and intents.",
        ],
    }
    (DATA / "summary.json").write_text(json.dumps(summary, indent=2, default=dict))
    (SITE / "data.js").write_text("window.CITATION_PILOT = " + json.dumps(summary, default=dict) + ";\n")

    print(json.dumps({key: summary[key] for key in ["candidate_papers", "included_papers", "internal_citation_edges", "edges_with_context", "citation_contexts", "primary_intent_counts"]}, indent=2, default=dict))


if __name__ == "__main__":
    main()
