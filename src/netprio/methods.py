"""
methods.py - the gene prioritization algorithms we compare.

All methods share one interface:  score = method(net, train_seeds)  ->  np.ndarray, one score per
network node (higher = more likely a disease gene). `net` is a Net object (below) that holds the
graph as a sparse matrix plus everything that does NOT depend on the disease (computed once).

Methods (with the paper each comes from):
  random    - null model
  degree    - number of partners; ignores the seeds (hub bias baseline)
  neighbors - 'guilt by association': number of seed neighbours (direct-neighbour voting)
  rwr       - random walk with restart from the seeds (Koehler et al. 2008)
  diamond   - DIAMOnD connectivity-significance module growing (Ghiassian et al. 2015)
  hybrid    - Bonomi et al. 2026 style: GA-weighted centralities + RWR, 50/50
  embed_lr  - node2vec/DeepWalk embeddings + logistic regression (Grover & Leskovec 2016)
"""
from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import networkx as nx
import scipy.sparse as sp
from scipy.stats import hypergeom

METHODS = ["random", "degree", "neighbors", "rwr", "diamond", "hybrid", "embed_lr"]


class Net:
    """Graph + precomputed, disease-independent pieces."""

    def __init__(self, G: nx.Graph, cache_dir: Path | None = None, tag: str = "700"):
        self.G = G
        self.nodes = list(G.nodes())
        self.idx = {n: i for i, n in enumerate(self.nodes)}
        self.N = len(self.nodes)
        self.A = nx.to_scipy_sparse_array(G, nodelist=self.nodes, format="csr", dtype=float)
        self.deg = np.asarray(self.A.sum(axis=1)).ravel()
        self.W = self.A @ sp.diags(1.0 / self.deg)        # column-normalised (for RWR)
        self.cache_dir = cache_dir
        self.tag = tag
        self._features = None
        self._emb = None

    def ids(self, genes) -> np.ndarray:
        return np.array([self.idx[g] for g in genes if g in self.idx], dtype=int)

    # ---- 7 centralities, cheap enough for a 16k-node network (the paper's 11 minus the
    #      four all-pairs-shortest-path ones: closeness, harmonic, load, eccentricity)
    @property
    def features(self) -> np.ndarray:
        if self._features is None:
            path = self.cache_dir / f"features_{self.tag}.npy" if self.cache_dir else None
            if path and path.exists():
                self._features = np.load(path)
            else:
                G = self.G
                f = [nx.degree_centrality(G),
                     nx.betweenness_centrality(G, k=300, seed=42),       # sampled: exact is too slow
                     nx.eigenvector_centrality_numpy(G),
                     nx.pagerank(G),
                     nx.clustering(G),
                     nx.core_number(G),
                     nx.average_neighbor_degree(G)]
                X = np.array([[d[n] for d in f] for n in self.nodes], dtype=float)
                X = (X - X.min(0)) / (X.max(0) - X.min(0))
                self._features = X
                if path:
                    np.save(path, X)
        return self._features

    # ---- DeepWalk = node2vec with p = q = 1 (unbiased walks), 64 dimensions
    @property
    def embedding(self) -> np.ndarray:
        if self._emb is None:
            path = self.cache_dir / f"embedding_{self.tag}.npy" if self.cache_dir else None
            if path and path.exists():
                self._emb = np.load(path)
            else:
                from gensim.models import Word2Vec
                rng = np.random.default_rng(42)
                indptr, indices = self.A.indptr, self.A.indices
                walks = []
                for _ in range(10):                       # 10 walks per node
                    for start in rng.permutation(self.N):
                        w, cur = [start], start
                        for _ in range(39):               # length 40
                            nb = indices[indptr[cur]:indptr[cur + 1]]
                            cur = nb[rng.integers(len(nb))]
                            w.append(cur)
                        walks.append([str(x) for x in w])
                m = Word2Vec(walks, vector_size=64, window=5, min_count=0, sg=1, workers=4, epochs=1, seed=42)
                self._emb = np.array([m.wv[str(i)] for i in range(self.N)])
                if path:
                    np.save(path, self._emb)
        return self._emb


# ---------------------------------------------------------------------------- methods
def m_random(net: Net, seeds, rng_seed: int = 0):
    return np.random.default_rng(rng_seed).random(net.N)


def m_degree(net: Net, seeds):
    return net.deg.copy()


def m_neighbors(net: Net, seeds):
    y = np.zeros(net.N); y[seeds] = 1
    s = net.A @ y
    return s + 1e-6 * net.deg / net.deg.max()            # tie-break by degree


