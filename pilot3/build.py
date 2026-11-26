"""Phase 1: build the three representations for every clean post.

  python build.py words          word-count matrix (Level 1)
  python build.py scree          singular values to choose the number of themes
  python build.py topics K       Topic-SCORE themes + per-post theme mixes (Level 2)
  python build.py embed          sentence embeddings, plus versions with event words masked (Level 3)
"""
import json
import os
import sys
import time

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import CountVectorizer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from common import (APOS, LEX, OUT, STOP, TOKEN, WORK, in_lex, lex_union, load_clean, mask_text)  # noqa: E402
import topicscore  # noqa: E402
from topicscore import estimate_W, match_topics, topic_score  # noqa: E402

_vh = topicscore.vertex_hunt


def trimmed_vertex_hunt(R, K, n_clusters=None, seed=0, weights=None):
    """Drop the 2% most extreme rows of R (outlier rare words) before vertex hunting;
    otherwise single oddball words become 'themes' with ~0 weight."""
    norms = np.linalg.norm(R, axis=1)
    keep = norms <= np.quantile(norms, 0.98)
    return _vh(R[keep], K, n_clusters=n_clusters, seed=seed)


topicscore.vertex_hunt = trimmed_vertex_hunt

# removal sets used anywhere in the pilot (event words and seasonal confounders)
REMOVALS = [(), ("covid",), ("christmas",), ("halloween",), ("halloween", "politics"), ("christmas", "politics")]


def rkey(r):
    return "+".join(r) if r else "none"


def words():
    df = load_clean()
    cv = CountVectorizer(lowercase=True, token_pattern=TOKEN, stop_words=list(STOP), min_df=20, max_df=0.5)
    X = cv.fit_transform(df.text.str.translate(APOS)).tocsr().astype(np.int32)
    vocab = cv.get_feature_names_out()
    sp.save_npz(os.path.join(WORK, "X_words.npz"), X)
    np.save(os.path.join(WORK, "vocab.npy"), vocab)
    lex_hits = {k: sorted(w for w in vocab if in_lex(w, v)) for k, v in LEX.items()}
    json.dump(dict(docs=X.shape[0], vocab=len(vocab), lexicon_words_in_vocab=lex_hits),
              open(os.path.join(OUT, "words_summary.json"), "w"), indent=1)
    print(X.shape, {k: len(v) for k, v in lex_hits.items()})


def topic_matrix():
    """Pruned vocabulary for Topic-SCORE (words in >= 200 posts; Sumin's pitfall #5)."""
    X = sp.load_npz(os.path.join(WORK, "X_words.npz")).tocsc()
    vocab = np.load(os.path.join(WORK, "vocab.npy"), allow_pickle=True)
    df_counts = np.asarray((X > 0).sum(0)).ravel()
    keep = np.where(df_counts >= 200)[0]
    return X[:, keep].tocsr(), vocab[keep]


def scree():
    Xt, v = topic_matrix()
    out = topic_score(Xt.T.tocsc().astype(float), 2, return_all=True)
    s = out["sing"][:40]
    json.dump(dict(vocab=len(v), singular_values=[round(float(x), 3) for x in s]),
              open(os.path.join(OUT, "scree.json"), "w"), indent=1)
    print(len(v), np.round(s[:30], 2))


def topics(K):
    Xt, v = topic_matrix()
    D = Xt.T.tocsc().astype(float)
    t0 = time.time()
    A = topic_score(D, K, n_clusters=10 * K, seed=0)
    # stability: refit on two random halves of the posts, match themes by cosine
    rng = np.random.default_rng(0)
    perm = rng.permutation(D.shape[1])
    h1, h2 = perm[: len(perm) // 2], perm[len(perm) // 2:]
    A1 = topic_score(D[:, h1], K, n_clusters=10 * K, seed=1)
    A2 = topic_score(D[:, h2], K, n_clusters=10 * K, seed=2)
    _, s1 = match_topics(A, A1)
    _, s2 = match_topics(A, A2)
    # theme mixes for every post, for each removal set (drop those words, renormalize themes)
    W = {}
    for r in REMOVALS:
        drop = lex_union(r)
        rows = np.array([not in_lex(w, drop) for w in v])
        Ar = A[rows] / A[rows].sum(0, keepdims=True)
        W[rkey(r)] = estimate_W(D[rows], Ar).T.astype(np.float32)   # n x K
    np.savez(os.path.join(WORK, "themes.npz"), A=A, vocab=v, **{f"W_{k}": w for k, w in W.items()})
    # describe themes: anchor-ish words = highest share of the word's mass on this theme
    share = A / A.sum(1, keepdims=True)
    desc = []
    for k in range(K):
        top = v[np.argsort(-A[:, k])[:12]]
        anchor = v[np.argsort(-(share[:, k] * np.sqrt(A[:, k])))[:12]]
        desc.append(dict(theme=k, top_words=" ".join(top), anchor_words=" ".join(anchor),
                         avg_weight=round(float(W["none"][:, k].mean()), 4),
                         stability_half1=round(float(s1[k]), 3), stability_half2=round(float(s2[k]), 3)))
    json.dump(dict(K=K, vocab=len(v), runtime_s=round(time.time() - t0, 1), themes=desc),
              open(os.path.join(OUT, "themes.json"), "w"), indent=1)
    for d in desc:
        print(d)


def embed():
    import torch
    from sentence_transformers import SentenceTransformer
    df = load_clean()
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device=dev)
    texts = df.text.tolist()
    t0 = time.time()
    E = model.encode(texts, batch_size=128, normalize_embeddings=True, show_progress_bar=False)
    np.save(os.path.join(WORK, "emb_none.npy"), E.astype(np.float16))
    print("full", E.shape, round(time.time() - t0), "s", flush=True)
    for r in REMOVALS[1:]:
        words_ = lex_union(r)
        masked = [mask_text(t, words_) for t in texts]
        changed = np.array([a != b for a, b in zip(masked, texts)])
        Er = E.copy()
        idx = np.where(changed)[0]
        if len(idx):
            Er[idx] = model.encode([masked[i] for i in idx], batch_size=128, normalize_embeddings=True,
                                   show_progress_bar=False)
        np.save(os.path.join(WORK, f"emb_{rkey(r)}.npy"), Er.astype(np.float16))
        print(rkey(r), "re-embedded", len(idx), flush=True)


if __name__ == "__main__":
    stage = sys.argv[1]
    {"words": words, "scree": scree, "embed": embed}.get(stage, lambda: topics(int(sys.argv[2])))()
