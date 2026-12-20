"""
evaluate.py - fair evaluation (no data leakage) and 'data richness' measures.

Evaluation 1: k-fold cross-validation on the seed genes.
    The seeds are split into 5 parts. Each method sees 4 parts and must rank the hidden part
    among ALL network genes it was not given. A method never sees the genes it is tested on.
Evaluation 2: independent GWAS genes.
    The method sees all seeds; the test genes are GWAS Catalog genes that are NOT seeds.
Metrics (higher = better):
    AUROC      0.5 = random, 1 = every hidden gene ranked above every other gene
    AUPRC      precision-recall area, reported as a ratio to random (fold enrichment)
    Recall@100 fraction of hidden genes found in the top 100 candidates
Data richness (per disease, method-independent):
    n_seeds, seed LCC fraction, seed module z-score (Menche et al. 2015), mean seed degree.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import networkx as nx
from sklearn.metrics import roc_auc_score, average_precision_score

from .methods import METHODS, run


def metrics(scores: np.ndarray, candidates: np.ndarray, positives: np.ndarray, k: int = 100) -> dict:
    y = np.isin(candidates, positives).astype(int)
    s = scores[candidates]
    if y.sum() == 0 or y.sum() == len(y):
        return {}
    order = np.argsort(-s)
    return {"AUROC": roc_auc_score(y, s),
            "AUPRC_ratio": average_precision_score(y, s) / y.mean(),
            "Recall@100": y[order[:k]].sum() / y.sum()}


def cross_validate(net, seed_ids: np.ndarray, methods=METHODS, n_folds: int = 5, rng_seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(rng_seed)
    perm = rng.permutation(seed_ids)
    folds = np.array_split(perm, min(n_folds, len(perm)))
    rows = []
    for f, test in enumerate(folds):
        train = np.setdiff1d(seed_ids, test)
        if len(train) < 2:
            continue
        cand = np.setdiff1d(np.arange(net.N), train)          # everything the method did not see
        for m in methods:
            sc = run(m, net, train)
            rows.append({"fold": f, "method": m, **metrics(sc, cand, test)})
    return pd.DataFrame(rows)


def gwas_validate(net, seed_ids: np.ndarray, gwas_ids: np.ndarray, methods=METHODS) -> pd.DataFrame:
    test = np.setdiff1d(gwas_ids, seed_ids)
    if len(test) < 3:
        return pd.DataFrame()
    cand = np.setdiff1d(np.arange(net.N), seed_ids)
    return pd.DataFrame([{"method": m, "n_test": len(test), **metrics(run(m, net, seed_ids), cand, test)}
                         for m in methods])


def richness(net, seed_ids: np.ndarray, n_random: int = 200, rng_seed: int = 42) -> dict:
    """How 'connected' the seeds are. LCC = largest connected component of the subnetwork
    formed by the seeds alone. z-score compares it with degree-matched random gene sets."""
    G = net.G
    names = [net.nodes[i] for i in seed_ids]

    def lcc(nodes):
        H = G.subgraph(nodes)
        return max((len(c) for c in nx.connected_components(H)), default=0)

    obs = lcc(names)
    # degree-matched random sets: sample from the same degree bin (10 log-spaced bins)
    bins = np.digitize(np.log10(net.deg), np.linspace(0, np.log10(net.deg.max()) + 1e-9, 11))
    by_bin = {b: np.where(bins == b)[0] for b in np.unique(bins)}
    rng = np.random.default_rng(rng_seed)
    null = []
    for _ in range(n_random):
        pick = [rng.choice(by_bin[bins[i]]) for i in seed_ids]
        null.append(lcc([net.nodes[j] for j in pick]))
    null = np.array(null)
    return {"n_seeds": len(seed_ids), "seed_lcc": obs, "seed_lcc_frac": obs / max(len(seed_ids), 1),
            "lcc_z": (obs - null.mean()) / (null.std() + 1e-9),
            "mean_seed_degree": float(net.deg[seed_ids].mean())}
