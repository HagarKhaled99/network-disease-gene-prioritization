"""
Backend of the web interface (FastAPI). It runs the same algorithms as the benchmark (src/netprio) on the
user's own disease or gene list and serves the React front end (web/frontend/dist).

Run (from the project folder):   python web/run.py        then open http://localhost:8000

API
  GET  /api/status                      is the protein network loaded?
  GET  /api/methods                     algorithm names, colours, one-line descriptions
  GET  /api/search?q=parkinson          disease search (Open Targets, only hits with a Disease Ontology ID)
  GET  /api/benchmark                   summary of our 14-disease benchmark (for the "Benchmark" page)
  POST /api/jobs                        start an analysis -> {"id": ...}
  GET  /api/jobs/{id}                   progress, per-algorithm results as they finish, final result
  POST /api/jobs/{id}/clusters          Leiden clusters of input genes + top 100 candidates, with enrichment
  GET  /api/jobs/{id}/download/{what}   CSV downloads: "top500" or "accuracy"
"""
import hashlib
import json
import sys
import threading
import time
import uuid
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from netprio import data, methods, evaluate   # noqa: E402

warnings.filterwarnings("ignore", category=FutureWarning)

RES = ROOT / "results"
DIST = ROOT / "web" / "frontend" / "dist"
RULE = json.loads((RES / "reliability_rule.json").read_text()) if (RES / "reliability_rule.json").exists() else {}

METHODS = {
    "rwr": ("RWR", "#2a78d6", "Random walk with restart from your genes; proteins visited often score high (Köhler et al. 2008)."),
    "neighbors": ("Direct neighbours", "#1baf7a", "Counts how many of your genes each protein touches."),
    "embed_lr": ("Embedding + LR", "#6250d6", "DeepWalk network embeddings + logistic regression (machine learning)."),
    "diamond": ("DIAMOnD", "#e87ba4", "Grows a disease module by connectivity significance (Ghiassian et al. 2015)."),
    "hybrid": ("Hybrid (Bonomi 2026)", "#eb6834", "The DisGraph paper's method: GA-weighted centralities + RWR."),
    "degree": ("Degree", "#eda100", "Proteins with many partners first; ignores your genes."),
    "random": ("Random (baseline)", "#9a9994", "Random scores: every real method must beat this."),
}
BENCH_ORDER = list(METHODS)          # 14-disease ranking, used to break ties

app = FastAPI(title="Disease protein network explorer")
pool = ThreadPoolExecutor(max_workers=2)
JOBS: dict[str, dict] = {}
CACHE: dict[str, dict] = {}          # dataset key -> finished result (re-running the same input is instant)
_net, _net_lock = None, threading.Lock()


def get_net():
    global _net
    with _net_lock:
        if _net is None:
            _net = methods.Net(data.load_string_network(700), data.CACHE, "700")
        return _net


threading.Thread(target=get_net, daemon=True).start()     # load the network while the page opens


# ---------------------------------------------------------------- small helpers
_search_cache: dict[str, list] = {}
_disease_cache: dict[tuple, tuple] = {}


def to_string_names(symbols: list[str]) -> dict:
    """Old or alternative symbols (e.g. GBA1 -> GBA in STRING v12) via the STRING alias service."""
    if not symbols:
        return {}
    try:
        r = requests.post("https://string-db.org/api/json/get_string_ids",
                          data={"identifiers": "\r".join(symbols), "species": 9606, "limit": 1, "echo_query": 1,
                                "caller_identity": "student_bioinformatics_project"}, timeout=60)
        return {d["queryItem"].upper(): d["preferredName"] for d in r.json()}
    except Exception:
        return {}


def f(x, nd=4):
    """JSON-safe float."""
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), nd)


# ---------------------------------------------------------------- simple endpoints
@app.get("/api/status")
def status():
    return {"ready": _net is not None, "proteins": _net.N if _net is not None else None,
            "interactions": _net.G.number_of_edges() if _net is not None else None}


@app.get("/api/methods")
def list_methods():
    return [{"id": k, "label": v[0], "color": v[1], "what": v[2]} for k, v in METHODS.items()]


