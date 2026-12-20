"""Shared test setup.

Most tests use a small synthetic network (300 proteins) with a planted "disease module": 25 proteins that are
much more densely connected to each other than to the rest. That gives a known right answer, so we can check
that the algorithms find the module, and the tests run in seconds without any download.

Tests marked `real_data` use the real STRING network and results/ tables; they are skipped automatically when
data/cache has not been built yet (python scripts/01_get_seeds.py and the notebooks build it).
"""
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "web" / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from netprio import methods   # noqa: E402

N_NODES, MODULE = 300, 25
HAS_REAL_DATA = (ROOT / "data" / "cache" / "string_human_700.pkl").exists()
real_data = pytest.mark.skipif(not HAS_REAL_DATA, reason="data/cache not built (run the notebooks first)")


def planted_module_graph(seed: int = 7) -> tuple[nx.Graph, list[str]]:
    """Random background network + one dense module (the 'disease genes')."""
    rng = np.random.default_rng(seed)
    G = nx.Graph()
    names = [f"P{i:03d}" for i in range(N_NODES)]
    G.add_nodes_from(names)
    for i in range(N_NODES):                                  # a ring keeps everything connected
        G.add_edge(names[i], names[(i + 1) % N_NODES])
    for _ in range(600):                                      # sparse random background
        a, b = rng.choice(N_NODES, 2, replace=False)
        G.add_edge(names[a], names[b])
    module = names[:MODULE]
    for i in range(MODULE):                                   # dense module: ~40% of pairs linked
        for j in range(i + 1, MODULE):
            if rng.random() < 0.4:
                G.add_edge(module[i], module[j])
    return G, module


@pytest.fixture(scope="session")
def toy():
    """(net, module_ids) for the synthetic network; shared by all tests (features/embedding computed once)."""
    G, module = planted_module_graph()
    net = methods.Net(G, cache_dir=None, tag="test")
    return net, net.ids(module)
