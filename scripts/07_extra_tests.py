"""
Step 7 - two extra tests that close limitations of the main benchmark.

A. Time-split test ("can the past predict the future?")
   seeds = GWAS Catalog genes for the disease that were added to the catalog BEFORE 2019
   test  = GWAS genes added in 2019 or later that are not seeds
   No gene the method sees was known at the cut-off date, so this mimics real discovery.
   Diseases need >= 10 seeds and >= 10 test genes in the network.

B. Brain-specific network
   STRING (score >= 0.7) restricted to proteins expressed in at least one brain region
   (Human Protein Atlas consensus RNA, nTPM >= 1; largest connected component).
   The fast methods are re-run on all 14 diseases (cross-validation + GWAS test, main seeds);
   non-brain diseases act as a control: if tissue specificity matters, brain diseases should
   gain more (or lose less) than the others.

Output: results/timesplit_gwas.csv, results/timesplit_summary.csv,
        results/brain_network.csv, results/brain_network_summary.csv,
        figures/benchmark/F11_timesplit.png, figures/benchmark/F12_brain_network.png
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np                                     # noqa: E402
import pandas as pd                                    # noqa: E402
import requests                                        # noqa: E402
import networkx as nx                                  # noqa: E402
import matplotlib.pyplot as plt                        # noqa: E402
from scipy import stats                                # noqa: E402
from netprio import data, methods, evaluate            # noqa: E402

RES, FIG = ROOT / "results", ROOT / "figures" / "benchmark"
CUTOFF = "2019-01-01"
MIN_GENES = 10
FAST = ["random", "degree", "neighbors", "rwr"]
ORDER = ["random", "degree", "hybrid", "diamond", "embed_lr", "neighbors", "rwr"]
LABEL = {"random": "Random", "degree": "Degree", "neighbors": "Direct neighbours", "rwr": "RWR",
         "diamond": "DIAMOnD", "hybrid": "Hybrid (Bonomi)", "embed_lr": "Embedding + LR"}
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
COL = {"random": "#9a9994", "degree": CAT[3], "hybrid": CAT[1], "diamond": CAT[4], "embed_lr": CAT[6],
       "neighbors": CAT[2], "rwr": CAT[0]}
BRAIN_TISSUES = ["amygdala", "basal ganglia", "cerebellum", "cerebral cortex", "hippocampal formation",
                 "hypothalamus", "midbrain", "spinal cord"]
BRAIN_DISEASES = {"neurodegenerative", "neurodevelopmental/psychiatric"}
HPA_URL = "https://www.proteinatlas.org/download/tsv/rna_tissue_consensus.tsv.zip"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 200, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e5e0",
                     "axes.axisbelow": True, "savefig.bbox": "tight", "figure.facecolor": "white"})


def slug(d):
    return d.lower().replace(" ", "_")


def time_split(net, cfg):
    rows, summ = [], []
    for r in cfg.itertuples():
        g = pd.read_csv(RES / "seeds" / f"{slug(r.name)}_gwas.csv")
        early = net.ids(g.gene[g.first_date < CUTOFF])
        late = np.setdiff1d(net.ids(g.gene[g.first_date >= CUTOFF]), early)
        used = len(early) >= MIN_GENES and len(late) >= MIN_GENES
        summ.append({"disease": r.name, "category": r.category, "seeds_before_2019": len(early),
                     "test_from_2019": len(late), "used": used})
        print(f"time split  {r.name:32s} seeds={len(early):4d} test={len(late):4d} used={used}", flush=True)
        if used:
            rows.append(evaluate.gwas_validate(net, early, late).assign(disease=r.name, category=r.category))
    pd.DataFrame(summ).to_csv(RES / "timesplit_summary.csv", index=False)
    res = pd.concat(rows, ignore_index=True)
    res.to_csv(RES / "timesplit_gwas.csv", index=False)
    return res


def brain_graph(G):
    z = ROOT / "data" / "raw" / "hpa" / "rna_tissue_consensus.tsv.zip"
    if not z.exists():
        z.parent.mkdir(parents=True, exist_ok=True)
        z.write_bytes(requests.get(HPA_URL, timeout=600).content)
    hpa = pd.read_csv(z, sep="\t")
    brain = hpa[hpa.Tissue.isin(BRAIN_TISSUES)].groupby("Gene name").nTPM.max()
    keep = set(brain.index[brain >= 1]) & set(G.nodes)
    H = G.subgraph(keep)
    return H.subgraph(max(nx.connected_components(H), key=len)).copy()


def brain_test(G, cfg, seeds_tab):
    B = brain_graph(G)
    print(f"brain network: {B.number_of_nodes()} proteins, {B.number_of_edges()} interactions", flush=True)
    nets = {"whole": methods.Net(G, data.CACHE, "700"), "brain": methods.Net(B, None, "brain")}
    rows = []
    for r in cfg.itertuples():
        seed_names = seeds_tab.loc[r.name, "seeds"].split(";")
        gw = pd.read_csv(RES / "seeds" / f"{slug(r.name)}_gwas.csv").gene
        for tag, net in nets.items():
            s, t = net.ids(seed_names), net.ids(gw)
            cv = evaluate.cross_validate(net, s, methods=FAST).groupby("method").AUROC.mean()
            gv = evaluate.gwas_validate(net, s, t, methods=FAST).set_index("method").AUROC
            for m in FAST:
                rows.append({"disease": r.name, "category": r.category, "network": tag, "method": m,
                             "n_seeds": len(s), "cv_auroc": cv.get(m, np.nan), "gwas_auroc": gv.get(m, np.nan)})
        print(f"brain net   {r.name:32s} done", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(RES / "brain_network.csv", index=False)
    return res, B


if __name__ == "__main__":
    cfg = pd.read_csv(ROOT / "config" / "diseases.csv")
    seeds_tab = pd.read_csv(RES / "seeds_summary.csv").set_index("disease")
    G = data.load_string_network(700)
    net = methods.Net(G, data.CACHE, "700")

    # ---------------- A. time split
    ts = time_split(net, cfg)
    piv = ts.pivot(index="disease", columns="method", values="AUROC")[ORDER]
    fr = stats.friedmanchisquare(*[piv[m] for m in ORDER])
    wil = {m: stats.wilcoxon(piv.rwr, piv[m]).pvalue for m in ORDER if m != "rwr"}
    tsum = pd.DataFrame({"mean_AUROC": piv.mean(), "mean_rank": piv.rank(axis=1, ascending=False).mean(),
                         "n_best": piv.idxmax(axis=1).value_counts().reindex(ORDER).fillna(0).astype(int),
                         "wilcoxon_p_rwr_vs": pd.Series(wil)})
    tsum.to_csv(RES / "analysis_timesplit.csv")
    print(tsum.round(3)); print("Friedman p =", fr.pvalue)

    fig, ax = plt.subplots(figsize=(8, 4.6))
    d = piv.sort_values("rwr")
    y = np.arange(len(d))
    for m in ORDER:
        ax.scatter(d[m], y, s=28 if m != "rwr" else 55, color=COL[m], label=LABEL[m], zorder=3 if m == "rwr" else 2)
    ax.axvline(0.5, color="#9a9994", ls="--", lw=1)
    ax.set_yticks(y); ax.set_yticklabels(d.index)
    ax.set_xlabel("AUROC on GWAS genes added from 2019 (seeds = GWAS genes added before 2019)")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4)
    ax.set_title(f"Time-split test: genes known before 2019 predict later GWAS genes; RWR mean {piv.rwr.mean():.2f}, "
                 f"Friedman p = {fr.pvalue:.0e}", fontsize=10)
    fig.savefig(FIG / "F11_timesplit.png"); plt.close(fig)

    # ---------------- B. brain network
    br, B = brain_test(G, cfg, seeds_tab)
    w = br.pivot_table(index=["disease", "category", "method"], columns="network",
                       values=["cv_auroc", "gwas_auroc"]).reset_index()
    w.columns = ["_".join(c).strip("_") for c in w.columns]
    w["d_cv"] = w.cv_auroc_brain - w.cv_auroc_whole
    w["d_gwas"] = w.gwas_auroc_brain - w.gwas_auroc_whole
    w["brain_disease"] = w.category.isin(BRAIN_DISEASES)
    rwr = w[w.method == "rwr"]
    mw_cv = stats.mannwhitneyu(rwr.d_cv[rwr.brain_disease], rwr.d_cv[~rwr.brain_disease])
    mw_gw = stats.mannwhitneyu(rwr.d_gwas[rwr.brain_disease], rwr.d_gwas[~rwr.brain_disease])
    bsum = pd.DataFrame([{"group": "brain diseases" if b else "other diseases", "n": len(g),
                          "mean_change_cv_rwr": g.d_cv.mean(), "mean_change_gwas_rwr": g.d_gwas.mean()}
                         for b, g in rwr.groupby("brain_disease")])
    bsum["mannwhitney_p_cv"], bsum["mannwhitney_p_gwas"] = mw_cv.pvalue, mw_gw.pvalue
    bsum["brain_net_proteins"], bsum["brain_net_edges"] = B.number_of_nodes(), B.number_of_edges()
    bsum.to_csv(RES / "brain_network_summary.csv", index=False)
    w.to_csv(RES / "brain_network.csv", index=False)
    print(bsum.round(4))

    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True)
    d = rwr.sort_values("d_gwas")
    for ax, col, lab in [(axs[0], "d_cv", "cross-validation"), (axs[1], "d_gwas", "GWAS test")]:
        colors = [CAT[1] if b else "#9a9994" for b in d.brain_disease]
        ax.barh(d.disease, d[col], color=colors, height=0.65)
        ax.axvline(0, color="#52514e", lw=0.8)
        ax.set_xlabel(f"change in RWR AUROC, {lab}\n(brain network − whole network)")
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_locator(plt.MaxNLocator(5))
    axs[1].scatter([], [], color=CAT[1], label="brain disease"); axs[1].scatter([], [], color="#9a9994", label="other disease")
    fig.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, 0.95), ncol=2)
    fig.suptitle(f"Brain-specific network ({B.number_of_nodes():,} proteins): change for brain vs other diseases "
                 f"(GWAS test Mann–Whitney p = {mw_gw.pvalue:.2f})", fontsize=10.5, y=1.02)
    fig.savefig(FIG / "F12_brain_network.png"); plt.close(fig)
    print("done")
