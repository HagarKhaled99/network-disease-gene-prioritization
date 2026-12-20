# When does network-based disease gene prioritization work?
### A 14-disease benchmark of 6 algorithms, from data-rich to data-poor diseases — plus a web app

Builds on **DisGraph** (Bonomi *et al.*, *Scientific Reports* 2026, doi:10.1038/s41598-026-71419-z), which was
tested on 3 diseases only. We ask for which diseases protein-network methods can find new disease genes,
and turn the answer into a reliability warning in a web app that accepts any disease name.

**Team:** Hagar Khaled · MennatAllah Hussien · Shahd Rafaat (who did what: `team/README.md`)

## Project parts
| Part | File | What it does |
|---|---|---|
| Paper | `paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.pdf` | the research paper (Abstract, Introduction, Methods, Results, Discussion, References) |
| Slides | `presentations/Final_Presentation.pptx` | final presentation (idea, problem, methods, results, discussion) |
| Phase 1 | `DisGraph_lite_Alzheimer.ipynb` | Reproduction of DisGraph for Alzheimer's + validation with brain expression data (GEO GSE5281) |
| Phase 2 | `Multi_Disease_Benchmark.ipynb` | The 14-disease benchmark (runs the scripts below) |
| Code | `src/netprio/` | data download, 6 algorithms, evaluation (reusable, disease name as input) |
| Scripts | `scripts/01_get_seeds.py` … `07_extra_tests.py` | seeds → benchmark → analysis → clusters vs enrichment → ClinVar-seed check → workflow diagram → time-split and brain-network tests |
| Web app | `web/` | React interface + FastAPI backend: disease name or gene list → every algorithm tested on it → best one ranks candidates, interactive network, clusters |

## Installation
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## Usage
```bash
jupyter nbconvert --to notebook --execute --inplace Multi_Disease_Benchmark.ipynb   # ~60 min first time, ~2 min after
python scripts/01_get_seeds.py "Parkinson disease"      # seeds for any disease
python web/run.py                                        # the web app -> http://localhost:8000
```

## Tests
```bash
python -m pytest                       # 44 tests, ~20 s: algorithms, evaluation (no data leakage), clustering, web backend
cd web/frontend && npm test            # 9 tests: reading gene lists from GWAS Catalog, Open Targets, GEO2R and plain files
```
The algorithm and evaluation tests use a small synthetic network with a planted disease module, so they need no
download; the web-backend tests use the real network and are skipped until `data/cache` has been built.

## Data sources (all public, downloaded automatically into data/raw/)
| Data | Source |
|---|---|
| Disease name → IDs; disease–gene scores | Open Targets Platform (GraphQL API) |
| Disease–gene links (curated, GWAS, text-mining) | DISEASES, JensenLab (api.jensenlab.org) |
| Human protein network (combined score ≥ 0.7 / 0.9) | STRING v12 bulk download (stringdb-downloads.org) |
| Independent test genes (p ≤ 5×10⁻⁸) | NHGRI-EBI GWAS Catalog bulk download |
| Independent seeds (rare-variant genes) | NCBI ClinVar `gene_condition_source_id` (ftp.ncbi.nlm.nih.gov) |
| Pathway enrichment | STRING enrichment API |
| Brain expression (phase 1) | NCBI GEO GSE5281 |
| Tissue expression (brain-specific network) | Human Protein Atlas consensus RNA (proteinatlas.org) |

## Main results
* **RWR is the best method:** mean cross-validation AUROC 0.925; best in 9/14 diseases; better than every other method (Wilcoxon p ≤ 0.002). The Bonomi hybrid scores 0.827.
* **Cross-validation over-estimates:** RWR falls from 0.78–0.99 (hidden known genes) to 0.55–0.70 (independent GWAS genes).
* **Data richness did not predict success** (no Spearman p < 0.1, n = 14). Small seed sets that are one gene family make cross-validation look easy.
* **Immune diseases are easiest** on GWAS genes (0.66 vs 0.58, Mann–Whitney p = 0.001).
* The stricter 0.9 network (Bonomi's) lowers AUROC for every method (RWR −0.055).
* **The GWAS result holds with independent seeds:** with NCBI ClinVar seeds (rare variants) instead of DISEASES +
  Open Targets, RWR on GWAS genes is unchanged (mean AUROC 0.592 vs 0.593, 11 diseases with ≥ 8 ClinVar genes),
  still ranks first (best in 9/11; Friedman p = 1e-9) and beats all methods except Embedding + LR (Wilcoxon p = 0.001; vs Embedding + LR p = 0.12).
  Immune diseases are again the easiest (Crohn's 0.65, ulcerative colitis 0.66, asthma 0.62 vs 0.57 for the rest; Mann–Whitney p = 0.012).

* **Time-split test:** GWAS genes added to the catalog before 2019 predict those added later (RWR AUROC 0.592,
  best in 9 of 12 diseases; immune diseases again easiest, p = 0.003).
* **A brain-specific network does not help brain diseases** (RWR on GWAS genes −0.020 for brain vs −0.021 for other
  diseases, p = 0.95): the larger generic network works better.

## Folder structure
```
config/diseases.csv     the 14 diseases and their IDs
src/netprio/            data.py, methods.py, evaluate.py
src/disgraph_lite.py    phase-1 code (reused for seed fusion)
scripts/                01_get_seeds, 02_benchmark, 03_analysis, 04_case_studies, 05_clinvar_independent
web/                    web app: backend/ (FastAPI) + frontend/ (React, pre-built in dist/)
results/                CSV tables;  figures/benchmark/  figures
data/raw, data/cache    downloads and cached network/features (not committed)
```

## What is where in this folder
```
FINAL_PROJECT/
├── Multi_Disease_Benchmark.ipynb    main notebook: 14-disease study (phase 2)
├── DisGraph_lite_Alzheimer.ipynb    phase 1: Alzheimer's reproduction + brain expression data
├── README.md, requirements.txt, .gitignore
├── config/diseases.csv              the 14 diseases and their IDs
├── src/netprio/                     code: data.py, methods.py, evaluate.py
├── src/disgraph_lite.py             phase-1 code (reused for seed fusion)
├── scripts/                         01_get_seeds → 02_benchmark → 03_analysis → 04_case_studies → 05_clinvar_independent → 06_workflow_figure → 07_extra_tests
├── web/                             web app: python web/run.py (backend/server.py = FastAPI, frontend/ = React)
├── results/                         all result tables (CSV); results/seeds/ = genes per disease, results/clinvar/ = ClinVar seeds
├── figures/                         phase-1 figures; figures/benchmark/ = phase-2 figures F0 (workflow) – F12
├── data/raw, data/cache             downloaded data + cached network (~420 MB, not for GitHub)
├── paper/                           When_Does_Network-Based_Disease_Gene_Prioritization_Work.docx/.pdf + build_paper.py (rebuilds the .docx from results/)
├── docs/
│   ├── Project_Explained_DisGraph_Alzheimer.pdf  explainer of phase 1 (team study notes)
│   └── STUDY_GUIDE.md
├── presentations/                   Final_Presentation.pptx (+ build_slides.py) and the phase-1 deck
└── team/                            who owns which part, task lists, how each member pushes
```
The two source papers (Bonomi et al. 2026; Kaushal & Singh 2020) and the course handouts are not included
in this repository for copyright reasons; see the paper's reference list.
