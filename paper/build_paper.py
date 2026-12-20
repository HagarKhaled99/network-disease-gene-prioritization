"""Build the research paper (.docx) in Scientific Reports article format.
Run from the project folder (python-docx is in requirements.txt):
  python paper/build_paper.py . paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.docx
Then open the .docx in Word and export it as PDF (paper/When_Does_Network-Based_Disease_Gene_Prioritization_Work.pdf).
To change author names, edit AUTHORS below.
Tables are filled from results/*.csv so the numbers match the analysis exactly."""
import re
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])

# ---- EDIT HERE: team members in author order
AUTHORS = ["Hagar Khaled", "MennatAllah Hussien", "Shahd Rafaat"]
TITLE = ("When does network-based disease gene prioritization work? A 14-disease benchmark with independent "
         "genetic validation")


def initials(name):
    return ".".join(w[0].upper() for w in name.split()) + "."


M1, M2, M3 = (initials(a) for a in AUTHORS)
RES, FIG = ROOT / "results", ROOT / "figures"

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Cm(2.2))
sec.top_margin = sec.bottom_margin = Cm(2.0)

base = doc.styles["Normal"]
base.font.name = "Times New Roman"
base.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
base.font.size = Pt(11)
base.paragraph_format.space_after = Pt(6)
base.paragraph_format.line_spacing = 1.15

ORDER = {}          # key (index in REFS list, 1-based) -> number in order of first appearance


def cite(keys):
    nums = []
    for k in keys.split(","):
        k = int(k)
        if k not in ORDER:
            ORDER[k] = len(ORDER) + 1
        nums.append(ORDER[k])
    nums = sorted(nums)
    out, i = [], 0
    while i < len(nums):                     # compress runs: 4,5,6 -> 4–6
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(f"{nums[i]}–{nums[j]}" if j - i >= 2 else ",".join(map(str, nums[i:j + 1])))
        i = j + 1
    return ",".join(out)


TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\[\[.+?\]\]|\^\^.+?\^\^|__.+?__)")


def add_runs(p, text, size=None, color=None):
    """**bold**, *italic*, [[1,2]] = citation superscript, ^^x^^ = superscript, __x__ = subscript."""
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("[["):
            r = p.add_run(cite(part[2:-2])); r.font.superscript = True
        elif part.startswith("^^"):
            r = p.add_run(part[2:-2]); r.font.superscript = True
        elif part.startswith("__"):
            r = p.add_run(part[2:-2]); r.font.subscript = True
        elif part.startswith("*"):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    return p


def P(text, size=None, align=None, after=None, indent=False):
    p = doc.add_paragraph()
    add_runs(p, text, size)
    if align == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if indent:
        p.paragraph_format.left_indent = Cm(0.6)
    return p


def body(text):
    return P(text, align="j")


