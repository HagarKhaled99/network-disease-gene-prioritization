# Member 2: MennatAllah Hussien

**Role:** The six prioritization methods, the evaluation, the 14-disease benchmark and the statistics.

## Your part of the work
1. **The methods** (`src/netprio/methods.py`): random, degree, direct neighbours, RWR (restart 0.7), DIAMOnD,
   the Bonomi hybrid (GA weights for 7 centralities + RWR, 50/50) and Embedding + LR (DeepWalk 64-d + logistic
   regression). Know each in one sentence and why it was included.
2. **The evaluation** (`src/netprio/evaluate.py`): 5-fold cross-validation, the GWAS test, AUROC / Recall@100 /
   AUPRC ratio, and why there is no data leakage.
3. **The benchmark and statistics** (`scripts/02_benchmark.py`, `scripts/03_analysis.py`,
   `Multi_Disease_Benchmark.ipynb`, figures F1–F6, F8), plus the time-split and brain-network tests
   (`scripts/07_extra_tests.py`, F11, F12): RWR best (CV 0.925, GWAS 0.605, 12/14 diseases), CV
   over-estimates, data richness does not predict, immune diseases easiest (p = 0.001), 0.9 network is worse.

## To do before submission
- [ ] Clone the repository after Hagar has pushed, copy in your files and push them (commands below).
- [ ] After all three have pushed: in a fresh environment run `Multi_Disease_Benchmark.ipynb` with Restart & Run All
      (about 60 min the first time, because it downloads the data). It must finish without errors.
- [ ] Check that Tables 1 and 2 in the paper match `results/` (they are generated from those files).
- [ ] Rehearse your slides in `presentations/Final_Presentation.pptx`: slides 8–16 (workflow, methods, evaluation,
      results 1–6). Speaker notes are under each slide.

## Questions you must be able to answer
- Why does RWR beat the Bonomi hybrid? (hubs; skewed RWR scores after min-max scaling)
- Why does cross-validation look so much better than the GWAS test? (schizophrenia: one gene family)
- What do the Friedman, Wilcoxon, Spearman and Mann-Whitney tests each answer?

## How you push (after Hagar)
Hagar gives you the folder `team/member2_MennatAllah_Hussien/` from her computer (zip it, send by Drive or USB). Inside it, `files/`
holds your files at the paths they must have in the repository.
```bash
git clone https://github.com/<hagar-username>/<repo-name>.git
cd <repo-name>
git config user.name  "MennatAllah Hussien"
git config user.email "<the email of your GitHub account>"
cp -r "<path to>/member2_MennatAllah_Hussien/files/." .          # PowerShell: Copy-Item -Recurse -Force "<path>\files\*" .
git add --pathspec-from-file=team/member2_MennatAllah_Hussien/files.txt
git commit -m "Methods, evaluation, 14-disease benchmark and statistics"
git pull --rebase                                   # in case someone pushed in the meantime
git push
```
Accept the collaborator invitation e-mail from GitHub first, or the push will be refused.

## Files you push (36)
The exact list is in `files.txt` (used by `git add`).

- `Multi_Disease_Benchmark.ipynb`
- `figures/benchmark/F11_timesplit.png`
- `figures/benchmark/F12_brain_network.png`
- `figures/benchmark/F1_cv_auroc_heatmap.png`
- `figures/benchmark/F2_method_ranking.png`
- `figures/benchmark/F3_cv_vs_gwas.png`
- `figures/benchmark/F4_richness_vs_performance.png`
- `figures/benchmark/F5_network_robustness.png`
- `figures/benchmark/F6_gwas_auroc_heatmap.png`
- `figures/benchmark/F8_gwas_by_category.png`
- `pytest.ini`
- `results/analysis_correlations.csv`
- `results/analysis_cv_mean.csv`
- `results/analysis_cv_vs_gwas_rwr.csv`
- `results/analysis_method_ranking.csv`
- `results/analysis_network_robustness.csv`
- `results/analysis_richness_vs_performance.csv`
- `results/analysis_timesplit.csv`
- `results/analysis_wilcoxon.csv`
- `results/benchmark_cv.csv`
- `results/benchmark_gwas.csv`
- `results/brain_network.csv`
- `results/brain_network_summary.csv`
- `results/reliability_rule.json`
- `results/richness.csv`
- `results/timesplit_gwas.csv`
- `results/timesplit_summary.csv`
- `scripts/02_benchmark.py`
- `scripts/03_analysis.py`
- `scripts/07_extra_tests.py`
- `src/netprio/evaluate.py`
- `src/netprio/methods.py`
- `tests/conftest.py`
- `tests/test_clusters.py`
- `tests/test_evaluate.py`
- `tests/test_methods.py`
