"""
data.py - everything that downloads or prepares data.

Sources (all public, all downloaded automatically and cached in data/raw/):
  * Open Targets Platform  - disease name -> disease IDs, and a disease-gene score (0-1)
  * DISEASES (JensenLab)   - disease-gene links: curated knowledge, GWAS experiments, text-mining
  * STRING v12             - the whole human protein-protein interaction network
  * GWAS Catalog (EBI)     - genes near genome-wide significant variants (independent test set)

Every public function takes plain disease names / IDs, so the web app can reuse them.
"""
from __future__ import annotations

import gzip
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import networkx as nx
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
CACHE = ROOT / "data" / "cache"
for p in (RAW, CACHE):
    p.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT / "src"))
import disgraph_lite as dl          # noqa: E402  (reuse fetch + noisy-OR code from phase 1)

OT_URL = "https://api.platform.opentargets.org/api/v4/graphql"


def _cached_json(path: Path, fetch):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    data = fetch()
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


# ---------------------------------------------------------------- 1. disease name -> IDs
def search_disease(name: str, n: int = 5) -> list[dict]:
    """Search Open Targets for a disease name. Returns the best hits with both IDs:
    'ot_id' (MONDO/EFO, used by Open Targets and the GWAS Catalog) and 'doid'
    (Disease Ontology, used by DISEASES)."""
    q = """query($q:String!,$n:Int!){ search(queryString:$q, entityNames:["disease"], page:{index:0,size:$n}){
             hits{ id name object{ ... on Disease { dbXRefs } } } } }"""
    r = requests.post(OT_URL, json={"query": q, "variables": {"q": name, "n": n}}, timeout=60).json()
    out = []
    for h in r["data"]["search"]["hits"]:
        doids = [x.replace("DOID:", "DOID:") for x in (h["object"] or {}).get("dbXRefs", []) if x.startswith("DOID:")]
        out.append({"name": h["name"], "ot_id": h["id"], "doid": doids[0] if doids else None})
    return out


def resolve_disease(name: str) -> dict:
    """First Open Targets hit that also has a Disease Ontology ID."""
    for hit in search_disease(name):
        if hit["doid"]:
            return hit
    raise ValueError(f"No disease with a Disease Ontology ID found for '{name}'")


# ---------------------------------------------------------------- 2. seed genes
def build_seeds(doid: str, ot_id: str, thr: float = 0.7, min_seeds: int = 10) -> dict:
    """Known disease genes ('seeds'), as in Bonomi et al. 2026:
    noisy-OR fusion of 4 sources under 5 weightings; stable = score >= thr in all 5.
    If fewer than `min_seeds` genes are stable, the `min_seeds` genes with the highest
    minimum score are used instead and the disease is flagged as 'relaxed'."""
    sources = {
        "DISEASES_Knowledge": dl.fetch_diseases_channel(doid, "Knowledge"),
        "DISEASES_Experiments": dl.fetch_diseases_channel(doid, "Experiments"),
        "DISEASES_TextMining": dl.fetch_diseases_channel(doid, "Textmining"),
        "OpenTargets": dl.fetch_opentargets(ot_id),
    }
    P = dl.normalise_sources(sources)
    S = dl.sensitivity_analysis(P, thr=thr)
    stable = S.index[S.stable].tolist()
    relaxed = len(stable) < min_seeds
    seeds = S.index[:min_seeds].tolist() if relaxed else stable
    return {"seeds": seeds, "n_stable": len(stable), "relaxed": relaxed, "table": S,
            "source_sizes": {k: len(v) for k, v in sources.items()}}


# ---------------------------------------------------------------- 3. independent GWAS genes
GWAS_URL = ("https://ftp.ebi.ac.uk/pub/databases/gwas/releases/latest/"
            "gwas-catalog-associations_ontology-annotated-full.zip")


def _gwas_table() -> pd.DataFrame:
    """The whole GWAS Catalog (one bulk download, ~74 MB zipped; the REST API needs ~30 s per
    page). Kept columns: trait IDs, mapped genes, p-value, date added, PubMed ID."""
    cache = CACHE / "gwas_catalog.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    z = RAW / "gwas" / "gwas_full.zip"
    z.parent.mkdir(exist_ok=True)
    if not z.exists():
        z.write_bytes(requests.get(GWAS_URL, timeout=1800).content)
    cols = ["DATE ADDED TO CATALOG", "PUBMEDID", "MAPPED_GENE", "P-VALUE", "MAPPED_TRAIT_URI"]
    df = pd.read_csv(z, sep="\t", usecols=cols, dtype=str, compression="zip")
    df.columns = ["date", "pubmed", "genes", "p", "traits"]
    df["p"] = pd.to_numeric(df["p"], errors="coerce")
    df = df.dropna(subset=["genes", "traits", "p"])
    df.to_pickle(cache)
    return df


