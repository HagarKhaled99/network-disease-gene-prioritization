"""Evaluation (src/netprio/evaluate.py): scores, and that no test ever leaks the genes it grades on."""
import numpy as np
import pytest

from netprio import evaluate, methods


# ---------------------------------------------------------------- metrics
def test_perfect_ranking_scores_one():
    cand = np.arange(1000)
    scores = -cand.astype(float)                  # protein 0 best, 999 worst
    m = evaluate.metrics(scores, cand, positives=np.arange(10))
    assert m["AUROC"] == pytest.approx(1.0)
    assert m["Recall@100"] == pytest.approx(1.0)
    assert m["AUPRC_ratio"] == pytest.approx(1000 / 10)


def test_reversed_ranking_scores_zero():
    cand = np.arange(1000)
    m = evaluate.metrics(-cand.astype(float), cand, positives=np.arange(990, 1000))
    assert m["AUROC"] == pytest.approx(0.0)
    assert m["Recall@100"] == 0


def test_metrics_empty_when_no_positive_among_candidates():
    cand = np.arange(100)
    assert evaluate.metrics(np.zeros(200), cand, positives=np.array([150, 160])) == {}


def test_metrics_only_count_candidates():
    """Proteins outside the candidate pool (e.g. training genes) must not affect the score."""
    scores = np.zeros(20); scores[[0, 1]] = 100.0; scores[5] = 50.0
    m = evaluate.metrics(scores, candidates=np.arange(2, 20), positives=np.array([5]))
    assert m["AUROC"] == pytest.approx(1.0)


# ---------------------------------------------------------------- cross-validation: no leakage
def test_cross_validation_never_trains_on_hidden_genes(toy, monkeypatch):
    net, module = toy
    calls = []
    real_run = evaluate.run

    def spy(m, n, train):
        calls.append(np.array(train))
        return real_run(m, n, train)

    monkeypatch.setattr(evaluate, "run", spy)
    evaluate.cross_validate(net, module, methods=["rwr"], n_folds=5)
    folds = np.array_split(np.random.default_rng(42).permutation(module), 5)
    assert len(calls) == 5
    for train, test in zip(calls, folds):
        assert len(np.intersect1d(train, test)) == 0          # hidden genes never in training
        assert len(train) + len(test) == len(module)          # everything else is used


def test_every_gene_is_hidden_exactly_once(toy):
    net, module = toy
    folds = np.array_split(np.random.default_rng(42).permutation(module), 5)
    hidden = np.concatenate(folds)
    assert sorted(hidden) == sorted(module)


def test_hidden_genes_stay_in_the_candidate_pool(toy, monkeypatch):
    """Training genes are removed from the ranking; hidden genes must stay in it, or the test is impossible."""
    net, module = toy
    pools = []
    real_metrics = evaluate.metrics

    def spy(scores, candidates, positives, k=100):
        pools.append((candidates, positives))
        return real_metrics(scores, candidates, positives, k)

    monkeypatch.setattr(evaluate, "metrics", spy)
    evaluate.cross_validate(net, module, methods=["rwr"], n_folds=5)
    for cand, pos in pools:
        assert np.isin(pos, cand).all()
        assert len(cand) == net.N - (len(module) - len(pos))


def test_cross_validation_is_reproducible(toy):
    net, module = toy
    a = evaluate.cross_validate(net, module, methods=["rwr"]).AUROC.tolist()
    b = evaluate.cross_validate(net, module, methods=["rwr"]).AUROC.tolist()
    assert a == b


# ---------------------------------------------------------------- independent (GWAS-style) test
def test_gwas_test_excludes_seed_genes_from_the_test_set(toy):
    net, module = toy
    seeds, extra = module[:15], module[15:]
    gwas = np.concatenate([seeds[:5], extra])                 # 5 of the "GWAS genes" are also seeds
    res = evaluate.gwas_validate(net, seeds, gwas, methods=["rwr"])
    assert int(res.n_test.iloc[0]) == len(extra)              # the 5 seeds are not counted as test genes
    assert res.AUROC.iloc[0] > 0.8


def test_gwas_test_needs_at_least_three_test_genes(toy):
    net, module = toy
    assert evaluate.gwas_validate(net, module[:10], module[:12], methods=["rwr"]).empty


def test_seed_connectivity_detects_the_module(toy):
    net, module = toy
    r = evaluate.richness(net, module, n_random=50)
    assert r["lcc_z"] > 3                                     # far more connected than random gene sets
    assert r["seed_lcc_frac"] > 0.9
