# Member 1: Hagar Khaled

**Role:** Data, seed genes, phase 1 (Alzheimer's reproduction) and the ClinVar check. Owner of the GitHub repository.

## Your part of the work
1. **Data and seed genes** (`src/netprio/data.py`, `scripts/01_get_seeds.py`, `config/diseases.csv`): where every
   dataset comes from (Open Targets, DISEASES, STRING, GWAS Catalog, ClinVar), the noisy-OR fusion, the stable rule
   (score ≥ 0.7 in all 5 weightings), relaxed seeds, and the data problems we met (multiple sclerosis dropped, the
   autism ID, empty sources, non-protein GWAS labels).
2. **Phase 1, Alzheimer's reproduction** (`DisGraph_lite_Alzheimer.ipynb`, `src/disgraph_lite.py`): network vs the
   paper (1,831 proteins / 11,687 edges vs 1,925 / 11,004), leave-one-out (PRINCE 155, RWR 178, random 557,
   hybrid 735), the 4 modules, GSE5281 (1,020 DEGs; mitochondrial module p = 0.003).
3. **ClinVar check** (`scripts/05_clinvar_independent.py`, Fig. 7 of the paper): why we did it and the result
   (RWR 0.592 vs 0.593).

## To do before submission
- [ ] Create the GitHub repository and add MennatAllah and Shahd as collaborators (Settings → Collaborators).
- [ ] Push your files (commands below) **before** the others push theirs.
- [ ] Send Shahd the repository URL: it goes into the paper's "Code availability" section.
- [ ] In a fresh environment run `DisGraph_lite_Alzheimer.ipynb` with Kernel → Restart & Run All; it must finish without errors.
- [ ] Rehearse your slides in `presentations/Final_Presentation.pptx`: slides 1–7 (title, problem, DisGraph, gap and
      research question, data, phase 1). Speaker notes are under each slide.

## Questions you must be able to answer
- Why noisy-OR, and why is assuming the sources are independent a weakness?
- Why did we use 4 sources instead of the paper's 5?
- Why is GWAS a fairer test than cross-validation, and why did we also need ClinVar?

## How you push (you are first)
Work in the project folder itself (`FINAL_PROJECT`); it is already a git repository (`git init` was run).
Open Git Bash in that folder:
```bash
git config user.name  "Hagar Khaled"
git config user.email "<the email of your GitHub account>"
git add --pathspec-from-file=team/member1_Hagar_Khaled/files.txt
git commit -m "Data, seed genes, phase-1 Alzheimer's reproduction, ClinVar check, project setup"
git remote add origin https://github.com/<your-username>/<repo-name>.git
git push -u origin main
```
Create the repository on github.com first (New repository, **without** a README, .gitignore or licence, so the
first push does not conflict). Then add the others: Settings → Collaborators → Add people.
Do not add the other members' files yourself: they push their own part so that GitHub shows everyone's work.

## Files you push (100)
The exact list is in `files.txt` (used by `git add`).

- `.gitignore`
- `DisGraph_lite_Alzheimer.ipynb`
- `README.md`
- `config/diseases.csv`
- `docs/Project_Explained_DisGraph_Alzheimer.pdf`
- `figures/01_ground_truth_heatmap.png`
- `figures/02_network_degree.png`
- `figures/03_feature_correlation.png`
- `figures/04_ga_weights.png`
- `figures/05_method_correlation.png`
- `figures/06_leave_one_out.png`
- `figures/07_elbow.png`
- `figures/08_subnetwork_modules.png`
- `figures/09_enrichment_dotplot.png`
- `figures/10_volcano.png`
- `figures/11_precision_at_k_DEG.png`
- `figures/12_module_dysregulation.png`
- `figures/benchmark/F10_clinvar_method_ranking.png`
- `figures/benchmark/F9_clinvar_vs_main.png`
- `presentations/disgraph_alzheimer_redesigned.pptx`
- `requirements.txt`
- `results/GSE5281_differential_expression.csv`
- `results/analysis_clinvar_comparison.csv`
- `results/clinvar_gwas.csv`
- `results/clinvar_summary.csv`
- `results/enrichment_leiden_clusters.csv`
- `results/expression_validation_modules.csv`
- `results/expression_validation_rankings.csv`
- `results/ground_truth_sensitivity.csv`
- `results/leave_one_out.csv`
- `results/network_properties.csv`
- `results/rankings_all_methods.csv`
- `results/seeds_summary.csv`
- `results/subnetwork_clusters.csv`
- `results/topological_features.csv`
- `scripts/01_get_seeds.py`
- `scripts/05_clinvar_independent.py`
- `src/disgraph_lite.py`
- `src/netprio/__init__.py`
- `src/netprio/data.py`
- `team/README.md`
- `team/member1_Hagar_Khaled/TASKS.md`
- `team/member1_Hagar_Khaled/files.txt`
- `team/member2_MennatAllah_Hussien/TASKS.md`
- `team/member2_MennatAllah_Hussien/files.txt`
- `team/member3_Shahd_Rafaat/TASKS.md`
- `team/member3_Shahd_Rafaat/files.txt`
- `results/seeds/` (28 files: seeds and GWAS genes per disease)
- `results/clinvar/` (25 files: ClinVar seeds and test results per disease)

