"""Build the final presentation (presentations/Final_Presentation.pptx) from the project figures.
Run from the project folder:  python presentations/build_slides.py
Same dark style as the phase-1 deck. Speaker notes are included on every slide."""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG, BFIG = ROOT / "figures", ROOT / "figures" / "benchmark"
OUT = ROOT / "presentations" / "Final_Presentation.pptx"

BG, CARD, CARD2 = "0A1120", "141F33", "1B2942"
TEAL, PURPLE, ORANGE, RED, BLUE = "2DD4BF", "8B7CF6", "F59E0B", "EF6461", "3B82F6"
WHITE, MUTED, FAINT = "F1F5F9", "94A3B8", "4B5B75"
FONT = "Calibri"
HAGAR, MENNA, SHAHD = "Hagar Khaled", "MennatAllah Hussien", "Shahd Rafaat"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def rgb(h):
    return RGBColor.from_string(h)


def rect(sl, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.06
    return s


def text(sl, x, y, w, h, runs, size=14, color=WHITE, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=1.1):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {size,color,bold}) tuples."""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02); tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing
        parts = para if isinstance(para, list) else [(para, {})]
        for t, st in parts:
            r = p.add_run(); r.text = t
            f = r.font; f.name = FONT; f.size = Pt(st.get("size", size)); f.bold = st.get("bold", bold)
            f.color.rgb = rgb(st.get("color", color)); f.italic = st.get("italic", False)
            if st.get("sup"):
                r.font._element.set("baseline", "30000")
        if isinstance(para, list) and para and para[0][1].get("space"):
            p.space_before = Pt(para[0][1]["space"])
    return tb


def slide(eyebrow, title, presenter, notes=""):
    sl = prs.slides.add_slide(BLANK)
    sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(BG)
    text(sl, 0.55, 0.38, 9, 0.3, eyebrow.upper(), size=10.5, color=TEAL, bold=True)
    text(sl, 0.55, 0.62, 12.2, 0.75, title, size=28, bold=True)
    rect(sl, 0.57, 1.38, 1.0, 0.045, TEAL)
    ln = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(1.6), Inches(1.405), Inches(12.78), Inches(1.405))
    ln.line.color.rgb = rgb(CARD2); ln.line.width = Pt(0.75)
    n = len(prs.slides)
    text(sl, 0.55, 7.05, 8, 0.25, f"When does network gene prioritization work?  ·  presented by {presenter}",
         size=9, color=FAINT)
    text(sl, 12.2, 7.05, 0.6, 0.25, f"{n:02d}", size=9, color=FAINT, bold=True, align=PP_ALIGN.RIGHT)
    if notes:
        sl.notes_slide.notes_text_frame.text = notes
    return sl


def card(sl, x, y, w, h, label, body, accent=TEAL, body_size=13, label_color=None, title=None, title_size=15):
    rect(sl, x, y, w, h, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, y + 0.12, 0.05, h - 0.24, accent)
    yy = y + 0.14
    if label:
        text(sl, x + 0.22, yy, w - 0.35, 0.25, label.upper(), size=9.5, color=label_color or accent, bold=True)
        yy += 0.3
    if title:
        text(sl, x + 0.22, yy, w - 0.35, 0.4, title, size=title_size, bold=True)
        yy += 0.42 if title_size <= 16 else 0.55
    text(sl, x + 0.22, yy, w - 0.35, h - (yy - y) - 0.1, body, size=body_size, color="CBD5E1", spacing=1.15)


def stat(sl, x, y, w, h, value, label, accent=TEAL, vsize=30):
    rect(sl, x, y, w, h, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, y + 0.12, 0.05, h - 0.24, accent)
    text(sl, x + 0.22, y + 0.12, w - 0.3, 0.6, value, size=vsize, bold=True, color=WHITE)
    text(sl, x + 0.22, y + h - 0.55, w - 0.3, 0.5, label, size=11, color=MUTED, anchor=MSO_ANCHOR.BOTTOM)


def picture(sl, path, x, y, w, h, pad=0.12):
    rect(sl, x, y, w, h, "FFFFFF", shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    iw, ih = Image.open(path).size
    bw, bh = w - 2 * pad, h - 2 * pad
    s = min(bw / iw, bh / ih)
    pw, ph = iw * s, ih * s
    sl.shapes.add_picture(str(path), Inches(x + pad + (bw - pw) / 2), Inches(y + pad + (bh - ph) / 2),
                          Inches(pw), Inches(ph))


def takeaway(sl, msg, accent=TEAL, y=6.42):
    rect(sl, 0.55, y, 12.23, 0.5, CARD2, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, 0.55, y + 0.08, 0.05, 0.34, accent)
    text(sl, 0.8, y + 0.04, 11.9, 0.42, [[("Take-away  ", {"bold": True, "color": accent}), (msg, {})]],
         size=14, anchor=MSO_ANCHOR.MIDDLE)


def arrow_right(sl, x, y):
    a = sl.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(0.22), Inches(0.22))
    a.fill.solid(); a.fill.fore_color.rgb = rgb(FAINT); a.line.fill.background()


# ============================================================ 1 title
sl = prs.slides.add_slide(BLANK)
sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(BG)
c = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.6), Inches(-1.2), Inches(5.6), Inches(5.6))
c.fill.solid(); c.fill.fore_color.rgb = rgb("161A3A"); c.line.fill.background()
c = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.0), Inches(3.4), Inches(4.4), Inches(4.4))
c.fill.solid(); c.fill.fore_color.rgb = rgb("0E2A2E"); c.line.fill.background()
nodes = [(9.6, 1.4), (10.9, 0.9), (12.1, 1.6), (10.4, 2.4), (11.6, 2.9), (12.5, 2.3), (10.0, 3.4), (11.0, 3.9),
         (12.2, 3.7), (11.4, 4.8), (12.6, 4.5)]
edges = [(0, 1), (1, 2), (0, 3), (1, 3), (3, 4), (2, 5), (4, 5), (3, 6), (4, 7), (6, 7), (7, 8), (5, 8), (7, 9),
         (8, 10), (9, 10), (4, 8)]
for a, b in edges:
    l = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(nodes[a][0]), Inches(nodes[a][1]),
                                Inches(nodes[b][0]), Inches(nodes[b][1]))
    l.line.color.rgb = rgb("2F6F6A"); l.line.width = Pt(1.25)
for i, (x, y) in enumerate(nodes):
    r = 0.13 if i in (0, 3, 6, 9) else 0.09
    o = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - r), Inches(y - r), Inches(2 * r), Inches(2 * r))
    o.fill.solid(); o.fill.fore_color.rgb = rgb(PURPLE if i in (0, 3, 6, 9) else TEAL); o.line.fill.background()
rect(sl, 0.75, 1.45, 0.05, 0.3, TEAL)
text(sl, 0.95, 1.47, 8, 0.3, "BIOINFORMATICS  ·  NETWORK MEDICINE  ·  2026", size=11, color=TEAL, bold=True)
text(sl, 0.75, 2.0, 8.2, 1.9, [[("When Does Network-Based Disease", {})], [("Gene Prioritization Work?", {"color": TEAL})]],
     size=38, bold=True, spacing=1.0)
rect(sl, 0.77, 4.05, 1.6, 0.045, PURPLE)
text(sl, 0.75, 4.25, 8, 0.8, ["A 14-disease benchmark of six network methods,",
                              [("with independent GWAS and ClinVar tests, and a web app for any disease", {"color": MUTED})]],
     size=16)
rect(sl, 0.77, 5.45, 5.5, 0.015, CARD2)
text(sl, 0.75, 5.6, 6, 1.0, ["Hagar Khaled — 241000349", "MennatAllah Hussien — 241002100", "Shahd Rafaat — 241001713"],
     size=13, color="CBD5E1")
sl.notes_slide.notes_text_frame.text = ("Hagar opens: introduce the team and the question in one sentence: network "
                                        "methods rank candidate disease genes; we tested for which diseases they actually work.")

# ============================================================ 2 problem
sl = slide("Problem and importance", "Finding Disease Genes Is Slow and Expensive", HAGAR,
           "Complex diseases involve many genes. Labs can only test a few candidates, so they need a good shortlist. "
           "Network methods make that shortlist. The danger: a ranking that only re-finds known genes wastes lab time.")
items = [("01", "Complex diseases are network diseases",
          "Hundreds of genes each add a little risk; their proteins work together and sit close in the protein "
          "interaction network (a disease module).", TEAL),
         ("02", "Lab work needs a shortlist",
          "Testing one candidate gene takes months, so researchers rank all ~20,000 genes and test only the top.", BLUE),
         ("03", "Network methods make the ranking",
          "Start from genes already known for the disease (seeds) and score every protein by how close it is to them.",
          PURPLE)]
for i, (num, t, b, a) in enumerate(items):
    y = 1.75 + i * 1.5
    rect(sl, 0.55, y, 7.6, 1.32, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, 0.55, y + 0.12, 0.05, 1.08, a)
    text(sl, 0.8, y + 0.15, 0.5, 0.3, num, size=13, color=a, bold=True)
    text(sl, 1.25, y + 0.13, 6.7, 0.35, t, size=16, bold=True)
    text(sl, 1.25, y + 0.53, 6.7, 0.75, b, size=13, color="CBD5E1")
card(sl, 8.45, 1.75, 4.33, 2.2, "Why it matters",
     "If a ranking is only good at re-finding what is already known, the expensive lab work that follows is wasted.",
     accent=ORANGE, body_size=14)
card(sl, 8.45, 4.15, 4.33, 2.1, "What a tool should do",
     "Say how much its answer can be trusted for this particular disease, not only report one good average score.",
     accent=TEAL, body_size=14)

# ============================================================ 3 supporting paper
sl = slide("Supporting paper", "DisGraph: Gene Prioritization From a Disease Name Only", HAGAR,
           "Bonomi et al., Scientific Reports 2026. Four stages. We reproduced it for Alzheimer's in phase 1. "
           "Point out that it was tested on only three diseases.")
steps = [("01", "Ground truth", "5 disease–gene databases fused with noisy-OR; stable genes score ≥ 0.7 under 5 weightings", TEAL),
         ("02", "Network", "STRING interactions (score ≥ 0.9) among ~2,000 disease proteins", BLUE),
         ("03", "Hybrid ranking", "genetic-algorithm-weighted centrality + random walk with restart, 50/50", PURPLE),
         ("04", "Modules", "elbow cut → Leiden / MCL clusters → pathway enrichment", ORANGE)]
for i, (n_, t, b, a) in enumerate(steps):
    x = 0.55 + i * 3.1
    rect(sl, x, 1.75, 2.8, 2.55, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, 1.75, 2.8, 0.06, a)
    text(sl, x + 0.2, 1.95, 1, 0.3, n_, size=12, color=a, bold=True)
    text(sl, x + 0.2, 2.3, 2.45, 0.4, t, size=17, bold=True)
    text(sl, x + 0.2, 2.8, 2.45, 1.45, b, size=13, color="CBD5E1")
    if i < 3:
        arrow_right(sl, x + 2.84, 2.9)
stat(sl, 0.55, 4.55, 3.9, 1.6, "3 diseases", "Alzheimer's, Parkinson's, rheumatoid arthritis", TEAL, vsize=28)
stat(sl, 4.7, 4.55, 3.9, 1.6, "17 – 20", "stable genes per disease", PURPLE, vsize=28)
stat(sl, 8.85, 4.55, 3.93, 1.6, "Enrichment", "used as validation of the modules", ORANGE, vsize=28)
text(sl, 0.55, 6.35, 12, 0.4, "Bonomi S, Bottelli L, Oltra E, Alberio T. Sci Rep (2026). doi:10.1038/s41598-026-71419-z",
     size=11, color=MUTED)

# ============================================================ 4 gap + question
sl = slide("Research gap", "Three Diseases Cannot Show When a Method Works", HAGAR,
           "These four gaps come from the paper itself and from the review by Kaushal and Singh. The TA's comment "
           "(three diseases say nothing about others) became our research question.")
gaps = [("Only 3 diseases", "no evidence for the many diseases where far less is known", RED),
        ("Methods could not be told apart", "mean reciprocal rank 0.00465 vs 0.00466 for every method", ORANGE),
        ("Validation not independent", "enrichment and disease databases come from the same literature (the authors' own words)", PURPLE),
        ("Bias to well-studied genes", "Kaushal & Singh 2020: methods are biased towards well-studied genes", BLUE)]
for i, (t, b, a) in enumerate(gaps):
    y = 1.75 + i * 1.12
    rect(sl, 0.55, y, 6.9, 0.98, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, 0.55, y + 0.12, 0.05, 0.74, a)
    text(sl, 0.8, y + 0.1, 6.5, 0.35, t, size=15, bold=True)
    text(sl, 0.8, y + 0.47, 6.5, 0.5, b, size=12.5, color="CBD5E1")
rect(sl, 7.75, 1.75, 5.03, 4.34, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
rect(sl, 7.75, 1.87, 0.05, 4.1, TEAL)
text(sl, 8.0, 1.95, 4.6, 0.3, "OUR RESEARCH QUESTION", size=10, color=TEAL, bold=True)
text(sl, 8.0, 2.4, 4.6, 2.4, "For which diseases can protein-network methods find new disease genes, and what "
     "property of a disease predicts success?", size=21, bold=True, spacing=1.15)
text(sl, 8.0, 4.75, 4.6, 1.3, "14 diseases · 6 methods · tests a method cannot cheat on", size=14, color=MUTED)

# ============================================================ 5 data
sl = slide("Data", "Six Public Data Sources, All Downloaded by the Code", HAGAR,
           "Every dataset is downloaded automatically; nothing typed by hand. Mention the problems on the right: "
           "this is what the course guide asks for.")
srcs = [("Open Targets", "disease IDs and gene scores (API)"), ("DISEASES", "curated, GWAS and text-mining links"),
        ("STRING v12", "15,882 proteins · 236,712 interactions"), ("GWAS Catalog", "independent test genes, p ≤ 5×10⁻⁸"),
        ("NCBI ClinVar", "rare-variant genes, independent seeds"), ("GEO GSE5281", "brain expression, 87 AD / 74 controls")]
for i, (t, b) in enumerate(srcs):
    x = 0.55 + (i % 2) * 3.55; y = 1.75 + (i // 2) * 1.5
    rect(sl, x, y, 3.35, 1.32, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, y, 3.35, 0.06, [TEAL, BLUE, PURPLE, ORANGE, RED, TEAL][i])
    text(sl, x + 0.2, y + 0.22, 3, 0.35, t, size=16, bold=True)
    text(sl, x + 0.2, y + 0.65, 3, 0.6, b, size=12.5, color="CBD5E1")
card(sl, 7.75, 1.75, 5.03, 4.32, "Problems we met and what we did",
     ["• \"multiple sclerosis\" matched a sub-type → dropped",
      "• \"autism\" ID gave 1 stable gene, \"autism spectrum disorder\" 41 → IDs fixed in a config file",
      "• empty sources crashed the code (no GWAS channel for ALS, Parkinson's) → fixed",
      "• GWAS labels that are not proteins (antisense RNAs, pseudogenes) → removed",
      "• GeneCards needs a paid key → 4 sources instead of 5",
      "• GEO: broken characters, one brain region spelled 3 ways → cleaned"],
     accent=ORANGE, body_size=12.5)

# ============================================================ 6 phase 1 LOO
sl = slide("Phase 1 · Alzheimer's reproduction", "We Reproduced DisGraph, but Its Hybrid Was No Better Than Random", HAGAR,
           "Network matches the paper closely. Leave-one-out: hide one known gene, see where it lands. Only diffusion "
           "(PRINCE, RWR) beats random. The hybrid, the paper's main method, does not.")
picture(sl, FIG / "06_leave_one_out.png", 0.55, 1.7, 7.9, 4.55)
stat(sl, 8.75, 1.7, 1.95, 1.35, "1,831", "proteins (paper 1,925)", TEAL, vsize=26)
stat(sl, 10.83, 1.7, 1.95, 1.35, "34", "stable AD seed genes", PURPLE, vsize=26)
card(sl, 8.75, 3.2, 4.03, 3.05, "Median rank of the hidden gene",
     [[("PRINCE  ", {"bold": True, "color": WHITE}), ("155", {})], [("RWR  ", {"bold": True, "color": WHITE}), ("178", {})],
      [("Random  ", {"bold": True, "color": WHITE}), ("557", {})], [("Hybrid  ", {"bold": True, "color": WHITE}), ("735", {})],
      [("GA  ", {"bold": True, "color": WHITE}), ("783", {})], "(lower = better, out of 1,777)"],
     accent=ORANGE, body_size=14)
takeaway(sl, "Known AD genes are not hubs, so learning \"what central proteins look like\" does not find them.")

# ============================================================ 7 phase 1 patients
sl = slide("Phase 1 · independent check", "Single Genes Do Not Match Patient Data, but One Module Does", HAGAR,
           "GSE5281 was never used to build anything, so it is a fair test. Top candidates are not more often changed "
           "than random genes, but the mitochondrial module is strongly changed, which is what Bonomi et al. predicted.")
picture(sl, FIG / "12_module_dysregulation.png", 0.55, 1.7, 7.4, 4.55)
stat(sl, 8.25, 1.7, 2.2, 1.35, "1,020", "genes changed in AD neurons", TEAL, vsize=26)
stat(sl, 10.58, 1.7, 2.2, 1.35, "≈ 0.5", "AUROC of every ranking vs these genes", RED, vsize=26)
card(sl, 8.25, 3.2, 4.53, 3.05, "Module test",
     "The mitochondrial energy module is far more disturbed than random gene sets (p = 0.003); the other three "
     "modules are not. This supports the paper's untested prediction that one module is preferentially dysregulated.",
     accent=PURPLE, body_size=13.5)
takeaway(sl, "The hybrid failed on Alzheimer's. Is that true for other diseases?  →  Phase 2: 14 diseases.")

# ============================================================ 8 workflow
sl = slide("Method and workflow", "Our Pipeline: Reproduce, Then Benchmark on 14 Diseases", MENNA,
           "Walk through the diagram left to right. Phase 1 = reproduction. Phase 2 = 14 diseases, 6 methods, 3 tests, "
           "then statistics, case studies and the web app.")
picture(sl, BFIG / "F0_workflow.png", 0.55, 1.65, 12.23, 5.25, pad=0.08)

# ============================================================ 9 methods
sl = slide("Methods compared", "Six Methods, Same Input: Known Genes + the Network", MENNA,
           "Local methods look at direct neighbours, global methods use the whole network (Kaushal & Singh's grouping). "
           "We included the paper's hybrid and a machine-learning method, as the TA asked.")
meths = [("Degree", "topology only", "proteins with many partners score high; ignores the known genes", ORANGE),
         ("Direct neighbours", "local", "counts how many known genes a protein touches", TEAL),
         ("RWR", "global diffusion", "a walker leaves the known genes and jumps back 70% of the time (Köhler 2008)", BLUE),
         ("DIAMOnD", "module growth", "adds the protein with the most surprising number of links (Ghiassian 2015)", RED),
         ("Hybrid (DisGraph)", "topology + diffusion", "genetic algorithm weights 7 centralities, mixed 50/50 with RWR", PURPLE),
         ("Embedding + LR", "machine learning", "DeepWalk 64-number protein profile + logistic regression", TEAL)]
for i, (t, k, b, a) in enumerate(meths):
    x = 0.55 + (i % 3) * 4.13; y = 1.75 + (i // 3) * 2.15
    rect(sl, x, y, 3.93, 1.95, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, y, 3.93, 0.06, a)
    text(sl, x + 0.22, y + 0.22, 3.5, 0.3, k.upper(), size=10, color=a, bold=True)
    text(sl, x + 0.22, y + 0.52, 3.5, 0.4, t, size=18, bold=True)
    text(sl, x + 0.22, y + 1.0, 3.5, 0.9, b, size=13, color="CBD5E1")
takeaway(sl, "Plus a random baseline: anything useful must beat it.", accent=MUTED, y=6.15)

# ============================================================ 10 evaluation
sl = slide("Evaluation", "Three Tests That a Method Cannot Cheat On", MENNA,
           "No data leakage: a method never sees the genes it is scored on. Test 1 is the usual test; Tests 2 and 3 use "
           "genetic data the methods never saw.")
tests = [("Test 1", "Cross-validation", "hide 1/5 of the known genes, rank, check where they land. Standard, but the "
          "hidden genes are the same kind as the training genes.", BLUE),
         ("Test 2", "Independent GWAS genes", "give all known genes; test on GWAS Catalog genes that are not known genes. "
          "GWAS finds genes from DNA of thousands of people, not from papers.", ORANGE),
         ("Test 3", "GWAS genes, ClinVar seeds", "seeds only from NCBI ClinVar (rare variants, clinical testing), so seeds "
          "and test genes come from different kinds of study.", PURPLE)]
for i, (k, t, b, a) in enumerate(tests):
    x = 0.55 + i * 4.13
    rect(sl, x, 1.75, 3.93, 2.95, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, 1.75, 3.93, 0.06, a)
    text(sl, x + 0.22, 1.95, 3.5, 0.3, k.upper(), size=10, color=a, bold=True)
    text(sl, x + 0.22, 2.25, 3.5, 0.45, t, size=18, bold=True)
    text(sl, x + 0.22, 2.8, 3.5, 1.85, b, size=13, color="CBD5E1")
card(sl, 0.55, 4.9, 6.0, 1.4, "Scores",
     "AUROC (0.5 = random, 1 = perfect) · Recall@100 · AUPRC ratio", accent=TEAL, body_size=13.5)
card(sl, 6.78, 4.9, 6.0, 1.4, "Statistics",
     "Friedman + Wilcoxon (do methods differ?) · Spearman (does richness help?) · Mann–Whitney (groups)",
     accent=TEAL, body_size=13.5)

# ============================================================ 11 result RWR best
sl = slide("Result 1", "RWR Is the Best Method; the DisGraph Hybrid Is Not", MENNA,
           "RWR ranks first in both tests. The hybrid is fifth. Its centrality half pushes general hubs like TP53, "
           "EGFR and AKT1 to the top. The phase-1 Alzheimer's result holds across all 14 diseases.")
picture(sl, BFIG / "F2_method_ranking.png", 0.55, 1.7, 7.6, 4.55)
stat(sl, 8.45, 1.7, 2.1, 1.35, "0.925", "RWR, cross-validation AUROC", TEAL, vsize=26)
stat(sl, 10.68, 1.7, 2.1, 1.35, "12 / 14", "diseases where RWR is best (GWAS)", BLUE, vsize=26)
card(sl, 8.45, 3.2, 4.33, 3.05, "Hybrid (DisGraph)",
     ["Cross-validation AUROC 0.827 (5th of 6)", "GWAS AUROC 0.542",
      "Recall@100 only 0.11 vs 0.52 for RWR", "", "Friedman p = 4 × 10⁻¹³; RWR better than every method, Wilcoxon p ≤ 0.002"],
     accent=PURPLE, body_size=13.5)
takeaway(sl, "Simple diffusion beats the more complex hybrid: centrality rewards hubs, not disease genes.")

# ============================================================ 12 result CV overstates
sl = slide("Result 2", "The Usual Test Overstates Discovery", MENNA,
           "Blue = hidden known genes, orange = independent GWAS genes. Every disease drops. Schizophrenia looks "
           "excellent in cross-validation only because its seeds are one family of receptors.")
picture(sl, BFIG / "F3_cv_vs_gwas.png", 0.55, 1.7, 8.0, 4.55)
stat(sl, 8.85, 1.7, 3.93, 1.35, "0.79–0.99  →  0.55–0.70", "RWR AUROC: hidden known genes → GWAS genes", ORANGE, vsize=24)
card(sl, 8.85, 3.2, 3.93, 3.05, "Why",
     "Hidden known genes are the same kind as the training genes. Schizophrenia: 3 stable genes, yet cross-validation "
     "AUROC 0.976, because its seeds are dopamine and serotonin receptors (DRD2, DRD3, DRD4 …).",
     accent=RED, body_size=13)
takeaway(sl, "Still above random in every disease, but a high cross-validation score is not a promise of discovery.")

# ============================================================ 13 result disease properties
sl = slide("Result 3", "How Much We Know Does Not Predict Success; Disease Type Does", MENNA,
           "None of five data-richness measures correlated with performance (all p > 0.1). The five immune diseases "
           "are the five best on GWAS genes. The stricter 0.9 network makes every method worse.")
picture(sl, BFIG / "F8_gwas_by_category.png", 0.55, 1.7, 7.6, 4.55)
stat(sl, 8.45, 1.7, 2.1, 1.35, "p > 0.1", "every data-richness measure (n = 14)", MUTED, vsize=26)
stat(sl, 10.68, 1.7, 2.1, 1.35, "0.66 vs 0.58", "immune vs other (p = 0.001)", TEAL, vsize=24)
card(sl, 8.45, 3.2, 4.33, 3.05, "Why immune diseases",
     "Their GWAS genes sit in a few well-mapped, densely connected pathways (cytokines, JAK-STAT, antigen "
     "presentation). Also: Bonomi's stricter 0.9 network lowers AUROC for every method (RWR −0.055).",
     accent=ORANGE, body_size=13)
takeaway(sl, "We cannot judge a disease by its number of known genes; small gene-family seed sets fool cross-validation.")

# ============================================================ 14 ClinVar
sl = slide("Result 4 · independent check", "ClinVar Seeds Give the Same Picture", MENNA,
           "Worry: our seeds and the GWAS test genes partly share GWAS evidence. Fix: seeds from ClinVar only. The "
           "numbers barely move, so the conclusions are not an artefact.")
picture(sl, BFIG / "F9_clinvar_vs_main.png", 0.55, 1.7, 7.9, 4.55)
stat(sl, 8.75, 1.7, 4.03, 1.35, "0.592  vs  0.593", "RWR on GWAS genes: ClinVar seeds vs main seeds", BLUE, vsize=26)
card(sl, 8.75, 3.2, 4.03, 3.05, "Same conclusions",
     ["RWR best in 9 of 11 diseases (Friedman p = 1 × 10⁻⁹)", "Immune diseases still easiest (p = 0.012)",
      "ClinVar seeds look like clinical panels: breast cancer → BRCA1, BRCA2, ATM, PALB2"],
     accent=PURPLE, body_size=13.5)
takeaway(sl, "Our results do not depend on where the known genes came from.")

# ============================================================ 14b time split
sl = slide("Result 5 · time-split test", "Genes Known Before 2019 Predict Genes Found Later", MENNA,
           "The strongest test of real discovery: seeds are GWAS genes added before 2019, test genes are those added "
           "from 2019. Nothing the methods saw was known at the cut-off. Same ranking, same size of effect, immune "
           "diseases again easiest.")
picture(sl, BFIG / "F11_timesplit.png", 0.55, 1.7, 7.9, 4.55)
stat(sl, 8.75, 1.7, 1.95, 1.35, "0.592", "RWR mean AUROC (12 diseases)", BLUE, vsize=26)
stat(sl, 10.83, 1.7, 1.95, 1.35, "9 / 12", "diseases where RWR is best", TEAL, vsize=26)
card(sl, 8.75, 3.2, 4.03, 3.05, "Same picture as before",
     ["Method order unchanged (Friedman p = 3 × 10⁻¹⁰)", "Immune diseases easiest again: 0.635 vs 0.562 (p = 0.003)",
      "Breast cancer and dyslexia: no GWAS genes before 2019, so not tested"],
     accent=ORANGE, body_size=13.5)
takeaway(sl, "Genes known by 2018 already point, through the network, to genes that GWAS found later.")

# ============================================================ 14c brain network
sl = slide("Result 6 · tissue-specific network", "A Brain-Only Network Does Not Help Brain Diseases", MENNA,
           "We kept only proteins expressed in the brain (Human Protein Atlas). If tissue mattered, brain diseases "
           "should improve. They lose about as much as the control diseases: the bigger generic network is better.")
picture(sl, BFIG / "F12_brain_network.png", 0.55, 1.7, 8.3, 4.55)
stat(sl, 9.1, 1.7, 3.68, 1.35, "−0.020  vs  −0.021", "change in RWR GWAS AUROC: brain vs other diseases", ORANGE, vsize=24)
card(sl, 9.1, 3.2, 3.68, 3.05, "What we did",
     ["STRING ≥ 0.7, only proteins expressed in ≥ 1 brain region (nTPM ≥ 1)", "12,590 proteins (−3,292)",
      "All 14 diseases; non-brain diseases = control", "Mann–Whitney p = 0.95"],
     accent=PURPLE, body_size=13)
takeaway(sl, "Removing proteins costs more than tissue specificity gains, as with Bonomi's stricter 0.9 network.")

# ============================================================ 15 case studies
sl = slide("Case studies", "Clusters Are Always Enriched, Even When the Ranking Is Weak", SHAHD,
           "Course requirement: compare network clusters with enrichment. Seeds + top 100 RWR candidates, Leiden "
           "clusters, STRING enrichment. Dyslexia shows the warning: nice clusters, but no GWAS genes in the top 100.")
picture(sl, BFIG / "F7_case_dyslexia.png", 0.55, 1.7, 7.9, 4.55)
cs = [("Alzheimer's", "amyloid cluster (FDR 10⁻¹⁶); finds PICALM, BACE1; 22 / 100 GWAS genes", TEAL),
      ("Breast cancer", "cancer pathways + DNA repair (FDR 10⁻¹⁰⁹); 2 / 100 GWAS genes", BLUE),
      ("Dyslexia", "KIAA0319 #1, ROBO1 #4 (not seeds!), but 0 / 100 GWAS genes", ORANGE)]
for i, (t, b, a) in enumerate(cs):
    y = 1.7 + i * 1.53
    rect(sl, 8.75, y, 4.03, 1.4, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, 8.75, y + 0.12, 0.05, 1.16, a)
    text(sl, 8.97, y + 0.12, 3.7, 0.35, t, size=15, bold=True)
    text(sl, 8.97, y + 0.5, 3.7, 0.85, b, size=12.5, color="CBD5E1")
takeaway(sl, "A nice enrichment result is not proof that a ranking is reliable.")

# ============================================================ 16 web app
sl = slide("Web app · live demo", "Which Algorithm Is Best for Your Dataset?", SHAHD,
           "Run the live demo here: python web/run.py, then open http://localhost:8000. Use Parkinson disease. Close other programs first (needs "
           "about 1.5 GB of memory). Point at the accuracy table and the 'algorithms agreeing' column.")
flow = [("Input", "a disease name, or your own gene list (.txt / .csv)", TEAL),
        ("Test", "runs all 7 algorithms and measures each on your data (cross-validation + GWAS)", BLUE),
        ("Choose", "uses the most accurate algorithm for this dataset", PURPLE),
        ("Show", "top candidates, agreement between algorithms, network picture, clusters, downloads", ORANGE)]
for i, (t, b, a) in enumerate(flow):
    x = 0.55 + i * 3.1
    rect(sl, x, 1.75, 2.8, 2.3, CARD, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(sl, x, 1.75, 2.8, 0.06, a)
    text(sl, x + 0.2, 1.95, 2.45, 0.3, f"0{i + 1}", size=12, color=a, bold=True)
    text(sl, x + 0.2, 2.28, 2.45, 0.4, t, size=18, bold=True)
    text(sl, x + 0.2, 2.78, 2.45, 1.25, b, size=13, color="CBD5E1")
    if i < 3:
        arrow_right(sl, x + 2.84, 2.8)
card(sl, 0.55, 4.3, 6.0, 1.95, "Example: Parkinson's disease",
     "Best = RWR (GWAS AUROC 0.603 vs 0.560 for the hybrid, 0.516 random). Top candidates GAK, HSPA8, SQSTM1, each "
     "linked to several Parkinson's genes.", accent=TEAL, body_size=13.5)
card(sl, 6.78, 4.3, 6.0, 1.95, "Honest by design",
     "Warns when a disease has fewer than 10 well-supported genes and reminds users that a high cross-validation "
     "score alone does not mean new genes will be found.", accent=ORANGE, body_size=13.5)

# ============================================================ 17 discussion
sl = slide("Discussion", "What Our Results Mean", SHAHD,
           "Connect each point to a paper: Bonomi (hubs, enrichment caveat), Kaushal & Singh (bias), Agrawal "
           "(scattered pathways), Mountjoy (nearest-gene problem).")
pts = [("Why the hybrid loses", "Centrality rewards hubs; known disease genes mostly are not hubs. Bonomi et al. "
        "themselves warn that topology \"may capture general cellular hubs\".", PURPLE),
       ("Why cross-validation misleads", "It measures how alike the known genes are, matching Kaushal & Singh's warning "
        "about bias towards well-studied genes.", BLUE),
       ("GWAS is a noisy test", "A variant is assigned to its nearest gene, often not the causal one, so 0.60 is a lower "
        "bound. The method ranking was the same in every test.", ORANGE),
       ("Enrichment is coherence, not proof", "Clusters were enriched even for dyslexia. Validation needs independent "
        "data such as GWAS, ClinVar or patient expression.", TEAL)]
for i, (t, b, a) in enumerate(pts):
    x = 0.55 + (i % 2) * 6.23; y = 1.75 + (i // 2) * 2.3
    card(sl, x, y, 6.0, 2.1, None, b, accent=a, title=t, title_size=17, body_size=13.5)

# ============================================================ 18 limitations
sl = slide("Limitations and next steps", "What We Would Do With More Time", SHAHD,
           "Be open about limitations: it shows understanding. The time-split test is the most natural next step.")
card(sl, 0.55, 1.75, 6.0, 4.45, "Limitations",
     ["• 14 diseases is a small sample: \"not significant\" ≠ \"no effect\"",
      "• GWAS genes are noisy (nearest-gene mapping)", "• ClinVar and GWAS still come from human genetics research",
      "• time split uses the date added to the GWAS Catalog",
      "• 4 diseases needed relaxed seeds; 4 of 5 sources",
      "• simplified hybrid (7 of 11 centralities, smaller GA)"], accent=RED, body_size=14)
card(sl, 6.78, 1.75, 6.0, 4.45, "Next steps",
     ["• done: time-split test and a brain-specific network (Results 5 and 6)",
      "• co-expression-based tissue networks instead of an expression filter",
      "• locus-to-gene scores instead of nearest gene for GWAS test genes",
      "• graph neural networks as an extra method", "• more diseases, especially data-poor ones"],
     accent=TEAL, body_size=14)

# ============================================================ 19 conclusion
sl = slide("Conclusion", "Network Prioritization Works, but Modestly", SHAHD,
           "Answer the research question directly, then thank the audience and open for questions.")
concl = [("Which method?", "RWR, a plain random walk, was best in every test, including the time split; the more complex hybrid did not "
          "improve on it.", TEAL),
         ("How well?", "Above random in every disease, but far below what cross-validation suggests (AUROC ~0.60).", ORANGE),
         ("For which diseases?", "Not those with more known genes, but immune diseases, whose genes sit in dense "
          "pathways.", PURPLE)]
for i, (t, b, a) in enumerate(concl):
    x = 0.55 + i * 4.13
    card(sl, x, 1.75, 3.93, 3.0, None, b, accent=a, title=t, title_size=20, body_size=15)
rect(sl, 0.55, 5.0, 12.23, 1.25, CARD2, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(sl, 0.85, 5.1, 11.7, 1.05, "Tools that rank candidate genes should report how well they do on the user's own "
     "disease, as our web app does, instead of relying on one benchmark.", size=17, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================ 20 references
sl = slide("References", "Papers and Data Sources", SHAHD, "Be ready to say what each reference was used for.")
refs = [
    "1. Bonomi S et al. Network-based gene prioritization using hybrid scoring for complex disease module discovery. Sci Rep (2026).",
    "2. Kaushal P, Singh S. Network-based disease gene prioritization based on PPI networks. Netw Model Anal Health Inform Bioinform 9:55 (2020).",
    "3. Köhler S et al. Walking the interactome for prioritization of candidate disease genes. Am J Hum Genet 82:949–958 (2008).",
    "4. Ghiassian SD, Menche J, Barabási AL. DIAMOnD algorithm. PLoS Comput Biol 11:e1004120 (2015).",
    "5. Menche J et al. Uncovering disease-disease relationships through the incomplete interactome. Science 347:1257601 (2015).",
    "6. Agrawal M, Zitnik M, Leskovec J. Large-scale analysis of disease pathways in the human interactome. PSB 23:111–122 (2018).",
    "7. Picart-Armada S et al. Benchmarking network propagation methods for disease gene identification. PLoS Comput Biol 15:e1007276 (2019).",
    "8. Perozzi B et al. DeepWalk (KDD 2014); Grover A, Leskovec J. node2vec (KDD 2016).",
    "9. Szklarczyk D et al. The STRING database in 2023. Nucleic Acids Res 51:D638–D646 (2023).",
    "10. Sollis E et al. The NHGRI-EBI GWAS Catalog. Nucleic Acids Res 51:D977–D985 (2023).",
    "11. Landrum MJ et al. ClinVar. Nucleic Acids Res 46:D1062–D1067 (2018).",
    "12. Grissa D et al. DISEASES 2.0. Database (2022); Ochoa D et al. Open Targets Platform. Nucleic Acids Res (2023).",
    "13. Liang WS et al. AD and energy metabolism genes in posterior cingulate neurons (GSE5281). PNAS 105:4441–4446 (2008).",
    "14. Traag VA et al. From Louvain to Leiden. Sci Rep 9:5233 (2019).",
    "15. Uhlén M et al. Tissue-based map of the human proteome (Human Protein Atlas). Science 347:1260419 (2015).",
]
text(sl, 0.55, 1.7, 12.2, 5.2, refs, size=11.5, color="CBD5E1", spacing=1.18)

cp = prs.core_properties
cp.title = "When Does Network-Based Disease Gene Prioritization Work?"
cp.author = "; ".join([HAGAR, MENNA, SHAHD])
cp.last_modified_by = HAGAR
cp.subject = "Bioinformatics course project, 2026"
prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