def H1(text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(14)
    p.paragraph_format.space_before = Pt(14); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True


def H2(text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(11.5)
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    add_runs(p, text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def figure(path, n, caption, width=16.0):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_runs(c, f"**Fig. {n}** " + caption, size=9.5)
    c.paragraph_format.space_after = Pt(10)


def placeholder_figure(n, caption):
    t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    cell.width = Cm(16)
    cp = cell.paragraphs[0]; cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(cp, "\n\n[ Insert the team's own workflow diagram here ]\n"
                 "(the course guide asks that this diagram is not AI-generated)\n\n",
             size=10, color=RGBColor(0x88, 0x88, 0x88))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_runs(c, f"**Fig. {n}** " + caption, size=9.5)
    c.paragraph_format.space_after = Pt(10)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hex_fill)
    tcPr.append(s)


def table(caption, header, rows, widths=None, note=None):
    c = doc.add_paragraph(); add_runs(c, caption, size=9.5)
    c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]; cell.text = ""
        r = cell.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(8.5)
        shade(cell, "E8E8E8")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            add_runs(cells[i].paragraphs[0], str(v), size=8.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(0)
    if note:
        n = doc.add_paragraph(); add_runs(n, note, size=8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# ------------------------------------------------------------------ data for tables
cfg = pd.read_csv(ROOT / "config" / "diseases.csv").set_index("name")
seeds = pd.read_csv(RES / "seeds_summary.csv").set_index("disease")
rich = pd.read_csv(RES / "richness.csv")
rich = rich[rich.network == "STRING>=0.7"].set_index("disease")
cvg = pd.read_csv(RES / "analysis_cv_vs_gwas_rwr.csv").set_index("disease")
gw = pd.read_csv(RES / "benchmark_gwas.csv")
ntest = gw[gw.method == "rwr"].set_index("disease").n_test
clv = pd.read_csv(RES / "clinvar_summary.csv").set_index("disease")
cvm = pd.read_csv(RES / "analysis_cv_mean.csv")
clin = pd.read_csv(RES / "clinvar_gwas.csv")

NICE = {"Alzheimer disease": "Alzheimer's disease", "Parkinson disease": "Parkinson's disease",
        "amyotrophic lateral sclerosis": "Amyotrophic lateral sclerosis",
        "autism spectrum disorder": "Autism spectrum disorder", "schizophrenia": "Schizophrenia",
        "dyslexia": "Dyslexia", "rheumatoid arthritis": "Rheumatoid arthritis", "Crohn disease": "Crohn's disease",
        "ulcerative colitis": "Ulcerative colitis", "type 1 diabetes mellitus": "Type 1 diabetes",
        "asthma": "Asthma", "type 2 diabetes mellitus": "Type 2 diabetes",
        "coronary artery disorder": "Coronary artery disease", "breast cancer": "Breast cancer"}
CAT = {"neurodegenerative": "Neurodegenerative", "neurodevelopmental/psychiatric": "Neurodev./psychiatric",
       "immune": "Immune", "metabolic/cardiovascular": "Metabolic/cardiovascular", "cancer": "Cancer"}

# ================================================================== FRONT MATTER
p = P("Article", size=10, after=2); p.runs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)
t = doc.add_paragraph(); r = t.add_run(TITLE)
r.bold = True; r.font.size = Pt(18); t.paragraph_format.space_after = Pt(8)
P(" · ".join(AUTHORS), size=11, after=12)

H1("Abstract")
body("Network-based methods rank candidate disease genes by where they sit in a protein interaction network "
     "relative to genes already linked to the disease. Most of these methods are developed on a few well-studied "
     "diseases and scored by hiding known genes and asking the method to find them again. We asked for which "
     "diseases these methods find genuinely new genes, and whether any property of a disease predicts success. "
     "We first reproduced the DisGraph pipeline of Bonomi et al. for Alzheimer's disease. We then compared six "
     "methods (degree, direct neighbours, random walk with restart (RWR), DIAMOnD, the DisGraph hybrid and a "
     "network-embedding classifier) on 14 diseases ranging from data-rich to data-poor, using the whole human "
     "STRING network. Every method was tested twice: by 5-fold cross-validation on known genes, and on "
     "independent genome-wide association (GWAS) genes. The GWAS test was then repeated with seed genes taken "
     "only from NCBI ClinVar, and two further checks were run: a time-split test (genes added to the GWAS Catalog "
     "before 2019 used to find genes added later) and a brain-specific network. RWR was the best method in both tests (mean cross-validation AUROC 0.925; GWAS AUROC "
     "0.605, best in 12 of 14 diseases), while the DisGraph hybrid ranked fifth. Cross-validation overstated "
     "discovery: RWR fell from 0.79–0.99 on hidden known genes to 0.55–0.70 on GWAS genes. Neither the number nor "
     "the connectivity of known genes predicted performance (all Spearman *p* > 0.1), but immune diseases were "
     "consistently easier (GWAS AUROC 0.66 vs 0.58, Mann–Whitney *p* = 0.001). ClinVar seeds gave the same "
     "picture (RWR 0.592 vs 0.593), the time-split test agreed (RWR 0.592, best in 9 of 12 diseases), and a "
     "brain-only network did not help brain diseases. Network prioritization works, but modestly, and a high cross-validation score "
     "says little about how a method will do on a new disease.")
P("**Keywords** Disease gene prioritization · Protein–protein interaction network · Random walk with restart · "
  "Benchmarking · GWAS · ClinVar · Cross-validation bias", size=10, after=10)

# ================================================================== INTRODUCTION
H1("Introduction")
body("Complex diseases rarely come from a single broken gene. Risk is spread over many genes whose products work "
     "together, and the proteins linked to one disease tend to cluster in the same neighbourhood of the human "
     "interactome, forming a *disease module*[[1,2]]. This observation is the basis of network-based disease gene "
     "prioritization: given a few genes already known to be involved (the *seeds*), rank every other protein by how "
     "close it is to them, and send the top of the list to the laboratory[[3]]. Because experimental follow-up is "
     "slow and expensive, the quality of that ranking matters.")
body("Many methods exist. Kaushal and Singh group them into *local* methods, which only look at a protein's direct "
     "neighbours, and *global* methods, which use the whole network[[3]]. The simplest local method counts how many "
     "seeds a protein touches. The classic global method is random walk with restart (RWR), in which a walker leaves "
     "the seeds, moves along interactions and regularly jumps back, so that proteins it visits often are considered "
     "close to the disease[[4,5]]. DIAMOnD instead grows a module one protein at a time, adding the protein whose "
     "links to the module are most surprising[[6]], and more recent approaches learn a vector *embedding* of each "
     "protein's neighbourhood and train a classifier on it[[10]].")
body("Bonomi et al. recently proposed DisGraph, a disease-agnostic framework that needs only a disease name[[7]]. "
     "It fuses five disease–gene databases with a noisy-OR model, keeps only the genes that stay above 0.7 under five "
     "weighting schemes (\"stable\" genes), ranks proteins with a hybrid of genetic-algorithm-weighted centrality and "
     "RWR, and validates the resulting modules by pathway enrichment. The framework was applied unchanged to "
     "Alzheimer's disease (AD), Parkinson's disease (PD) and rheumatoid arthritis (RA). Two features of that "
     "evaluation leave the central question open. First, the ranking methods were compared by mean reciprocal rank, "
     "which was almost identical for every non-random method (0.00465–0.00471), so the methods could not be told "
     "apart[[7]]. Second, the authors note that their enrichment validation is \"not a fully independent external "
     "validation\", because pathway databases and disease databases are curated from overlapping literature, and that "
     "genuinely external validation \"would require evidence generated independently of the curated literature\"[[7]]. "
     "Three well-characterised diseases also say little about the many diseases for which far less is known.")
body("Whether network methods work has been asked before, but rarely as \"for which diseases\". Menche et al. showed "
     "that a disease module only becomes detectable once enough of its genes are known[[2]], Agrawal et al. found that "
     "methods perform poorly when a disease's pathway is fragmented in the interactome[[8]], and Picart-Armada et al. "
     "showed that the network and the validation scheme both change how methods compare[[9]]. Kaushal and Singh warn "
     "that approaches trained on disease-specific data \"are biased towards the well-studied set of genes\" and that "
     "\"there is no standard data to compare the performance of different approaches\"[[3]]. Hub proteins are a known "
     "source of such bias[[11]].")
body("Here we ask: **for which diseases can protein-network methods find new disease genes, and what property of a "
     "disease predicts success?** We first reproduced DisGraph for AD and tested it against an independent patient "
     "expression dataset. We then benchmarked six methods on 14 diseases with two tests that a method cannot cheat on, "
     "repeated the independent test with seeds from a different kind of genetic evidence, and added a time-split test "
     "and a tissue-specific network.")
H2("Key contributions")
bullet("A reproduction of the DisGraph pipeline for AD, with a leave-one-out evaluation that separates methods and a "
       "non-circular check against brain gene expression from patients (GEO GSE5281).")
bullet("A benchmark of six prioritization methods plus a random baseline on 14 diseases from five disease groups, from "
       "data-rich (PD, breast cancer) to data-poor (dyslexia), on the whole human STRING network.")
bullet("An independent test on GWAS Catalog genes, repeated with NCBI ClinVar seeds so that seeds and test genes come "
       "from different kinds of genetic study.")
bullet("A time-split test (genes known before 2019 used to predict genes found later) and a brain-specific network "
       "built from Human Protein Atlas expression.")
bullet("An analysis of which disease properties predict success, and an open web application that reports, for any "
       "disease or gene list, how well each method does on that dataset before it ranks candidates.")

# ================================================================== METHODS
H1("Methods")
body("The study has two phases (Fig. 1). Phase 1 reproduces DisGraph for AD. Phase 2 is the multi-disease benchmark. "
     "All data are public and are downloaded by the code; no gene list was typed in by hand.")
figure(ROOT / "figures/benchmark/F0_workflow.png", 1, "Overview of the study. Phase 1: AD ground truth → STRING network (score ≥ 0.9) → 11 centrality "
                      "features → eight ranking methods → leave-one-out test → elbow cut, Leiden/MCL modules and "
                      "enrichment → independent check with patient brain expression (GSE5281). Phase 2: 14 diseases → "
                      "seed genes (noisy-OR, stable rule) → whole human STRING network (score ≥ 0.7) → six methods and a "
                      "random baseline → 5-fold cross-validation, GWAS test and ClinVar-seed GWAS test → statistics on "
                      "methods and on disease properties → case studies (clusters vs enrichment) and web app.", width=16.5)

H2("Diseases")
body("We chose 14 diseases from five groups so that the set ranges from data-rich to data-poor: neurodegenerative "
     "(AD, PD, amyotrophic lateral sclerosis), neurodevelopmental/psychiatric (autism spectrum disorder, "
     "schizophrenia, dyslexia), immune (RA, Crohn's disease, ulcerative colitis, type 1 diabetes, asthma), "
     "metabolic/cardiovascular (type 2 diabetes, coronary artery disease) and cancer (breast cancer). AD, PD and RA "
     "are the three diseases of Bonomi et al.[[7]], so our results can be compared with theirs. Each disease was mapped "
     "to an Open Targets (MONDO/EFO) identifier and a Disease Ontology identifier. Automatic name matching proved "
     "unreliable: \"multiple sclerosis\" matched a sub-type and the main entry was not returned, so multiple sclerosis "
     "was dropped, and \"autism\" (DOID:12849) had one stable gene while \"autism spectrum disorder\" (DOID:0060041) had "
     "41. Identifiers were therefore fixed in a configuration file (Table 1).")

H2("Seed genes")
body("Seeds were built with the DisGraph rule[[7]]. For each disease we collected gene scores from three DISEASES "
     "channels (curated knowledge, experiments and text mining)[[12]] and from the Open Targets Platform[[13]], "
     "normalised them to 0–1 and fused them with noisy-OR[[14]], *S*(*g*) = 1 − ∏__i__(1 − *w*__i__*p*__ig__), plus the "
     "authors' bonus for genes supported by several sources. GeneCards needs a paid key, Gene2Phenotype has no panel "
     "for most of our diseases and NCBI Gene has no ranking API, so we used four sources instead of five. The fusion was "
     "repeated under the five published weighting schemes (default, conservative, liberal, curated-only, balanced); a "
     "gene is *stable* if it scores ≥ 0.7 in all five. When fewer than ten genes were stable, the ten genes with the "
     "highest minimum score were used and the disease was flagged *relaxed*. This happened for schizophrenia, dyslexia, "
     "ulcerative colitis and coronary artery disease, and the flag itself marks a data-poor disease.")

H2("Protein interaction network")
body("We used the whole human STRING v12 network[[15]] from the bulk download, keeping interactions with combined "
     "score ≥ 0.7, removing self-loops and keeping the largest connected component (15,882 proteins, 236,712 "
     "interactions). DisGraph builds a disease-specific network from the ~2,000 proteins most associated with the "
     "disease in the literature[[7]]; we avoided this because such a network already contains much of the answer, which "
     "would favour every method in an independent test. To test sensitivity to the network, the fast methods were "
     "repeated on the stricter network used by DisGraph (score ≥ 0.9; 11,693 proteins, 100,383 interactions), and on a "
     "brain-specific network: the score ≥ 0.7 network restricted to proteins expressed (nTPM ≥ 1) in at least one of eight "
     "brain and spinal-cord regions of the Human Protein Atlas consensus RNA data[[32]] (12,590 proteins, 183,219 "
     "interactions). All 14 diseases were run on it, so that the eight non-brain diseases act as a control.")

H2("Prioritization methods")
body("Every method receives the same input, the seeds and the network, and returns a score for each of the 15,882 "
     "proteins.")
bullet("**Random** – random scores; the baseline any method must beat.")
bullet("**Degree** – the number of interaction partners. It ignores the seeds and tests whether hubs alone are a good guess.")
bullet("**Direct neighbours** – the number of seeds a protein touches (\"guilt by association\"), ties broken by degree; "
       "the simplest local method[[3]].")
bullet("**RWR**[[4,7]] – the steady state of *p* = (1 − *r*)*Wp* + *rp*__0__, with *W* the column-normalised adjacency "
       "matrix, *p*__0__ uniform on the seeds and restart probability *r* = 0.7, solved by iteration to a tolerance of "
       "10^^−8^^.")
bullet("**DIAMOnD** – starting from the seeds, the protein whose number of links to the module has the lowest "
       "hypergeometric *p*-value is added, 200 times; proteins are ranked by the order in which they join[[6]].")
bullet("**Hybrid (DisGraph)** – a genetic algorithm learns non-negative weights, summing to one, for seven min–max "
       "scaled centralities (degree, betweenness, eigenvector, PageRank, clustering coefficient, core number, average "
       "neighbour degree) that place the training seeds high, using average precision as fitness (population 60, 30 "
       "generations, crossover 0.7, mutation 0.2). The weighted centrality and RWR are each min–max scaled and mixed "
       "0.5/0.5, as in DisGraph[[7]]. We dropped closeness, harmonic, load and eccentricity, which need all-pairs shortest "
       "paths on ~16,000 proteins, and shrank the genetic algorithm from 100 × 50 so that 14 diseases × 5 folds stayed "
       "affordable.")
bullet("**Embedding + LR** – DeepWalk embeddings[[16]] (node2vec with *p* = *q* = 1[[17]]; 10 walks of length 40 per "
       "protein, skip-gram window 5, 64 dimensions) fed to a class-balanced logistic regression[[18]] trained on the seeds "
       "against 2,000 random non-seed proteins; the score is the predicted probability.")

H2("Evaluation")
body("No method ever sees the genes it is scored on. **Test 1, cross-validation.** The seeds were split into five folds; "
     "each method was given four folds and scored on how high it ranked the fifth among all proteins it had not been "
     "given. **Test 2, independent GWAS genes.** The method was given all seeds and scored on GWAS genes that are not "
     "seeds. GWAS genes were taken from the NHGRI-EBI GWAS Catalog[[19]] (associations with *p* ≤ 5 × 10^^−8^^ for the "
     "disease's ontology term; both flanking genes were kept for intergenic variants, and non-coding labels such as "
     "antisense RNAs and pseudogenes were removed). GWAS finds genes by statistics on the DNA of many people, not by "
     "reading the literature, so this test is closer to real discovery. **Test 3, ClinVar seeds.** DISEASES and Open "
     "Targets both use GWAS evidence when they score genes, so in Test 2 seeds and test genes partly share evidence. We "
     "therefore repeated Test 2 with seeds taken only from NCBI ClinVar[[20]] (gene_condition_source_id file), which links "
     "genes to diseases through mostly rare variants found in clinical testing and family studies. Diseases with fewer "
     "than eight ClinVar genes in the network were not tested. **Test 4, time split.** The GWAS Catalog records when "
     "each association was added. Seeds were the disease's GWAS genes added before 1 January 2019 and test genes those "
     "added from 2019 that were not seeds, so nothing a method sees was known at the cut-off. This is the closest "
     "retrospective stand-in for real discovery; diseases needed at least ten genes on each side.")
body("We report the area under the ROC curve (AUROC; 0.5 = random), recall in the top 100 (Recall@100) and the area "
     "under the precision–recall curve divided by its random expectation (AUPRC ratio). Methods were compared across "
     "diseases with the Friedman test and, pairwise against RWR, with the Wilcoxon signed-rank test paired by disease, "
     "following Demšar[[21]].")

H2("Disease properties")
body("Before running any method we measured how rich and how connected each disease's seed set is: the numbers of "
     "stable and of expert-curated genes; the fraction of seeds in their largest connected component; the size of that "
     "component as a z-score against 200 random gene sets with the same degree distribution (10 logarithmic degree "
     "bins), as in Menche et al.[[2]]; and the mean degree of the seeds. Each property was correlated with RWR "
     "performance with Spearman's rank correlation, and immune diseases were compared with the rest with a "
     "Mann–Whitney test. With 14 diseases these correlations are descriptive.")

H2("Case studies: network clusters compared with enrichment")
body("For one data-rich neurological disease (AD), one data-rich non-neurological disease (breast cancer) and one "
     "data-poor disease (dyslexia), we took the seeds and the top 100 new RWR candidates, induced their subnetwork, "
     "split it with the Leiden algorithm[[22]] (clusters of at least five proteins) and tested each cluster for "
     "over-representation with the STRING enrichment service[[15]] (GO Biological Process, KEGG, Reactome, "
     "WikiPathways; Benjamini–Hochberg FDR < 0.05[[23]]).")

H2("Phase 1: reproduction for Alzheimer's disease")
body("Phase 1 followed DisGraph as closely as public tools allowed[[7]]: the 2,000 proteins most associated with AD in "
     "DISEASES, their STRING interactions at score ≥ 0.9 (web API instead of Cytoscape), the largest connected "
     "component, 11 centralities and eight rankers (random, degree, equal-weight mean, CRITIC, PRINCE[[24]], RWR, genetic "
     "algorithm (100 × 50) and hybrid). Because mean reciprocal rank could not separate methods, we used leave-one-out: "
     "each stable seed in turn was hidden, every seed-based method was rebuilt without it, and its rank among the 1,777 "
     "non-seed proteins was recorded. The top of the hybrid ranking was cut at the elbow of the score curve, clustered "
     "with Leiden and MCL and tested for enrichment. As an independent check we used GEO dataset GSE5281[[25,26]]: "
     "laser-captured neurons from six brain regions of 87 AD and 74 control samples. Expression was log2-transformed, "
     "probes were mapped to genes, and each gene was fitted with expression ~ AD + brain region; differentially "
     "expressed genes (DEGs) had FDR < 0.01 and at least a two-fold change. We asked whether each method's top "
     "candidates were DEGs more often than chance, and whether any module was more dysregulated than 10,000 random gene "
     "sets of the same size (mean |*t*|), which is the falsifiable prediction stated by Bonomi et al.[[7]].")

H2("Implementation")
body("Everything was written in Python 3.12 with NetworkX[[27]], SciPy, scikit-learn[[18]], gensim, igraph/leidenalg and "
     "pandas. A web application (React interface with a FastAPI backend) reuses the same code: it accepts a disease name or a user gene list, runs "
     "every method, reports their cross-validation and (for diseases) GWAS accuracy on that dataset, uses the best one, "
     "and warns when a disease has fewer than ten well-supported genes.")

# ================================================================== RESULTS
H1("Results")
H2("The DisGraph network reproduces, but its hybrid ranking does no better than random on hidden AD genes")
body("Our AD network closely matched the published one: 1,831 proteins with at least one interaction and 11,687 "
     "interactions (DisGraph: 1,925 and 11,004), a largest component of 1,809 proteins and a mean degree of 12.9 (12.8). "
     "Fusion gave 34 stable genes, all textbook AD genes (APOE, APP, PSEN1, PSEN2, TREM2, ABCA7, SORL1, CLU, ADAM10, "
     "MAPT, among others); DisGraph reported 17, and our larger set is expected because each of our four sources carries "
     "more weight than each of their five.")
body("Leave-one-out separated the methods clearly (Fig. 2). Only the two diffusion methods beat random: the hidden gene's "
     "median rank was 155 for PRINCE and 178 for RWR, against 557 for random, and they placed 10 and 8 of 33 hidden "
     "genes in the top 50 (random: 2). The genetic algorithm (median 783) and the hybrid (735), the showcase methods of "
     "DisGraph, were no better than random. The elbow cut kept 52 genes, which split into four Leiden modules: "
     "signalling hubs with tau kinases, amyloid processing with lipid transport, mitochondrial complex I, and lysosomal "
     "cathepsins. These match the amyloid, lipid and lysosomal themes reported for AD by Bonomi et al.[[7]]; the "
     "mitochondrial module and the lysosomal module were identical under Leiden and MCL.")
figure(FIG / "06_leave_one_out.png", 2,
       "Leave-one-out test for AD (phase 1). Each dot is one of 33 stable seed genes that was hidden; the y-axis is the "
       "rank it then received among 1,777 non-seed proteins (log scale, 1 = top) and the black bar is the median. Only "
       "the diffusion methods PRINCE and RWR rank hidden genes clearly higher than random (grey); the genetic algorithm "
       "(GA) and the DisGraph hybrid do not.", width=15)
body("The patient data told a more cautious story. GSE5281 gave 1,020 DEGs among 10,843 expressed genes (745 down, 275 "
     "up). No ranking enriched for DEGs: every method's AUROC lay between 0.485 and 0.503. At the module level, however, "
     "the mitochondrial module was strongly dysregulated (mean |*t*| = 6.27, permutation *p* = 0.003), while the other "
     "three were not (*p* = 0.46–0.93). This agrees with the reduced energy-metabolism expression reported by the original "
     "GSE5281 study[[26]] and supports, for one module, the prediction of Bonomi et al. that independent transcriptomes "
     "\"should show reproducible preferential dysregulation of one module over the others\"[[7]]. The hybrid's poor "
     "leave-one-out result raised the question that motivated phase 2: is this specific to AD, or general?")

H2("RWR is the most accurate method across 14 diseases; the DisGraph hybrid is not")
rows = []
for d in cfg.index:
    s = seeds.loc[d]
    seed_txt = f"{int(s.n_seeds)} ({int(s.n_stable)}{', relaxed' if s.relaxed else ''})"
    cl = clv.loc[d]
    rows.append([NICE[d], CAT[cfg.loc[d, 'category']], seed_txt, int(ntest[d]),
                 f"{int(cl.clinvar_in_network)}" + ("" if cl.used else "*"),
                 f"{rich.loc[d, 'lcc_z']:.1f}", f"{cvg.loc[d, 'CV']:.3f}", f"{cvg.loc[d, 'GWAS']:.3f}"])
table("**Table 1** The 14 diseases. Seeds: number used (number stable under all five weightings); *relaxed* = fewer than "
      "ten stable genes, so the ten best were used. GWAS test genes: GWAS Catalog genes in the network that are not "
      "seeds. ClinVar: ClinVar genes in the network (* = fewer than eight, not used in Test 3). Seed connectivity: "
      "z-score of the seeds' largest connected component against degree-matched random sets. Last two columns: RWR "
      "AUROC in cross-validation and on GWAS genes.",
      ["Disease", "Group", "Seeds (stable)", "GWAS test genes", "ClinVar genes", "Seed conn. z",
       "RWR AUROC CV", "RWR AUROC GWAS"], rows, widths=[3.4, 2.7, 2.2, 1.6, 1.5, 1.4, 1.5, 1.6])

body("Table 1 lists the diseases. Seed sets ranged from 10 to 55 genes and GWAS test sets from 24 (amyotrophic lateral "
     "sclerosis) to 1,557 genes (type 2 diabetes). In cross-validation every seed-based method recovered hidden known "
     "genes in every disease (Fig. 3), and the methods differed strongly (Friedman *p* = 4 × 10^^−13^^). RWR had the "
     "highest mean AUROC (0.925) and the highest Recall@100 (0.52), was best in 9 of 14 diseases, and beat every other "
     "method (Wilcoxon *p* ≤ 0.002; Table 2). The same held on independent GWAS genes: RWR had the highest AUROC (0.605) "
     "and was best in 12 of 14 diseases (Friedman *p* = 2 × 10^^−11^^); the embedding classifier was second (0.589) and "
     "won the other two (amyotrophic lateral sclerosis and breast cancer).")
order = ["rwr", "neighbors", "embed_lr", "diamond", "hybrid", "degree", "random"]
LBL = {"random": "Random", "degree": "Degree", "neighbors": "Direct neighbours", "rwr": "RWR", "diamond": "DIAMOnD",
       "hybrid": "Hybrid (DisGraph)", "embed_lr": "Embedding + LR"}
cvmean = cvm.groupby("method")[["AUROC", "Recall@100"]].mean()
gwm = gw.groupby("method")[["AUROC", "Recall@100"]].mean()
clm = clin.groupby("method").AUROC.mean()
tsm = pd.read_csv(RES / "timesplit_gwas.csv").groupby("method").AUROC.mean()
rank = pd.read_csv(RES / "analysis_method_ranking.csv").set_index("method").mean_rank
rows = [[LBL[m], f"{cvmean.loc[m, 'AUROC']:.3f}", f"{cvmean.loc[m, 'Recall@100']:.3f}", f"{rank[m]:.2f}",
         f"{gwm.loc[m, 'AUROC']:.3f}", f"{gwm.loc[m, 'Recall@100']:.3f}", f"{clm[m]:.3f}", f"{tsm[m]:.3f}"] for m in order]
table("**Table 2** Method performance, mean over diseases. Cross-validation (CV) and GWAS test: 14 diseases, seeds from "
      "DISEASES + Open Targets. ClinVar test: 11 diseases, seeds from NCBI ClinVar, test genes from GWAS. Time split: 12 "
      "diseases, seeds = GWAS genes added before 2019, test = GWAS genes added from 2019. Mean rank: "
      "average rank of the method across the 14 diseases in cross-validation (1 = best).",
      ["Method", "CV AUROC", "CV Recall@100", "CV mean rank", "GWAS AUROC", "GWAS Recall@100", "ClinVar-seed GWAS AUROC",
       "Time-split AUROC"], rows, widths=[3.0, 1.7, 1.8, 1.7, 1.7, 1.8, 2.0, 1.8])
figure(ROOT / "figures/benchmark/F1_cv_auroc_heatmap.png", 3,
       "Cross-validation AUROC for every disease (rows, with the number of stable seeds) and method (columns). Darker = "
       "better; 0.5 = random. Seed-based methods recover hidden known genes in every disease, while degree and the "
       "DisGraph hybrid lag behind.", width=15)
body("The hybrid ranked fifth in both tests (CV AUROC 0.827, GWAS 0.542), ahead only of degree and random. Its Recall@100 "
     "in cross-validation (0.11) was a fifth of RWR's, and it was zero for asthma, autism and ulcerative colitis: half of "
     "its score is a learned centrality, and centrality pushes general hubs such as TP53, EGFR and AKT1 to the top of the "
     "list. The AD leave-one-out result of phase 1 therefore holds across all 14 diseases.")

H2("Cross-validation overstates how well methods discover new genes")
body("Every method scored much lower on GWAS genes than on hidden known genes (Fig. 4). RWR fell from 0.79–0.99 in "
     "cross-validation to 0.55–0.70 on GWAS genes, and its Recall@100 fell from 0.52 to 0.03. RWR stayed above random in "
     "every disease, and its AUPRC ratio of 2.5 means that the top of its list holds about two and a half times more GWAS "
     "genes than a random list. That is a real but modest signal. The drop was not uniform: the diseases with the "
     "highest cross-validation scores (coronary artery disease 0.985, type 2 diabetes 0.983, breast cancer 0.978, "
     "schizophrenia 0.976) were among the lowest on GWAS genes (0.551–0.575).")
figure(ROOT / "figures/benchmark/F3_cv_vs_gwas.png", 4,
       "RWR AUROC on hidden known genes (cross-validation, blue) and on independent GWAS genes (orange) for each disease. "
       "The dashed line is random (0.5). Performance falls sharply in every disease, and cross-validation does not "
       "predict the GWAS result.", width=15.5)

H2("The amount and connectivity of known genes do not predict success")
body("We expected diseases with more known genes, or with better-connected known genes, to do better. None of the five "
     "properties correlated significantly with RWR performance in either test (all Spearman *p* > 0.1, *n* = 14; "
     "Fig. 5). For example, seed connectivity against cross-validation Recall@100 gave ρ = 0.24 (*p* = 0.41), and the "
     "number of stable genes against GWAS AUROC gave ρ = −0.26 (*p* = 0.37).")
body("Looking at individual diseases explains why. Schizophrenia had only three stable genes, yet a cross-validation "
     "AUROC of 0.976, because its ten seeds are mostly one gene family: the dopamine receptors DRD2, DRD3 and DRD4 and the "
     "serotonin receptors HTR1A, HTR2A and HTR2C. Hiding DRD3 while keeping DRD2 and DRD4 is easy. Coronary artery "
     "disease is similar, with a single cholesterol pathway (LDLR, APOB, APOE, PCSK9, HMGCR); with ten seeds each fold "
     "hides only two genes, and even the random baseline reached 0.71 there. Cross-validation is therefore measuring how "
     "alike the known genes are, not how well a method finds new ones. At the other extreme, breast cancer seeds were "
     "almost all connected (52 of 54) but mostly hubs, so their connectivity was barely above chance (z = 3.4), and "
     "dyslexia seeds were scattered (2 of 10 connected, z = 3.1, the lowest of all).")
figure(ROOT / "figures/benchmark/F4_richness_vs_performance.png", 5,
       "Disease properties against RWR performance in cross-validation (Recall@100). Left: seed connectivity (z-score "
       "against degree-matched random sets). Right: number of stable seed genes. Each point is a disease, coloured by "
       "group; red rings mark relaxed seed sets. Neither property predicts performance.", width=16)

H2("Immune diseases are the easiest")
body("The one property that did predict the GWAS test was the disease group (Fig. 6). The five highest GWAS AUROCs all "
     "belonged to the five immune diseases: type 1 diabetes 0.701, ulcerative colitis 0.663, Crohn's disease 0.656, RA "
     "0.646 and asthma 0.614. Their mean was 0.656, against 0.577 for the other nine diseases (Mann–Whitney *p* = 0.001).")
figure(ROOT / "figures/benchmark/F8_gwas_by_category.png", 6,
       "RWR AUROC on independent GWAS genes by disease group. Immune diseases (orange) occupy the five highest positions. "
       "The dashed line is random.", width=14.5)

H2("A stricter network makes every method worse")
body("On the score ≥ 0.9 network used by DisGraph, cross-validation AUROC fell for every method we repeated: RWR by "
     "0.055, direct neighbours by 0.088 and degree by 0.096. The stricter network has about 4,200 fewer proteins and "
     "less than half the interactions, so some seeds and many of their links are lost. This agrees with Picart-Armada et "
     "al., who found that larger networks generally help[[9]].")

H2("ClinVar seeds give the same picture")
body("Eleven of the 14 diseases had at least eight ClinVar genes in the network; dyslexia (one gene), RA (five) and "
     "type 1 diabetes (seven) did not, which itself shows how little rare-variant evidence exists for them. ClinVar seed "
     "lists look like clinical gene panels (for breast cancer, BRCA1, BRCA2, ATM, PALB2 and RAD51C). Only 0–17 ClinVar "
     "genes per disease were also GWAS genes, so seeds and test genes now come from different kinds of genetic study.")
body("The results barely moved (Fig. 7, Table 2). Mean RWR AUROC on GWAS genes was 0.592 with ClinVar seeds and 0.593 "
     "with the main seeds on the same 11 diseases, and the order of the methods was unchanged. RWR was best in 9 of 11 "
     "diseases (mean rank 1.18; Friedman *p* = 1 × 10^^−9^^) and beat every method except the embedding classifier "
     "(Wilcoxon *p* = 0.001; against the embedding classifier *p* = 0.12). The immune advantage remained (0.643 vs "
     "0.573, *p* = 0.012). The main GWAS results are therefore not an artefact of seeds and test genes sharing GWAS "
     "evidence.")
figure(ROOT / "figures/benchmark/F9_clinvar_vs_main.png", 7,
       "RWR AUROC on GWAS genes for the 11 diseases with enough ClinVar genes, using the main seeds (DISEASES + Open "
       "Targets, orange) or seeds from NCBI ClinVar only (blue). The two seed sources give almost the same result.",
       width=15)

H2("Genes known before 2019 predict genes found later")
body("The time split could be run for 12 diseases; breast cancer and dyslexia have no GWAS genes added before 2019. "
     "Seed sets ranged from 14 (amyotrophic lateral sclerosis) to 259 genes and test sets from 14 to 1,446 genes. "
     "Genes known before 2019 pointed to genes found afterwards in every disease (Fig. 8, Table 2): RWR reached a mean "
     "AUROC of 0.592 (range 0.541–0.689), was best in 9 of 12 diseases (the embedding classifier won the other three) and "
     "beat every other method except the embedding classifier (Wilcoxon *p* ≤ 0.001; against the embedding classifier "
     "*p* = 0.09; Friedman *p* = 3 × 10^^−10^^). The method order was the same as in the main GWAS test, and immune "
     "diseases were again the easiest (0.635 vs 0.562, Mann–Whitney *p* = 0.003). The size of the effect also matched: "
     "on the same 12 diseases the main GWAS test gave a mean RWR AUROC of 0.610.")
figure(ROOT / "figures/benchmark/F11_timesplit.png", 8,
       "Time-split test. Seeds are each disease's GWAS genes added to the GWAS Catalog before 2019; the test genes are "
       "those added from 2019. Each point is one method (RWR enlarged); the dashed line is random. RWR is best in 9 of "
       "12 diseases and immune diseases are at the top, as in the main GWAS test.", width=15)

H2("A brain-specific network does not help brain diseases")
body("Restricting the network to brain-expressed proteins removed 3,292 proteins and about a fifth of the interactions. "
     "It did not help the six brain diseases (Fig. 9). On GWAS genes, RWR lost 0.020 on average for brain diseases and "
     "0.021 for the other eight diseases (Mann–Whitney *p* = 0.95); in cross-validation the losses were 0.010 and 0.031 "
     "(*p* = 0.75). No brain disease improved on GWAS genes. A tissue filter based on expression therefore mainly "
     "removes proteins and links, which agrees with the result for the stricter network above.")
figure(ROOT / "figures/benchmark/F12_brain_network.png", 9,
       "Change in RWR AUROC when the whole human network is replaced by a brain-specific network (proteins expressed in "
       "at least one brain region, Human Protein Atlas). Left: cross-validation; right: GWAS test. Orange: brain "
       "diseases; grey: other diseases (control). Brain diseases gain nothing.", width=16)

H2("Clusters agree with enrichment even when the ranking is weak")
body("In all three case studies each large cluster had its own, highly significant pathways. For AD, the clusters were "
     "an apolipoprotein and acute-phase cluster (44 proteins; acute inflammatory response, FDR = 2 × 10^^−20^^), an "
     "amyloid cluster (24; amyloid precursor protein catabolic process, FDR = 1 × 10^^−16^^) and a synaptic cluster "
     "(19; neurotransmitter receptors and postsynaptic transmission, FDR = 4 × 10^^−32^^), among others. Its top new "
     "candidates included PICALM and BACE1, two well-known AD genes that were not seeds, and 22 of the top 100 were "
     "GWAS genes. Breast cancer split cleanly into a cancer-signalling cluster (77; pathways in cancer, FDR = 2 × "
     "10^^−48^^) and a DNA-repair cluster (72; FDR = 4 × 10^^−109^^); its top candidates were DNA-repair genes (CHEK1, WRN, "
     "EXO1, MSH6, BLM, MLH1), but only 2 of the top 100 were GWAS genes, because breast cancer GWAS loci are mostly "
     "regulatory rather than DNA-repair proteins.")
body("Dyslexia, the data-poor case, is the most instructive (Fig. 10). Seven of its ten relaxed seeds come from the 2022 "
     "dyslexia GWAS[[28]]. RWR ranked KIAA0319 first and ROBO1 fourth; neither was a seed, and both are the classic dyslexia "
     "candidate genes from earlier family studies. The clusters were biologically sensible for brain development "
     "(semaphorin–plexin signalling and axon guidance, FDR = 2 × 10^^−14^^; axonemal dynein assembly, a cilia process, "
     "FDR = 7 × 10^^−40^^). Yet none of the other dyslexia GWAS genes reached the top 100. Highly significant, coherent "
     "clusters appeared whether the ranking was good or not.")
figure(ROOT / "figures/benchmark/F7_case_dyslexia.png", 10,
       "Dyslexia case study: the ten seeds (black rings) and the top 100 RWR candidates, coloured by Leiden cluster and "
       "labelled with each cluster's top enriched pathway. KIAA0319 and ROBO1 are ranked first and fourth without being "
       "seeds, but no other dyslexia GWAS gene reaches the top 100.", width=16)

# ================================================================== DISCUSSION
H1("Discussion")
body("Across 14 diseases, a plain random walk with restart was the most reliable way to rank candidate genes, in "
     "cross-validation, on independent GWAS genes, with independent ClinVar seeds and in a time-split test. All "
     "network methods found real "
     "signal, but much less than the standard cross-validation score suggests, and the usual measures of how much is "
     "known about a disease did not tell us where they would work. Only the disease group did: immune diseases were "
     "clearly easier.")
body("Why does the DisGraph hybrid lose to its own RWR half? Half of its score is a learned mix of centralities, and "
     "centrality rewards hubs. Known disease genes such as APOE, PSEN1 or HLA-DRB1 are mostly not hubs, so learning \"what "
     "a disease gene's centrality looks like\" from some seeds does not find the others. Bonomi et al. anticipated this: "
     "topological methods \"may nonetheless capture general cellular hubs rather than disease-specific ones\"[[7]]. The "
     "mixing step adds to the problem, because RWR scores are very skewed and, after min–max scaling, the centrality "
     "half dominates. Degree bias is a long-standing issue in guilt-by-association methods[[11,29]]. This does not "
     "undermine DisGraph's aim of finding interpretable modules, but for choosing which genes to test next, the "
     "simpler diffusion method is better. We also note that our hybrid is simplified (seven of eleven centralities, a "
     "smaller genetic algorithm), although the same pattern appeared in phase 1 with the full version.")
body("The gap between cross-validation and the GWAS test is the main practical warning of this study. Hidden known genes "
     "are the same kind of gene as the training genes: well studied, often from one pathway or gene family. That is "
     "exactly the bias Kaushal and Singh describe[[3]]. The GWAS test is not perfect either. A GWAS variant is usually "
     "assigned to its nearest gene, which is often not the causal one[[30]], and many GWAS genes may sit far from the core "
     "disease biology[[31]]. Part of the low GWAS score is therefore noise in the test set, and 0.60 is best read as a "
     "lower bound. What matters for our conclusions is that the method ranking was the same in every test, including "
     "the time split, where nothing the methods saw was known at the cut-off date. That test is the most direct answer "
     "to the worry that benchmarks reward re-discovery: genes known before 2019 did point to genes found later, by about "
     "the same margin as in the main test.")
body("Menche et al. showed that a module becomes detectable only above a minimum number of known genes[[2]], so we "
     "expected data richness to predict success. It did not, partly because small seed sets that are one gene family "
     "make cross-validation look easy. The immune advantage is easier to explain: immune GWAS genes concentrate in a few "
     "well-mapped signalling systems (cytokines, JAK–STAT, antigen presentation), whose proteins are densely connected "
     "in STRING. This fits Agrawal et al.'s finding that methods struggle when a disease's genes are scattered across "
     "the network[[8]]. Brain and psychiatric diseases, whose GWAS genes are numerous and spread out, sit at the bottom, "
     "and a brain-specific network did not lift them: the generic network's extra proteins and links were worth more "
     "than tissue specificity. "
     "For the web application we turned these findings into a cautious rule: it warns when a disease has too few "
     "well-supported genes, reports the accuracy each method actually reaches on the user's data, and never claims "
     "that a ranking is reliable.")
body("The case studies show why enrichment is weak evidence for a ranking. DisGraph validates its modules by enrichment, "
     "and its authors already write that enrichment demonstrates \"biological coherence\" rather than independent "
     "validation[[7]]. We found coherent, highly significant clusters even for dyslexia, where the top 100 candidates "
     "contained no further GWAS genes. A network neighbourhood is always enriched for something, because STRING itself is "
     "partly built from pathway and co-expression knowledge. The patient-expression test of phase 1 points the same way: "
     "individual top candidates were no more often changed in AD neurons than random genes, but one module, mitochondrial "
     "energy production, was. Modules may be the right level at which network results meet independent data.")
H2("Limitations")
body("Fourteen diseases is a small sample, so a correlation that is \"not significant\" means no clear evidence, not no "
     "effect. ClinVar and GWAS evidence both come from human genetics research on the same diseases, so even Test 3 is "
     "not a perfect separation. The time split uses the date an association was added to the GWAS Catalog, which is "
     "close to, but not the same as, the publication date, and its seeds are GWAS genes rather than curated genes. Our "
     "tissue test filtered one network by expression; tissue-specific interaction networks built from co-expression "
     "might behave differently. Four diseases needed relaxed seeds, we used four of DisGraph's five sources, and "
     "cross-validation is noisy for small seed sets. Multiple sclerosis was dropped because of identifier problems. "
     "Finally, test genes were assigned to GWAS loci by proximity; locus-to-gene scores[[30]] would give cleaner test "
     "sets and are the most natural next step.")

H1("Conclusions")
body("Network-based gene prioritization works across very different diseases, but modestly. Random walk with restart "
     "was the best of six methods in four tests, including a time split in which genes known before 2019 predicted "
     "genes found later, and the more complex DisGraph hybrid did not improve on it. A high "
     "cross-validation score mostly reflects how similar the known genes are and should not be read as a promise of "
     "discovery; independent genetic data such as GWAS or ClinVar give a more honest estimate. How much is known about "
     "a disease did not predict success, and a brain-specific network did not help brain diseases, while immune "
     "diseases were consistently easier. Tools that rank candidate genes "
     "should report how well they do on the user's own disease, as our web application does, rather than rely on a "
     "single benchmark.")

H1("Data availability")
body("All data are public and are downloaded automatically by the code: Open Targets Platform (GraphQL API), DISEASES "
     "(JensenLab API), STRING v12 bulk files, NHGRI-EBI GWAS Catalog bulk download, NCBI ClinVar gene_condition_source_id, "
     "STRING enrichment API, Human Protein Atlas consensus RNA data and NCBI GEO GSE5281. All result tables are in the results/ folder of the repository.")
H1("Code availability")
body("All code, the two Jupyter notebooks and the web application are available at [GitHub repository URL].")
H1("Author contributions")
body(f"{M1} collected the data, built the seed and GWAS gene sets, reproduced DisGraph for Alzheimer's disease "
     f"including the patient-expression validation, and ran the ClinVar analysis. {M2} implemented the six "
     f"prioritization methods and the evaluation, ran the 14-disease benchmark, the time-split and brain-network tests and "
     f"performed the statistical analysis. "
     f"{M3} carried out the cluster and enrichment case studies, built the web application and prepared the "
     f"manuscript. All authors interpreted the results, revised the manuscript and approved the final version.")

# ================================================================== REFERENCES
H1("References")
REFS = [
    "Barabási, A. L., Gulbahce, N. & Loscalzo, J. Network medicine: a network-based approach to human disease. *Nat. Rev. Genet.* **12**, 56–68. https://doi.org/10.1038/nrg2918 (2011).",
    "Menche, J. et al. Uncovering disease-disease relationships through the incomplete interactome. *Science* **347**, 1257601. https://doi.org/10.1126/science.1257601 (2015).",
    "Kaushal, P. & Singh, S. Network-based disease gene prioritization based on protein–protein interaction networks. *Netw. Model. Anal. Health Inform. Bioinform.* **9**, 55. https://doi.org/10.1007/s13721-020-00260-9 (2020).",
    "Köhler, S., Bauer, S., Horn, D. & Robinson, P. N. Walking the interactome for prioritization of candidate disease genes. *Am. J. Hum. Genet.* **82**, 949–958. https://doi.org/10.1016/j.ajhg.2008.02.013 (2008).",
    "Cowen, L., Ideker, T., Raphael, B. J. & Sharan, R. Network propagation: a universal amplifier of genetic associations. *Nat. Rev. Genet.* **18**, 551–562. https://doi.org/10.1038/nrg.2017.38 (2017).",
    "Ghiassian, S. D., Menche, J. & Barabási, A. L. A DIseAse MOdule Detection (DIAMOnD) algorithm derived from a systematic analysis of connectivity patterns of disease proteins in the human interactome. *PLoS Comput. Biol.* **11**, e1004120. https://doi.org/10.1371/journal.pcbi.1004120 (2015).",
    "Bonomi, S., Bottelli, L., Oltra, E. & Alberio, T. Network-based gene prioritization using hybrid scoring for complex disease module discovery. *Sci. Rep.* https://doi.org/10.1038/s41598-026-71419-z (2026).",
    "Agrawal, M., Zitnik, M. & Leskovec, J. Large-scale analysis of disease pathways in the human interactome. *Pac. Symp. Biocomput.* **23**, 111–122 (2018).",
    "Picart-Armada, S. et al. Benchmarking network propagation methods for disease gene identification. *PLoS Comput. Biol.* **15**, e1007276. https://doi.org/10.1371/journal.pcbi.1007276 (2019).",
    "Kircali Ata, S. et al. Recent advances in network-based methods for disease gene prediction. *Brief. Bioinform.* **22**, bbaa303. https://doi.org/10.1093/bib/bbaa303 (2021).",
    "Gillis, J. & Pavlidis, P. The impact of multifunctional genes on \"guilt by association\" analysis. *PLoS One* **6**, e17258. https://doi.org/10.1371/journal.pone.0017258 (2011).",
    "Grissa, D., Junge, A., Oprea, T. I. & Jensen, L. J. DISEASES 2.0: a weekly updated database of disease–gene associations from text mining and data integration. *Database* **2022**, baac019. https://doi.org/10.1093/database/baac019 (2022).",
    "Ochoa, D. et al. The next-generation Open Targets Platform: reimagined, redesigned, rebuilt. *Nucleic Acids Res.* **51**, D1353–D1359. https://doi.org/10.1093/nar/gkac1046 (2023).",
    "Pearl, J. *Probabilistic Reasoning in Intelligent Systems: Networks of Plausible Inference* (Morgan Kaufmann, 1988).",
    "Szklarczyk, D. et al. The STRING database in 2023: protein–protein association networks and functional enrichment analyses for any sequenced genome of interest. *Nucleic Acids Res.* **51**, D638–D646. https://doi.org/10.1093/nar/gkac1000 (2023).",
    "Perozzi, B., Al-Rfou, R. & Skiena, S. DeepWalk: online learning of social representations. In *Proc. 20th ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining* 701–710. https://doi.org/10.1145/2623330.2623732 (2014).",
    "Grover, A. & Leskovec, J. node2vec: scalable feature learning for networks. In *Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining* 855–864. https://doi.org/10.1145/2939672.2939754 (2016).",
    "Pedregosa, F. et al. Scikit-learn: machine learning in Python. *J. Mach. Learn. Res.* **12**, 2825–2830 (2011).",
    "Sollis, E. et al. The NHGRI-EBI GWAS Catalog: knowledgebase and deposition resource. *Nucleic Acids Res.* **51**, D977–D985. https://doi.org/10.1093/nar/gkac1010 (2023).",
    "Landrum, M. J. et al. ClinVar: improving access to variant interpretations and supporting evidence. *Nucleic Acids Res.* **46**, D1062–D1067. https://doi.org/10.1093/nar/gkx1153 (2018).",
    "Demšar, J. Statistical comparisons of classifiers over multiple data sets. *J. Mach. Learn. Res.* **7**, 1–30 (2006).",
    "Traag, V. A., Waltman, L. & van Eck, N. J. From Louvain to Leiden: guaranteeing well-connected communities. *Sci. Rep.* **9**, 5233. https://doi.org/10.1038/s41598-019-41695-z (2019).",
    "Benjamini, Y. & Hochberg, Y. Controlling the false discovery rate: a practical and powerful approach to multiple testing. *J. R. Stat. Soc. B* **57**, 289–300. https://doi.org/10.1111/j.2517-6161.1995.tb02031.x (1995).",
    "Vanunu, O., Magger, O., Ruppin, E., Shlomi, T. & Sharan, R. Associating genes and protein complexes with disease via network propagation. *PLoS Comput. Biol.* **6**, e1000641. https://doi.org/10.1371/journal.pcbi.1000641 (2010).",
    "Edgar, R., Domrachev, M. & Lash, A. E. Gene Expression Omnibus: NCBI gene expression and hybridization array data repository. *Nucleic Acids Res.* **30**, 207–210. https://doi.org/10.1093/nar/30.1.207 (2002).",
    "Liang, W. S. et al. Alzheimer's disease is associated with reduced expression of energy metabolism genes in posterior cingulate neurons. *Proc. Natl Acad. Sci. USA* **105**, 4441–4446. https://doi.org/10.1073/pnas.0709259105 (2008).",
    "Hagberg, A. A., Schult, D. A. & Swart, P. J. Exploring network structure, dynamics, and function using NetworkX. In *Proc. 7th Python in Science Conference (SciPy 2008)* 11–15 (2008).",
    "Doust, C. et al. Discovery of 42 genome-wide significant loci associated with dyslexia. *Nat. Genet.* **54**, 1621–1629. https://doi.org/10.1038/s41588-022-01192-y (2022).",
    "Erten, S., Bebek, G., Ewing, R. M. & Koyutürk, M. DADA: degree-aware algorithms for network-based disease gene prioritization. *BioData Min.* **4**, 19. https://doi.org/10.1186/1756-0381-4-19 (2011).",
    "Mountjoy, E. et al. An open approach to systematically prioritize causal variants and genes at all published human GWAS trait-associated loci. *Nat. Genet.* **53**, 1527–1533. https://doi.org/10.1038/s41588-021-00945-5 (2021).",
    "Boyle, E. A., Li, Y. I. & Pritchard, J. K. An expanded view of complex traits: from polygenic to omnigenic. *Cell* **169**, 1177–1186. https://doi.org/10.1016/j.cell.2017.05.038 (2017).",
    "Uhlén, M. et al. Tissue-based map of the human proteome. *Science* **347**, 1260419. https://doi.org/10.1126/science.1260419 (2015).",
]
missing = set(range(1, len(REFS) + 1)) - set(ORDER)
assert not missing, f"references never cited: {sorted(missing)}"
assert max(ORDER) <= len(REFS), "citation key beyond reference list"
for i, ref in enumerate([REFS[k - 1] for k in sorted(ORDER, key=ORDER.get)], 1):
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.7)
    p.paragraph_format.first_line_indent = Cm(-0.7); p.paragraph_format.space_after = Pt(2)
    add_runs(p, f"{i}.\t" + ref, size=9)

# page numbers in footer
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run()
    if tag:
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag); r._r.append(fc)
    else:
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)

cp = doc.core_properties
cp.title = TITLE
cp.author = "; ".join(AUTHORS)
cp.last_modified_by = AUTHORS[0]
cp.subject = "Bioinformatics course project, 2026"
cp.keywords = "disease gene prioritization; protein interaction network; random walk with restart; GWAS; ClinVar"
cp.comments = ""
doc.save(OUT)

# ---- sanity: every reference cited, citations in order of first appearance
full = "\n".join(p.text for p in doc.paragraphs)
print("saved", OUT, "refs", len(REFS))
