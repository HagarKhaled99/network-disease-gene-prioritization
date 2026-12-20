# Example datasets for the web app

Upload any of these with **My gene list → Upload file** (only the first column is read).

| File | Kind | What to expect |
|---|---|---|
| `hypertrophic_cardiomyopathy.txt` | curated textbook genes (heart sarcomere) | cross-validation close to 1.0: the genes are one tight protein complex (the "gene family" effect from the paper) |
| `primary_ciliary_dyskinesia.csv` | curated textbook genes (cilia dynein) | same: near-perfect cross-validation |
| `alzheimer_brain_DEGs_GSE5281.csv` | **real patient data**: the 80 most significantly changed genes in Alzheimer's neurons vs controls (NCBI GEO GSE5281, our phase-1 analysis) | much weaker scores: genes changed in patients are not one module in the protein network |
| `glaucoma_GWAS_before_2019.csv` | **real GWAS data** for a disease the project never used: genes added to the GWAS Catalog before 2019 (p ≤ 5×10⁻⁸) | upload it, then check how many of the app's candidates appear in the answer key below |
| `glaucoma_GWAS_from_2019_ANSWER_KEY.csv` | glaucoma GWAS genes discovered from 2019 on | **do not upload**: compare it with the app's top candidates (a live "can the past predict the future?" test) |
| `psoriasis_GWAS_Catalog.csv` | **real GWAS data** for psoriasis (never used in the project): the 120 most significant genes from the GWAS Catalog (p ≤ 5×10⁻⁸) | an immune disease: our benchmark predicts it should score better than glaucoma |
| `bipolar_disorder_GWAS_Catalog.csv` | **real GWAS data** for bipolar disorder (never used in the project): the 120 most significant genes from the GWAS Catalog | a psychiatric disease: our benchmark predicts it should score lower than psoriasis |
