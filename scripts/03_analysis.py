"""
Step 3 - analysis and figures of the benchmark.

  F1  AUROC heatmap: disease x method (cross-validation)
  F2  method ranking across diseases (average rank + Friedman test)
  F3  cross-validation vs independent GWAS test (how much CV over-estimates)
  F4  WHEN does it work: performance vs data richness (Spearman correlation)
  F5  robustness: STRING >= 0.7 vs >= 0.9
  F6  GWAS-test heatmap
Output: figures/benchmark/*.png and results/analysis_*.csv
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np                                     # noqa: E402
import pandas as pd                                    # noqa: E402
import matplotlib.pyplot as plt                        # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from scipy import stats                                # noqa: E402

RES = ROOT / "results"
FIG = ROOT / "figures" / "benchmark"
FIG.mkdir(parents=True, exist_ok=True)

CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
GREY, INK, INK2 = "#9a9994", "#0b0b0b", "#52514e"
SEQ = LinearSegmentedColormap.from_list("seq", ["#f4f8fd", "#86b6ef", "#2a78d6", "#104281"])
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 200, "font.size": 10, "axes.titlesize": 11,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e5e0", "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "savefig.bbox": "tight", "figure.facecolor": "white"})
LABEL = {"random": "Random", "degree": "Degree", "neighbors": "Direct neighbours", "rwr": "RWR",
         "diamond": "DIAMOnD", "hybrid": "Hybrid (Bonomi)", "embed_lr": "Embedding + LR"}
ORDER = ["random", "degree", "hybrid", "diamond", "embed_lr", "neighbors", "rwr"]
COL = {m: c for m, c in zip(ORDER, [GREY, CAT[3], CAT[1], CAT[4], CAT[6], CAT[2], CAT[0]])}


def save(fig, name):
    fig.savefig(FIG / f"{name}.png")
    plt.close(fig)


def short(d):
    return {"amyotrophic lateral sclerosis": "ALS", "autism spectrum disorder": "Autism spectrum",
            "type 1 diabetes mellitus": "Type 1 diabetes", "type 2 diabetes mellitus": "Type 2 diabetes",
            "coronary artery disorder": "Coronary artery dis.", "rheumatoid arthritis": "Rheumatoid arthritis",
            "Alzheimer disease": "Alzheimer's", "Parkinson disease": "Parkinson's",
            "Crohn disease": "Crohn's"}.get(d, d.capitalize())


if __name__ == "__main__":
    summ = pd.read_csv(RES / "seeds_summary.csv")
    cv = pd.read_csv(RES / "benchmark_cv.csv")
    gw = pd.read_csv(RES / "benchmark_gwas.csv")
    rich = pd.read_csv(RES / "richness.csv")
    main = "STRING>=0.7"

    cvm = (cv[cv.network == main].groupby(["disease", "method"])[["AUROC", "AUPRC_ratio", "Recall@100"]]
           .mean().reset_index())
    cvm.to_csv(RES / "analysis_cv_mean.csv", index=False)
    order_d = summ.sort_values("n_stable", ascending=False).disease.tolist()

    # ---------------- F1 heatmap
    M = cvm.pivot(index="disease", columns="method", values="AUROC").loc[order_d, ORDER]
    fig, ax = plt.subplots(figsize=(8.6, 6.2))
    im = ax.imshow(M.values, cmap=SEQ, vmin=0.4, vmax=1.0, aspect="auto"); ax.grid(False)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8, color="white" if v > 0.8 else INK)
    ax.set_xticks(range(len(ORDER))); ax.set_xticklabels([LABEL[m] for m in ORDER], rotation=30, ha="right")
    n_st = summ.set_index("disease").n_stable
    ax.set_yticks(range(len(order_d)))
    ax.set_yticklabels([f"{short(d)}  ({n_st[d]})" for d in order_d])
    ax.set_xlabel("method"); ax.set_ylabel("disease  (number of stable seed genes)")
    fig.colorbar(im, ax=ax, fraction=.035, label="AUROC (0.5 = random)")
    ax.set_title("Cross-validation: seed-based methods recover hidden known genes in every disease;\n"
                 "degree and the Bonomi hybrid lag behind")
    save(fig, "F1_cv_auroc_heatmap")

    # ---------------- F2 average rank + Friedman
    R = M.rank(axis=1, ascending=False)
    fr = stats.friedmanchisquare(*[M[m].values for m in ORDER])
    avg = R.mean().sort_values()
    pd.DataFrame({"mean_AUROC": M.mean(), "mean_rank": R.mean(), "median_AUROC": M.median()}).loc[avg.index] \
        .to_csv(RES / "analysis_method_ranking.csv")
    # paired Wilcoxon: best method vs every other
    best = avg.index[0]
    wil = {m: stats.wilcoxon(M[best], M[m]).pvalue for m in ORDER if m != best}
    pd.Series(wil, name=f"wilcoxon_p_vs_{best}").to_csv(RES / "analysis_wilcoxon.csv")
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.barh([LABEL[m] for m in avg.index][::-1], avg.values[::-1],
            color=[COL[m] for m in avg.index][::-1], height=.6)
    ax.set_xlabel(f"average rank across {len(M)} diseases (1 = best)"); ax.grid(axis="y", visible=False)
    ax.set_title(f"{LABEL[best]} ranks best overall (Friedman test p = {fr.pvalue:.1e})")
    save(fig, "F2_method_ranking")

    # ---------------- F3 CV vs GWAS
    gwm = gw.pivot(index="disease", columns="method", values="AUROC")
    both = pd.DataFrame({"CV": M["rwr"], "GWAS": gwm["rwr"]}).dropna().loc[[d for d in order_d if d in gwm.index]]
    fig, ax = plt.subplots(figsize=(8, 5))
    y = np.arange(len(both))
    ax.hlines(y, both.GWAS, both.CV, color="#cfcec8", lw=2)
    ax.scatter(both.CV, y, color=CAT[0], s=45, zorder=3, label="cross-validation (hidden known genes)")
    ax.scatter(both.GWAS, y, color=CAT[1], s=45, zorder=3, label="independent GWAS genes")
    ax.axvline(0.5, color=GREY, ls="--", lw=1); ax.text(0.505, len(both) - .6, "random", color=INK2, fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels([short(d) for d in both.index]); ax.invert_yaxis()
    ax.set_xlabel("AUROC of RWR"); ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8)
    ax.set_title("Cross-validation over-estimates: on independent GWAS genes RWR drops from ~0.93 to ~0.60 AUROC")
    save(fig, "F3_cv_vs_gwas")
    both.to_csv(RES / "analysis_cv_vs_gwas_rwr.csv")

    # ---------------- F4 when does it work
    rr = rich[rich.network == main].set_index("disease")
    tab = summ.set_index("disease")[["n_stable", "n_curated", "relaxed", "category"]].join(
        rr[["seed_lcc_frac", "lcc_z", "mean_seed_degree"]])
    tab["rwr_cv_auroc"] = M["rwr"]; tab["best_cv_auroc"] = M.drop(columns="random").max(axis=1)
    tab["rwr_cv_recall100"] = cvm[cvm.method == "rwr"].set_index("disease")["Recall@100"]
    tab["rwr_gwas_auroc"] = gwm["rwr"]
    tab.to_csv(RES / "analysis_richness_vs_performance.csv")
    corr = []
    for x in ["n_stable", "n_curated", "seed_lcc_frac", "lcc_z", "mean_seed_degree"]:
        for yv in ["rwr_cv_auroc", "rwr_cv_recall100", "rwr_gwas_auroc"]:
            d = tab[[x, yv]].dropna()
            rho, p = stats.spearmanr(d[x], d[yv])
            corr.append({"richness_measure": x, "performance": yv, "spearman_rho": rho, "p": p, "n": len(d)})
    pd.DataFrame(corr).to_csv(RES / "analysis_correlations.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    catcol = {c: CAT[i] for i, c in enumerate(sorted(tab.category.unique()))}
    for ax, x, xl in [(axes[0], "lcc_z", "seed connectivity (LCC z-score vs random gene sets)"),
                      (axes[1], "n_stable", "number of stable seed genes")]:
        for c, sub in tab.groupby("category"):
            ax.scatter(sub[x], sub["rwr_cv_recall100"], s=50, color=catcol[c], label=c, zorder=3,
                       edgecolor=["#c0392b" if r else "white" for r in sub.relaxed], linewidth=1.5)
        for d, row in tab.iterrows():
            ax.annotate(short(d), (row[x], row["rwr_cv_recall100"]), fontsize=7, xytext=(4, 3), textcoords="offset points")
        rho = pd.DataFrame(corr).query("richness_measure == @x and performance == 'rwr_cv_recall100'").iloc[0]
        ax.set_xlabel(xl); ax.set_ylabel("RWR recall@100 (cross-validation)")
        ax.set_title(f"Spearman rho = {rho.spearman_rho:.2f} (p = {rho.p:.3f}, n = {int(rho.n)})")
    axes[1].legend(frameon=False, fontsize=7, loc="upper left")
    fig.suptitle("No single data-richness measure predicts cross-validation performance across 14 diseases "
                 "(red ring = relaxed seeds)", y=1.02)
    save(fig, "F4_richness_vs_performance")

    # ---------------- F5 robustness 0.7 vs 0.9
    r9 = cv[cv.network == "STRING>=0.9"].groupby(["disease", "method"]).AUROC.mean().unstack()
    if len(r9):
        fig, ax = plt.subplots(figsize=(5, 4.6))
        for m in ["degree", "neighbors", "rwr"]:
            ax.scatter(M[m], r9.loc[M.index, m], s=35, color=COL[m], label=LABEL[m], zorder=3)
        ax.plot([.4, 1], [.4, 1], color=GREY, ls="--", lw=1)
        ax.set_xlabel("AUROC, STRING >= 0.7 (main)"); ax.set_ylabel("AUROC, STRING >= 0.9 (as in Bonomi)")
        ax.legend(frameon=False, fontsize=8)
        drop = (M[["degree", "neighbors", "rwr"]] - r9.loc[M.index, ["degree", "neighbors", "rwr"]]).mean()
        pd.DataFrame({"mean_AUROC_drop_0.7_to_0.9": drop}).to_csv(RES / "analysis_network_robustness.csv")
        ax.set_title(f"The stricter 0.9 network (Bonomi's) scores lower for every method\n"
                     f"(mean AUROC drop: RWR {drop['rwr']:.3f}, degree {drop['degree']:.3f})")
        save(fig, "F5_network_robustness")

    # ---------------- F6 GWAS heatmap
    G6 = gwm.loc[[d for d in order_d if d in gwm.index], ORDER]
    fig, ax = plt.subplots(figsize=(8.6, 6))
    im = ax.imshow(G6.values, cmap=SEQ, vmin=0.4, vmax=0.75, aspect="auto"); ax.grid(False)
    for i in range(G6.shape[0]):
        for j in range(G6.shape[1]):
            ax.text(j, i, f"{G6.values[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if G6.values[i, j] > 0.65 else INK)
    ax.set_xticks(range(len(ORDER))); ax.set_xticklabels([LABEL[m] for m in ORDER], rotation=30, ha="right")
    ntest = gw.drop_duplicates("disease").set_index("disease").n_test
    ax.set_yticks(range(len(G6))); ax.set_yticklabels([f"{short(d)}  ({ntest[d]} GWAS genes)" for d in G6.index])
    fig.colorbar(im, ax=ax, fraction=.035, label="AUROC (0.5 = random)")
    ax.set_xlabel("method"); ax.set_ylabel("disease")
    ax.set_title("Independent GWAS test: every method falls to modest AUROC (about 0.55-0.70);\n"
                 "RWR is still the best, immune diseases score highest")
    save(fig, "F6_gwas_auroc_heatmap")
    # ---------------- F8 GWAS performance by disease category (the one significant predictor)
    tab["group"] = np.where(tab.category == "immune", "immune", "other")
    mw = stats.mannwhitneyu(tab.loc[tab.group == "immune", "rwr_gwas_auroc"],
                            tab.loc[tab.group == "other", "rwr_gwas_auroc"])
    fig, ax = plt.subplots(figsize=(7.5, 4))
    cats = sorted(tab.category.unique())
    for i, c in enumerate(cats):
        v = tab.loc[tab.category == c]
        ax.scatter(np.full(len(v), i) + np.linspace(-.12, .12, len(v)), v.rwr_gwas_auroc, s=55,
                   color=catcol[c], zorder=3)
        for (d, row), xo in zip(v.iterrows(), np.linspace(-.12, .12, len(v))):
            ax.annotate(short(d), (i + xo, row.rwr_gwas_auroc), fontsize=7, xytext=(5, -2), textcoords="offset points")
    ax.axhline(0.5, color=GREY, ls="--", lw=1)
    ax.set_xticks(range(len(cats))); ax.set_xticklabels(cats, rotation=15)
    ax.set_ylabel("RWR AUROC on independent GWAS genes"); ax.set_xlabel("disease category")
    ax.set_title(f"Immune diseases are easiest: GWAS AUROC {tab.loc[tab.group=='immune','rwr_gwas_auroc'].mean():.2f} "
                 f"vs {tab.loc[tab.group=='other','rwr_gwas_auroc'].mean():.2f} (Mann-Whitney p = {mw.pvalue:.3f})")
    save(fig, "F8_gwas_by_category")

    # ---------------- reliability rule used by the web app (honest: richness did not predict success)
    import json
    rule = {"note": "Data-richness measures did not predict performance (all Spearman p > 0.1, n = 14). "
                    "The app therefore only flags diseases with too few verified genes (relaxed seeds) as LOW, "
                    "never claims HIGH, and reports the benchmark's expected performance.",
            "low_if_relaxed": True,
            "expected_cv_auroc_rwr": round(float(M["rwr"].mean()), 3),
            "expected_gwas_auroc_rwr": round(float(gwm["rwr"].mean()), 3),
            "expected_gwas_auroc_immune": round(float(tab.loc[tab.group == "immune", "rwr_gwas_auroc"].mean()), 3),
            "expected_gwas_auroc_other": round(float(tab.loc[tab.group == "other", "rwr_gwas_auroc"].mean()), 3),
            "immune_vs_other_mannwhitney_p": round(float(mw.pvalue), 4)}
    (RES / "reliability_rule.json").write_text(json.dumps(rule, indent=2))
    print("figures written to", FIG)
