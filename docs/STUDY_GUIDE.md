# Study guide – understanding the project and preparing the presentation

## Part A. The idea in plain language

**The problem.** Alzheimer's disease (AD) is not caused by one broken gene. Many proteins work together, and
the disease comes from problems spreading through these "teams". If we draw every protein as a dot and every
physical/functional interaction as a line, we get a **protein–protein interaction (PPI) network**. Genes that
cause the same disease tend to sit **close to each other** in this network.

**The goal.** Use the network to answer: *which proteins (besides the ones we already know) deserve follow-up
experiments?* — this is **candidate gene prioritization**.

**The paper (DisGraph, Bonomi et al. 2026)** does it in 4 stages:
1. *What do we already know?* Combine 5 databases into one "known AD genes" list (**ground truth**).
2. *Build the network* from STRING for the disease.
3. *Rank proteins* by (a) their position in the network (**centrality** – hubs and bridges) and (b) how close they are
   to the known genes (**random walk with restart**), and mix the two (**hybrid**).
4. *Group the top proteins into modules* (clusters) and check what each module does (**pathway enrichment**).

**The gap we fill.** The paper only "validates" with pathway enrichment, but pathway databases are written from the
**same papers** as the disease databases – so it is partly circular. The authors themselves say real validation
needs **patient expression data**, and they predict that *one module should be more disturbed than the others in
patients*. They never tested it. **We test it** with real brain expression data (GEO GSE5281).

## Part B. Every concept you will be asked about

| Concept | One-sentence explanation |
|---|---|
| STRING | Database of known + predicted protein interactions; each edge has a confidence score 0–1. We keep only ≥ 0.9. |
| DISEASES / Open Targets | Databases that list genes linked to a disease, with a confidence score. |
| Noisy-OR | "Probability that at least one source is right" = 1 − (probability all sources are wrong). Sources we trust more get a higher weight. |
| Sensitivity analysis | Repeat the fusion with 5 different weight settings; genes that stay ≥ 0.7 in all 5 are **stable** = robust to our choices. They become **seeds**. |
| Largest connected component | The biggest piece of the network where you can walk from any protein to any other. |
| Degree | Number of partners. |
| Betweenness | How often a protein lies on the shortest path between two others ("bridge"). |
| Closeness | 1 / average distance to everyone. |
| Eigenvector / PageRank | Important if your partners are important. |
| Clustering coefficient | Fraction of your partners that are also partners of each other. |
| Min-max normalization | Rescale a feature to 0–1 so different features are comparable. |
| CRITIC | Gives more weight to features that vary a lot and are not copies of other features. |
| Genetic algorithm (GA) | Try 100 random weight combinations, keep the best, "mate" and "mutate" them, repeat 50 times. Fitness = how high the known genes end up. |
| Random walk with restart (RWR) | A walker starts at a known gene, hops to random neighbours, and 70 % of the time teleports back to a known gene. Proteins it visits often are "close to the disease". |
| PRINCE | Same idea as RWR (propagation of "heat" from seeds), slightly different normalisation. |
| Hybrid | 0.5 × GA score + 0.5 × RWR score. |
| Leave-one-out | Hide one known gene, rerun everything without it, see where it is ranked. Tests if a method can *find* genes, without cheating. |
| Elbow method | Where the sorted score curve bends most → cut-off for the "top" subnetwork. |
| Leiden | Community detection: groups nodes so there are many more edges inside groups than expected by chance (modularity). |
| MCL | Community detection by simulating flow; flow gets trapped inside clusters. |
| Over-representation analysis (ORA) | Does a module contain more genes of pathway X than chance? Fisher/hypergeometric test. |
| FDR (Benjamini–Hochberg) | Correction because we test thousands of pathways; FDR < 0.05 = at most 5 % false discoveries expected. |
| Background | The "universe" for the test – we use the 1,809 network proteins, otherwise everything looks "Alzheimer-enriched". |
| Differential expression (DE) | Is a gene's mRNA level different between AD and control brains? We fit expression ~ AD + brain region per gene. |
| DEG | Differentially expressed gene: FDR < 0.01 and at least 2-fold change (|log2FC| ≥ 1). |
| AUROC | 0.5 = random, 1 = perfect separation of DEGs from non-DEGs by a ranking. |
| Permutation test | Compare a module with 10,000 random gene sets of the same size; p = fraction of random sets that look at least as extreme. |