@app.get("/api/search")
def search(q: str):
    q = q.strip()
    if len(q) < 2:
        return []
    if q.lower() not in _search_cache:
        try:
            hits = data.search_disease(q, n=10)
        except Exception as e:
            raise HTTPException(502, f"Open Targets search failed: {e}")
        _search_cache[q.lower()] = [h for h in hits if h["doid"]]
    return _search_cache[q.lower()]


@app.get("/api/benchmark")
def benchmark():
    """Numbers for the Benchmark page, read from the results/ tables of the study."""
    cv = pd.read_csv(RES / "analysis_cv_mean.csv")
    gw = pd.read_csv(RES / "benchmark_gwas.csv")
    cl = pd.read_csv(RES / "clinvar_gwas.csv")
    ts = pd.read_csv(RES / "timesplit_gwas.csv")
    cfg = pd.read_csv(ROOT / "config" / "diseases.csv").set_index("name")
    per = pd.read_csv(RES / "analysis_cv_vs_gwas_rwr.csv")
    meth = []
    for m in BENCH_ORDER:
        meth.append({"id": m, "label": METHODS[m][0], "color": METHODS[m][1],
                     "cv": f(cv[cv.method == m].AUROC.mean()), "gwas": f(gw[gw.method == m].AUROC.mean()),
                     "clinvar": f(cl[cl.method == m].AUROC.mean()), "timesplit": f(ts[ts.method == m].AUROC.mean())})
    dis = [{"disease": r.disease, "category": cfg.loc[r.disease, "category"], "cv": f(r.CV), "gwas": f(r.GWAS)}
           for r in per.itertuples()]
    return {"methods": meth, "diseases": dis, "rule": RULE,
            "facts": {"diseases": 14, "proteins": 15882, "interactions": 236712}}


# ---------------------------------------------------------------- the analysis job
class JobIn(BaseModel):
    mode: str = Field(pattern="^(disease|genes)$")
    label: str = "my gene list"
    doid: str | None = None
    ot_id: str | None = None
    genes: list[str] = []
    methods: list[str] = list(METHODS)
    folds: int = 5
    top_n: int = 15


def _step(job, text, frac=None):
    job["stage"] = text
    if frac is not None:
        job["progress"] = round(frac, 3)
    job["log"].append({"t": round(time.time() - job["t0"], 1), "text": text})