def m_rwr(net: Net, seeds, r: float = 0.7, tol: float = 1e-8):
    p0 = np.zeros(net.N); p0[seeds] = 1 / len(seeds)
    p = p0.copy()
    for _ in range(200):
        p_new = (1 - r) * (net.W @ p) + r * p0
        if np.abs(p_new - p).sum() < tol:
            break
        p = p_new
    return p_new


def m_diamond(net: Net, seeds, n_iter: int = 200):
    """Repeatedly add the node whose number of links to the current module is most
    significant (lowest hypergeometric p-value). Rank = order of addition; nodes never
    added are ranked after, by their links to the final module."""
    in_mod = np.zeros(net.N, bool); in_mod[seeds] = True
    ks = np.asarray(net.A @ in_mod.astype(float)).ravel()   # links to module
    score = np.zeros(net.N)
    s0 = in_mod.sum()
    for it in range(n_iter):
        cand = np.where((ks > 0) & ~in_mod)[0]
        if len(cand) == 0:
            break
        p = hypergeom.sf(ks[cand] - 1, net.N, s0, net.deg[cand])
        best = cand[np.lexsort((-ks[cand], p))[0]]
        score[best] = n_iter * 10 - it                       # earlier = higher
        in_mod[best] = True; s0 += 1
        ks += net.A[[best], :].toarray().ravel()
    rest = ~in_mod
    score[rest] = ks[rest] / (ks.max() + 1)                  # below every added node
    score[seeds] = 0
    return score


def _ap(scores, pos):
    order = np.argsort(-scores)
    hits = pos[order]
    if hits.sum() == 0:
        return 0.0
    prec = np.cumsum(hits) / np.arange(1, len(hits) + 1)
    return float((prec * hits).sum() / hits.sum())


def ga_weights(X, seeds, pop=60, gens=30, cx=0.7, mut=0.2, rng_seed=42):
    """Genetic algorithm (Bonomi et al.): learn non-negative feature weights summing to 1
    that put the training seeds high. Smaller population/generations than the paper's
    100x50 to keep 12 diseases x 5 folds affordable."""
    rng = np.random.default_rng(rng_seed)
    pos = np.zeros(X.shape[0], bool); pos[seeds] = True
    k = X.shape[1]
    P = rng.dirichlet(np.ones(k), pop)
    F = np.array([_ap(X @ w, pos) for w in P])
    for _ in range(gens):
        kids = [P[F.argmax()].copy()]
        while len(kids) < pop:
            a, b = (P[max(rng.choice(pop, 3), key=lambda i: F[i])] for _ in range(2))
            c = a.copy()
            if rng.random() < cx:
                t = rng.random(); c = t * a + (1 - t) * b
            if rng.random() < mut:
                c = c + rng.normal(0, 0.1, k)
            c = np.clip(c, 0, None); c = c / c.sum() if c.sum() else np.ones(k) / k
            kids.append(c)
        P = np.array(kids); F = np.array([_ap(X @ w, pos) for w in P])
    return P[F.argmax()]


def _minmax(x):
    return (x - x.min()) / (x.max() - x.min() + 1e-12)


def m_hybrid(net: Net, seeds, lam: float = 0.5):
    w = ga_weights(net.features, seeds)
    return lam * _minmax(net.features @ w) + (1 - lam) * _minmax(m_rwr(net, seeds))


def m_embed_lr(net: Net, seeds, n_neg: int = 2000, rng_seed: int = 0):
    """Supervised: positives = training seeds, negatives = random other nodes."""
    from sklearn.linear_model import LogisticRegression
    E = net.embedding
    rng = np.random.default_rng(rng_seed)
    others = np.setdiff1d(np.arange(net.N), seeds)
    neg = rng.choice(others, min(n_neg, len(others)), replace=False)
    Xtr = np.vstack([E[seeds], E[neg]])
    ytr = np.r_[np.ones(len(seeds)), np.zeros(len(neg))]
    clf = LogisticRegression(class_weight="balanced", max_iter=2000, C=1.0).fit(Xtr, ytr)
    return clf.predict_proba(E)[:, 1]


FUNCS = {"random": m_random, "degree": m_degree, "neighbors": m_neighbors, "rwr": m_rwr,
         "diamond": m_diamond, "hybrid": m_hybrid, "embed_lr": m_embed_lr}


def run(method: str, net: Net, seeds: np.ndarray) -> np.ndarray:
    return FUNCS[method](net, seeds)
