"""Step 6 - draw the study workflow (Figure 1 of the paper, also used on the slides).
Output: figures/benchmark/F0_workflow.png"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "benchmark" / "F0_workflow.png"

INK, INK2, LINE = "#1f1f1d", "#52514e", "#9a9994"
DATA, PROC, TEST, OUTC = "#dbe8fa", "#eceae4", "#fde3d3", "#d5f0e5"   # input / processing / evaluation / output
EDGE = {DATA: "#2a78d6", PROC: "#8a8984", TEST: "#eb6834", OUTC: "#1baf7a"}


def box(ax, x, y, w, h, title, sub, fill):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.018",
                                fc=fill, ec=EDGE[fill], lw=1.3))
    ax.text(x + w / 2, y + h - 0.035, title, ha="center", va="top", fontsize=9.2, weight="bold", color=INK)
    ax.text(x + w / 2, y + h - 0.085, sub, ha="center", va="top", fontsize=7.4, color=INK2, linespacing=1.25)


def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=11, lw=1.2, color=LINE))


fig, ax = plt.subplots(figsize=(13, 7.6))
ax.set_xlim(0, 1.235); ax.set_ylim(0, 1); ax.axis("off")

W, H, GAP = 0.205, 0.17, 0.0425
xs = [0.025 + i * (W + GAP) for i in range(5)]

# ---------------- phase 1
ax.text(0.025, 0.975, "Phase 1  ·  Reproducing DisGraph for Alzheimer's disease", fontsize=11.5, weight="bold",
        color=INK, va="top")
y1 = 0.71
p1 = [("Known AD genes", "DISEASES (3 channels)\n+ Open Targets\nnoisy-OR, 5 weightings\n→ 34 stable seeds", DATA),
      ("AD network", "STRING API, score ≥ 0.9\ntop 2,000 AD proteins\nlargest component\n1,809 proteins", DATA),
      ("Rank proteins", "11 centralities\n8 methods: degree, CRITIC,\nPRINCE, RWR, GA, hybrid …", PROC),
      ("Leave-one-out test", "hide each seed,\nrebuild, record its rank\namong 1,777 proteins", TEST),
      ("Modules + patients", "elbow → Leiden / MCL\n→ enrichment (STRING)\nGSE5281: 87 AD / 74 ctrl\nDEGs, module test", OUTC)]
for x, (t, s, c) in zip(xs, p1):
    box(ax, x, y1, W, H, t, s, c)
for i in range(4):
    arrow(ax, xs[i] + W + 0.004, y1 + H / 2, xs[i + 1] - 0.004, y1 + H / 2)

# link between phases
ax.text(0.61, 0.645, "hybrid no better than random on hidden AD genes  →  is this true for other diseases?",
        ha="center", fontsize=8.6, style="italic", color=INK2)
arrow(ax, 0.61, 0.632, 0.61, 0.585)

# ---------------- phase 2
ax.text(0.025, 0.575, "Phase 2  ·  Benchmark on 14 diseases", fontsize=11.5, weight="bold", color=INK, va="top")
y2 = 0.31
p2 = [("14 diseases", "5 groups, data-rich\nto data-poor\nIDs fixed in\nconfig/diseases.csv", DATA),
      ("Seed genes", "same noisy-OR + stable rule\n(< 10 stable → top 10,\n'relaxed')\nalt.: NCBI ClinVar seeds", DATA),
      ("Human network", "STRING v12, score ≥ 0.7\n15,882 proteins\n236,712 interactions\n(check: ≥ 0.9)", DATA),
      ("6 methods + random", "degree · direct neighbours\nRWR · DIAMOnD\nhybrid (DisGraph)\nembedding + LR", PROC),
      ("3 tests", "1  5-fold cross-validation\n2  GWAS Catalog genes\n3  GWAS genes with\n    ClinVar seeds", TEST)]
for x, (t, s, c) in zip(xs, p2):
    box(ax, x, y2, W, H, t, s, c)
for i in range(4):
    arrow(ax, xs[i] + W + 0.004, y2 + H / 2, xs[i + 1] - 0.004, y2 + H / 2)

# outputs
y3 = 0.05
outs = [("Statistics", "Friedman, Wilcoxon (methods)\nSpearman, Mann–Whitney\n(disease properties)", OUTC),
        ("Case studies", "AD, breast cancer, dyslexia\nseeds + top 100 → Leiden\n→ enrichment", OUTC),
        ("Web app", "any disease or gene list\nruns every method,\nreports accuracy, uses best", OUTC)]
ox = [0.16, 0.51, 0.86]
bus = 0.245
ax.plot([xs[4] + W / 2, xs[4] + W / 2], [y2 - 0.004, bus], color=LINE, lw=1.2)
ax.plot([ox[0] + W / 2, xs[4] + W / 2], [bus, bus], color=LINE, lw=1.2)
for x, (t, s_, c) in zip(ox, outs):
    box(ax, x, y3, W, 0.155, t, s_, c)
    arrow(ax, x + W / 2, bus, x + W / 2, y3 + 0.155 + 0.008)

# legend (one row, right of the phase-2 title)
lx = 0.60
for i, (c, lab) in enumerate([(DATA, "data / input"), (PROC, "method"), (TEST, "evaluation"), (OUTC, "result / output")]):
    x = lx + i * 0.155
    ax.add_patch(FancyBboxPatch((x, 0.533), 0.025, 0.024, boxstyle="round,pad=0.003", fc=c, ec=EDGE[c]))
    ax.text(x + 0.033, 0.545, lab, va="center", fontsize=8.5, color=INK2)

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=220, bbox_inches="tight", facecolor="white")
print("saved", OUT)