def _run(job_id: str, inp: JobIn):
    job = JOBS[job_id]
    try:
        _step(job, "Loading the human protein network", 0.02)
        net = get_net()
        gwas_names, n_stable, relaxed, renamed = [], None, False, {}
        if inp.mode == "disease":
            _step(job, "Collecting known disease genes (DISEASES + Open Targets, noisy-OR)", 0.05)
            key = (inp.doid, inp.ot_id)
            if key not in _disease_cache:
                s = data.build_seeds(inp.doid, inp.ot_id)
                _step(job, "Collecting independent GWAS Catalog genes", 0.08)
                gw = data.fetch_gwas_genes(inp.ot_id)
                _disease_cache[key] = (s["seeds"], s["n_stable"], s["relaxed"], gw.gene.tolist())
            seed_names, n_stable, relaxed, gwas_names = _disease_cache[key]
        else:
            upper = {n.upper(): n for n in net.nodes}           # case-insensitive: C14ORF39 -> C14orf39
            seed_names = list(dict.fromkeys(upper.get(g.strip().upper(), g.strip().upper())
                                            for g in inp.genes if g.strip()))
            unknown = [g for g in seed_names if g not in net.idx]
            if unknown:
                _step(job, "Translating gene names to STRING names", 0.06)
                alias = to_string_names(unknown)
                renamed = {g: alias[g] for g in unknown if alias.get(g) in net.idx}
                seed_names = list(dict.fromkeys(renamed.get(g, g) for g in seed_names))
        in_net = [g for g in seed_names if g in net.idx]
        missing = [g for g in seed_names if g not in net.idx]
        job["dataset"] = {"label": inp.label, "mode": inp.mode, "n_input": len(seed_names), "n_in_network": len(in_net),
                          "missing": missing[:40], "n_missing": len(missing), "renamed": renamed,
                          "n_stable": n_stable, "relaxed": relaxed, "seeds": in_net,
                          "n_gwas_test": len(set(gwas_names) - set(seed_names)) if gwas_names else None}
        if len(in_net) < 6:
            raise ValueError("At least 6 genes must be in the network to test the algorithms. Add more genes.")

        chosen = [m for m in BENCH_ORDER if m in inp.methods] or ["rwr"]
        folds = 3 if inp.folds == 3 else 5
        key = hashlib.md5(json.dumps([sorted(in_net), sorted(gwas_names), chosen, folds,
                                     max(5, min(int(inp.top_n), 50))]).encode()).hexdigest()
        if key in CACHE:
            job.update(CACHE[key], cached=True)
            job["dataset"] = {**job["dataset"]}
            _step(job, "Done (same dataset as before, reused)", 1.0)
            job["status"] = "done"
            return

        seeds = net.ids(in_net)
        gwas = net.ids(gwas_names)
        cand_all = np.setdiff1d(np.arange(net.N), seeds)
        test = np.setdiff1d(gwas, seeds)
        rows, scores = [], {}
        for k, m in enumerate(chosen):
            _step(job, f"Testing {METHODS[m][0]} ({k + 1} of {len(chosen)})", 0.1 + 0.8 * k / len(chosen))
            t0 = time.time()
            cv = evaluate.cross_validate(net, seeds, methods=[m], n_folds=folds)
            scores[m] = methods.run(m, net, seeds)
            g = evaluate.metrics(scores[m], cand_all, test) if len(test) >= 3 else {}
            row = {"method": m, "label": METHODS[m][0], "color": METHODS[m][1],
                   "cv_auroc": f(cv.AUROC.mean()), "cv_sd": f(cv.AUROC.std()), "cv_recall100": f(cv["Recall@100"].mean()),
                   "gwas_auroc": f(g.get("AUROC")), "gwas_recall100": f(g.get("Recall@100")),
                   "seconds": round(time.time() - t0, 1)}
            rows.append(row)
            job["accuracy"] = list(rows)                       # the page shows each algorithm as it finishes

        _step(job, "Choosing the best algorithm and ranking all proteins", 0.92)
        use_gwas = len(test) >= 10 and any(r["gwas_auroc"] is not None for r in rows)
        score_key = "gwas_auroc" if use_gwas else "cv_auroc"
        real = [r for r in rows if r["method"] != "random"] or rows
        best = sorted(real, key=lambda r: (-round(r[score_key] or 0, 3), -(r["cv_recall100"] or 0),
                                           BENCH_ORDER.index(r["method"])))[0]["method"]

        sc = scores[best].copy()
        sc[seeds] = -np.inf
        order = np.argsort(-sc)
        is_seed = np.zeros(net.N, bool); is_seed[seeds] = True
        top100 = {m: set(np.argsort(-np.where(is_seed, -np.inf, s))[:100]) for m, s in scores.items() if m != "random"}
        seed_set, gw_set = set(in_net), set(gwas_names)
        n_top = max(5, min(int(inp.top_n), 50))
        cands = []
        for r, i in enumerate(order[:n_top]):
            name = net.nodes[i]
            cands.append({"rank": r + 1, "gene": name, "score": float(sc[i]), "partners": int(net.deg[i]),
                          "agree": sum(i in t for t in top100.values()), "agree_of": len(top100),
                          "gwas": name in gw_set,
                          "linked": sorted(set(net.G.neighbors(name)) & seed_set)[:8]})

        # network for the picture: input genes (up to 60) + candidates, only nodes with at least one link
        cand_names = [c["gene"] for c in cands]
        node_names = list(dict.fromkeys(in_net[:60] + cand_names))
        H = net.G.subgraph(node_names)
        links = [{"source": a, "target": b} for a, b in H.edges()]
        linked = {x for e in links for x in (e["source"], e["target"])}
        nodes = [{"id": n, "type": "candidate" if n in set(cand_names) else "input", "degree": int(net.deg[net.idx[n]]),
                  "rank": cand_names.index(n) + 1 if n in cand_names else None} for n in node_names if n in linked]

        top500 = pd.DataFrame({"protein": [net.nodes[i] for i in order[:500]],
                               **{METHODS[m][0]: [float(scores[m][i]) for i in order[:500]] for m in scores}})
        result = {"accuracy": rows, "best": best, "score_key": score_key, "use_gwas": use_gwas,
                  "candidates": cands, "network": {"nodes": nodes, "links": links},
                  "top100": [net.nodes[i] for i in order[:100]],
                  "benchmark": {"cv": RULE.get("expected_cv_auroc_rwr"), "gwas": RULE.get("expected_gwas_auroc_rwr")},
                  "_top500": top500.to_csv(index=False),
                  "_accuracy_csv": pd.DataFrame(rows).drop(columns=["color"]).to_csv(index=False)}
        CACHE[key] = result
        job.update(result)
        _step(job, "Done", 1.0)
        job["status"] = "done"
    except Exception as e:                                       # shown on the page
        job["status"] = "error"
        job["error"] = str(e)


