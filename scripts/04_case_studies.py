"""
Step 4 - case studies: clusters compared with enrichment (course requirement) + top candidates.

For a few diseases (default: Alzheimer's = data-rich, breast cancer = data-rich non-brain,
dyslexia = data-poor):
  1. rank every protein with RWR from ALL seeds (the best method in the benchmark)
  2. take seeds + top 100 new candidates, build their subnetwork in the global STRING network
  3. split it into clusters with Leiden (modularity), keep clusters of >= 5 genes
  4. STRING enrichment API per cluster (GO Process, KEGG, Reactome, WikiPathways; FDR < 0.05)
  5. compare: does each cluster have its own significant, specific pathways?
  6. for dyslexia: which GWAS genes (Doust et al. 2022) land in the top 100?
Output: results/case_<disease>_top.csv, results/case_<disease>_clusters.csv,
        results/case_<disease>_enrichment.csv, figures/benchmark/F7_case_<disease>.png
"""
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np                                     # noqa: E402
import pandas as pd                                    # noqa: E402
import requests                                        # noqa: E402
import matplotlib.pyplot as plt                        # noqa: E402
import networkx as nx                                  # noqa: E402
from netprio import data, methods                      # noqa: E402

RES, FIG = ROOT / "results", ROOT / "figures" / "benchmark"
FIG.mkdir(parents=True, exist_ok=True)
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]


def slug(d):
    return d.lower().replace(" ", "_")


def leiden(H: nx.Graph, min_size: int = 5) -> dict:
    import igraph as ig
    import leidenalg
    # fixed node and edge order: Python randomises string hashing per run, so without sorting the
    # same subnetwork could reach Leiden in a different order and give different clusters
    S = nx.Graph()
    S.add_nodes_from(sorted(H.nodes))
    S.add_edges_from(sorted(tuple(sorted(e)) for e in H.edges))
    g = ig.Graph.from_networkx(S)
    part = leidenalg.find_partition(g, leidenalg.ModularityVertexPartition, n_iterations=10, seed=42)
    lab, k = {}, 0
    for comm in sorted(part, key=len, reverse=True):
        if len(comm) >= min_size:
            k += 1
            for v in comm:
                lab[g.vs[v]["_nx_name"]] = k
    return lab


def enrichment(genes, tag):
    # the cache name includes a hash of the gene list, so a cluster whose genes change is never
    # matched with an old cluster's enrichment result
    key = hashlib.md5(",".join(sorted(genes)).encode()).hexdigest()[:10]
    path = data.RAW / f"STRING_enrich_case_{tag}_{key}.json"
    if not path.exists():
        r = requests.post("https://string-db.org/api/json/enrichment",
                          data={"identifiers": "\r".join(genes), "species": 9606,
                                "caller_identity": "student_bioinformatics_project"}, timeout=600)
        path.write_text(r.text, encoding="utf-8")
        time.sleep(1)
    df = pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))
    if df.empty or "category" not in df:
        return pd.DataFrame()
    return df[df.category.isin(["Process", "KEGG", "RCTM", "WikiPathways"]) & (df.fdr < 0.05)].sort_values("fdr")


