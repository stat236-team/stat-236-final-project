# Citation-intent pilot: influential Transformer and LLM papers

This is a deliberately condensed feasibility test for the first project idea. It asks:

> Among highly cited Transformer-based language-model papers, how do the papers cite one another—and what role does each citation play?

## Pilot definition

- **Domain:** Transformer-based foundation language models, not all AI or computer vision.
- **Seed set:** 15 canonical papers from 2017–2023, beginning with *Attention Is All You Need*.
- **Inclusion threshold:** at least 5,000 OpenAlex citations as retrieved on 12 November 2026.
- **Retained corpus:** 12 papers.
- **Network:** 29 citation edges among retained papers.
- **Citation text:** 135 compact contexts extracted from open arXiv HTML through ar5iv.
- **Intent labels:** transparent keyword rules assigning each context to background/motivation, method/use, or result/comparison. Edge intent is the plurality label across its contexts.

## What the pilot found

- *Attention Is All You Need* is the most-cited foundation inside this small lineage, with seven incoming edges.
- RoBERTa has six incoming edges, and BERT has five.
- Of 29 edges, 13 are primarily method/use, nine result/comparison, and seven background/motivation.
- Every retained edge produced at least one citation context, which makes the text-analysis part technically feasible.
- The same paper pair can carry several intents. BERT cites *Attention Is All You Need* as the architecture it uses, as motivation for bidirectionality, and as a model-size comparison point.
- Five of 29 edge-level plurality labels changed when the classifier input changed from the full citing paragraph to an 80-word window around the citation. That sensitivity is large enough to be a central result, not a footnote.
- A hard citation threshold changes the story. At 10,000 citations, the graph shrinks from 12 papers/29 edges to 9 papers/19 edges. At 20,000 citations, it shrinks to 6 papers/8 edges and contains no edge primarily labeled result/comparison.
- Chinchilla has 4,617 OpenAlex citations in this snapshot and is excluded by the 5,000 cutoff despite its conceptual importance. This is strong evidence that citation count should be an interactive sensitivity parameter, not an unquestioned inclusion rule.

## Feasibility verdict

The condensed citation project is feasible in three weeks and may be safer than the dream project for statistical inference, provided the team narrows the claim.

The strongest version is not “What is the true intent of every citation?” It is:

> **How does the apparent intellectual lineage of Transformer-based language models change when we vary the citation threshold and the definition of citation intent?**

That framing turns two weaknesses—threshold arbitrariness and uncertain intent labels—into the main analytical contribution.

### Main risks

1. **Seed-set bias.** The 15 papers are curated, not an exhaustive sample. A final analysis should define the field with a reproducible OpenAlex topic/query and deduplicate preprints and proceedings versions.
2. **Citation-count drift.** Live counts change and differ across databases. Freeze a retrieval date and retain IDs.
3. **Intent validity.** The current labels are screening heuristics. Hand-code a stratified sample with two annotators, report agreement, and evaluate any classifier or LLM against that gold set.
4. **Edge aggregation.** One paper-to-paper edge can contain multiple contexts and multiple intents. The interface should preserve context-level evidence rather than forcing a single label.
5. **Open-text coverage.** ar5iv coverage is good in this pilot, but a larger corpus will contain failed conversions and licensing gaps.

## Reproduce

```bash
python3 -m pip install -r ../requirements.txt
python3 build_pilot.py
python3 -m http.server 8766 --directory site
```

Then visit `http://localhost:8766`.

Downloaded OpenAlex JSON and ar5iv HTML are cached locally in `cache/` and excluded from Git. Derived CSV/JSON files in `data/` and the interactive site contain paper metadata and citation contexts.

## Sources

- [OpenAlex citation documentation](https://help.openalex.org/data/works/citations/)
- [OpenAlex API](https://help.openalex.org/api/)
- [Semantic Scholar Academic Graph API](https://api.semanticscholar.org/api-docs) — evaluated as an alternative source for its supplied citation-intent fields, but the unauthenticated endpoint returned HTTP 429 during this pilot.
- [ar5iv](https://ar5iv.labs.arxiv.org/) for structured HTML versions of open arXiv papers.