def fetch_gwas_genes(ot_id: str, p_thr: float = 5e-8) -> pd.DataFrame:
    """Genes mapped to genome-wide significant variants (p <= 5e-8) for this trait.
    'A - B' (variant between two genes) and 'A, B' both give two genes. Non-coding labels
    (antisense, LINC, LOC, MIR ...) are dropped because they cannot be network proteins."""
    df = _gwas_table()
    df = df[df.traits.str.contains(ot_id, regex=False) & (df.p <= p_thr)]
    rec = []
    for genes, p, date, pm in df[["genes", "p", "date", "pubmed"]].itertuples(index=False):
        for g in pd.Series(genes.replace(" - ", ",").replace(";", ",").split(",")).str.strip():
            if g:
                rec.append((g, p, date, pm))
    out = pd.DataFrame(rec, columns=["gene", "p", "date", "pubmed"])
    out = out[~out.gene.str.contains(r"-AS\d|-DT$|^LINC|^LOC|^MIR|-IT\d|^SNOR|^RNU|^Y_RNA", regex=True)]
    return out.groupby("gene", as_index=False).agg(p=("p", "min"), first_date=("date", "min"),
                                                    n_studies=("pubmed", "nunique"))


# ---------------------------------------------------------------- 3b. NCBI ClinVar (rare-variant genes)
CLINVAR_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/gene_condition_source_id"


def fetch_clinvar_genes(ot_id: str, name_pattern: str) -> pd.DataFrame:
    """Genes that NCBI ClinVar links to the disease through (mostly rare, clinically tested)
    variants. This is genetic evidence of a different kind from GWAS (common variants in large
    populations), so ClinVar seeds + GWAS test genes give a cleaner, more independent test.
    Matching = the disease's MONDO ID and its sub-types (Open Targets 'descendants'), OR the
    ClinVar disease name matching `name_pattern` (needed because many numbered sub-types such as
    'Parkinson disease 8' are not linked by ID). Rows about protection/resistance are dropped."""
    path = RAW / "ncbi" / "gene_condition_source_id"
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        path.write_bytes(requests.get(CLINVAR_URL, timeout=300).content)
    cv = pd.read_csv(path, sep="\t")
    cv.columns = [c.strip("#") for c in cv.columns]
    q = "query($id:String!){ disease(efoId:$id){ descendants } }"
    d = requests.post(OT_URL, json={"query": q, "variables": {"id": ot_id}}, timeout=60).json()["data"]["disease"]
    ids = {ot_id.replace("_", ":")} | {x.replace("_", ":") for x in (d or {}).get("descendants", [])}
    hit = cv.SourceID.isin(ids) | cv.DiseaseName.str.contains(name_pattern, case=False, regex=True, na=False)
    hit &= ~cv.DiseaseName.str.contains("protection|resistance", case=False, na=False)
    out = cv[hit & cv.AssociatedGenes.notna()]
    return (out.groupby("AssociatedGenes").DiseaseName.apply(lambda s: "; ".join(sorted(set(s)))[:200])
            .reset_index().rename(columns={"AssociatedGenes": "gene", "DiseaseName": "clinvar_conditions"}))


# ---------------------------------------------------------------- 4. the global network
def load_string_network(score: int = 700) -> nx.Graph:
    """Whole human STRING v12 network (combined score >= score/1000), gene symbols as
    node names, largest connected component only. Cached as a pickle after the first build."""
    cache = CACHE / f"string_human_{score}.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    folder = RAW / "string_full"
    folder.mkdir(exist_ok=True)
    for f in ["protein.links.v12.0/9606.protein.links.v12.0.txt.gz",
              "protein.info.v12.0/9606.protein.info.v12.0.txt.gz"]:
        dest = folder / Path(f).name
        if not dest.exists():
            dest.write_bytes(requests.get(f"https://stringdb-downloads.org/download/{f}", timeout=900).content)
    info = pd.read_csv(folder / "9606.protein.info.v12.0.txt.gz", sep="\t", usecols=[0, 1])
    name = dict(zip(info.iloc[:, 0], info.iloc[:, 1]))
    e = pd.read_csv(folder / "9606.protein.links.v12.0.txt.gz", sep=" ")
    e = e[e.combined_score >= score]
    e = e[e.protein1 < e.protein2]                       # each pair is listed twice
    G = nx.Graph()
    G.add_edges_from(zip(e.protein1.map(name), e.protein2.map(name)))
    G.remove_edges_from(nx.selfloop_edges(G))
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    cache.write_bytes(pickle.dumps(G))
    return G
