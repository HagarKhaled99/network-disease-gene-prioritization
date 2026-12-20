# Team and division of work

| Member | Role | Presents |
|---|---|---|
| 1. Hagar Khaled | Data, seed genes, phase 1 (Alzheimer's reproduction) and the ClinVar check. Owner of the GitHub repository. | problem and background, data, phase 1 |
| 2. MennatAllah Hussien | The six prioritization methods, the evaluation, the 14-disease benchmark and the statistics. | method and workflow, benchmark results |
| 3. Shahd Rafaat | Case studies (clusters vs enrichment), the web app, the research paper and the presentation. | case studies, live demo of the web app |

Everyone must be able to explain the method and workflow (the course guide asks for this), and everyone reads and
approves the paper.

## Pushing to GitHub
Each member pushes their own files, so the repository history shows who did what. Order: Hagar (member 1) first, then MennatAllah (member 2), then Shahd (member 3).
Each member's folder has a `TASKS.md` (what to do, what to know, exact git commands) and a `files.txt` (the exact
files to push). Members 2 and 3 also get a `files/` folder with copies of their files; that folder is not pushed.

| Member | Files |
|---|---|
| 1. Hagar Khaled | 121 |
| 2. MennatAllah Hussien | 36 |
| 3. Shahd Rafaat | 63 |

Not pushed (see `.gitignore`): downloaded data and caches (`data/`, ~420 MB, re-downloaded by the code), the two
source papers and the course handouts (copyright), and internal team documents.

## Final checklist (course requirements)
- [ ] Notebooks run from start to finish in a fresh environment (Restart & Run All): member 1 phase 1, member 2 phase 2
- [ ] Research paper with Abstract, Introduction, Methods, Results, Discussion, References, citations and a clear
      research question: member 3 (`paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.pdf`)
- [ ] PowerPoint presentation (idea, problem, importance, methods, results, discussion): all three, file by member 3
- [ ] The web app runs (live demo): member 3
- [ ] GitHub repository with README (title, overview, installation, data sources, usage, results, folder structure)
      and requirements.txt: member 1
