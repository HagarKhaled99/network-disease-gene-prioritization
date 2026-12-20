"""Leiden clustering in the case studies must not depend on the order in which proteins arrive
(Python randomises string hashing between runs; before the fix this changed the clusters)."""
import importlib.util

import networkx as nx
import numpy as np

from conftest import ROOT, planted_module_graph


def load_case_studies():
    spec = importlib.util.spec_from_file_location("case_studies", ROOT / "scripts" / "04_case_studies.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_leiden_clusters_do_not_depend_on_node_order():
    cs = load_case_studies()
    G, _ = planted_module_graph()
    results = []
    for seed in range(4):
        order = np.random.default_rng(seed).permutation(list(G.nodes))
        H = nx.Graph()
        H.add_nodes_from(order)
        edges = list(G.edges)
        H.add_edges_from(edges[i] for i in np.random.default_rng(seed + 10).permutation(len(edges)))
        results.append(cs.leiden(H))
    assert all(r == results[0] for r in results)


def test_planted_module_ends_up_in_one_cluster():
    cs = load_case_studies()
    G, module = planted_module_graph()
    lab = cs.leiden(G)
    module_labels = [lab.get(n) for n in module]
    most = max(set(module_labels), key=module_labels.count)
    assert module_labels.count(most) >= 0.8 * len(module)
