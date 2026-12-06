"""Whole-post embeddings on Modal GPUs (Section 3 main embedding).

Model: nomic-ai/modernbert-embed-base (ModernBERT, 8,192-token window, so posts are read whole).
Task prefix "clustering: " as the model card asks for clustering use.

Input:  data/act2_full/texts.json.gz  (list of post texts in corpus() order; written by act2_structure.py)
Output: data/act2_full/emb_raw.f16    (float16, n x 768, L2-normalized, same row order)
        data/act2_full/tokens.json     (token length of every post)

    modal run src/analysis/modal_embed.py --n 2000     # timing test on a random 2,000 posts (incl. the longest)
    modal run src/analysis/modal_embed.py              # all posts

The local side uses only the standard library (the Modal CLI has its own Python).
"""
import gzip
import json
import os
import random
import time

import modal

MODEL = "nomic-ai/modernbert-embed-base"
PREFIX = "clustering: "
MAXLEN = 8192
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "act2_full")


def _download():
    from sentence_transformers import SentenceTransformer
    SentenceTransformer(MODEL)


image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.5.1", "transformers==4.48.3", "sentence-transformers==3.4.1", "numpy<2.2")
         .run_function(_download))
app = modal.App("stat236-dreams-embed", image=image)


@app.function(gpu="A10G", timeout=3600)
def embed_chunk(texts):
    import numpy as np
    import torch
    from sentence_transformers import SentenceTransformer
    t0 = time.time()
    model = SentenceTransformer(MODEL, device="cuda", model_kwargs={"torch_dtype": torch.float16})
    model.max_seq_length = MAXLEN
    lens = [len(x) for x in model.tokenizer([PREFIX + t for t in texts], add_special_tokens=True,
                                              truncation=False)["input_ids"]]
    # long posts in small batches so attention memory stays bounded; encode() sorts by length inside
    order = sorted(range(len(texts)), key=lambda i: lens[i])
    E = np.zeros((len(texts), 768), np.float32)
    short = [i for i in order if lens[i] <= 512]
    mid = [i for i in order if 512 < lens[i] <= 2048]
    long_ = [i for i in order if lens[i] > 2048]
    for idx, bs in ((short, 128), (mid, 16), (long_, 2)):
        if idx:
            E[idx] = model.encode([PREFIX + texts[i] for i in idx], batch_size=bs, normalize_embeddings=True,
                                  convert_to_numpy=True)
    return E.astype(np.float16).tobytes(), lens, time.time() - t0


@app.local_entrypoint()
def main(n: int = 0, chunk: int = 10000):
    texts = json.load(gzip.open(os.path.join(OUT, "texts.json.gz"), "rt"))
    idx = list(range(len(texts)))
    if n:
        rng = random.Random(236)
        longest = sorted(idx, key=lambda i: -len(texts[i]))[:20]          # make sure the test sees the longest posts
        idx = sorted(set(rng.sample(idx, n - 20)) | set(longest))
    parts = [idx[s:s + chunk] for s in range(0, len(idx), chunk)]
    print(f"{len(idx):,} posts in {len(parts)} chunks of up to {chunk:,}", flush=True)
    t0 = time.time()
    res = list(embed_chunk.map([[texts[i] for i in p] for p in parts]))
    wall = time.time() - t0
    tag = f"_test{n}" if n else ""
    with open(os.path.join(OUT, f"emb_raw{tag}.f16"), "wb") as f:
        for b, _, _ in res:
            f.write(b)
    lens = [x for _, l_, _ in res for x in l_]
    json.dump(dict(index=idx, tokens=lens, gpu_seconds=[round(s) for _, _, s in res], wall_seconds=round(wall)),
              open(os.path.join(OUT, f"tokens{tag}.json"), "w"))
    srt = sorted(lens)
    print(f"done in {wall:.0f}s wall; GPU seconds per chunk {[round(s) for _, _, s in res]}")
    print(f"tokens: median {srt[len(srt) // 2]}, p90 {srt[int(.9 * len(srt))]}, max {srt[-1]}, "
          f"over {MAXLEN}: {sum(x > MAXLEN for x in lens)}")
