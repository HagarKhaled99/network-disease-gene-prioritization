"""
Step 5 - a cleaner independent test with NCBI ClinVar seeds.

Problem it fixes: in the main benchmark the seeds come from DISEASES + Open Targets, and both use
GWAS evidence to score genes. The test genes are GWAS genes. So the seeds were partly chosen with
the same kind of evidence that we test on.

Fix: seeds = genes that NCBI ClinVar links to the disease (rare, clinically tested variants);
test  = GWAS Catalog genes (common variants) that are NOT ClinVar seeds.
The two lists come from different kinds of genetic studies, so this test is much more independent.

Diseases need >= 8 ClinVar genes in the network; the rest are reported as 'too few'.
Output: results/clinvar/<disease>_clinvar.csv (gene lists, for checking by eye),
        results/clinvar_summary.csv, results/clinvar_gwas.csv,
        figures/benchmark/F9_clinvar_vs_main.png, F10_clinvar_method_ranking.png
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np                                     # noqa: E402
import pandas as pd                                    # noqa: E402
import matplotlib.pyplot as plt                        # noqa: E402
from scipy import stats                                # noqa: E402
from netprio import data, methods, evaluate            # noqa: E402

RES, FIG = ROOT / "results", ROOT / "figures" / "benchmark"
(RES / "clinvar").mkdir(parents=True, exist_ok=True)
MIN_SEEDS = 8
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
GREY, INK2 = "#9a9994", "#52514e"
LABEL = {"random": "Random", "degree": "Degree", "neighbors": "Direct neighbours", "rwr": "RWR",
         "diamond": "DIAMOnD", "hybrid": "Hybrid (Bonomi)", "embed_lr": "Embedding + LR"}
COL = {"random": GREY, "degree": CAT[3], "hybrid": CAT[1], "diamond": CAT[4], "embed_lr": CAT[6],
       "neighbors": CAT[2], "rwr": CAT[0]}
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 200, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e5e0",
                     "axes.axisbelow": True, "savefig.bbox": "tight", "figure.facecolor": "white"})


def slug(d):
    return d.lower().replace(" ", "_")


if __name__ == "__main__":
    cfg = pd.read_csv(ROOT / "config" / "diseases.csv")
    main_seeds = pd.read_csv(RES / "seeds_summary.csv").set_index("disease").seeds
    net = methods.Net(data.load_string_network(700), data.CACHE, "700")
    summ, rows = [], []
    for r in cfg.itertuples():
        cv = data.fetch_clinvar_genes(r.ot_id, r.clinvar_pattern)
        cv.to_csv(RES / "clinvar" / f"{slug(r.name)}_clinvar.csv", index=False)
        seeds = net.ids(cv.gene)
        gwas = net.ids(pd.read_csv(RES / "seeds" / f"{slug(r.name)}_gwas.csv").gene)
        test = np.setdiff1d(gwas, seeds)
        s = {"disease": r.name, "category": r.category, "clinvar_genes": len(cv), "clinvar_in_network": len(seeds),
             "overlap_with_main_seeds": len(set(cv.gene) & set(main_seeds[r.name].split(";"))),
             "overlap_with_gwas": len(np.intersect1d(seeds, gwas)), "n_test_gwas": len(test),
             "used": len(seeds) >= MIN_SEEDS and len(test) >= 3}
        summ.append(s)
        print(f"{r.name:32s} clinvar={len(cv):3d} in_net={len(seeds):3d} test={len(test):4d} used={s['used']}", flush=True)
        part = RES / "clinvar" / f"{slug(r.name)}_gwas_test.csv"      # per-disease file = resumable
        if s["used"]:
            if not part.exists():
                gv = evaluate.gwas_validate(net, seeds, gwas)
                gv.assign(disease=r.name, category=r.category).to_csv(part, index=False)
            rows.append(pd.read_csv(part))
    pd.DataFrame(summ).to_csv(RES / "clinvar_summary.csv", index=False)
    res = pd.concat(rows, ignore_index=True)
    res.to_csv(RES / "clinvar_gwas.csv", index=False)

    # ---- compare with the main benchmark (same GWAS test idea, seeds from DISEASES + Open Targets)
    main = pd.read_csv(RES / "benchmark_gwas.csv").pivot(index="disease", columns="method", values="AUROC")
    clean = res.pivot(index="disease", columns="method", values="AUROC")
    order = ["random", "degree", "hybrid", "diamond", "embed_lr", "neighbors", "rwr"]
    comp = pd.DataFrame({"main_mean_AUROC": main.loc[clean.index, order].mean(),
                         "clinvar_mean_AUROC": clean[order].mean(),
                         "clinvar_mean_rank": clean[order].rank(axis=1, ascending=False).mean()})
    fr = stats.friedmanchisquare(*[clean[m].values for m in order])
    wil = {m: stats.wilcoxon(clean["rwr"], clean[m]).pvalue for m in order if m != "rwr"}
    comp["wilcoxon_p_rwr_vs_method"] = pd.Series(wil)
    comp.to_csv(RES / "analysis_clinvar_comparison.csv")
    print(comp.round(3)); print("Friedman p =", fr.pvalue)

    # F9: per-disease RWR AUROC, main seeds vs ClinVar seeds
    d = pd.DataFrame({"main": main.loc[clean.index, "rwr"], "clinvar": clean["rwr"]}).sort_values("main")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    y = np.arange(len(d))
    ax.hlines(y, d.min(axis=1), d.max(axis=1), color="#cfcec8", lw=2)
    ax.scatter(d.main, y, s=45, color=CAT[1], zorder=3, label="seeds from DISEASES + Open Targets (main)")
    ax.scatter(d.clinvar, y, s=45, color=CAT[0], zorder=3, label="seeds from NCBI ClinVar (independent)")
    ax.axvline(0.5, color=GREY, ls="--", lw=1)
    ax.set_yticks(y); ax.set_yticklabels(d.index)
    ax.set_xlabel("RWR AUROC on GWAS test genes (0.5 = random)")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=1)
    ax.set_title(f"Independent ClinVar seeds give a similar picture: RWR mean {d.clinvar.mean():.2f} "
                 f"vs {d.main.mean():.2f} with the main seeds")
    fig.savefig(FIG / "F9_clinvar_vs_main.png"); plt.close(fig)

    # F10: method ranking with ClinVar seeds
    avg = comp.clinvar_mean_rank.sort_values()
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.barh([LABEL[m] for m in avg.index][::-1], avg.values[::-1], color=[COL[m] for m in avg.index][::-1], height=.6)
    ax.set_xlabel(f"average rank across {len(clean)} diseases (1 = best), GWAS test with ClinVar seeds")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"With independent ClinVar seeds, {LABEL[avg.index[0]]} still ranks first (Friedman p = {fr.pvalue:.1e})")
    fig.savefig(FIG / "F10_clinvar_method_ranking.png"); plt.close(fig)
    print("done")
