"""Act 2 (Section 3): do dreams form distinct types?  Main-window rerun, Jan 2016 - Jun 2023.

Run one stage at a time (each writes results/act2/stageN_*.json):

    modal run src/modal_embed.py                           # Stage 1: whole-post ModernBERT embeddings (GPU)
    .venv/bin/python src/act2_structure.py embed_full      # load them, neighbor lists, compare with MiniLM
    .venv/bin/python src/act2_structure.py kgrid           # then kgrid_more, stage3, stage4, stage4b, stage5, stage5b, stage6

Choice rule used throughout (fixed before running): pick the smallest value whose neutral
criterion (connectivity / reproducibility / precision) is within 2 standard errors of the best.
Headline results (purity, agreement) are never used to choose a setting.

Aggregates only: no post text, authors or IDs are written to results/.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from load_dreams import load_clean  # noqa: E402  (team's shared loader)

RAW = os.path.join(ROOT, "data", "dreams", "raw")
BASE = os.path.join(ROOT, "data", "act2")          # git-ignored caches shared by all variants (posts, word counts)
# Main analysis: whole-post ModernBERT embeddings (src/modal_embed.py, then `embed_full`).
# EMB=minilm reproduces the earlier truncated MiniLM run (Stage 1 `embed`), archived in results/act2/archive_minilm.
VARIANT = os.environ.get("EMB", "full")
WORK = BASE if VARIANT == "minilm" else os.path.join(ROOT, "data", "act2_full")   # embedding-dependent caches
OUT = os.path.join(ROOT, "results", "act2", "archive_minilm") if VARIANT == "minilm" else os.path.join(ROOT, "results", "act2")
PILOT = os.path.join(ROOT, "data", "pilot3")
SEED = 236
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def save(name, obj):
    json.dump(obj, open(os.path.join(OUT, name), "w"), indent=1)
    log("wrote", os.path.relpath(os.path.join(OUT, name), ROOT))


# ---------------- corpus ----------------
def corpus():
    """Period A clean posts, sorted by date then id so every seeded step is reproducible."""
    path = os.path.join(BASE, "posts.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    df = load_clean(RAW)
    df = df[df.period == "A"].sort_values(["date", "id"]).reset_index(drop=True)
    df["author_key"] = df.author.fillna("anon_" + df.id)   # deleted accounts count as separate people
    df = df[["id", "author_key", "date", "month", "flair", "text", "low", "n_words"]]
    df.to_pickle(path)
    return df


# ---------------- Stage 1: embeddings ----------------
def embed():
    import torch
    from sentence_transformers import SentenceTransformer

    df = corpus()
    n = len(df)
    log(f"Period A clean posts: {n:,}  ({df.date.min():%Y-%m} .. {df.date.max():%Y-%m})")
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    model = SentenceTransformer(MODEL, device=dev)
    tok = model.tokenizer
    maxlen = model.max_seq_length

    # reuse pilot embeddings for identical posts (same model, same text construction)
    pp = pd.read_pickle(os.path.join(PILOT, "posts.pkl"))
    pe = np.load(os.path.join(PILOT, "emb_none.npy"))
    prow = pd.Series(np.arange(len(pp)), index=pp.id.values)
    pos = prow.reindex(df.id.values).to_numpy()
    reuse = ~np.isnan(pos)
    same_text = np.zeros(n, bool)
    same_text[reuse] = (pp.text.values[pos[reuse].astype(int)] == df.text.values[reuse])
    reuse &= same_text
    E = np.zeros((n, 384), np.float32)
    E[reuse] = pe[pos[reuse].astype(int)].astype(np.float32)
    log(f"reusing pilot embeddings for {reuse.sum():,} posts; embedding {(~reuse).sum():,} new")

    # verify reuse: re-embed a random sample of reused posts and compare
    rng = np.random.default_rng(SEED)
    chk = rng.choice(np.where(reuse)[0], 500, replace=False)
    Ec = model.encode(df.text.values[chk].tolist(), batch_size=128, normalize_embeddings=True)
    cos = (Ec * E[chk]).sum(1)
    log(f"reuse check cosine: min {cos.min():.4f}, mean {cos.mean():.4f}")

    t0 = time.time()
    idx = np.where(~reuse)[0]
    for s in range(0, len(idx), 8192):
        b = idx[s:s + 8192]
        E[b] = model.encode(df.text.values[b].tolist(), batch_size=128, normalize_embeddings=True)
        log(f"  embedded {min(s + 8192, len(idx)):,}/{len(idx):,}")
    t_embed = time.time() - t0
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    np.save(os.path.join(WORK, "emb.npy"), E.astype(np.float16))

    # truncation: how many posts exceed the model's window?
    lens = np.zeros(n, int)
    for s in range(0, n, 20000):
        enc = tok(df.text.values[s:s + 20000].tolist(), add_special_tokens=True, truncation=False)["input_ids"]
        lens[s:s + 20000] = [len(x) for x in enc]
    trunc = lens > maxlen
    log(f"truncated posts: {trunc.mean():.1%} (window {maxlen} tokens)")

    # truncation check: whole-post embedding (mean over token chunks) vs truncated, on 5,000 long posts
    m = 5000
    samp = rng.choice(np.where(trunc)[0], min(m, trunc.sum()), replace=False)
    full = np.zeros((len(samp), 384), np.float32)
    step = maxlen - 2
    for j, i in enumerate(samp):
        ids = tok(df.text.values[i], add_special_tokens=False)["input_ids"]
        chunks = [tok.decode(ids[a:a + step]) for a in range(0, len(ids), step)]
        v = model.encode(chunks, batch_size=64, normalize_embeddings=True)
        w = np.array([min(step, len(ids) - a) for a in range(0, len(ids), step)], float)
        full[j] = (v * w[:, None]).sum(0)
        if (j + 1) % 1000 == 0:
            log(f"  whole-post embeddings {j + 1:,}/{len(samp):,}")
    full /= np.linalg.norm(full, axis=1, keepdims=True)

    K = 15

    def nn(Q, selves):
        out = np.zeros((len(Q), K), int)
        for s in range(0, len(Q), 512):
            S = Q[s:s + 512] @ E.T
            S[np.arange(len(S)), selves[s:s + 512]] = -np.inf
            out[s:s + 512] = np.argpartition(-S, K, axis=1)[:, :K]
        return out

    a, b = nn(E[samp], samp), nn(full, samp)
    overlap = np.array([len(set(x) & set(y)) / K for x, y in zip(a, b)])
    simf = (E[samp] * full).sum(1)
    log(f"truncated vs whole-post: cosine mean {simf.mean():.3f}; 15-NN overlap mean {overlap.mean():.2f}")

    save("stage1_embeddings.json", dict(
        posts=int(n), months=f"{df.month.min()} .. {df.month.max()}", model=MODEL, device=dev,
        reused_from_pilot=int(reuse.sum()), newly_embedded=int((~reuse).sum()),
        embed_seconds=round(t_embed),
        reuse_check=dict(n=len(chk), cosine_min=round(float(cos.min()), 4), cosine_mean=round(float(cos.mean()), 4)),
        tokens=dict(window=int(maxlen), median=int(np.median(lens)), p90=int(np.percentile(lens, 90)),
                    share_truncated=round(float(trunc.mean()), 4)),
        truncation_check=dict(n_long_posts=int(len(samp)), k=K,
                              cosine_trunc_vs_whole_mean=round(float(simf.mean()), 3),
                              cosine_trunc_vs_whole_p10=round(float(np.percentile(simf, 10)), 3),
                              neighbor_overlap_mean=round(float(overlap.mean()), 3),
                              neighbor_overlap_median=round(float(np.median(overlap)), 3),
                              share_overlap_at_least_half=round(float((overlap >= .5).mean()), 3))))


# ---------------- Stage 1b: whole-post embeddings (ModernBERT, from Modal) ----------------
def embed_full():
    """Load the Modal output, save emb.npy for the EMB=full variant, and compare with the truncated MiniLM
    embeddings: 15-nearest-neighbor overlap for every post, split by whether MiniLM had to cut the post."""
    assert VARIANT == "full", "embed_full is the main (ModernBERT) variant"
    n = len(corpus())
    E = np.fromfile(os.path.join(WORK, "emb_raw.f16"), np.float16).reshape(n, -1)
    tok = json.load(open(os.path.join(WORK, "tokens.json")))
    assert tok["index"] == list(range(n))
    Ef = E.astype(np.float32)
    Ef /= np.linalg.norm(Ef, axis=1, keepdims=True)
    np.save(os.path.join(WORK, "emb.npy"), Ef.astype(np.float16))
    Nf = neighbor_lists()
    No = np.load(os.path.join(BASE, "nn100.npy"))
    K = 15
    ov = np.array([len(set(a[:K]) & set(b[:K])) / K for a, b in zip(Nf, No)])
    s1 = json.load(open(os.path.join(ROOT, "results", "act2", "archive_minilm", "stage1_embeddings.json")))
    import transformers
    mtok = transformers.AutoTokenizer.from_pretrained(MODEL)
    df = corpus()
    mlen = np.array([len(x) for x in mtok(df.text.tolist(), add_special_tokens=True, truncation=False)["input_ids"]])
    cut = mlen > 256
    lens = np.array(tok["tokens"])
    save("stage1b_full_embeddings.json", dict(
        model="nomic-ai/modernbert-embed-base", prefix="clustering: ", window=8192, dim=int(E.shape[1]),
        gpu="Modal A10G x 17", wall_seconds=tok["wall_seconds"],
        tokens=dict(median=int(np.median(lens)), p90=int(np.percentile(lens, 90)), max=int(lens.max()),
                    over_window=int((lens > 8192).sum())),
        neighbor_overlap_15_vs_minilm=dict(all=round(float(ov.mean()), 3),
                                           posts_minilm_cut=round(float(ov[cut].mean()), 3),
                                           posts_minilm_whole=round(float(ov[~cut].mean()), 3)),
        minilm_reference=s1["truncation_check"]))
    log(f"15-NN overlap with MiniLM: all {ov.mean():.2f}; posts MiniLM cut {ov[cut].mean():.2f}; "
        f"posts MiniLM read whole {ov[~cut].mean():.2f}")


# ---------------- network tools ----------------
KMAX_LIST = 100     # neighbors stored per post; enough for k <= 50 inside an 80% subsample


def neighbor_lists():
    """Top-100 neighbors of every post by cosine, sorted by similarity (self excluded). Cached."""
    path = os.path.join(WORK, "nn100.npy")
    if os.path.exists(path):
        return np.load(path)
    E = np.load(os.path.join(WORK, "emb.npy")).astype(np.float32)
    n = len(E)
    Nb = np.zeros((n, KMAX_LIST), np.int32)
    t0 = time.time()
    with np.errstate(all="ignore"):          # numpy/Accelerate on macOS raises spurious matmul warnings
        for s in range(0, n, 512):
            S = E[s:s + 512] @ E.T
            r = np.arange(len(S))
            S[r, np.arange(s, s + len(S))] = -np.inf
            top = np.argpartition(-S, KMAX_LIST, axis=1)[:, :KMAX_LIST]
            order = np.argsort(-S[r[:, None], top], axis=1)
            Nb[s:s + 512] = top[r[:, None], order]
            if (s // 512) % 50 == 0:
                log(f"  neighbor lists {min(s + 512, n):,}/{n:,}")
    np.save(path, Nb)
    log(f"neighbor lists done in {time.time() - t0:.0f}s")
    return Nb


def knn_graph(Nb, k, mask=None):
    """Symmetric 0/1 kNN graph ('either' rule). With mask, neighbors are chosen inside the subsample only
    (equivalent to rebuilding the kNN graph on the subsample). Returns (A, node index array)."""
    import scipy.sparse as sp
    n = len(Nb)
    nodes = np.arange(n) if mask is None else np.where(mask)[0]
    pos = np.full(n, -1)
    pos[nodes] = np.arange(len(nodes))
    L = Nb[nodes]
    ok = np.ones_like(L, bool) if mask is None else mask[L]
    take = ok & (np.cumsum(ok, axis=1) <= k)
    rows = np.repeat(np.arange(len(nodes)), take.sum(1))
    cols = pos[L[take]]
    A = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(nodes), len(nodes)))
    A = ((A + A.T) > 0).astype(np.float64).tocsr()
    return A, nodes


def giant(A):
    from scipy.sparse.csgraph import connected_components
    nc, comp = connected_components(A, directed=False)
    big = comp == np.bincount(comp).argmax()
    return nc, big


def top_eigs(A, k):
    from scipy.sparse.linalg import eigsh
    vals, vecs = eigsh(A, k=k, which="LA", tol=1e-6)
    o = np.argsort(-vals)
    vecs = vecs[:, o]
    if vecs[:, 0].sum() < 0:
        vecs[:, 0] *= -1
    return vals[o], vecs


def score_ratios(vecs, K):
    """SCORE (Jin 2015): eigenvectors 2..K divided by the leading one, truncated at +-log n."""
    xi1 = np.where(vecs[:, 0] > 1e-12, vecs[:, 0], 1e-12)
    T = np.log(len(xi1))
    R = vecs[:, 1:K] / xi1[:, None]
    return np.clip(R, -T, T), float((np.abs(R) > T).any(1).mean())


def kmeans(R, K, seed=SEED):
    from sklearn.cluster import KMeans
    return KMeans(K, n_init=10, random_state=seed).fit_predict(R)


def score_labels(A, Ks, seed=SEED):
    """SCORE labels for several K from one eigendecomposition."""
    _, vecs = top_eigs(A, max(Ks))
    return {K: kmeans(score_ratios(vecs, K)[0], K, seed) for K in Ks}


def subsample_stability(Nb, k, Ks, reps, frac=0.8, seed=SEED):
    """For each repeat: two random 80% subsamples, rebuild the kNN graph inside each, SCORE on its giant
    component, ARI between the two labelings on the posts both contain. Returns {K: [ARI per repeat]}."""
    from sklearn.metrics import adjusted_rand_score as ARI
    n = len(Nb)
    rng = np.random.default_rng(seed)
    out = {K: [] for K in Ks}
    for r in range(reps):
        labs = []
        for _ in range(2):
            mask = rng.random(n) < frac
            A, nodes = knn_graph(Nb, k, mask)
            _, big = giant(A)
            lab = score_labels(A[big][:, big], Ks, seed + r)
            full = {K: np.full(n, -1) for K in Ks}
            for K in Ks:
                full[K][nodes[big]] = lab[K]
            labs.append(full)
        for K in Ks:
            both = (labs[0][K] >= 0) & (labs[1][K] >= 0)
            out[K].append(float(ARI(labs[0][K][both], labs[1][K][both])))
    return out


def within_2se(means, ses):
    """Indices whose mean is within 2 SE (of the difference) of the best."""
    b = int(np.argmax(means))
    return [i for i in range(len(means)) if means[b] - means[i] <= 2 * np.sqrt(ses[b] ** 2 + ses[i] ** 2)]


# ---------------- Stage 2: choose k ----------------
K_GRID = [5, 10, 15, 20, 30, 50]
K_FOR_k = [8, 12, 16]      # k is chosen with stability averaged over these K, so k does not depend on K
REPS = 5


def kgrid():
    Nb = neighbor_lists()
    n = len(Nb)
    rows = []
    for k in K_GRID:
        t0 = time.time()
        A, _ = knn_graph(Nb, k)
        nc, big = giant(A)
        deg = np.asarray(A.sum(1)).ravel()
        st = subsample_stability(Nb, k, K_FOR_k, REPS)
        per_rep = np.mean([st[K] for K in K_FOR_k], axis=0)        # average over K within each repeat
        row = dict(k=k, edges=int(A.nnz // 2), components=int(nc), giant_share=round(float(big.mean()), 5),
                   connected=bool(nc == 1), degree_median=float(np.median(deg)),
                   degree_p99=float(np.percentile(deg, 99)), degree_max=float(deg.max()),
                   stability_by_K={str(K): [round(x, 3) for x in st[K]] for K in K_FOR_k},
                   stability_mean=round(float(per_rep.mean()), 4),
                   stability_se=round(float(per_rep.std(ddof=1) / np.sqrt(REPS)), 4),
                   seconds=round(time.time() - t0))
        rows.append(row)
        log(f"k={k}: components {nc}, giant {big.mean():.4f}, degree median {row['degree_median']:.0f} "
            f"max {row['degree_max']:.0f}, stability {row['stability_mean']:.3f} +- {row['stability_se']:.3f} "
            f"({row['seconds']}s)")
    cand = [r for r in rows if r["connected"]]
    near = within_2se([r["stability_mean"] for r in cand], [r["stability_se"] for r in cand])
    chosen = min(cand[i]["k"] for i in near) if cand else None
    save("stage2_k.json", dict(
        posts=int(n), rule=("among connected graphs, the smallest k whose mean subsample stability "
                            "(ARI, averaged over K = 8, 12, 16; 5 repeats of two 80 percent subsamples) is within "
                            f"2 SE of the best; connectivity floor from theory: k > log n = {np.log(n):.1f}"),
        log_n=round(float(np.log(n)), 2), grid=rows,
        within_2se_of_best=[cand[i]["k"] for i in near], chosen_k=chosen))
    log(f"chosen k = {chosen}")


# ---------------- shared word rules (copied verbatim from src/course_methods_check.py on main) ----------------
GENERIC = {"dream", "dreams", "dreamt", "dreamed", "dreaming", "like", "just", "know", "really", "got", "get", "went",
           "going", "said", "told", "thing", "things", "im", "dont", "didnt", "remember", "woke", "felt", "feel",
           "think", "time", "one", "also", "could", "would", "back", "way", "saw", "see", "something", "someone",
           "around", "started", "even", "us", "ive", "wasnt", "couldnt", "wanted", "want", "say", "looked", "look",
           "came", "come", "make", "made", "knew", "tell", "trying", "tried", "kind", "lot", "bit", "actually",
           "pretty", "point", "maybe", "right", "thought", "seemed", "goes", "says", "happened", "decided"}


def tokens(text):
    import re
    return re.findall(r"[a-z]{3,}", text.replace("'", ""))


def word_matrix(min_share=0.002, max_share=0.5):
    """Binary post x word matrix with the team's tokenizer and stop list (on the shared loader's `low` text)."""
    import scipy.sparse as sp
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer
    tag = f"{min_share:g}_{max_share:g}"
    px, pv = os.path.join(BASE, f"X_{tag}.npz"), os.path.join(BASE, f"vocab_{tag}.npy")
    if os.path.exists(px):
        return sp.load_npz(px).tocsr(), np.load(pv, allow_pickle=True)
    df = corpus()
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, binary=True,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC),
                          min_df=max(2, int(np.ceil(min_share * len(df)))), max_df=max_share)
    X = vec.fit_transform(df.low.values).tocsr().astype(np.float32)
    vocab = vec.get_feature_names_out()
    sp.save_npz(px, X)
    np.save(pv, vocab)
    return X, vocab


def distinctive_words(X, vocab, mask, n=8):
    p = np.asarray(X.mean(0)).ravel()
    q = np.asarray(X[mask].mean(0)).ravel()
    z = (q - p) / np.sqrt(p * (1 - p) / max(mask.sum(), 1) + 1e-12)
    return [str(vocab[i]) for i in np.argsort(-z)[:n]]


def modularity(A, lab):
    import scipy.sparse as sp
    Z = sp.csr_matrix((np.ones(len(lab)), (np.arange(len(lab)), lab)))
    two_m = A.sum()
    within = (Z.T @ A @ Z).diagonal().sum()
    d = np.asarray(Z.T @ np.asarray(A.sum(1)).ravel()).ravel()
    return float(within / two_m - ((d / two_m) ** 2).sum())


def ncut_spectral(A, K, seed=SEED):
    """Baseline: normalized adjacency D^-1/2 A D^-1/2, row-normalized eigenvectors, k-means (Ng-Jordan-Weiss)."""
    import scipy.sparse as sp
    d = np.asarray(A.sum(1)).ravel()
    Dm = sp.diags(1 / np.sqrt(d))
    _, U = top_eigs(Dm @ A @ Dm, K)
    U /= np.linalg.norm(U, axis=1, keepdims=True)
    return kmeans(U, K, seed)


# ---------------- Stage 3: SCORE and choose K ----------------
K_CHOICES = list(range(4, 21))
REPS_K = 15


def chosen_k():
    return json.load(open(os.path.join(OUT, "stage2_k.json")))["chosen_k"]


def stability_all_K(Nb, k, reps, seed):
    """Subsample stability for every K in K_CHOICES; one eigendecomposition per subsample serves all K."""
    from sklearn.metrics import adjusted_rand_score as ARI
    n = len(Nb)
    rng = np.random.default_rng(seed)
    out = {K: [] for K in K_CHOICES}
    for r in range(reps):
        t0 = time.time()
        labs = []
        for _ in range(2):
            mask = rng.random(n) < 0.8
            A, nodes = knn_graph(Nb, k, mask)
            _, big = giant(A)
            lab = score_labels(A[big][:, big], K_CHOICES, seed + r)
            full = {}
            for K in K_CHOICES:
                full[K] = np.full(n, -1)
                full[K][nodes[big]] = lab[K]
            labs.append(full)
        for K in K_CHOICES:
            both = (labs[0][K] >= 0) & (labs[1][K] >= 0)
            out[K].append(float(ARI(labs[0][K][both], labs[1][K][both])))
        log(f"  repeat {r + 1}/{reps} ({time.time() - t0:.0f}s)")
    return out


def stage3():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import adjusted_rand_score as ARI

    k = chosen_k()
    Nb = neighbor_lists()
    A, _ = knn_graph(Nb, k)
    n = A.shape[0]
    deg = np.asarray(A.sum(1)).ravel()
    log(f"k = {k}: {n:,} nodes, {A.nnz // 2:,} edges")

    # 1. eigenvalues (elbow check)
    vals, vecs = top_eigs(A, 30)
    gaps = vals[1:-1] - vals[2:]                      # gap after the K-th eigenvalue, K = 2..29 (lambda_1 is the
    eig_K = int(np.argmax(gaps[:19]) + 2)             # degree/connectivity eigenvalue, so the search starts at K = 2)
    rel_gap = gaps / vals[1:-1]
    log("top eigenvalues:", np.round(vals[:12], 2).tolist(), "| largest gap at K =", eig_K)

    # 2. stability over K
    st = stability_all_K(Nb, k, REPS_K, SEED + 2000)
    means = [float(np.mean(st[K])) for K in K_CHOICES]
    ses = [float(np.std(st[K], ddof=1) / np.sqrt(REPS_K)) for K in K_CHOICES]
    near = within_2se(means, ses)
    K_star = min(K_CHOICES[i] for i in near)
    log("stability:", {K: round(m, 3) for K, m in zip(K_CHOICES, means)})
    log(f"within 2 SE of best: {[K_CHOICES[i] for i in near]}; chosen K = {K_star}")

    # 3. SCORE at K*, spectral baseline, cap share
    R, capped = score_ratios(vecs, K_star)
    lab = kmeans(R, K_star)
    order = np.argsort(-np.bincount(lab))
    lab = np.argsort(order)[lab]                      # community 0 = largest
    lab_nc = ncut_spectral(A, K_star)
    np.save(os.path.join(WORK, f"score_labels_K{K_star}.npy"), lab)
    X, vocab = word_matrix()
    comms = [dict(id=c, share=round(float((lab == c).mean()), 4), words=distinctive_words(X, vocab, lab == c, 10))
             for c in range(K_star)]
    for c in comms:
        log(f"  C{c['id']}: {100 * c['share']:.1f}%  {', '.join(c['words'][:8])}")

    save("stage3_score.json", dict(
        k=k, nodes=int(n), edges=int(A.nnz // 2),
        degree=dict(median=float(np.median(deg)), p99=float(np.percentile(deg, 99)), max=float(deg.max())),
        eigenvalues=np.round(vals, 3).tolist(), gaps=np.round(gaps, 3).tolist(),
        relative_gaps=np.round(rel_gap, 4).tolist(), largest_gap_K=eig_K,
        stability=dict(rule="smallest K within 2 SE of the most stable K; subsample stability = ARI between SCORE "
                            "labels on two 80 percent subsamples (graph rebuilt in each), 15 repeats",
                       K=K_CHOICES, mean=[round(m, 4) for m in means], se=[round(s, 4) for s in ses],
                       per_repeat={str(K): [round(x, 3) for x in st[K]] for K in K_CHOICES},
                       within_2se_of_best=[K_CHOICES[i] for i in near]),
        chosen_K=K_star, ratio_cap=dict(cap=round(float(np.log(n)), 2), share_of_posts_capped=round(capped, 5)),
        score=dict(modularity=round(modularity(A, lab), 4), communities=comms),
        baseline_spectral=dict(modularity=round(modularity(A, lab_nc), 4),
                               ari_vs_score=round(float(ARI(lab, lab_nc)), 4))))

    # figures
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(range(1, 31), vals, "o-", ms=4)
    ax[0].set(xlabel="index", ylabel="eigenvalue", title=f"Post network (k = {k}): top eigenvalues")
    ax[0].grid(alpha=.3)
    ax[1].errorbar(K_CHOICES, means, yerr=2 * np.array(ses), fmt="o-", capsize=3)
    ax[1].axvline(K_star, color="crimson", ls="--", lw=1)
    ax[1].set(xlabel="K", ylabel="subsample stability (ARI)", title=f"Stability by K (±2 SE); chosen K = {K_star}")
    ax[1].grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stage3_eigen_stability.png"), dpi=130)


# ---------------- Stage 4: Mixed-SCORE ----------------
def mixed_score(vals, vecs, K, trim=0.02, mult=10, seed=SEED):
    """Mixed-SCORE (Jin, Ke & Luo 2024): SCORE ratios -> vertex hunting (k-means with mult*K centers on the rows
    left after trimming the `trim` most extreme, then successive projection) -> barycentric coordinates ->
    b1 degree correction -> memberships Pi (n x K, rows sum to 1)."""
    from sklearn.cluster import KMeans
    from topicscore import barycentric, successive_projection
    R = score_ratios(vecs, K)[0]
    nr = np.linalg.norm(R, axis=1)
    keep = nr <= np.quantile(nr, 1 - trim) if trim > 0 else np.ones(len(R), bool)
    C = KMeans(mult * K, n_init=4, random_state=seed).fit(R[keep]).cluster_centers_
    V = C[successive_projection(C, K)]
    W = barycentric(R, V)
    b1 = 1 / np.sqrt(vals[0] + ((V ** 2) * vals[1:K]).sum(1))
    Pi = W / b1
    return Pi / Pi.sum(1, keepdims=True)


def purity_summary(Pi):
    K = Pi.shape[1]
    p = Pi.max(1)
    adj = (p - 1 / K) / (1 - 1 / K)                      # 0 = spread evenly over K types, 1 = a single type
    ent = -(Pi * np.log(np.clip(Pi, 1e-12, None))).sum(1) / np.log(K)
    return dict(mean_purity=round(float(p.mean()), 4), median_purity=round(float(np.median(p)), 4),
                share_no_majority=round(float((p < .5).mean()), 4), share_nearly_pure=round(float((p > .8).mean()), 4),
                mean_adjusted_purity=round(float(adj.mean()), 4), median_adjusted_purity=round(float(np.median(adj)), 4),
                share_adjusted_below_half=round(float((adj < .5).mean()), 4),
                mean_normalized_entropy=round(float(ent.mean()), 4))


def membership_agreement(P, Q):
    """Match columns of two membership matrices (Hungarian on correlation); mean matched correlation."""
    from scipy.optimize import linear_sum_assignment
    K = P.shape[1]
    C = np.corrcoef(P.T, Q.T)[:K, K:]
    r, c = linear_sum_assignment(-C)
    return round(float(C[r, c].mean()), 4)


def stage4():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    k = chosen_k()
    A, _ = knn_graph(neighbor_lists(), k)
    vals, vecs = top_eigs(A, max(K_CHOICES))
    log(f"k = {k}; eigendecomposition done")

    across = []
    keep_pi = {}
    for K in K_CHOICES:
        t0 = time.time()
        Pi = mixed_score(vals, vecs, K)
        hard = kmeans(score_ratios(vecs, K)[0], K)
        from scipy.optimize import linear_sum_assignment
        M = np.vstack([Pi[hard == c].mean(0) for c in range(K)])     # match vertices to hard communities
        rr, cc = linear_sum_assignment(-M)
        agree = float((np.argsort(cc)[Pi.argmax(1)] == hard).mean())   # vertex -> matched hard community
        row = dict(K=K, **purity_summary(Pi), top_type_agrees_with_hard_label=round(agree, 4))
        across.append(row)
        if K in (6, 12):
            keep_pi[K] = Pi
            np.save(os.path.join(WORK, f"mixed_Pi_K{K}.npy"), Pi.astype(np.float32))
        log(f"K={K}: mean purity {row['mean_purity']:.3f}, no-majority {row['share_no_majority']:.1%}, "
            f"nearly pure {row['share_nearly_pure']:.1%}, adjusted purity {row['mean_adjusted_purity']:.3f}, "
            f"agrees with hard {agree:.1%} ({time.time() - t0:.0f}s)")

    sens = {}
    for K in (6, 12):
        base = keep_pi[K]
        rows = []
        for trim in (0, 0.01, 0.02, 0.05):
            for mult in ((5, 10, 20) if trim == 0.02 else (10,)):
                Pi = base if (trim, mult) == (0.02, 10) else mixed_score(vals, vecs, K, trim, mult)
                rows.append(dict(trim=trim, small_clusters=f"{mult}K", **purity_summary(Pi),
                                 matched_membership_corr_vs_default=membership_agreement(base, Pi)))
                log(f"  K={K} trim={trim} clusters={mult}K: no-majority {rows[-1]['share_no_majority']:.1%}, "
                    f"corr vs default {rows[-1]['matched_membership_corr_vs_default']:.3f}")
        sens[str(K)] = rows

    grid = np.round(np.linspace(0, 1, 101), 2)
    curves = {str(K): [round(float((keep_pi[K].max(1) < t).mean()), 4) for t in grid] for K in (6, 12)}
    claim = all(r["share_no_majority"] > .5 for r in across)
    claim_adj = all(r["share_adjusted_below_half"] > .5 for r in across)
    save("stage4_mixed.json", dict(
        k=k, method="Mixed-SCORE: trim 2 percent, 10K k-means centers, successive projection, b1 correction",
        across_K=across, sensitivity=sens, purity_curve=dict(threshold=grid.tolist(), share_below=curves),
        preset_claim=dict(rule="globally mixed if most posts have purity < 0.5 at every K from 4 to 20",
                          holds=claim, holds_chance_adjusted=claim_adj)))
    log(f"pre-set claim (most posts < 0.5 at every K): {claim}; chance-adjusted version: {claim_adj}")

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.2))
    for K in (6, 12):
        ax[0].hist(keep_pi[K].max(1), bins=50, alpha=.55, label=f"K = {K}")
        ax[1].plot(grid, curves[str(K)], label=f"K = {K}")
    ax[0].axvline(.5, color="k", lw=.8, ls="--")
    ax[0].set(xlabel="purity (largest membership)", ylabel="posts", title="Mixed-SCORE purity")
    ax[1].axvline(.5, color="k", lw=.8, ls="--")
    ax[1].set(xlabel="threshold", ylabel="share of posts below", title="Purity curve")
    Ks = [r["K"] for r in across]
    ax[2].plot(Ks, [r["share_no_majority"] for r in across], "o-", label="no majority type (< 0.5)")
    ax[2].plot(Ks, [r["share_adjusted_below_half"] for r in across], "s-", label="chance-adjusted purity < 0.5")
    ax[2].plot(Ks, [r["share_nearly_pure"] for r in across], "^-", label="nearly pure (> 0.8)")
    ax[2].set(xlabel="K", ylabel="share of posts", title="Mixedness across K", ylim=(0, 1))
    for a_ in ax:
        a_.grid(alpha=.3)
        a_.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stage4_mixed.png"), dpi=130)


SETTINGS = [(0, 10), (0.01, 10), (0.02, 5), (0.02, 10), (0.02, 20), (0.05, 10)]   # (trim, small clusters per K)


def stage4b():
    """Mixed-SCORE sensitivity at every K (same six settings for every K)."""
    k = chosen_k()
    A, _ = knn_graph(neighbor_lists(), k)
    vals, vecs = top_eigs(A, max(K_CHOICES))
    rows = []
    for K in K_CHOICES:
        base = mixed_score(vals, vecs, K)
        res = []
        for trim, mult in SETTINGS:
            Pi = base if (trim, mult) == (0.02, 10) else mixed_score(vals, vecs, K, trim, mult)
            res.append(dict(trim=trim, small_clusters=f"{mult}K", **purity_summary(Pi),
                            corr_vs_default=membership_agreement(base, Pi)))
        nm = [r["share_no_majority"] for r in res]
        adj = [r["share_adjusted_below_half"] for r in res]
        pure = [r["share_nearly_pure"] for r in res]
        cor = [r["corr_vs_default"] for r in res]
        rows.append(dict(K=K, settings=res,
                         no_majority=dict(min=min(nm), median=float(np.median(nm)), max=max(nm)),
                         adjusted_below_half=dict(min=min(adj), median=float(np.median(adj)), max=max(adj)),
                         nearly_pure=dict(min=min(pure), max=max(pure)),
                         min_corr_vs_default=min(cor)))
        log(f"K={K}: no-majority {min(nm):.0%}-{max(nm):.0%} (median {np.median(nm):.0%}), nearly pure "
            f"{min(pure):.0%}-{max(pure):.0%}, min corr vs default {min(cor):.2f}")
    med_all = all(r["no_majority"]["median"] > .5 for r in rows)
    n_hold = sum(s["share_no_majority"] > .5 for r in rows for s in r["settings"])
    save("stage4b_mixed_sensitivity.json", dict(
        k=k, settings=[dict(trim=t, small_clusters=f"{m}K") for t, m in SETTINGS], across_K=rows,
        summary=dict(median_setting_majority_mixed_at_every_K=med_all,
                     runs_with_majority_mixed=f"{n_hold}/{len(rows) * len(SETTINGS)}",
                     stable_K=[r["K"] for r in rows if r["min_corr_vs_default"] >= .95])))
    log(f"median setting: most posts mixed at every K = {med_all}; runs with most posts mixed {n_hold}/"
        f"{len(rows) * len(SETTINGS)}; K with all settings corr >= 0.95: "
        f"{[r['K'] for r in rows if r['min_corr_vs_default'] >= .95]}")


# ---------------- Stage 5: Topic-SCORE ----------------
CUTOFFS = [0.0005, 0.001, 0.002, 0.005]   # min share of posts a word must appear in
K_FOR_CUT = [8, 12, 16]
REPS_T = 15


def count_matrix(min_share):
    """Word counts (not binary) with the team's word rules; Topic-SCORE takes counts."""
    import scipy.sparse as sp
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer
    px, pv = os.path.join(BASE, f"C_{min_share:g}.npz"), os.path.join(BASE, f"Cvocab_{min_share:g}.npy")
    if os.path.exists(px):
        return sp.load_npz(px).tocsr(), np.load(pv, allow_pickle=True)
    df = corpus()
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC),
                          min_df=int(np.ceil(min_share * len(df))), max_df=0.5)
    X = vec.fit_transform(df.low.values).tocsr().astype(np.float32)
    vocab = vec.get_feature_names_out()
    sp.save_npz(px, X)
    np.save(pv, vocab)
    return X, vocab