## Part C. Our results (numbers to quote)

| What | Result |
|---|---|
| Ground truth | 10,612 genes with evidence; **34 stable seeds** (APOE, APP, PSEN1, PSEN2, TREM2, ABCA7, SORL1, CLU, ADAM10, GSK3B, MAPT …); paper had 17 with 5 sources |
| Network | 2,000 queried → 1,831 with edges, 11,687 edges, LCC 1,809 (90 %), mean degree 12.9 — paper: 1,925 / 11,004 / 89 % / 12.8 → **reproduced** |
| Leave-one-out (median rank of hidden known gene, ~1,776 candidates) | PRINCE 155, RWR 178, Degree 539, Random 557, Hybrid 735, GA 783 |
| Subnetwork | 52 genes (elbow) |
| Leiden modules | C1 hubs/tau-kinase (TP53, EGFR, AKT1, GSK3B, MAPT, CDK5) · C2 amyloid/APOE-lipid (APP, APOE, PSEN1/2, CLU, TREM2, SORL1) · C3 mitochondrial complex I (MT-ND1-6, NDUFA/S) · C4 lysosomal cathepsins (CTSB, CTSD, CST3) |
| Leiden vs MCL | C3 and C4 identical in both; C1+C2 merged by MCL |
| Enrichment | C3: complex I / OXPHOS (FDR ~1e-15); C2: amyloid precursor processing, amyloid fibril formation; C1: generic (Shigellosis, cancer) → the "hubs are not disease-specific" problem |
| Expression data | 161 samples, 6 regions, 10,843 expressed genes, 1,020 DEGs (745 down, 275 up) |
| **New result 1** | No ranking method is enriched for DEGs (all AUROC 0.48–0.50). Degree and RWR top-50 are even below chance. |
| **New result 2** | Only the mitochondrial module is dysregulated beyond chance (mean |t| = 6.3, permutation p = 0.003). Supports the paper's untested "parallel mechanistic axes" idea: modules are **not** equally affected. |

**Main message for the audience:** *Network methods rediscover what the literature already knows very well, but
"important in the network" does not mean "changed in patients". Looking at modules instead of single genes
connects the two: one specific module (mitochondria/energy) is clearly disturbed in AD neurons.*

## Part D. Slide plan (follows the presentation guide)

1. **Title + team.**
2. **The problem** – complex disease, PPI network idea, question: which proteins to study next? Goal: a reproducible pipeline.
3. **Supporting paper** – DisGraph in 4 stages; their main result (modules for AD/PD/RA); what we do: *reproduce for AD + fill the validation gap*.
4. **Data** – table of the 5 data sources (README); sizes; **problems met**: missing paid GeneCards key; STRING only via Cytoscape in paper → we used the API; GEO labels with hidden characters and 3 spellings of one region; non-log values; multi-gene probes ("A///B"); outdated gene symbols (ATP5C1→ATP5F1C); unbalanced AD/control per region; only 1,201 of 1,809 network genes measured.
5. **Workflow diagram** – ⚠ *draw it yourselves* (PowerPoint shapes / draw.io), the guide forbids AI-generated diagrams. Boxes: Disease name → [DISEASES + Open Targets] → noisy-OR + sensitivity → seeds | Disease name → top-2000 proteins → STRING API → network → 11 centralities → 8 ranking methods → leave-one-out evaluation → elbow → subnetwork → Leiden/MCL → STRING enrichment | GEO GSE5281 → cleaning → DE model → DEGs → validation of rankings + modules. Add parameters: score ≥ 0.9, r = 0.7, GA 100×50, λ = 0.5, FDR < 0.05.
6. **Results 1** – `figures/01_ground_truth_heatmap.png` + network table (reproduces paper).
7. **Results 2** – `figures/06_leave_one_out.png` (comparison against random baseline).
8. **Results 3** – `figures/08_subnetwork_modules.png` + `figures/09_enrichment_dotplot.png`.
9. **Results 4 (our contribution)** – `figures/11_precision_at_k_DEG.png` and `figures/12_module_dysregulation.png`.
10. **Challenges & lessons** – GA/Hybrid worse than random in leave-one-out (known AD genes are not hubs; min-max lets GA dominate the hybrid); hub module is generic; expression data dominated by energy-gene loss (may partly reflect neuron loss / RNA quality); data cleaning surprises.
11. **Remaining work & timeline** – see Part F.
12. **References** – Part G.

