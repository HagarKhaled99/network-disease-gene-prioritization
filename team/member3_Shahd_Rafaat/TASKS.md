# Member 3: Shahd Rafaat

**Role:** Case studies (clusters vs enrichment), the web app, the research paper and the presentation.

## Your part of the work
1. **Case studies** (`scripts/04_case_studies.py`, figures F7): seeds + top 100 RWR candidates → Leiden clusters
   → STRING enrichment, for Alzheimer's, breast cancer and dyslexia. Main message: clusters are always enriched,
   even when the ranking is weak (dyslexia), so enrichment is not proof that a ranking works.
2. **The web app** (`web/`: React interface in `web/frontend/src`, FastAPI backend in `web/backend/server.py`): disease name or own gene list → runs every algorithm → reports accuracy on that
   dataset → uses the best one → top candidates, network picture, clusters, warning for data-poor diseases.
3. **The research paper** (`paper/`) and **the final presentation** (`presentations/Final_Presentation.pptx`):
   final checks and submission. Figure 1 (workflow) is made by `scripts/06_workflow_figure.py`.

## To do before submission
- [ ] In `paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.docx`: fill in the GitHub URL under "Code availability"
      (Hagar sends it to you).
- [ ] Click the DOI of every reference once to check that it opens the right paper.
- [ ] Export the final Word file as PDF (File → Save As → PDF) over `paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.pdf`, and push both.
- [ ] Rehearse the live demo: `python web/run.py`, then open http://localhost:8000 (needs about 1.5 GB of free memory).
      To change the interface: `cd web/frontend`, `npm install`, `npm run build` (Node.js needed only for that).
- [ ] Rehearse your slides in `presentations/Final_Presentation.pptx`: slides 17–22 (case studies, web app with the
      live demo, discussion, limitations, conclusion, references). Speaker notes are under each slide.
- [ ] Bring the slides on a USB stick as well; open `Final_Presentation.pptx` once on the room's computer.

## Questions you must be able to answer
- Why does a nice enrichment result not prove that a ranking is reliable?
- How does the app choose the best algorithm for a dataset?
- What are the main limitations stated in the paper?

Note: `paper/build_paper.py` regenerates the .docx from `results/` (`python paper/build_paper.py .
paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.docx`) and `presentations/build_slides.py` regenerates the slides. Both overwrite manual edits,
so after you start editing the .docx or .pptx by hand, do not run them again.

## How you push (after Hagar and MennatAllah)
Hagar gives you the folder `team/member3_Shahd_Rafaat/` from her computer (zip it, send by Drive or USB). Inside it, `files/`
holds your files at the paths they must have in the repository.
```bash
git clone https://github.com/<hagar-username>/<repo-name>.git
cd <repo-name>
git config user.name  "Shahd Rafaat"
git config user.email "<the email of your GitHub account>"
cp -r "<path to>/member3_Shahd_Rafaat/files/." .          # PowerShell: Copy-Item -Recurse -Force "<path>\files\*" .
git add --pathspec-from-file=team/member3_Shahd_Rafaat/files.txt
git commit -m "Case studies, web app and research paper"
git pull --rebase                                   # in case someone pushed in the meantime
git push
```
Accept the collaborator invitation e-mail from GitHub first, or the push will be refused.

## Files you push (63)
The exact list is in `files.txt` (used by `git add`).

- `docs/STUDY_GUIDE.md`
- `figures/benchmark/F0_workflow.png`
- `figures/benchmark/F7_case_alzheimer_disease.png`
- `figures/benchmark/F7_case_breast_cancer.png`
- `figures/benchmark/F7_case_dyslexia.png`
- `paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.docx`
- `paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.pdf`
- `paper/build_paper.py`
- `presentations/Final_Presentation.pptx`
- `presentations/build_slides.py`
- `results/case_alzheimer_disease_cluster_summary.csv`
- `results/case_alzheimer_disease_clusters.csv`
- `results/case_alzheimer_disease_enrichment.csv`
- `results/case_alzheimer_disease_top.csv`
- `results/case_breast_cancer_cluster_summary.csv`
- `results/case_breast_cancer_clusters.csv`
- `results/case_breast_cancer_enrichment.csv`
- `results/case_breast_cancer_top.csv`
- `results/case_dyslexia_cluster_summary.csv`
- `results/case_dyslexia_clusters.csv`
- `results/case_dyslexia_enrichment.csv`
- `results/case_dyslexia_top.csv`
- `scripts/04_case_studies.py`
- `scripts/06_workflow_figure.py`
- `tests/test_web_backend.py`
- `web/backend/server.py`
- `web/examples/README.md`
- `web/examples/alzheimer_brain_DEGs_GSE5281.csv`
- `web/examples/bipolar_disorder_GWAS_Catalog.csv`
- `web/examples/glaucoma_GWAS_before_2019.csv`
- `web/examples/glaucoma_GWAS_from_2019_ANSWER_KEY.csv`
- `web/examples/hypertrophic_cardiomyopathy.txt`
- `web/examples/primary_ciliary_dyskinesia.csv`
- `web/examples/psoriasis_GWAS_Catalog.csv`
- `web/frontend/dist/assets/index-B55uc9nB.js`
- `web/frontend/dist/assets/index-kDwm23bd.css`
- `web/frontend/dist/assets/inter-cyrillic-ext-wght-normal-msQlbvh4.woff2`
- `web/frontend/dist/assets/inter-cyrillic-wght-normal-2agz58b6.woff2`
- `web/frontend/dist/assets/inter-greek-ext-wght-normal-B3KD7d9_.woff2`
- `web/frontend/dist/assets/inter-greek-wght-normal-Cya7PFu9.woff2`
- `web/frontend/dist/assets/inter-latin-ext-wght-normal-D1UEuuI2.woff2`
- `web/frontend/dist/assets/inter-latin-wght-normal-B-_oQOMI.woff2`
- `web/frontend/dist/assets/inter-vietnamese-wght-normal-DhWuCktV.woff2`
- `web/frontend/dist/favicon.svg`
- `web/frontend/dist/index.html`
- `web/frontend/index.html`
- `web/frontend/package-lock.json`
- `web/frontend/package.json`
- `web/frontend/public/favicon.svg`
- `web/frontend/src/App.jsx`
- `web/frontend/src/api.js`
- `web/frontend/src/components/Background.jsx`
- `web/frontend/src/components/Benchmark.jsx`
- `web/frontend/src/components/HowItWorks.jsx`
- `web/frontend/src/components/InputPanel.jsx`
- `web/frontend/src/components/NetworkGraph.jsx`
- `web/frontend/src/components/Results.jsx`
- `web/frontend/src/components/RunProgress.jsx`
- `web/frontend/src/main.jsx`
- `web/frontend/src/styles.css`
- `web/frontend/tests/parse.test.mjs`
- `web/frontend/vite.config.js`
- `web/run.py`