@app.post("/api/jobs")
def start_job(inp: JobIn):
    if inp.mode == "disease" and not (inp.doid and inp.ot_id):
        raise HTTPException(400, "Choose a disease from the search results.")
    if inp.mode == "genes" and len(inp.genes) < 6:
        raise HTTPException(400, "Enter at least 6 gene symbols.")
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"id": job_id, "status": "running", "stage": "Starting", "progress": 0.0, "log": [],
                    "t0": time.time(), "accuracy": [], "label": inp.label}
    pool.submit(_run, job_id, inp)
    return {"id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Unknown job")
    return {k: v for k, v in job.items() if not k.startswith("_") and k != "t0"} | \
           {"elapsed": round(time.time() - job["t0"], 1)}


@app.get("/api/jobs/{job_id}/download/{what}")
def download(job_id: str, what: str):
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        raise HTTPException(404, "Result not ready")
    body = job["_top500"] if what == "top500" else job["_accuracy_csv"]
    name = f"{job['label'].replace(' ', '_')}_{'top500' if what == 'top500' else 'algorithm_accuracy'}.csv"
    return PlainTextResponse(body, media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.post("/api/jobs/{job_id}/clusters")
def clusters(job_id: str):
    """Leiden clusters (>= 5 genes) of input genes + top 100 candidates, each with its top enriched pathway."""
    import igraph as ig
    import leidenalg
    import networkx as nx
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        raise HTTPException(404, "Result not ready")
    if "_clusters" in job:
        return job["_clusters"]
    net = get_net()
    S0 = net.G.subgraph(job["dataset"]["seeds"] + job["top100"])
    S = nx.Graph()                                     # fixed order -> the same clusters every run
    S.add_nodes_from(sorted(n for n in S0 if S0.degree(n) > 0))
    S.add_edges_from(sorted(tuple(sorted(e)) for e in S0.edges))
    g = ig.Graph.from_networkx(S)
    part = leidenalg.find_partition(g, leidenalg.ModularityVertexPartition, n_iterations=10, seed=42)
    seed_set = set(job["dataset"]["seeds"])
    out = []
    for comm in sorted(part, key=len, reverse=True):
        if len(comm) < 5:
            continue
        genes = sorted(g.vs[v]["_nx_name"] for v in comm)
        try:
            e = pd.DataFrame(requests.post("https://string-db.org/api/json/enrichment",
                                           data={"identifiers": "\r".join(genes), "species": 9606,
                                                 "caller_identity": "student_bioinformatics_project"},
                                           timeout=120).json())
            e = e[e.category.isin(["Process", "KEGG", "RCTM", "WikiPathways"]) & (e.fdr < .05)].sort_values("fdr") \
                if len(e) and "category" in e else pd.DataFrame()
        except Exception:
            e = pd.DataFrame()
        out.append({"cluster": len(out) + 1, "size": len(genes), "n_input": sum(x in seed_set for x in genes),
                    "genes": genes,
                    "terms": [{"term": r.description, "fdr": float(r.fdr), "source": r.category}
                              for r in e.head(3).itertuples()] if len(e) else []})
    job["_clusters"] = out
    return out


# ---------------------------------------------------------------- the React front end
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        p = DIST / path
        return FileResponse(p if path and p.is_file() else DIST / "index.html")