Figures support the guide's rules: every plot has labelled axes and a title that is the one-line takeaway.

## Part E. Questions to prepare

* **Why STRING and not BioGRID?** STRING has confidence scores, covers all of human, has an API *and* enrichment in one place, and the paper used it (same network → fair comparison).
* **Why score ≥ 0.9?** Same as the paper; fewer false edges. Limitation: not every edge is physical binding.
* **Why noisy-OR?** Several independent pieces of weak evidence should add up; one strong source is enough. Weakness: sources are not really independent (they read the same papers) → scores of famous genes are inflated.
* **How do you know the result is correct?** (1) the network matches the paper's numbers; (2) the stable genes are textbook AD genes; (3) leave-one-out beats random; (4) modules have distinct enrichment; (5) an independent dataset partly agrees (mitochondrial module).
* **How did you avoid leakage?** In leave-one-out the hidden gene is removed from the seeds before GA/RWR are rebuilt. The expression data was never used to build anything.
* **Why does the GA do badly?** It learns weights that put the *training* seeds high, but AD genes are not typical hubs, so the learned topology pattern does not generalise to the hidden one.
* **Limitations?** 4 instead of 5 sources; one microarray dataset of neurons (2007); post-mortem tissue; STRING is not brain-specific; DEG cut-offs are a choice; results only for AD.
* **What next with more time?** Rank-based hybrid instead of min-max; a second expression dataset (e.g. RNA-seq, other cohort); brain-specific network; apply to PD/RA as in the paper.

## Part F. Remaining work (suggested split for 4 people – adapt)

| Person | Task |
|---|---|
| 1 | Ground truth + data slides; try rank-based hybrid normalisation and report change |
| 2 | Network + ranking + leave-one-out slides; draw the workflow diagram |
| 3 | Clustering + enrichment slides; compare our modules with the paper's AD clusters |
| 4 | Expression validation slides; repeat with a second GEO dataset |
| All | Research paper (Abstract, Intro, Methods, Results, Discussion, References) + GitHub repo (README already written) |

## Part G. References

1. Bonomi S, Bottelli L, Oltra E, Alberio T. Network-based gene prioritization using hybrid scoring for complex disease module discovery. *Sci Rep* (2026). doi:10.1038/s41598-026-71419-z
2. Szklarczyk D *et al.* The STRING database in 2023. *Nucleic Acids Res* 51(D1):D638–D646 (2023). doi:10.1093/nar/gkac1000
3. Grissa D *et al.* DISEASES 2.0: a weekly updated database of disease–gene associations. *Database* (2022). doi:10.1093/database/baac019
4. Ochoa D *et al.* The next-generation Open Targets Platform. *Nucleic Acids Res* 51(D1):D1353–D1359 (2023). doi:10.1093/nar/gkac1046
5. Liang WS *et al.* Gene expression profiles in anatomically and functionally distinct regions of the normal aged human brain. *Physiol Genomics* 28:311–322 (2007). (GEO GSE5281)
6. Liang WS *et al.* Alzheimer's disease is associated with reduced expression of energy metabolism genes in posterior cingulate neurons. *PNAS* 105:4441–4446 (2008).
7. Köhler S *et al.* Walking the interactome for prioritization of candidate disease genes. *Am J Hum Genet* 82:949–958 (2008).
8. Vanunu O *et al.* Associating genes and protein complexes with disease via network propagation (PRINCE). *PLoS Comput Biol* 6:e1000641 (2010).
9. Traag VA, Waltman L, van Eck NJ. From Louvain to Leiden. *Sci Rep* 9:5233 (2019).
10. Enright AJ, Van Dongen S, Ouzounis CA. An efficient algorithm for large-scale detection of protein families (MCL). *Nucleic Acids Res* 30:1575–1584 (2002).
11. Barabási AL, Gulbahce N, Loscalzo J. Network medicine. *Nat Rev Genet* 12:56–68 (2011).
12. Hagberg A, Schult D, Swart P. NetworkX (SciPy 2008).