def case(disease: str, net, k_top: int = 100):
    summ = pd.read_csv(RES / "seeds_summary.csv").set_index("disease")
    seeds = net.ids(summ.loc[disease, "seeds"].split(";"))
    gw = set(pd.read_csv(RES / "seeds" / f"{slug(disease)}_gwas.csv").gene)
    sc = methods.m_rwr(net, seeds)
    sc[seeds] = -1
    top = np.argsort(-sc)[:k_top]
    top_df = pd.DataFrame({"rank": range(1, k_top + 1), "gene": [net.nodes[i] for i in top],
                           "rwr_score": sc[top], "degree": net.deg[top].astype(int),
                           "in_gwas_catalog": [net.nodes[i] in gw for i in top]})
    top_df.to_csv(RES / f"case_{slug(disease)}_top.csv", index=False)

    nodes = [net.nodes[i] for i in seeds] + top_df.gene.tolist()
    H = net.G.subgraph(nodes).copy()
    H.remove_nodes_from([n for n in list(H) if H.degree(n) == 0])
    lab = leiden(H)
    cl = pd.DataFrame({"gene": list(lab), "cluster": list(lab.values())})
    cl["seed"] = cl.gene.isin([net.nodes[i] for i in seeds])
    cl.to_csv(RES / f"case_{slug(disease)}_clusters.csv", index=False)

    rows = []
    for c, g in cl.groupby("cluster"):
        e = enrichment(sorted(g.gene), f"{slug(disease)}_C{c}")
        rows.append({"cluster": c, "size": len(g), "n_seeds": int(g.seed.sum()), "n_sig_terms": len(e),
                     "top_term": e.description.iloc[0] if len(e) else "",
                     "top_category": e.category.iloc[0] if len(e) else "",
                     "top_fdr": e.fdr.iloc[0] if len(e) else np.nan,
                     "top3_terms": " | ".join(e.description.head(3)),
                     "genes": ", ".join(sorted(g.gene))})
        if len(e):
            e.assign(cluster=c).to_csv(RES / f"case_{slug(disease)}_enrichment.csv", mode="a",
                                       header=not (RES / f"case_{slug(disease)}_enrichment.csv").exists(), index=False)
    ctab = pd.DataFrame(rows)
    ctab.to_csv(RES / f"case_{slug(disease)}_cluster_summary.csv", index=False)

    # figure: subnetwork coloured by cluster, seeds ringed
    keep = cl.gene.tolist()
    S = H.subgraph(keep)
    pos = nx.spring_layout(S, seed=42, k=1.5 / np.sqrt(len(S)), iterations=200)
    fig, ax = plt.subplots(figsize=(11, 8)); ax.axis("off")
    nx.draw_networkx_edges(S, pos, ax=ax, edge_color="#dcdbd5", width=0.4)
    colors = [CAT[(lab[n] - 1) % len(CAT)] for n in S]
    nx.draw_networkx_nodes(S, pos, ax=ax, node_color=colors, node_size=45,
                           edgecolors=["#0b0b0b" if n in set(cl.gene[cl.seed]) else "white" for n in S],
                           linewidths=[1.2 if n in set(cl.gene[cl.seed]) else .3 for n in S])
    top10 = set(top_df.gene.head(10))
    nx.draw_networkx_labels(S, pos, labels={n: n for n in S if n in top10}, font_size=8, font_weight="bold", ax=ax)
    for r in ctab.itertuples():
        ax.scatter([], [], color=CAT[(r.cluster - 1) % len(CAT)], s=40,
                   label=f"C{r.cluster} ({r.size}): {r.top_term[:45] or 'no significant term'}")
    ax.legend(frameon=False, fontsize=7, loc="upper left", bbox_to_anchor=(1, 1))
    ax.set_title(f"{disease}: seeds (black ring) + top {k_top} RWR candidates, Leiden clusters "
                 f"labelled with their top enriched pathway; top-10 candidates named")
    fig.savefig(FIG / f"F7_case_{slug(disease)}.png", bbox_inches="tight", dpi=200); plt.close(fig)
    return top_df, ctab


if __name__ == "__main__":
    net = methods.Net(data.load_string_network(700), data.CACHE, "700")
    for d in sys.argv[1:] or ["Alzheimer disease", "breast cancer", "dyslexia"]:
        for f in RES.glob(f"case_{slug(d)}_enrichment.csv"):
            f.unlink()
        top, ctab = case(d, net)
        print(f"\n=== {d}: top 10 = {', '.join(top.gene.head(10))}")
        print(f"GWAS genes in top 100: {int(top.in_gwas_catalog.sum())}")
        print(ctab[["cluster", "size", "n_seeds", "n_sig_terms", "top_term", "top_fdr"]].to_string(index=False))