def fit_topics(D, K, seed=0, trim=0.02):
    """Topic-SCORE with trimmed vertex hunting (drop the 2 percent most extreme word rows before k-means
    denoising, as in the pilot; otherwise single oddball words become topics)."""
    import topicscore as ts
    orig = ts.vertex_hunt

    def trimmed(R, K_, n_clusters=None, seed=0, weights=None):
        nr = np.linalg.norm(R, axis=1)
        return orig(R[nr <= np.quantile(nr, 1 - trim)], K_, n_clusters=n_clusters, seed=seed)

    ts.vertex_hunt = trimmed
    try:
        return ts.topic_score(D, K, n_clusters=10 * K, seed=seed)
    finally:
        ts.vertex_hunt = orig


def topic_stability(D, Ks, reps, seed):
    """Split posts into random halves, fit each, mean matched cosine between the halves' topics."""
    from topicscore import match_topics
    n = D.shape[1]
    rng = np.random.default_rng(seed)
    out = {K: [] for K in Ks}
    for r in range(reps):
        perm = rng.permutation(n)
        h1, h2 = perm[: n // 2], perm[n // 2:]
        for K in Ks:
            A1 = fit_topics(D[:, h1], K, seed + r)
            A2 = fit_topics(D[:, h2], K, seed + r)
            out[K].append(float(match_topics(A1, A2)[1].mean()))
    return out


def describe_topics(A, vocab, n=12):
    share = A / A.sum(1, keepdims=True)
    out = []
    for t in range(A.shape[1]):
        top = vocab[np.argsort(-A[:, t])[:n]]
        anchor = vocab[np.argsort(-(share[:, t] * np.sqrt(A[:, t])))[:n]]
        out.append(dict(topic=t, top_words=[str(w) for w in top], anchor_words=[str(w) for w in anchor]))
    return out


def stage5():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from topicscore import estimate_W

    # A. vocabulary cutoff
    cut_rows = []
    for c in CUTOFFS:
        t0 = time.time()
        X, vocab = count_matrix(c)
        D = X.T.tocsc()
        st = topic_stability(D, K_FOR_CUT, REPS_T, SEED + 3000)
        per_rep = np.mean([st[K] for K in K_FOR_CUT], axis=0)
        cut_rows.append(dict(min_share=c, min_posts=int(np.ceil(c * X.shape[0])), vocab=int(len(vocab)),
                             stability_by_K={str(K): [round(x, 3) for x in st[K]] for K in K_FOR_CUT},
                             stability_mean=round(float(per_rep.mean()), 4),
                             stability_se=round(float(per_rep.std(ddof=1) / np.sqrt(REPS_T)), 4)))
        log(f"cutoff {c:.2%} (>= {cut_rows[-1]['min_posts']} posts, vocab {len(vocab):,}): stability "
            f"{per_rep.mean():.3f} +- {cut_rows[-1]['stability_se']:.3f} ({time.time() - t0:.0f}s)")
    near = within_2se([r["stability_mean"] for r in cut_rows], [r["stability_se"] for r in cut_rows])
    cut = min(CUTOFFS[i] for i in near)
    log(f"cutoffs within 2 SE of best: {[CUTOFFS[i] for i in near]}; chosen {cut:.2%}")

    # B. stability over K at the chosen cutoff
    X, vocab = count_matrix(cut)
    D = X.T.tocsc()
    st = topic_stability(D, K_CHOICES, REPS_T, SEED + 4000)
    means = [float(np.mean(st[K])) for K in K_CHOICES]
    ses = [float(np.std(st[K], ddof=1) / np.sqrt(REPS_T)) for K in K_CHOICES]
    nearK = [K_CHOICES[i] for i in within_2se(means, ses)]
    log("topic stability by K:", {K: round(m, 3) for K, m in zip(K_CHOICES, means)})
    log(f"K within 2 SE of best: {nearK}")

    # scree (singular values) for the elbow check
    import topicscore as ts
    sing = np.array(ts.topic_score(D, 30, return_all=True)["sing"])   # top 30 singular values

    # C. full fits at K = 6 and 12
    fits = {}
    for K in (6, 12):
        A = fit_topics(D, K, 0)
        W = estimate_W(D, A).T                                  # posts x K
        np.savez(os.path.join(BASE, f"topics_K{K}.npz"), A=A, W=W.astype(np.float32), vocab=vocab)
        desc = describe_topics(A, vocab)
        for t, d_ in enumerate(desc):
            d_["avg_weight"] = round(float(W[:, t].mean()), 4)
            d_["share_largest"] = round(float((W.argmax(1) == t).mean()), 4)
        fits[str(K)] = desc
        log(f"K={K} topics:")
        for d_ in desc:
            log(f"  T{d_['topic']} ({d_['avg_weight']:.1%}): {', '.join(d_['anchor_words'][:8])}")

    save("stage5_topics.json", dict(
        word_rules="team tokenizer + GENERIC stop list (src/course_methods_check.py on main); max_df 0.5",
        cutoff=dict(rule="smallest min-share whose split-half topic stability (mean matched cosine, averaged over "
                         "K = 8, 12, 16; 15 repeats) is within 2 SE of the best", grid=cut_rows,
                    within_2se_of_best=[CUTOFFS[i] for i in near], chosen=cut),
        vocab=int(len(vocab)), singular_values=np.round(sing[:30], 3).tolist(),
        stability_by_K=dict(K=K_CHOICES, mean=[round(m, 4) for m in means], se=[round(s, 4) for s in ses],
                            within_2se_of_best=nearK, smallest_within_2se=min(nearK),
                            K12_within=12 in nearK, K6_within=6 in nearK),
        topics=fits))

    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(range(1, len(sing[:30]) + 1), sing[:30], "o-", ms=4)
    ax[0].set(xlabel="index", ylabel="singular value", title="Topic-SCORE singular values")
    ax[1].errorbar(K_CHOICES, means, yerr=2 * np.array(ses), fmt="o-", capsize=3)
    ax[1].set(xlabel="K", ylabel="split-half topic match (cosine)", title="Topic stability by K (±2 SE)")
    for a_ in ax:
        a_.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stage5_topics.png"), dpi=130)



# ---------------- Stage 5b: refit topics at the team default cutoff (0.2%) ----------------
def stage5b(cut=0.002):
    """User decision after Stage 5: the stability rule ran to the edge of the cutoff grid because smaller
    vocabularies are trivially easier to reproduce, so use the team default 0.2% (bracketed by the grid).
    Repeats Stage 5 parts B and C at 0.2%; the 0.5% fits are kept with a _cut0.005 suffix."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import topicscore as ts
    from topicscore import estimate_W
    for K in (6, 12):
        old, keep = os.path.join(BASE, f"topics_K{K}.npz"), os.path.join(BASE, f"topics_K{K}_cut0.005.npz")
        if os.path.exists(old) and not os.path.exists(keep):
            os.rename(old, keep)
    X, vocab = count_matrix(cut)
    D = X.T.tocsc()
    st = topic_stability(D, K_CHOICES, REPS_T, SEED + 4000)
    means = [float(np.mean(st[K])) for K in K_CHOICES]
    ses = [float(np.std(st[K], ddof=1) / np.sqrt(REPS_T)) for K in K_CHOICES]
    nearK = [K_CHOICES[i] for i in within_2se(means, ses)]
    log("topic stability by K:", {K: round(m, 3) for K, m in zip(K_CHOICES, means)})
    log(f"K within 2 SE of best: {nearK}")
    sing = np.array(ts.topic_score(D, 30, return_all=True)["sing"])
    fits = {}
    for K in (6, 12):
        A = fit_topics(D, K, 0)
        W = estimate_W(D, A).T
        np.savez(os.path.join(BASE, f"topics_K{K}.npz"), A=A, W=W.astype(np.float32), vocab=vocab)
        desc = describe_topics(A, vocab)
        for t, d_ in enumerate(desc):
            d_["avg_weight"] = round(float(W[:, t].mean()), 4)
            d_["share_largest"] = round(float((W.argmax(1) == t).mean()), 4)
        fits[str(K)] = desc
        log(f"K={K} topics:")
        for d_ in desc:
            log(f"  T{d_['topic']} ({d_['avg_weight']:.1%}): {', '.join(d_['anchor_words'][:8])}")
    # how much did the cutoff change the topics? match 0.2% topics to the 0.5% ones on shared words
    from topicscore import match_topics
    vs_05 = {}
    for K in (6, 12):
        old = np.load(os.path.join(BASE, f"topics_K{K}_cut0.005.npz"), allow_pickle=True)
        new_ = np.load(os.path.join(BASE, f"topics_K{K}.npz"), allow_pickle=True)
        common = sorted(set(old["vocab"]) & set(new_["vocab"]))
        io = {w: i for i, w in enumerate(old["vocab"])}
        inn = {w: i for i, w in enumerate(new_["vocab"])}
        Ao = old["A"][[io[w] for w in common]]
        An = new_["A"][[inn[w] for w in common]]
        vs_05[str(K)] = [round(float(x), 3) for x in match_topics(Ao / Ao.sum(0), An / An.sum(0))[1]]
        log(f"K={K}: matched cosine 0.2% vs 0.5% topics: {vs_05[str(K)]}")
    save("stage5b_topics_cut0.2.json", dict(
        cutoff=dict(chosen=cut, why=("team default (src/course_methods_check.py); the 2-SE stability rule chose "
                                     "the grid edge 0.5% because stability rises as words are dropped"),
                    rule_choice_was=0.005),
        vocab=int(len(vocab)), singular_values=np.round(sing[:30], 3).tolist(),
        stability_by_K=dict(K=K_CHOICES, mean=[round(m, 4) for m in means], se=[round(s, 4) for s in ses],
                            within_2se_of_best=nearK),
        topics=fits, matched_cosine_vs_cut0005=vs_05))
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(range(1, 31), sing[:30], "o-", ms=4)
    ax[0].set(xlabel="index", ylabel="singular value", title="Topic-SCORE singular values (cutoff 0.2%)")
    ax[1].errorbar(K_CHOICES, means, yerr=2 * np.array(ses), fmt="o-", capsize=3)
    ax[1].set(xlabel="K", ylabel="split-half topic match (cosine)", title="Topic stability by K (±2 SE)")
    for a_ in ax:
        a_.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stage5b_topics_cut0.2.png"), dpi=130)


# ---------------- Stage 6: word network (PPMI) ----------------
V_GRID = [1000, 2000, 3000]          # most common words kept (by number of posts)
KW_GRID = [10, 20, 30]               # strongest links kept per word
MIN_CO = 60                          # precision rule: SE of a log ratio ~ 1/sqrt(count); 60 posts -> +-0.13
K_FOR_W = [8, 12, 16]
REPS_W = 10


def ppmi(Xb, min_count=MIN_CO):
    """Positive PMI between words: log P(both) / (P(a) P(b)), using post-level co-occurrence.
    Pairs seen together in fewer than min_count posts are set to 0 (too noisy)."""
    C = (Xb.T @ Xb).toarray().astype(np.float64)
    n = Xb.shape[0]
    d = np.diag(C).copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        P = np.log(C * n / np.outer(d, d))
    P[(C < min_count) | ~np.isfinite(P)] = 0
    np.fill_diagonal(P, 0)
    return np.clip(P, 0, None)


def word_graph(P, k):
    """Each word links to its k highest-PPMI partners (only positive ones); symmetrized with the 'either' rule."""
    import scipy.sparse as sp
    V = P.shape[0]
    nb = np.argsort(-P, axis=1)[:, :k]
    ok = np.take_along_axis(P, nb, 1) > 0
    rows = np.repeat(np.arange(V), k)[ok.ravel()]
    A = sp.csr_matrix((np.ones(ok.sum()), (rows, nb.ravel()[ok.ravel()])), shape=(V, V))
    return ((A + A.T) > 0).astype(np.float64).tocsr()


def word_stability(Xv, k, Ks, reps, seed, frac=0.8):
    """Two random 80% subsamples of POSTS; rebuild PPMI and the word graph in each; SCORE on the giant
    component; ARI between the two word labelings on the words both contain."""
    from sklearn.metrics import adjusted_rand_score as ARI
    n, V = Xv.shape
    rng = np.random.default_rng(seed)
    out = {K: [] for K in Ks}
    for r in range(reps):
        labs = []
        for _ in range(2):
            m = rng.random(n) < frac
            A = word_graph(ppmi(Xv[m]), k)
            _, big = giant(A)
            lab = score_labels(A[big][:, big], Ks, seed + r)
            full = {K: np.full(V, -1) for K in Ks}
            for K in Ks:
                full[K][np.where(big)[0]] = lab[K]
            labs.append(full)
        for K in Ks:
            both = (labs[0][K] >= 0) & (labs[1][K] >= 0)
            out[K].append(float(ARI(labs[0][K][both], labs[1][K][both])))
    return out


def stage6():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import adjusted_rand_score as ARI, normalized_mutual_info_score as NMI
    X, vocab = word_matrix(0.002)                       # binary, team rules, cutoff 0.2%
    Xb = (X > 0).astype(np.float32).tocsr()
    dfreq = np.asarray(Xb.sum(0)).ravel()
    order = np.argsort(-dfreq)
    log(f"posts {Xb.shape[0]:,}, vocab {len(vocab):,}")

    # A. grid over (V, k): connectivity + split-sample stability
    rows = []
    for V in V_GRID:
        cols = order[:V]
        Xv = Xb[:, cols].tocsr()
        P = ppmi(Xv)
        for k in KW_GRID:
            t0 = time.time()
            A = word_graph(P, k)
            nc, big = giant(A)
            st = word_stability(Xv, k, K_FOR_W, REPS_W, SEED + 5000 + V + k)
            per = np.mean([st[K] for K in K_FOR_W], axis=0)
            deg = np.asarray(A.sum(1)).ravel()
            rows.append(dict(V=V, k=k, giant_share=round(float(big.mean()), 4), components=int(nc),
                             edges=int(A.nnz // 2), median_degree=float(np.median(deg)),
                             share_pairs_kept=round(float((P > 0).mean()), 4),
                             stability_by_K={str(K): [round(x, 3) for x in st[K]] for K in K_FOR_W},
                             stability_mean=round(float(per.mean()), 4),
                             stability_se=round(float(per.std(ddof=1) / np.sqrt(REPS_W)), 4)))
            log(f"V={V} k={k}: giant {big.mean():.1%}, edges {A.nnz // 2:,}, stability "
                f"{per.mean():.3f} +- {rows[-1]['stability_se']:.3f} ({time.time() - t0:.0f}s)")
    near = within_2se([r["stability_mean"] for r in rows], [r["stability_se"] for r in rows])
    cand = [rows[i] for i in near]
    pick = min(cand, key=lambda r: (r["V"], r["k"]))
    V, k = pick["V"], pick["k"]
    log(f"within 2 SE of best: {[(r['V'], r['k']) for r in cand]}; chosen V={V}, k={k}")

    # B. at the chosen (V, k): eigenvalues and stability over K
    cols = order[:V]
    Xv = Xb[:, cols].tocsr()
    vv = vocab[cols]
    A = word_graph(ppmi(Xv), k)
    _, big = giant(A)
    Ab = A[big][:, big].tocsr()
    words = vv[big]
    vals, vecs = top_eigs(Ab, 30)
    stK = word_stability(Xv, k, K_CHOICES, REPS_W, SEED + 6000)
    means = [float(np.mean(stK[K])) for K in K_CHOICES]
    ses = [float(np.std(stK[K], ddof=1) / np.sqrt(REPS_W)) for K in K_CHOICES]
    nearK = [K_CHOICES[i] for i in within_2se(means, ses)]
    log("eigenvalues:", np.round(vals[:12], 2).tolist())
    log("word-community stability by K:", {K: round(m, 3) for K, m in zip(K_CHOICES, means)})
    log(f"K within 2 SE of best: {nearK}")

    # C. communities at K = 6 and 12, compared with Topic-SCORE (0.2%) and a spectral baseline
    wf = dfreq[cols][big]
    fits = {}
    for K in (6, 12):
        lab = kmeans(score_ratios(vecs, K)[0], K)
        nl = ncut_spectral(Ab, K)
        T = np.load(os.path.join(BASE, f"topics_K{K}.npz"), allow_pickle=True)
        tv = {str(w): i for i, w in enumerate(T["vocab"])}
        At = T["A"] / T["A"].sum(0)
        tlab = np.array([int(At[tv[str(w)]].argmax()) if str(w) in tv else -1 for w in words])
        has = tlab >= 0
        comms = []
        for c in np.argsort(-np.bincount(lab, minlength=K)):
            m = lab == c
            tc = np.bincount(tlab[m & has], minlength=K)
            comms.append(dict(size=int(m.sum()),
                              hub_words=[str(w) for w in words[m][np.argsort(-wf[m])[:15]]],
                              main_topic=int(tc.argmax()), main_topic_share=round(float(tc.max() / max(tc.sum(), 1)), 3)))
        fits[str(K)] = dict(modularity_score=round(modularity(Ab, lab), 3),
                            modularity_spectral=round(modularity(Ab, nl), 3),
                            ari_score_vs_spectral=round(float(ARI(lab, nl)), 3),
                            ari_vs_topics=round(float(ARI(lab[has], tlab[has])), 3),
                            nmi_vs_topics=round(float(NMI(lab[has], tlab[has])), 3),
                            words_in_topic_vocab=int(has.sum()), communities=comms)
        np.savez(os.path.join(BASE, f"word_comms_K{K}.npz"), words=words, lab=lab, spectral=nl)
        f = fits[str(K)]
        log(f"K={K}: modularity SCORE {f['modularity_score']} vs spectral {f['modularity_spectral']}; "
            f"ARI vs spectral {f['ari_score_vs_spectral']}; vs topics ARI {f['ari_vs_topics']} NMI {f['nmi_vs_topics']}")
        for c in comms:
            log(f"   {c['size']:4d} words, topic T{c['main_topic']} ({c['main_topic_share']:.0%}): {', '.join(c['hub_words'][:10])}")

    save("stage6_words.json", dict(
        rules=dict(words="binary post x word matrix, team tokenizer/stop list, cutoff 0.2%, max_df 0.5",
                   link_strength="positive PMI from post-level co-occurrence",
                   min_cooccurrence=(f"{MIN_CO} posts: SE of a log ratio is about 1/sqrt(count), so 60 posts gives "
                                     "about +-0.13; fixed by precision, not tuned"),
                   choice=("smallest V, then smallest k, whose split-sample stability (ARI of SCORE word "
                           f"communities, averaged over K = {K_FOR_W}; {REPS_W} repeats of two 80 percent post "
                           "subsamples) is within 2 SE of the best")),
        grid=rows, within_2se_of_best=[[r["V"], r["k"]] for r in cand], chosen=dict(V=V, k=k),
        giant_words=int(big.sum()), edges=int(Ab.nnz // 2),
        eigenvalues=np.round(vals, 3).tolist(),
        stability_by_K=dict(K=K_CHOICES, mean=[round(m, 4) for m in means], se=[round(s, 4) for s in ses],
                            within_2se_of_best=nearK),
        fits=fits))

    fig, ax = plt.subplots(1, 3, figsize=(16, 4))
    for V_ in V_GRID:
        rr = [r for r in rows if r["V"] == V_]
        ax[0].errorbar([r["k"] for r in rr], [r["stability_mean"] for r in rr],
                       yerr=[2 * r["stability_se"] for r in rr], fmt="o-", capsize=3, label=f"V={V_}")
    ax[0].set(xlabel="links per word k", ylabel="split-sample ARI", title="Word network: choosing V and k (±2 SE)")
    ax[0].legend()
    ax[1].plot(range(1, 31), vals, "o-", ms=4)
    ax[1].set(xlabel="index", ylabel="eigenvalue", title=f"Word graph eigenvalues (V={V}, k={k})")
    ax[2].errorbar(K_CHOICES, means, yerr=2 * np.array(ses), fmt="o-", capsize=3)
    ax[2].set(xlabel="K", ylabel="split-sample ARI", title="Word-community stability by K (±2 SE)")
    for a_ in ax:
        a_.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stage6_words.png"), dpi=130)


# ---------------- Stage 7: do the three views agree? ----------------
N_SHUFFLE = 200          # shuffle baseline: 99th percentile of the statistic under random relabeling of posts/words


def _corr(A, B):
    """Pearson correlations between the columns of A (n x a) and B (n x b)."""
    A = (A - A.mean(0)) / (A.std(0) + 1e-12)
    B = (B - B.mean(0)) / (B.std(0) + 1e-12)
    return A.T @ B / len(A)


def _mutual(C):
    """Pairs (i, j) where j is i's best match AND i is j's best match (by the largest entry of C)."""
    return {(i, int(C[i].argmax())) for i in range(C.shape[0]) if int(C[:, C[i].argmax()].argmax()) == i}


def stage7():
    """Agreement between post types (SCORE K=4), blends (Mixed-SCORE K=12), themes (Topic-SCORE K=6/12) and
    word communities (K=12), each against a shuffle baseline and next to the method's own reproducibility.
    A theme counts as recovered by a view only if the two are each other's best match (mutual best match)
    AND the match beats the 99th percentile of the shuffle baseline. Both rules fixed before running."""
    from sklearn.metrics import adjusted_rand_score as ARI, normalized_mutual_info_score as NMI
    rng = np.random.default_rng(SEED + 7000)
    lab4 = np.load(os.path.join(WORK, "score_labels_K4.npy"))
    p4 = os.path.join(WORK, "mixed_Pi_K4.npy")
    if not os.path.exists(p4):
        A, _ = knn_graph(neighbor_lists(), chosen_k())
        vals, vecs = top_eigs(A, max(K_CHOICES))
        np.save(p4, mixed_score(vals, vecs, 4))
    Pi12 = np.load(os.path.join(WORK, "mixed_Pi_K12.npy"))
    T = {K: np.load(os.path.join(BASE, f"topics_K{K}.npz"), allow_pickle=True) for K in (6, 12)}
    W = {K: T[K]["W"].astype(np.float64) for K in T}
    n = len(lab4)
    out = {}

    # A. hard partitions: ARI / NMI vs shuffle baseline
    hard = {}
    pairs = [("post_types_K4", lab4, "topics_K6", W[6].argmax(1)), ("post_types_K4", lab4, "topics_K12", W[12].argmax(1)),
             ("blends_K12", Pi12.argmax(1), "topics_K12", W[12].argmax(1))]
    for a, la, b, lb in pairs:
        sh = [(ARI(la, p), NMI(la, p)) for p in (rng.permutation(lb) for _ in range(N_SHUFFLE // 4))]
        sh = np.array(sh)
        hard[f"{a}_vs_{b}"] = dict(ari=round(float(ARI(la, lb)), 4), nmi=round(float(NMI(la, lb)), 4),
                                   shuffle_p99_ari=round(float(np.quantile(sh[:, 0], .99)), 4),
                                   shuffle_p99_nmi=round(float(np.quantile(sh[:, 1], .99)), 4))
        log(f"{a} vs {b}: ARI {hard[f'{a}_vs_{b}']['ari']}, NMI {hard[f'{a}_vs_{b}']['nmi']} "
            f"(shuffle p99 {hard[f'{a}_vs_{b}']['shuffle_p99_ari']}, {hard[f'{a}_vs_{b}']['shuffle_p99_nmi']})")
    s3 = json.load(open(os.path.join(OUT, "stage3_score.json")))
    out["hard"] = hard
    out["ceiling"] = dict(note="each method agreeing with itself on random subsamples (from Stages 3, 5, 6)",
                          post_types_K4_ari=s3["stability"]["mean"][s3["stability"]["K"].index(4)])

    # B. post-level matches: topic weights vs post-type indicators and vs blend shares
    def post_match(M, name):
        C = _corr(W[12], M)                                   # topics x groups
        null = []
        for _ in range(N_SHUFFLE):
            null.append(np.abs(_corr(W[12], M[rng.permutation(n)])).max())
        thr = float(np.quantile(null, .99))
        mut = _mutual(C)
        log(f"{name}: shuffle p99 of max |r| = {thr:.4f}; mutual best matches {sorted(mut)}")
        return C, thr, mut
    C4, thr4, mut4 = post_match(np.eye(4)[lab4], "post types K4")
    C12, thr12, mut12 = post_match(Pi12, "blends K12")

    # C. word-level matches: where each topic's anchor words sit in the word network
    z = np.load(os.path.join(BASE, "word_comms_K12.npz"), allow_pickle=True)
    wlab = {str(w): int(l) for w, l in zip(z["words"], z["lab"])}
    rank = np.argsort(np.argsort(-np.bincount(z["lab"], minlength=12)))        # same numbering as stage6_words.json
    A12, voc = T[12]["A"], T[12]["vocab"]
    share = A12 / A12.sum(1, keepdims=True)
    anchors = []
    for t in range(12):
        order = np.argsort(-(share[:, t] * np.sqrt(A12[:, t])))
        anchors.append([str(voc[i]) for i in order if str(voc[i]) in wlab][:20])
    def overlap(lab_of):
        S = np.zeros((12, 12))
        for t, ws in enumerate(anchors):
            for w in ws:
                S[t, lab_of[w]] += 1 / len(ws)
        return S
    words_list = list(wlab)
    labs_arr = np.array([int(rank[wlab[w]]) for w in words_list])
    base = np.bincount(labs_arr, minlength=12) / len(labs_arr)                  # share of all words in each community
    Sw_raw = overlap({w: int(rank[l]) for w, l in wlab.items()})
    Sw = Sw_raw - base                                                           # excess over community size
    null = [(overlap(dict(zip(words_list, rng.permutation(labs_arr)))) - base).max() for _ in range(N_SHUFFLE)]
    thrw = float(np.quantile(null, .99))
    mutw = _mutual(Sw)
    log(f"word communities: shuffle p99 of max excess share = {thrw:.3f}; mutual best matches {sorted(mutw)}")

    # D. shared-themes table (one row per K=12 topic)
    s5 = json.load(open(os.path.join(OUT, "stage5b_topics_cut0.2.json")))
    s6 = json.load(open(os.path.join(OUT, "stage6_words.json")))
    X, vocab = word_matrix()
    rows = []
    for t in range(12):
        b4, b12, bw = int(C4[t].argmax()), int(C12[t].argmax()), int(Sw[t].argmax())
        row = dict(topic=t, anchor_words=s5["topics"]["12"][t]["anchor_words"][:8],
                   avg_weight=s5["topics"]["12"][t]["avg_weight"],
                   post_type=dict(best=b4, r=round(float(C4[t, b4]), 3), recovered=bool((t, b4) in mut4 and C4[t, b4] > thr4)),
                   blend_corner=dict(best=b12, r=round(float(C12[t, b12]), 3),
                                     corner_words=distinctive_words(X, vocab, Pi12[:, b12] > .5, 6),
                                     recovered=bool((t, b12) in mut12 and C12[t, b12] > thr12)),
                   word_community=dict(best=bw, share=round(float(Sw_raw[t, bw]), 3), excess=round(float(Sw[t, bw]), 3),
                                       expected=round(float(base[bw]), 3),
                                       hub_words=s6["fits"]["12"]["communities"][bw]["hub_words"][:6],
                                       recovered=bool((t, bw) in mutw and Sw[t, bw] > thrw)))
        row["views_recovering"] = 1 + sum(int(row[v]["recovered"]) for v in ("post_type", "blend_corner", "word_community"))
        rows.append(row)
        log(f"T{t:2d} {', '.join(row['anchor_words'][:5]):45s} type C{b4} r={C4[t, b4]:.2f}{'*' if row['post_type']['recovered'] else ' '}"
            f" corner {b12} r={C12[t, b12]:.2f}{'*' if row['blend_corner']['recovered'] else ' '}"
            f" words W{bw} {Sw_raw[t, bw]:.0%} (+{Sw[t, bw]:.0%}){'*' if row['word_community']['recovered'] else ' '}  -> {row['views_recovering']}/4")

    # E. the odd topic: what the posts that load on it look like (aggregates only)
    df = corpus()
    odd = {}
    for K, t in ((12, int(np.argmin(W[12].mean(0)))), (6, int(np.argmin(W[6].mean(0))))):
        w = W[K][:, t]
        top = np.argsort(-w)[:200]
        m = np.zeros(n, bool)
        m[top] = True
        odd[f"K{K}"] = dict(topic=t, avg_weight=round(float(w.mean()), 5), posts_with_weight_over_half=int((w > .5).sum()),
                            top200_median_words=float(np.median(df.n_words.values[top])),
                            top200_distinctive_words=distinctive_words(X, vocab, m, 12),
                            top200_share_by_post_type=np.round(np.bincount(lab4[top], minlength=4) / 200, 3).tolist(),
                            top200_distinct_authors=len(set(df.author_key.values[top])))
        log(f"odd topic K={K} T{t}: {odd[f'K{K}']}")
        for i in top[:8]:
            print("   ·", df.text.values[i][:160].replace("\n", " "))       # console only, never saved

    save("stage7_agreement.json", dict(
        rules=dict(recovered="mutual best match AND above the 99th percentile of a 200-draw shuffle baseline",
                   post_level="Pearson r between Topic-SCORE K=12 weights and post-type indicators / Mixed-SCORE K=12 shares",
                   word_level="share of a topic's 20 anchor words (within the 1,000-word network) in each word community, minus that community's share of all 1,000 words"),
        hard=hard, ceiling=out["ceiling"],
        shuffle_p99=dict(post_types=round(thr4, 4), blends=round(thr12, 4), word_communities=round(thrw, 3)),
        themes=rows, odd_topic=odd))


# ---------------- Stage 8: robustness (one post per author; early vs late years) ----------------
REPS_ROBUST = 10


def subset_neighbors(nodes, kmax=50):
    """Exact top-kmax cosine neighbors computed inside a subset of posts (local indices). kmax=50 leaves
    about 40 in-sample neighbors inside each 80% stability subsample, enough for k = 20."""
    E = np.load(os.path.join(WORK, "emb.npy"), mmap_mode="r")
    Es = np.ascontiguousarray(E[nodes], np.float32)
    m = len(Es)
    Nb = np.zeros((m, kmax), np.int32)
    with np.errstate(all="ignore"):
        for s in range(0, m, 1024):
            S = Es[s:s + 1024] @ Es.T
            r = np.arange(len(S))
            S[r, np.arange(s, s + len(S))] = -np.inf
            top = np.argpartition(-S, kmax, axis=1)[:, :kmax]
            Nb[s:s + 1024] = top[r[:, None], np.argsort(-S[r[:, None], top], axis=1)]
    return Nb


def robust_variant(name, nodes, lab_full, X, vocab):
    """Rerun Stages 2-4 decisions on a subset of posts with the same rules; compare with the full-data result."""
    from scipy.optimize import linear_sum_assignment
    from sklearn.metrics import adjusted_rand_score as ARI
    t0 = time.time()
    k = chosen_k()
    Nb = subset_neighbors(nodes)
    A, _ = knn_graph(Nb, k)
    nc, big = giant(A)
    deg = np.asarray(A.sum(1)).ravel()
    vals, vecs = top_eigs(A, 30)
    gaps = vals[1:-1] - vals[2:]
    eig_K = int(np.argmax(gaps[:19]) + 2)
    log(f"[{name}] {len(nodes):,} posts, giant {big.mean():.2%}, largest eigengap at K = {eig_K} "
        f"(gap {gaps[eig_K - 2]:.2f}, next largest {np.sort(gaps[:19])[-2]:.2f}) ({time.time() - t0:.0f}s)")

    st = stability_all_K(Nb, k, REPS_ROBUST, SEED + 8100 + len(nodes) % 997)
    means = [float(np.mean(st[K])) for K in K_CHOICES]
    ses = [float(np.std(st[K], ddof=1) / np.sqrt(REPS_ROBUST)) for K in K_CHOICES]
    near = [K_CHOICES[i] for i in within_2se(means, ses)]
    log(f"[{name}] stability by K: {dict(zip(K_CHOICES, np.round(means, 3)))}; within 2 SE: {near}")

    # SCORE at K = 4 (the main-text K) and agreement with the full-data types on the same posts
    lab = kmeans(score_ratios(vecs, 4)[0], 4)
    full = lab_full[nodes]
    M = np.array([[np.sum((lab == a) & (full == b)) for b in range(4)] for a in range(4)])
    ra, cb = linear_sum_assignment(-M)
    to_full = dict(zip(ra, cb))                                    # variant community -> matched full-data type
    types = []
    for a in range(4):
        b = to_full[a]
        m = lab == a
        types.append(dict(matched_full_type=int(b), share=round(float(m.mean()), 4),
                          full_share_same_posts=round(float((full == b).mean()), 4),
                          jaccard=round(float(M[a, b] / (m.sum() + (full == b).sum() - M[a, b])), 3),
                          words=distinctive_words(X[nodes], vocab, m, 8)))
    types.sort(key=lambda t: t["matched_full_type"])

    # Mixed-SCORE across K (default setting): does the coarse-vs-fine pattern hold?
    vals20, vecs20 = vals[:20], vecs[:, :20]
    mix = []
    for K in K_CHOICES:
        s = purity_summary(mixed_score(vals20, vecs20, K))
        mix.append(dict(K=K, share_no_majority=s["share_no_majority"], share_nearly_pure=s["share_nearly_pure"],
                        mean_purity=s["mean_purity"]))
    hi = [r["share_no_majority"] for r in mix if r["K"] >= 8]
    res = dict(posts=int(len(nodes)), giant_share=round(float(big.mean()), 5), components=int(nc),
               degree_median=float(np.median(deg)), eigenvalues=np.round(vals[:20], 3).tolist(),
               largest_gap_K=eig_K, stability=dict(K=K_CHOICES, mean=[round(m, 4) for m in means],
                                                   se=[round(s, 4) for s in ses], within_2se_of_best=near,
                                                   chosen_K=min(near), repeats=REPS_ROBUST),
               K4=dict(ari_vs_full=round(float(ARI(lab, full)), 4), types=types),
               mixed=dict(across_K=mix, K4_no_majority=mix[0]["share_no_majority"],
                          K4_nearly_pure=mix[0]["share_nearly_pure"],
                          K8plus_no_majority_range=[min(hi), max(hi)]),
               seconds=round(time.time() - t0))
    log(f"[{name}] K=4 ARI vs full {res['K4']['ari_vs_full']}; types: " +
        "; ".join(f"{t['share']:.1%} ({', '.join(t['words'][:4])}) J={t['jaccard']}" for t in types))
    log(f"[{name}] Mixed-SCORE: K=4 no-majority {mix[0]['share_no_majority']:.1%}, nearly pure "
        f"{mix[0]['share_nearly_pure']:.1%}; K>=8 no-majority {min(hi):.1%}-{max(hi):.1%} ({res['seconds']}s)")
    return res


def stage8():
    """Robustness of the Section 3 results: (A) one randomly chosen post per author, so prolific posters cannot
    create a type; (B) early (2016-2019) vs late (2020-Jun 2023) posts. Same k, same rules, graph rebuilt inside
    each subset. Results are compared with the full-data run (Stages 3-4)."""
    df = corpus()
    lab_full = np.load(os.path.join(WORK, "score_labels_K4.npy"))
    X, vocab = word_matrix()
    rng = np.random.default_rng(SEED + 8000)
    one = df.assign(r=rng.random(len(df))).sort_values("r").drop_duplicates("author_key").index.values
    year = df.date.dt.year.values
    variants = dict(one_post_per_author=np.sort(one), early_2016_2019=np.where(year <= 2019)[0],
                    late_2020_2023=np.where(year >= 2020)[0])
    s3 = json.load(open(os.path.join(OUT, "stage3_score.json")))
    s4 = json.load(open(os.path.join(OUT, "stage4_mixed.json")))
    out = dict(full=dict(posts=int(len(df)), largest_gap_K=s3["largest_gap_K"], chosen_K=s3["chosen_K"],
                         type_shares=[c["share"] for c in s3["score"]["communities"]],
                         K4_no_majority=s4["across_K"][0]["share_no_majority"],
                         K4_nearly_pure=s4["across_K"][0]["share_nearly_pure"]),
               rules="same as Stages 2-4: k = 20; largest eigengap; smallest K within 2 SE of the most reproducible "
                     f"({REPS_ROBUST} repeats here vs 15 in the full run); Mixed-SCORE default setting",
               variants={})
    for name, nodes in variants.items():
        out["variants"][name] = robust_variant(name, nodes, lab_full, X, vocab)
        save("stage8_robustness.json", out)                       # saved after each variant


def kgrid_more(extra=10):
    """Borderline decision: add `extra` repeats (fresh subsamples) to every k that was within 2 SE of the best,
    then apply the same rule to all repeats. The rule itself is unchanged."""
    Nb = neighbor_lists()
    d = json.load(open(os.path.join(OUT, "stage2_k.json")))
    rows = {r["k"]: r for r in d["grid"]}
    for k in d["within_2se_of_best"]:
        t0 = time.time()
        st = subsample_stability(Nb, k, K_FOR_k, extra, seed=SEED + 1000)
        r = rows[k]
        for K in K_FOR_k:
            r["stability_by_K"][str(K)] += [round(x, 3) for x in st[K]]
        per_rep = np.mean([r["stability_by_K"][str(K)] for K in K_FOR_k], axis=0)
        r["repeats"] = len(per_rep)
        r["stability_mean"] = round(float(per_rep.mean()), 4)
        r["stability_se"] = round(float(per_rep.std(ddof=1) / np.sqrt(len(per_rep))), 4)
        log(f"k={k}: {len(per_rep)} repeats, stability {r['stability_mean']:.3f} +- {r['stability_se']:.3f} "
            f"({time.time() - t0:.0f}s)")
    cand = [rows[k] for k in d["within_2se_of_best"]]
    near = within_2se([r["stability_mean"] for r in cand], [r["stability_se"] for r in cand])
    d["first_pass"] = dict(within_2se_of_best=d["within_2se_of_best"], chosen_k=d["chosen_k"], repeats=REPS)
    d["note"] = (f"first pass was borderline, so {extra} more repeats (fresh subsamples) were added to every k "
                 "within 2 SE of the best; same rule applied to all repeats")
    d["within_2se_of_best"] = [cand[i]["k"] for i in near]
    d["chosen_k"] = min(d["within_2se_of_best"])
    d["grid"] = list(rows.values())
    save("stage2_k.json", d)
    log(f"within 2 SE of best: {d['within_2se_of_best']}; chosen k = {d['chosen_k']}")


# ---------------- Stage 9: two-layer topic tree (professor's design) ----------------
# Layer 1: Topic-SCORE at a small K chosen by the elbow of the singular values plus reading the topics.
# Each post gets topic weights W (least squares, clipped, renormalized); a post whose largest weight is
# >= tau joins that topic's pure group, otherwise it goes to a "mixed" bin. Layer 2 refits Topic-SCORE
# inside each pure group. Stage 9a only fits candidate K for layer 1 so the analyst can inspect them.
L1_KS = [3, 4, 5, 6, 7]
N_SEEDS = 20
USERNAMES = {"varzandeh"}    # only username frequent enough (>= 0.2% of posts) to enter the vocabulary
TAUS = [0.5, 0.6, 0.7]


def stage9a(cut=0.002):
    import topicscore as ts
    from topicscore import estimate_W
    X, vocab = count_matrix(cut)
    df = corpus()
    # Non-English posts: at every K one topic slot went to ~27 Spanish posts (words like "era", "normal").
    # Rule: Spanish function words are >= 15% of the post's words and outnumber English ones (26-33 posts
    # for thresholds 0.10-0.30). Posts with no vocabulary words carry no topic information either.
    import re
    sp_w = {"que", "de", "la", "el", "en", "y", "los", "las", "una", "por", "con", "para", "mi", "pero", "es",
            "muy", "sueño", "yo", "estaba", "como", "lo", "se", "del", "al", "un", "me"}
    en_w = {"the", "and", "i", "was", "to", "a", "of", "in", "my", "it", "that", "me", "we"}

    def is_spanish(t):
        w = re.findall(r"[a-záéíóúñü]+", t.lower())
        if not w:
            return False
        s_, e_ = sum(x in sp_w for x in w) / len(w), sum(x in en_w for x in w) / len(w)
        return s_ >= 0.15 and s_ > e_
    spanish = np.array([is_spanish(t) for t in df.low.values])
    # Usernames are not dream content: u/varzandeh (an interpreter many posts are addressed to, 116 posts,
    # 2 posters write almost all) formed its own topic. Drop username columns before fitting.
    ucols = [i for i, w in enumerate(vocab) if w in USERNAMES]
    if ucols:
        mask = np.ones(len(vocab), bool)
        mask[ucols] = False
        X, vocab = X[:, np.where(mask)[0]], vocab[mask]
    # One author's daily "Dream/Sleep Fact #" series (179 posts) are facts about sleep, not dream reports.
    facts = df.low.str.contains("sleep fact #", regex=False).values | \
        df.low.str.contains("dream/sleep fact", regex=False).values
    empty = np.asarray(X.sum(1)).ravel() == 0
    keep = ~spanish & ~empty & ~facts
    log(f"dropping {spanish.sum()} non-English, {(facts & ~spanish).sum()} 'sleep fact' and "
        f"{(empty & ~spanish & ~facts).sum()} empty posts; removed username columns {list(USERNAMES)}; {keep.sum():,} kept")
    np.save(os.path.join(BASE, "l1_keep.npy"), keep)
    D = X[keep].T.tocsc()
    df = df[keep].reset_index(drop=True)
    sing = np.array(ts.topic_score(D, 30, return_all=True)["sing"])
    drops = -np.diff(sing)
    log("singular values:", np.round(sing[:10], 1).tolist())
    log("drops after index i:", np.round(drops[:10], 1).tolist())
    fits, As = {}, {}
    rng = np.random.default_rng(SEED + 9000)
    from topicscore import match_topics
    seed_info = {}
    for K in L1_KS:
        # Vertex hunting starts k-means from random points, and one fixed seed can land on a minority
        # arrangement (after the cleaning, seed 0 did). Fit N_SEEDS seeds and keep the most typical one:
        # the fit whose worst-matched topic agrees best, on average, with all the other fits.
        cands = [fit_topics(D, K, s) for s in range(N_SEEDS)]
        M = np.array([[match_topics(a_, b_)[1].min() for b_ in cands] for a_ in cands])
        best = int(np.argmax(M.mean(1)))
        A = cands[best]
        seed_info[str(K)] = dict(seed=best, n_seeds=N_SEEDS, agree_share=round(float((M[best] >= 0.9).mean()), 3))
        log(f"K={K}: typical seed {best}; {seed_info[str(K)]['agree_share']:.0%} of seeds give the same topics")
        W = estimate_W(D, A).T.astype(np.float32)          # n x K
        np.savez(os.path.join(BASE, f"l1_topics_K{K}.npz"), A=A, W=W, vocab=vocab)
        As[K] = A
        mx, am = W.max(1), W.argmax(1)
        desc = describe_topics(A, vocab)
        for t, d_ in enumerate(desc):
            d_["avg_weight"] = round(float(W[:, t].mean()), 4)
            d_["share_largest"] = round(float((am == t).mean()), 4)
            d_["pure_share"] = {str(tau): round(float(((am == t) & (mx >= tau)).mean()), 4) for tau in TAUS}
            d_["median_words_pure"] = int(np.median(df.n_words.values[(am == t) & (mx >= 0.6)])) \
                if ((am == t) & (mx >= 0.6)).any() else None
        fits[str(K)] = dict(topics=desc,
                            mixed_share={str(tau): round(float((mx < tau).mean()), 4) for tau in TAUS},
                            max_weight_quantiles={str(q): round(float(np.quantile(mx, q)), 3)
                                                  for q in (0.1, 0.25, 0.5, 0.75, 0.9)},
                            max_weight_hist=np.histogram(mx, bins=20, range=(0, 1))[0].tolist())
        log(f"K={K}: mixed share at tau 0.5/0.6/0.7 =", fits[str(K)]["mixed_share"])
        for t, d_ in enumerate(desc):
            log(f"  T{t} avg {d_['avg_weight']:.1%} largest {d_['share_largest']:.1%} pure@.6 "
                f"{d_['pure_share']['0.6']:.1%}: {', '.join(d_['anchor_words'][:10])}")
            # console only (never saved): a few typical posts per topic, for reading
            idx = np.where((am == t) & (mx >= 0.7) & (df.n_words.values >= 60))[0]
            for i in rng.choice(idx, min(3, len(idx)), replace=False):
                print("      >", " ".join(df.text.values[i].split()[:30]))
    lineage = {}
    for K in L1_KS[1:]:
        a, b = As[K - 1] / np.linalg.norm(As[K - 1], axis=0), As[K] / np.linalg.norm(As[K], axis=0)
        S = a.T @ b                                        # (K-1) x K cosine
        lineage[f"{K-1}->{K}"] = np.round(S, 3).tolist()
    st = topic_stability(D, L1_KS, REPS_T, SEED + 9100)       # split-half topic match, as in Stage 5b
    st = dict(K=L1_KS, mean=[round(float(np.mean(st[K])), 4) for K in L1_KS],
              se=[round(float(np.std(st[K], ddof=1) / np.sqrt(REPS_T)), 4) for K in L1_KS])
    log("stability by K:", st)
    save("stage9a_level1_topics.json", dict(
        cutoff=cut, vocab=int(len(vocab)), n_posts=int(D.shape[1]),
        dropped=dict(non_english=int(spanish.sum()), sleep_fact_series=int((facts & ~spanish).sum()),
                     empty=int((empty & ~spanish & ~facts).sum()), username_words=sorted(USERNAMES)),
        singular_values=np.round(sing[:30], 3).tolist(), drops=np.round(drops[:29], 3).tolist(),
        stability_by_K=st, seed_choice=seed_info, fits=fits, lineage_cosine=lineage))


L1_OPTIONS = [4]             # both K = 4 and K = 5 were fitted first; the analyst later chose K = 5
K9 = int(os.environ.get("K9", 4))                     # layer-1 K for the saved trees, Part B and robustness
SFX = "" if K9 == 4 else f"_K{K9}"                    # K = 4 outputs keep their original names
TAU_MAIN, TAU_CHECK = 0.5, 0.6
MIN_GROUP = 2000             # a pure group smaller than this is reported as one theme, not split
L2_KS = [2, 3, 4, 5]


def group_counts(texts, cut=0.002, max_share=0.5):
    """Within-group word counts: vocabulary refit on the group itself (words in >= 0.2% of the group's
    posts, and in at most half of them, so the words that define the whole group drop out)."""
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer
    vec = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None,
                          stop_words=sorted(ENGLISH_STOP_WORDS | GENERIC | USERNAMES),
                          min_df=max(10, int(np.ceil(cut * len(texts)))), max_df=max_share)
    X = vec.fit_transform(texts).tocsr().astype(np.float32)
    return X, vec.get_feature_names_out()


def layer2_groups(df, W1, group_words, rng, tag):
    """Shared by both parts: cut layer-1 weights W1 (n x K) at TAU_MAIN into K pure groups + mixed, then
    fit Topic-SCORE with L2_KS subtopics inside each pure group (own vocabulary), with the elbow
    (singular values) and a stability check at TAU_CHECK. group_words: list of word lists naming groups."""
    import topicscore as ts
    from topicscore import estimate_W, match_topics
    mx, am = W1.max(1), W1.argmax(1)
    groups = []
    for t in range(W1.shape[1]):
        g = dict(topic=t, words=list(group_words[t]),
                 size={str(tau): int(((am == t) & (mx >= tau)).sum()) for tau in (0.5, 0.55, 0.6, 0.7)})
        idx = np.where((am == t) & (mx >= TAU_MAIN))[0]
        g["median_words"] = int(np.median(df.n_words.values[idx])) if len(idx) else None
        if len(idx) < MIN_GROUP:
            g["split"] = False
            groups.append(g)
            continue
        X, vocab = group_counts(df.low.values[idx])
        ok = np.asarray(X.sum(1)).ravel() > 0
        D = X[ok].T.tocsc()
        sing = np.array(ts.topic_score(D, 15, return_all=True)["sing"])
        g.update(split=True, n_fit=int(ok.sum()), vocab=int(len(vocab)),
                 singular_values=np.round(sing[:15], 2).tolist(), drops=np.round(-np.diff(sing[:15]), 2).tolist())
        idx2 = np.where((am == t) & (mx >= TAU_CHECK))[0]          # sensitivity: stricter cutoff, own vocabulary
        X2, vocab2 = group_counts(df.low.values[idx2])
        D2 = X2[np.asarray(X2.sum(1)).ravel() > 0].T.tocsc()
        fits = {}
        for K2 in L2_KS:
            A = fit_topics(D, K2, 0)
            W = estimate_W(D, A).T
            m2, a2 = W.max(1), W.argmax(1)
            d2 = describe_topics(A, vocab)
            for s_, d_ in enumerate(d2):
                d_["avg_weight"] = round(float(W[:, s_].mean()), 4)
                d_["share_largest"] = round(float((a2 == s_).mean()), 4)
                d_["pure_share"] = round(float(((a2 == s_) & (m2 >= TAU_MAIN)).mean()), 4)
                d_["top_words"], d_["anchor_words"] = d_["top_words"][:10], d_["anchor_words"][:10]
            A2 = fit_topics(D2, K2, 0)
            common = sorted(set(vocab) & set(vocab2))
            i1 = {w: i for i, w in enumerate(vocab)}
            i2 = {w: i for i, w in enumerate(vocab2)}
            B1, B2 = A[[i1[w] for w in common]], A2[[i2[w] for w in common]]
            _, sims = match_topics(B1 / B1.sum(0), B2 / B2.sum(0))
            fits[str(K2)] = dict(topics=d2, mixed_share=round(float((m2 < TAU_MAIN).mean()), 4),
                                 match_vs_tau_check=[round(float(x), 3) for x in sims])
            log(f"{tag} group {t} ({len(idx):,} posts) K2={K2}: mixed {fits[str(K2)]['mixed_share']:.0%}, "
                f"match at tau {TAU_CHECK}: {fits[str(K2)]['match_vs_tau_check']}")
            for s_, d_ in enumerate(d2):
                log(f"     S{s_} {d_['avg_weight']:.0%}: {', '.join(d_['anchor_words'][:10])}")
                if K2 == 3:               # console only: a couple of typical posts, never saved
                    j = np.where((a2 == s_) & (m2 >= 0.6))[0]
                    for i in rng.choice(j, min(2, len(j)), replace=False):
                        print("        >", " ".join(df.low.values[idx[ok]][i].split()[:25]))
        g["layer2"] = fits
        groups.append(g)
    return groups, {str(tau): int((mx < tau).sum()) for tau in (0.5, 0.55, 0.6, 0.7)}


def stage9b():
    """Part A (topics within topics): Topic-SCORE layer-1 weights, cutoff, layer-2 Topic-SCORE per pure group."""
    keep = np.load(os.path.join(BASE, "l1_keep.npy"))
    df = corpus()[keep].reset_index(drop=True)
    rng = np.random.default_rng(SEED + 9200)
    out = dict(tau_main=TAU_MAIN, tau_check=TAU_CHECK, min_group=MIN_GROUP, n_posts=int(len(df)), options={})
    prev = os.path.join(OUT, "stage9b_two_layer.json")
    if os.path.exists(prev):                      # keep options fitted earlier on the same posts
        old_ = json.load(open(prev))
        if old_.get("n_posts") == out["n_posts"]:
            out["options"] = old_["options"]
    opts = [int(k) for k in os.environ["L1"].split(",")] if os.environ.get("L1") else L1_OPTIONS
    for K in opts:
        z = np.load(os.path.join(BASE, f"l1_topics_K{K}.npz"), allow_pickle=True)
        desc1 = describe_topics(z["A"], z["vocab"])
        groups, mixed = layer2_groups(df, z["W"], [d["anchor_words"][:10] for d in desc1], rng, f"A K={K}")
        out["options"][str(K)] = dict(groups=groups, mixed=mixed)
        save("stage9b_two_layer.json", out)


# Analyst choices for Part A (K = 4), made by reading the stage-9b fits. Rule: the elbow of each group's own
# singular values gives the number of subtopics; a split is kept only if every subtopic is stable at the
# stricter cutoff (matched cosine >= 0.85 at tau 0.6) and readable; otherwise the group stays one theme.
PART_A = dict(
    K=4,
    names={0: "Media, games & places", 1: "Relationships & people", 2: "Sleep & lucid dreaming",
           3: "Body, threat & home"},
    k2={0: None, 1: None, 2: 2, 3: 3},
    why={0: "elbow 3, but two of the three subtopics are unreadable (scene/dude; characters/song): not split",
         1: "no elbow (flat after the first singular value): not split",
         2: "elbow 2 (drops 54, 5.4, then 0.2); both subtopics stable (0.95)",
         3: "elbow 3 (drops 137, 5.1, 4.6, then 1.6); all three subtopics stable (0.92-0.99)"},
    # names from each subtopic's most over-used words (stage 9d, top_lift_words), not only its frequent words
    sub_names={2: {0: "Lucid dreaming & control", 1: "Sleep problems & paralysis"},
               3: {0: "Animals & outdoor scenes", 1: "Teeth", 2: "Bedroom & body sensations"}})


# Part A at K = 5 (the analyst's final choice). Subtopic counts as read from the stage-9b fits and approved:
# elbow of each group's own singular values plus stability at tau 0.6 (matched cosine >= 0.85).
PART_A_K5 = dict(
    K=5,
    names={0: "Romance & relationships", 1: "Music, games & media", 2: "Teeth & animals",
           3: "Sleep problems", 4: "Places, travel & chases"},
    k2={0: 2, 1: 2, 2: 2, 3: 2, 4: 3},
    why={0: "elbow 2 (drops 60, 3.5, then 1.2); both subtopics stable (0.95, 0.97)",
         1: "elbow 3 (drops 28, 21, then 3.1), but the 3rd subtopic is tiny (5%) and unstable (0.40); 2 kept, "
            "one subtopic below the stability bar (0.78, 0.90): weakest split",
         2: "elbow 2 (drops 71, 3.9, then 1.5); both stable (0.95, 0.97); a 3rd (food) is unstable (0.67)",
         3: "no clear elbow (drops 64, 1.7, 0.8), but the 2-way split is stable (0.94, 0.96) and readable",
         4: "elbow 3 (drops 97, 21, then 2.3); all three stable (0.96, 0.98, 0.96)"},
    # names from each leaf's most over-used words vs the corpus (scratch leaf-words check), not frequent words
    sub_names={0: {0: "Crushes & dating", 1: "Exes, cheating & sex"},
               1: {0: "Songs & music", 1: "Games, apps & websites"},
               2: {0: "Teeth & mouth", 1: "Snakes, spiders & animals"},
               3: {0: "Sleep paralysis & false awakenings", 1: "Nightmares & poor sleep"},
               4: {0: "Roads, water & disasters", 1: "Houses, family & cars", 2: "Chases & being followed"}})


def _save_tree(part, W1, layer2_json, assign_name, out_name):
    """Freeze one part: the chosen tree (aggregates) and, under data/, each post's bin and subtopic."""
    from topicscore import estimate_W
    keep = np.load(os.path.join(BASE, "l1_keep.npy"))
    df = corpus()[keep].reset_index(drop=True)
    mx, am = W1.max(1), W1.argmax(1)
    bin_ = np.where(mx >= TAU_MAIN, am, -1)                       # -1 = mixed
    sub = np.full(len(df), -1)
    tree = []
    for g in layer2_json["groups"]:
        t = g["topic"]
        k2 = part["k2"][t]
        node = dict(group=t, name=part["names"][t], words=g.get("words", g.get("anchor_words")),
                    posts=g["size"][str(TAU_MAIN)], share_of_posts=round(g["size"][str(TAU_MAIN)] / len(df), 4),
                    median_words=g["median_words"], elbow_drops=g.get("drops", [])[:6], n_subtopics=k2,
                    why=part["why"][t])
        if k2:
            f = g["layer2"][str(k2)]
            node["subtopics"] = [dict(name=part["sub_names"][t][i], words=s_["anchor_words"], weight=s_["avg_weight"],
                                      pure_share=s_["pure_share"], stable=f["match_vs_tau_check"][i])
                                 for i, s_ in enumerate(f["topics"])]
            node["mixed_within"] = f["mixed_share"]
            idx = np.where(bin_ == t)[0]                          # refit to label each post (same seed, same data)
            X, vocab = group_counts(df.low.values[idx])
            ok = np.asarray(X.sum(1)).ravel() > 0
            D = X[ok].T.tocsc()
            W = estimate_W(D, fit_topics(D, k2, 0)).T
            sub[idx[ok]] = np.where(W.max(1) >= TAU_MAIN, W.argmax(1), -1)
        tree.append(node)
    np.savez(os.path.join(BASE, assign_name), keep=keep, bin=bin_, sub=sub, maxw=mx.astype(np.float32))
    save(out_name, dict(K=part["K"], tau=TAU_MAIN, n_posts=int(len(df)), mixed_posts=int((bin_ == -1).sum()),
                        mixed_share=round(float((bin_ == -1).mean()), 4), rule=(
        f"layer-1 K = {part['K']}; cutoff tau = 0.5 (one group holds the majority of a post's weight); layer-2 subtopics "
        "from each group's own elbow, kept only if every subtopic is stable (cosine >= 0.85 at tau 0.6) and "
        "readable"), groups=tree))


def stage9_save_a():
    part = PART_A if K9 == 4 else PART_A_K5
    z = np.load(os.path.join(BASE, f"l1_topics_K{part['K']}.npz"), allow_pickle=True)
    d = json.load(open(os.path.join(OUT, "stage9b_two_layer.json")))["options"][str(part["K"])]
    _save_tree(part, z["W"], d, f"partA_assign{SFX}.npz", f"stage9_partA_tree{SFX}.json")


# Analyst choices for Part B (same rule as Part A), made by reading the stage-9c fits.
PART_B = dict(
    K=4,
    names={0: "Romance", 1: "Teeth", 2: "Sleep & home nightmares", 3: "Action narratives"},
    k2={0: 2, 1: None, 2: 2, 3: 2},
    why={0: "elbow 2 (drops 74, 9.6, 3.7, 1.7); 3 adds a tiny unreadable subtopic; both stable (0.99)",
         1: "no elbow (flat after the first singular value): not split",
         2: "elbow 2 (drops 124, 16.7, 2.5); both stable (0.99)",
         3: "elbow 2 (drops 119, 15.2, 0.8); both stable (0.94-0.97); borderline readable"},
    sub_names={0: {0: "Love & heartbreak", 1: "Relationships, sex & school"},
               2: {0: "Lucid dreaming & sleep experiences", 1: "Animals & the supernatural"},
               3: {0: "Violence & police", 1: "Games, war & sci-fi worlds"}})


# Part B at K = 5, same rule: start from each group's elbow; if any subtopic is unstable at tau 0.6 (cosine
# < 0.85) step down until all are stable; with no clear elbow, take the largest K2 before the first failure.
PART_B_K5 = dict(
    K=5,
    names={0: "Nightmares & sleep paralysis", 1: "Lucid dreams & everyday places", 2: "Romance", 3: "Teeth",
           4: "Adventure & sci-fi stories"},
    k2={0: 3, 1: 2, 2: 2, 3: None, 4: 3},
    why={0: "no clear elbow (drops 87, 2.9, 2.2, 3.2); 2 and 3 all stable (0.93-0.98), 4 fails (0.39): 3",
         1: "elbow 3 (drops 93, 7.9, 4.1, then 1.3), but one of 3 is unstable (0.78); 2 is stable (0.98, 0.89)",
         2: "elbow 2 (drops 55, 17.5, then 4.0); both stable (0.91, 0.97); a 3rd is tiny and unstable (0.16)",
         3: "1,651 posts, below the 2,000-post minimum: not split",
         4: "elbow 4 (drops 100, 5.4, 4.1, 15.1, then 0.3), but two of 4 are unstable (0.69, 0.70); 3 all stable "
            "(0.92-0.96)"},
    sub_names={0: {0: "Snakes, spiders & explosions", 1: "Sleep paralysis & false awakenings", 2: "Murder & violence"},
               1: {0: "Lucid dreaming & dream recall", 1: "School & everyday places"},
               2: {0: "Love, marriage & heartbreak", 1: "Crushes, dating & cheating"},
               4: {0: "Chases & being followed", 1: "Missions, ships & facilities", 2: "Aliens, planets & fantasy"}})


def stage9_save_b():
    part = PART_B if K9 == 4 else PART_B_K5
    keep = np.load(os.path.join(BASE, "l1_keep.npy"))
    Pi = np.load(os.path.join(WORK, f"mixed_Pi_K{K9}.npy"))[keep]
    Pi = Pi / np.clip(Pi.sum(1, keepdims=True), 1e-12, None)
    d = json.load(open(os.path.join(OUT, f"stage9c_embed_two_layer{SFX}.json")))
    _save_tree(part, Pi, d, f"partB_assign{SFX}.npz", f"stage9_partB_tree{SFX}.json")


def full_pi(K):
    """Mixed-SCORE weights (and SCORE hard labels) at K on the full ModernBERT network, cached under data/."""
    p, q = os.path.join(WORK, f"mixed_Pi_K{K}.npy"), os.path.join(WORK, f"score_labels_K{K}.npy")
    if not (os.path.exists(p) and os.path.exists(q)):
        A, _ = knn_graph(neighbor_lists(), chosen_k())
        vals, vecs = top_eigs(A, max(K_CHOICES))
        np.save(p, mixed_score(vals, vecs, K).astype(np.float32))
        np.save(q, kmeans(score_ratios(vecs, K)[0], K))
        log(f"Mixed-SCORE and SCORE labels at K = {K} saved")
    return np.load(p), np.load(q)


def stage9c():
    """Part B (topics within communities): Mixed-SCORE K = 4 weights from the ModernBERT network, same posts,
    same cutoff and the same layer-2 procedure as Part A."""
    keep = np.load(os.path.join(BASE, "l1_keep.npy"))
    df = corpus()[keep].reset_index(drop=True)
    Pi_full, lab_full = full_pi(K9)
    Pi = Pi_full[keep]
    Pi = Pi / np.clip(Pi.sum(1, keepdims=True), 1e-12, None)
    Xb, vb = word_matrix()
    Xb = Xb[keep]
    am, mx = Pi.argmax(1), Pi.max(1)
    words = [distinctive_words(Xb, vb, (am == t) & (mx >= TAU_MAIN), 10) for t in range(Pi.shape[1])]
    lab4 = lab_full[keep]
    cross = [[int(((am == t) & (mx >= TAU_MAIN) & (lab4 == c)).sum()) for c in range(K9)] for t in range(K9)]
    rng = np.random.default_rng(SEED + 9300)
    groups, mixed = layer2_groups(df, Pi, words, rng, f"B K={K9}")
    save(f"stage9c_embed_two_layer{SFX}.json", dict(tau_main=TAU_MAIN, tau_check=TAU_CHECK, n_posts=int(len(df)),
                                              groups=groups, mixed=mixed,
                                              pure_group_vs_score_hard_label=cross))


def stage9d():
    """Compare Part A (words -> words) with Part B (meaning -> words) on the same posts."""
    from scipy.stats import spearmanr
    from sklearn.metrics import adjusted_rand_score as ARI, normalized_mutual_info_score as NMI, cohen_kappa_score
    a = np.load(os.path.join(BASE, f"partA_assign{SFX}.npz"))
    b = np.load(os.path.join(BASE, f"partB_assign{SFX}.npz"))
    ta = json.load(open(os.path.join(OUT, f"stage9_partA_tree{SFX}.json")))
    tb = json.load(open(os.path.join(OUT, f"stage9_partB_tree{SFX}.json")))
    keep = a["keep"]
    rng = np.random.default_rng(SEED + 9400)
    ba, bb = a["bin"], b["bin"]
    na = [g["name"] for g in ta["groups"]] + ["Mixed"]
    nb = [g["name"] for g in tb["groups"]] + ["Mixed"]
    ia, ib = np.where(ba < 0, K9, ba), np.where(bb < 0, K9, bb)
    table = [[int(((ia == r) & (ib == c)).sum()) for c in range(K9 + 1)] for r in range(K9 + 1)]
    ari, nmi = ARI(ia, ib), NMI(ia, ib)
    null = [ARI(ia, rng.permutation(ib)) for _ in range(200)]
    both = (ba >= 0) & (bb >= 0)
    mixed_a, mixed_b = ba < 0, bb < 0
    rho = spearmanr(a["maxw"], b["maxw"]).correlation
    log(f"bins: ARI {ari:.3f} (shuffle p99 {np.quantile(null, .99):.4f}), NMI {nmi:.3f}; "
        f"pure in both: ARI {ARI(ba[both], bb[both]):.3f}")
    log(f"mixed: P(B mixed | A mixed) {mixed_b[mixed_a].mean():.1%}, P(B mixed | A pure) {mixed_b[~mixed_a].mean():.1%}, "
        f"kappa {cohen_kappa_score(mixed_a, mixed_b):.3f}; Spearman of purity {rho:.3f}")

    def leaves(assign, tree, tag):
        lab = np.array([f"{tag}-Mixed"] * len(assign["bin"]), dtype=object)
        names = {}
        for g in tree["groups"]:
            t = g["group"]
            m = assign["bin"] == t
            if g.get("subtopics"):
                for i, s_ in enumerate(g["subtopics"]):
                    lab[m & (assign["sub"] == i)] = f"{tag}{t}.{i}"
                    names[f"{tag}{t}.{i}"] = f"{g['name']} / {s_['name']}"
                lab[m & (assign["sub"] < 0)] = f"{tag}{t}.mix"
                names[f"{tag}{t}.mix"] = f"{g['name']} / mixed within"
            else:
                lab[m] = f"{tag}{t}"
                names[f"{tag}{t}"] = g["name"]
        names[f"{tag}-Mixed"] = "Mixed"
        return lab, names
    la, names_a = leaves(a, ta, "A")
    lb, names_b = leaves(b, tb, "B")
    X, vocab = count_matrix(0.002)
    m_ = ~np.isin(vocab, list(USERNAMES))
    X, vocab = X[keep][:, np.where(m_)[0]], vocab[m_]
    X = X.multiply(1 / np.clip(np.asarray(X.sum(1)), 1, None)).tocsr()   # word shares per post
    base = np.asarray(X.mean(0)).ravel() + 1e-6
    def profile(mask):                                                   # log lift of each word vs the corpus
        return np.log((np.asarray(X[mask].mean(0)).ravel() + 1e-6) / base)
    real_a = [k for k in names_a if not k.endswith(("Mixed", ".mix"))]
    real_b = [k for k in names_b if not k.endswith(("Mixed", ".mix"))]
    Pa = {k: profile(la == k) for k in real_a}
    Pb = {k: profile(lb == k) for k in real_b}
    cos = np.array([[float(Pa[x] @ Pb[y] / np.linalg.norm(Pa[x]) / np.linalg.norm(Pb[y])) for y in real_b] for x in real_a])
    overlap = np.array([[int(((la == x) & (lb == y)).sum()) for y in real_b] for x in real_a])
    size_a = {k: int((la == k).sum()) for k in real_a}
    size_b = {k: int((lb == k).sum()) for k in real_b}
    mutual = []
    for i, x in enumerate(real_a):
        j = int(cos[i].argmax())
        if int(cos[:, j].argmax()) == i:
            mutual.append(dict(a=names_a[x], b=names_b[real_b[j]], cosine=round(float(cos[i, j]), 3),
                               share_of_a_in_b=round(overlap[i, j] / size_a[x], 3),
                               share_of_b_in_a=round(overlap[i, j] / size_b[real_b[j]], 3)))
    top = lambda P: [str(vocab[i]) for i in np.argsort(-P)[:8]]
    log("leaf profile cosine (rows A, cols B):")
    for i, x in enumerate(real_a):
        log(f"  {names_a[x][:45]:45s} {' '.join(f'{c:5.2f}' for c in cos[i])}")
    log("cols: " + " | ".join(names_b[y] for y in real_b))
    for m in mutual:
        log(f"  MATCH {m['a']}  <->  {m['b']}: cosine {m['cosine']}, {m['share_of_a_in_b']:.0%} of A's posts in B's leaf")
    save(f"stage9d_compare{SFX}.json", dict(
        bins=dict(rows_A=na, cols_B=nb, table=table, ari=round(ari, 4), nmi=round(nmi, 4),
                  ari_shuffle_p99=round(float(np.quantile(null, .99)), 4),
                  ari_pure_in_both=round(ARI(ba[both], bb[both]), 4), pure_in_both_share=round(float(both.mean()), 4)),
        mixed=dict(A=round(float(mixed_a.mean()), 4), B=round(float(mixed_b.mean()), 4),
                   B_mixed_given_A_mixed=round(float(mixed_b[mixed_a].mean()), 4),
                   B_mixed_given_A_pure=round(float(mixed_b[~mixed_a].mean()), 4),
                   kappa=round(float(cohen_kappa_score(mixed_a, mixed_b)), 4), purity_spearman=round(float(rho), 4)),
        leaves=dict(A=[dict(id=k, name=names_a[k], posts=size_a[k], top_lift_words=top(Pa[k])) for k in real_a],
                    B=[dict(id=k, name=names_b[k], posts=size_b[k], top_lift_words=top(Pb[k])) for k in real_b],
                    cosine=np.round(cos, 3).tolist(), post_overlap=overlap.tolist(), mutual_best_matches=mutual)))


def stage9e():
    """Robustness: rerun both parts on one random post per author, with every choice held fixed (K = 4,
    tau = 0.5, the same number of subtopics per group), and check that the same groups and subthemes return."""
    from scipy.optimize import linear_sum_assignment
    from sklearn.metrics import adjusted_rand_score as ARI
    import topicscore as ts
    from topicscore import estimate_W, match_topics
    keep = np.load(os.path.join(BASE, "l1_keep.npy"))
    df = corpus()[keep].reset_index(drop=True)
    rng = np.random.default_rng(SEED + 8000)
    order = rng.permutation(len(df))
    first = ~pd.Series(df.author_key.values[order]).duplicated().values   # first post of each author in a random order
    sub = np.sort(order[first])
    dsub = df.iloc[sub].reset_index(drop=True)
    log(f"one post per author: {len(sub):,} of {len(df):,} posts")
    out = dict(n_posts=int(len(sub)), n_full=int(len(df)))

    def cos_match(A_full, v_full, A_new, v_new):
        common = sorted(set(v_full) & set(v_new))
        i1 = {w: i for i, w in enumerate(v_full)}
        i2 = {w: i for i, w in enumerate(v_new)}
        B1, B2 = A_full[[i1[w] for w in common]], A_new[[i2[w] for w in common]]
        perm, sims = match_topics(B1 / B1.sum(0), B2 / B2.sum(0))
        return perm, sims

    def layer2_check(tree, bins_full_sub, W_new, col_of_group, tag):
        """For each split group: refit the full-data subtopics, fit the same number on the subset group,
        match them. For each unsplit group: report the subset group's elbow drops."""
        mx, am = W_new.max(1), W_new.argmax(1)
        res = []
        for g in tree["groups"]:
            t = g["group"]
            c = col_of_group[t]
            idx_new = np.where((am == c) & (mx >= TAU_MAIN))[0]
            r = dict(group=g["name"], posts=int(len(idx_new)), share=round(len(idx_new) / len(dsub), 4),
                     full_share=g["share_of_posts"],
                     same_bin_as_full=round(float((bins_full_sub[idx_new] == t).mean()), 4) if len(idx_new) else None)
            Xn, vn = group_counts(dsub.low.values[idx_new])
            Dn = Xn[np.asarray(Xn.sum(1)).ravel() > 0].T.tocsc()
            sing = np.array(ts.topic_score(Dn, 8, return_all=True)["sing"])
            r["elbow_drops"] = np.round(-np.diff(sing[:8]), 2).tolist()
            if g.get("subtopics"):
                k2 = len(g["subtopics"])
                full_idx = np.where(FULL_BINS[tag] == t)[0]
                Xf, vf = group_counts(df.low.values[full_idx])
                Df = Xf[np.asarray(Xf.sum(1)).ravel() > 0].T.tocsc()
                Af = fit_topics(Df, k2, 0)
                An = fit_topics(Dn, k2, 0)
                perm, sims = cos_match(Af, vf, An, vn)
                r["subtopics"] = [dict(name=g["subtopics"][i]["name"], cosine_vs_full=round(float(sims[i]), 3))
                                  for i in range(k2)]
            log(f"[{tag}] {g['name']}: {r['share']:.1%} of posts (full {g['share_of_posts']:.1%}), "
                f"same bin as full {r['same_bin_as_full']}, elbow drops {r['elbow_drops'][:5]}, "
                f"subtopics {[(x['name'], x['cosine_vs_full']) for x in r.get('subtopics', [])]}")
            res.append(r)
        return res

    FULL_BINS = dict(A=np.load(os.path.join(BASE, f"partA_assign{SFX}.npz"))["bin"],
                     B=np.load(os.path.join(BASE, f"partB_assign{SFX}.npz"))["bin"])

    # ---- Part A: Topic-SCORE layer 1 on the subset (typical of N_SEEDS seeds), matched to the full topics
    X, vocab = count_matrix(0.002)
    m_ = ~np.isin(vocab, list(USERNAMES))
    X, vocab = X[keep][:, np.where(m_)[0]], vocab[m_]
    D = X[sub].T.tocsc()
    sing = np.array(ts.topic_score(D, 10, return_all=True)["sing"])
    cands = [fit_topics(D, K9, s_) for s_ in range(N_SEEDS)]
    M = np.array([[match_topics(a_, b_)[1].min() for b_ in cands] for a_ in cands])
    A_new = cands[int(np.argmax(M.mean(1)))]
    zf = np.load(os.path.join(BASE, f"l1_topics_K{K9}.npz"), allow_pickle=True)
    perm, sims = match_topics(zf["A"], A_new)                     # full topic i <-> subset topic perm[i]
    W_new = estimate_W(D, A_new).T
    bins_new = np.where(W_new.max(1) >= TAU_MAIN, np.argsort(perm)[W_new.argmax(1)], -1)   # in full-topic labels
    fa = FULL_BINS["A"][sub]
    ta = json.load(open(os.path.join(OUT, f"stage9_partA_tree{SFX}.json")))
    log(f"[A] singular value drops {np.round(-np.diff(sing[:8]), 1).tolist()}; topic cosine vs full {np.round(sims, 3)}; "
        f"mixed {(bins_new < 0).mean():.1%} (full {ta['mixed_share']:.1%}); bin ARI vs full {ARI(fa, bins_new):.3f}")
    out["A"] = dict(drops=np.round(-np.diff(sing[:8]), 2).tolist(), topic_cosine_vs_full=np.round(sims, 3).tolist(),
                    seeds_agree=round(float((M[int(np.argmax(M.mean(1)))] >= 0.9).mean()), 3),
                    mixed_share=round(float((bins_new < 0).mean()), 4), full_mixed_share=ta["mixed_share"],
                    bin_ari_vs_full=round(float(ARI(fa, bins_new)), 4),
                    same_bin_share=round(float((fa == bins_new).mean()), 4),
                    groups=layer2_check(ta, fa, W_new, {t: int(perm[t]) for t in range(K9)}, "A"))
    save(f"stage9e_one_per_author{SFX}.json", out)

    # ---- Part B: ModernBERT network on the subset, Mixed-SCORE K = 4, columns matched to the full weights
    nodes = np.where(keep)[0][sub]                                 # corpus row indices
    Nb = subset_neighbors(nodes)
    Aadj, _ = knn_graph(Nb, chosen_k())
    vals, vecs = top_eigs(Aadj, 20)
    gaps = vals[1:-1] - vals[2:]
    Pi = mixed_score(vals, vecs, K9)
    Pi = Pi / np.clip(Pi.sum(1, keepdims=True), 1e-12, None)
    Pf = np.load(os.path.join(WORK, f"mixed_Pi_K{K9}.npy"))[keep][sub]
    Pf = Pf / np.clip(Pf.sum(1, keepdims=True), 1e-12, None)
    C = Pf.T @ Pi                                                  # full column x subset column
    rr, cc = linear_sum_assignment(-C)
    col = dict(zip(rr, cc))
    inv = np.empty(K9, int)
    inv[cc] = rr
    bins_b = np.where(Pi.max(1) >= TAU_MAIN, inv[Pi.argmax(1)], -1)
    fb = FULL_BINS["B"][sub]
    tb = json.load(open(os.path.join(OUT, f"stage9_partB_tree{SFX}.json")))
    corr = [round(float(np.corrcoef(Pf[:, i], Pi[:, col[i]])[0, 1]), 3) for i in range(K9)]
    log(f"[B] largest eigengap at K = {int(np.argmax(gaps[:19]) + 2)}; membership corr vs full {corr}; "
        f"mixed {(bins_b < 0).mean():.1%} (full {tb['mixed_share']:.1%}); bin ARI vs full {ARI(fb, bins_b):.3f}")
    out["B"] = dict(largest_gap_K=int(np.argmax(gaps[:19]) + 2), membership_corr_vs_full=corr,
                    mixed_share=round(float((bins_b < 0).mean()), 4), full_mixed_share=tb["mixed_share"],
                    bin_ari_vs_full=round(float(ARI(fb, bins_b)), 4), same_bin_share=round(float((fb == bins_b).mean()), 4),
                    groups=layer2_check(tb, fb, Pi, col, "B"))
    save(f"stage9e_one_per_author{SFX}.json", out)


def stage9f(reps=10):
    """Split-half check of the layer-2 subthemes (review request): inside each split pure group, fit
    Topic-SCORE with the chosen number of subthemes on two random halves of the group's posts (vocabulary
    from the whole group) and match the halves' subthemes by cosine. Unlike the tau-0.6 refit, the halves
    share no posts. Also reports how many subthemes the rule keeps at stability bars 0.80 / 0.85 / 0.90."""
    from topicscore import match_topics
    keep = np.load(os.path.join(BASE, "l1_keep.npy"))
    df = corpus()[keep].reset_index(drop=True)
    rng = np.random.default_rng(SEED + 9600)
    out = dict(reps=reps, note="cosine between matched subthemes fitted on disjoint random halves of a group")
    for part, tree_name in (("A", f"stage9_partA_tree{SFX}.json"), ("B", f"stage9_partB_tree{SFX}.json")):
        tree = json.load(open(os.path.join(OUT, tree_name)))
        if part == "A":
            W1 = np.load(os.path.join(BASE, f"l1_topics_K{K9}.npz"), allow_pickle=True)["W"]
        else:
            W1 = full_pi(K9)[0][keep]
            W1 = W1 / np.clip(W1.sum(1, keepdims=True), 1e-12, None)
        mx, am = W1.max(1), W1.argmax(1)
        res = []
        for g in tree["groups"]:
            K2 = g.get("n_subtopics")
            if not K2:
                continue
            idx = np.where((am == g["group"]) & (mx >= TAU_MAIN))[0]
            X, _ = group_counts(df.low.values[idx])
            X = X[np.asarray(X.sum(1)).ravel() > 0]
            sims = []
            for r in range(reps):
                perm = rng.permutation(X.shape[0])
                h1, h2 = perm[: len(perm) // 2], perm[len(perm) // 2:]
                A1 = fit_topics(X[h1].T.tocsc(), K2, 0)
                A2 = fit_topics(X[h2].T.tocsc(), K2, 0)
                _, s_ = match_topics(A1 / A1.sum(0), A2 / A2.sum(0))
                sims.append(np.sort(s_))
            S = np.array(sims)
            res.append(dict(group=g["name"], n_subtopics=K2, posts=int(len(idx)),
                            min_cos_median=round(float(np.median(S[:, 0])), 3),
                            min_cos_range=[round(float(S[:, 0].min()), 3), round(float(S[:, 0].max()), 3)],
                            mean_cos_median=round(float(np.median(S.mean(1))), 3)))
            log(f"[{part}] {g['name']}: K2={K2}, split-half worst-subtheme cosine median {res[-1]['min_cos_median']} "
                f"(range {res[-1]['min_cos_range']}), mean {res[-1]['mean_cos_median']}")
        out[part] = res
    save(f"stage9f_split_half{SFX}.json", out)


if __name__ == "__main__":
    {"embed": embed, "embed_full": embed_full, "kgrid": kgrid, "kgrid_more": kgrid_more, "stage3": stage3, "stage4": stage4, "stage4b": stage4b, "stage5": stage5, "stage5b": stage5b, "stage6": stage6, "stage7": stage7, "stage8": stage8, "stage9a": stage9a, "stage9b": stage9b, "stage9_save_a": stage9_save_a, "stage9c": stage9c, "stage9_save_b": stage9_save_b, "stage9d": stage9d, "stage9e": stage9e, "stage9f": stage9f}[sys.argv[1]]()
