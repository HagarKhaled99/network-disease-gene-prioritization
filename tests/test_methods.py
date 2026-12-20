"""The seven prioritization methods (src/netprio/methods.py)."""
import numpy as np
import pytest

from netprio import evaluate, methods


@pytest.mark.parametrize("m", methods.METHODS)
def test_every_method_scores_every_protein(toy, m):
    net, module = toy
    s = methods.run(m, net, module[:15])
    assert s.shape == (net.N,)
    assert np.all(np.isfinite(s))


def test_random_is_reproducible_and_ignores_seeds(toy):
    net, module = toy
    a = methods.run("random", net, module[:5])
    b = methods.run("random", net, module[5:15])
    assert np.array_equal(a, b)


def test_degree_is_number_of_partners(toy):
    net, module = toy
    s = methods.run("degree", net, module)
    expected = np.array([net.G.degree(n) for n in net.nodes])
    assert np.array_equal(s, expected)


def test_neighbors_counts_seed_partners(toy):
    net, module = toy
    seeds = module[:10]
    s = methods.run("neighbors", net, seeds)
    seed_names = {net.nodes[i] for i in seeds}
    for i in [0, 50, 150, 299]:
        count = len(set(net.G.neighbors(net.nodes[i])) & seed_names)
        assert int(round(s[i])) == count                     # (tiny degree tie-break added on top)


def test_rwr_is_a_probability_distribution_centred_on_seeds(toy):
    net, module = toy
    seeds = module[:10]
    p = methods.run("rwr", net, seeds)
    assert np.all(p >= 0)
    assert p.sum() == pytest.approx(1.0, abs=1e-6)
    others = np.setdiff1d(np.arange(net.N), seeds)
    assert p[seeds].mean() > 10 * p[others].mean()           # restart 0.7 keeps most mass at the seeds


def test_hybrid_score_is_between_0_and_1(toy):
    net, module = toy
    s = methods.run("hybrid", net, module[:15])
    assert s.min() >= 0 and s.max() <= 1 + 1e-9


def test_diamond_never_ranks_the_seeds_and_adds_module_members_first(toy):
    net, module = toy
    seeds = module[:15]
    s = methods.run("diamond", net, seeds)
    assert np.all(s[seeds] == 0)
    first_added = np.argsort(-s)[:5]
    assert len(np.intersect1d(first_added, module)) >= 4     # the hidden module genes join first


@pytest.mark.parametrize("m", ["rwr", "neighbors", "diamond", "embed_lr", "hybrid"])
def test_seed_based_methods_find_the_planted_module(toy, m):
    net, module = toy
    auroc = evaluate.cross_validate(net, module, methods=[m]).AUROC.mean()
    assert auroc > 0.8, f"{m} should recover hidden module genes (AUROC {auroc:.2f})"


def test_random_baseline_is_near_chance(toy):
    net, module = toy
    auroc = evaluate.cross_validate(net, module, methods=["random"]).AUROC.mean()
    assert 0.25 < auroc < 0.75
