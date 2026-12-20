"""
disgraph_lite.py
================
A simplified, fully-scripted re-implementation of the DisGraph pipeline
(Bonomi et al., Scientific Reports 2026, doi:10.1038/s41598-026-71419-z)
plus one extension: external validation with a gene-expression study.

Every function is small and documented so each group member can explain it.
Downloads are cached in data/raw so the notebook can be re-run offline.
"""
from __future__ import annotations

import gzip
import io
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import networkx as nx
import requests
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
CALLER = "student_bioinformatics_project"   # STRING asks clients to identify themselves


# ---------------------------------------------------------------------------
# 0. small helper: download once, then reuse the cached file
# ---------------------------------------------------------------------------
def _cached_json(path: Path, fetch):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    data = fetch()
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


# ---------------------------------------------------------------------------
# 1. GROUND TRUTH: disease-gene evidence from several databases
# ---------------------------------------------------------------------------
def fetch_diseases_channel(doid: str, channel: str, limit: int = 10000) -> pd.DataFrame:
    """One channel of the JensenLab DISEASES database (Knowledge, Experiments,
    Textmining or Integration). Returns gene symbol + confidence (0-5 stars)."""
    path = RAW / f"DISEASES_{channel}_{doid.replace(':', '_')}_{limit}.json"
    url = (f"https://api.jensenlab.org/{channel}?type1=-26&id1={doid}"
           f"&type2=9606&limit={limit}&format=json")
    data = _cached_json(path, lambda: requests.get(url, timeout=120).json())
    rows = [{"ensp": k, "symbol": v["name"], "score": float(v["score"])}
            for k, v in data[0].items()]
    df = pd.DataFrame(rows, columns=["ensp", "symbol", "score"])   # columns kept even when a channel is empty
    # keep proteins only (the Integration channel also lists miRNAs etc.)
    df = df[df["ensp"].str.startswith("ENSP")]
    return df.drop_duplicates("symbol").reset_index(drop=True)


def fetch_opentargets(efo_id: str, n_max: int = 5000) -> pd.DataFrame:
    """Open Targets Platform overall association score (0-1) via GraphQL."""
    path = RAW / f"OpenTargets_{efo_id}_{n_max}.json"
    q = """query($id:String!,$i:Int!,$s:Int!){ disease(efoId:$id){
             associatedTargets(page:{index:$i,size:$s}){
               rows{ target{approvedSymbol} score } } } }"""

    def fetch():
        rows, size = [], 500
        for i in range(math.ceil(n_max / size)):
            r = requests.post("https://api.platform.opentargets.org/api/v4/graphql",
                              json={"query": q, "variables": {"id": efo_id, "i": i, "s": size}},
                              timeout=120).json()
            if not (r.get("data") or {}).get("disease"):      # unknown ID: no Open Targets evidence
                break
            page = r["data"]["disease"]["associatedTargets"]["rows"]
            rows += [{"symbol": x["target"]["approvedSymbol"], "score": x["score"]} for x in page]
            if len(page) < size:
                break
        return rows

    return pd.DataFrame(_cached_json(path, fetch), columns=["symbol", "score"]).drop_duplicates("symbol")


# The five weighting configurations are copied from the authors' code
# (00_GT_sensitivity.py). Sources we could not use (GeneCards needs a paid key,
# Gene2Phenotype has no Alzheimer panel, NCBI ranking is not exposed via API)
# are simply absent, so their weights are never used.
WEIGHT_CONFIGS = {
    "default":      {"w": {"DISEASES_Knowledge": 1.0, "DISEASES_Experiments": 0.8, "DISEASES_TextMining": 0.5, "OpenTargets": 0.9}, "bonus": 0.05, "cap": 0.20},
    "conservative": {"w": {"DISEASES_Knowledge": 1.0, "DISEASES_Experiments": 0.9, "DISEASES_TextMining": 0.3, "OpenTargets": 1.0}, "bonus": 0.03, "cap": 0.15},
    "liberal":      {"w": {"DISEASES_Knowledge": 0.9, "DISEASES_Experiments": 0.7, "DISEASES_TextMining": 0.7, "OpenTargets": 0.8}, "bonus": 0.08, "cap": 0.25},
    "curated_only": {"w": {"DISEASES_Knowledge": 1.0, "DISEASES_Experiments": 1.0, "DISEASES_TextMining": 0.0, "OpenTargets": 1.0}, "bonus": 0.05, "cap": 0.20},
    "balanced":     {"w": {"DISEASES_Knowledge": 0.85, "DISEASES_Experiments": 0.75, "DISEASES_TextMining": 0.6, "OpenTargets": 0.85}, "bonus": 0.05, "cap": 0.20},
}


def normalise_sources(sources: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Put every source on a 0-1 'probability' scale, one column per source.
    DISEASES stars are divided by 5 (as in the paper); Open Targets is already 0-1."""
    cols = {}
    for name, df in sources.items():
        s = df.set_index("symbol")["score"].astype(float)
        cols[name] = (s / 5.0).clip(upper=1.0) if name.startswith("DISEASES") else s.clip(upper=1.0)
    return pd.DataFrame(cols).fillna(0.0)


def noisy_or(P: pd.DataFrame, cfg: dict) -> pd.Series:
    """Weighted noisy-OR + heterogeneity bonus (paper Eq. 1-3, authors' code).
    P_base = 1 - prod_i (1 - w_i * p_i)
    bonus  = 1 + min(log(m + 1) * bonus, cap),  m = number of independent databases
    score  = min(P_base * bonus, 1)"""
    w = pd.Series(cfg["w"]).reindex(P.columns).fillna(0.0)
    p_base = 1.0 - np.prod(1.0 - P.values * w.values, axis=1)
    # independent DATABASES (the 3 DISEASES channels count as one database)
    db_of = [c.split("_")[0] for c in P.columns]
    present = pd.DataFrame((P.values * w.values) > 0, columns=db_of, index=P.index)
    m = present.T.groupby(level=0).any().T.sum(axis=1).values
    mult = 1.0 + np.minimum(np.log(m + 1) * cfg["bonus"], cfg["cap"])
    return pd.Series(np.minimum(p_base * mult, 1.0), index=P.index)


def sensitivity_analysis(P: pd.DataFrame, configs=WEIGHT_CONFIGS, thr: float = 0.7) -> pd.DataFrame:
    """Score every gene under every weighting configuration.
    A gene is 'stable' when its minimum score over all configs is >= thr (paper: 0.7)."""
    S = pd.DataFrame({name: noisy_or(P, cfg) for name, cfg in configs.items()})
    S["min_score"] = S.min(axis=1)
    S["n_sources"] = (P > 0).sum(axis=1)
    S["stable"] = S["min_score"] >= thr
    return S.sort_values(["min_score", "default"], ascending=False)


# ---------------------------------------------------------------------------
# 2. NETWORK: STRING protein-protein interactions
# ---------------------------------------------------------------------------
def fetch_string_network(genes: list[str], tag: str, required_score: int = 900) -> pd.DataFrame:
    """STRING v12 REST API, Homo sapiens, edges among the given genes only."""
    path = RAW / f"STRING_network_{tag}_{required_score}.tsv"
    if not path.exists():
        r = requests.post("https://string-db.org/api/tsv/network",
                          data={"identifiers": "\r".join(genes), "species": 9606,
                                "required_score": required_score, "caller_identity": CALLER},
                          timeout=600)
        r.raise_for_status()
        path.write_text(r.text, encoding="utf-8")
    return pd.read_csv(path, sep="\t")


def build_graph(edges: pd.DataFrame) -> tuple[nx.Graph, dict]:
    """Undirected graph, self-loops & duplicates removed, largest connected component kept."""
    G = nx.Graph()
    for a, b, s in edges[["preferredName_A", "preferredName_B", "score"]].itertuples(index=False):
        if a != b:
            G.add_edge(a, b, weight=float(s))        # adding twice just overwrites -> no duplicates
    full_n, full_m = G.number_of_nodes(), G.number_of_edges()
    lcc = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    info = {"nodes": full_n, "edges": full_m, "lcc_nodes": lcc.number_of_nodes(),
            "lcc_edges": lcc.number_of_edges(), "lcc_pct": 100 * lcc.number_of_nodes() / full_n,
            "density_lcc": nx.density(lcc),
            "mean_degree_lcc": 2 * lcc.number_of_edges() / lcc.number_of_nodes(),
            "n_components": nx.number_connected_components(G)}
    return lcc, info


# ---------------------------------------------------------------------------
# 3. FEATURES: eleven topological descriptors per protein (paper section "Feature extraction")
# ---------------------------------------------------------------------------
def topological_features(G: nx.Graph) -> pd.DataFrame:
    f = {
        "degree": nx.degree_centrality(G),
        "betweenness": nx.betweenness_centrality(G),
        "closeness": nx.closeness_centrality(G),
        "eigenvector": nx.eigenvector_centrality_numpy(G),
        "load": nx.load_centrality(G),
        "harmonic": nx.harmonic_centrality(G),
        "pagerank": nx.pagerank(G),
        "clustering": nx.clustering(G),
        "core_number": nx.core_number(G),
        "eccentricity": nx.eccentricity(G),
        "avg_neighbor_degree": nx.average_neighbor_degree(G),
    }
    X = pd.DataFrame(f)
    return (X - X.min()) / (X.max() - X.min())      # min-max to [0, 1]


# ---------------------------------------------------------------------------
# 4. RANKING METHODS
# ---------------------------------------------------------------------------
def critic_weights(X: pd.DataFrame) -> pd.Series:
    """CRITIC: weight_j ~ std_j * sum_k (1 - corr_jk). High-variance, non-redundant features win."""
    C = X.corr().fillna(0).values
    info = X.std().values * (1 - C).sum(axis=0)
    return pd.Series(info / info.sum(), index=X.columns)


def column_normalised_adjacency(G: nx.Graph, nodes: list[str]) -> np.ndarray:
    A = nx.to_numpy_array(G, nodelist=nodes, weight=None)
    return A / A.sum(axis=0, keepdims=True)


def rwr(W: np.ndarray, nodes: list[str], seeds, r: float = 0.7, tol: float = 1e-6) -> pd.Series:
    """Random walk with restart, p = (1-r) W p + r p0  (paper Eq. 6)."""
    idx = [nodes.index(s) for s in seeds if s in nodes]
    p0 = np.zeros(len(nodes)); p0[idx] = 1.0 / len(idx)
    p = p0.copy()
    for _ in range(1000):
        p_new = (1 - r) * W @ p + r * p0
        if np.abs(p_new - p).sum() < tol:
            break
        p = p_new
    return pd.Series(p_new, index=nodes)


def prince(G: nx.Graph, nodes: list[str], seeds, alpha: float = 0.8) -> pd.Series:
    """PRINCE-style propagation: F = (1-a) (I - a W')^-1 Y with W' = D^-1/2 A D^-1/2."""
    A = nx.to_numpy_array(G, nodelist=nodes, weight=None)
    d = 1 / np.sqrt(A.sum(axis=1))
    Wn = A * d[:, None] * d[None, :]
    Y = np.array([1.0 if n in set(seeds) else 0.0 for n in nodes])
    F = np.linalg.solve(np.eye(len(nodes)) - alpha * Wn, (1 - alpha) * Y)
    return pd.Series(F, index=nodes)


def average_precision(scores: np.ndarray, is_pos: np.ndarray) -> float:
    order = np.argsort(-scores)
    hits = is_pos[order]
    if hits.sum() == 0:
        return 0.0
    prec = np.cumsum(hits) / np.arange(1, len(hits) + 1)
    return float((prec * hits).sum() / hits.sum())


def genetic_algorithm(X: pd.DataFrame, seeds, pop: int = 100, gens: int = 50,
                      cx: float = 0.7, mut: float = 0.2, rng_seed: int = 42):
    """Learn feature weights (non-negative, sum to 1) so that the weighted topology
    score puts the seed genes as high as possible. Fitness = average precision of
    the seeds (a smoother cousin of the paper's MRR term). Same hyper-parameters
    as the paper: population 100, 50 generations, crossover 0.7, mutation 0.2."""
    rng = np.random.default_rng(rng_seed)
    Xv = X.values
    pos = X.index.isin(list(seeds)).astype(float)
    k = Xv.shape[1]
    P = rng.dirichlet(np.ones(k), size=pop)
    fit = lambda w: average_precision(Xv @ w, pos)
    F = np.array([fit(w) for w in P])
    history = [F.max()]
    for _ in range(gens):
        children = [P[F.argmax()].copy()]                       # elitism: keep the best
        while len(children) < pop:
            a, b = [P[max(rng.choice(pop, 3), key=lambda i: F[i])] for _ in range(2)]  # tournament
            c = a.copy()
            if rng.random() < cx:                                # blend crossover
                t = rng.random(); c = t * a + (1 - t) * b
            if rng.random() < mut:                               # gaussian mutation
                c = c + rng.normal(0, 0.1, k)
            c = np.clip(c, 0, None); c = c / c.sum() if c.sum() > 0 else np.ones(k) / k
            children.append(c)
        P = np.array(children); F = np.array([fit(w) for w in P])
        history.append(F.max())
    w = pd.Series(P[F.argmax()], index=X.columns)
    return w, history


def minmax(s: pd.Series) -> pd.Series:
    return (s - s.min()) / (s.max() - s.min())


def all_rankings(G, X, seeds, lam: float = 0.5, rng_seed: int = 42) -> tuple[pd.DataFrame, pd.Series]:
    """Scores of every method for every node (higher = more important)."""
    nodes = list(X.index)
    W = column_normalised_adjacency(G, nodes)
    w_ga, _ = genetic_algorithm(X, seeds, rng_seed=rng_seed)
    R = pd.DataFrame(index=nodes)
    R["Random"] = np.random.default_rng(rng_seed).random(len(nodes))
    R["Degree"] = X["degree"]
    R["Equal"] = X.mean(axis=1)
    R["CRITIC"] = X @ critic_weights(X)
    R["PRINCE"] = prince(G, nodes, seeds)
    R["RWR"] = rwr(W, nodes, seeds)
    R["GA"] = X @ w_ga
    R["Hybrid"] = lam * minmax(R["GA"]) + (1 - lam) * minmax(R["RWR"])   # paper Eq. 7
    return R, w_ga


def leave_one_out(G, X, seeds, methods=("Degree", "Equal", "CRITIC", "PRINCE", "RWR", "GA", "Hybrid")):
    """Hide one seed, rebuild everything that USES seeds (RWR, PRINCE, GA, Hybrid)
    without it, and record the rank of the hidden seed among all non-seed nodes.
    This avoids leakage: the method never saw the gene it is asked to find."""
    out = []
    for s in seeds:
        rest = [x for x in seeds if x != s]
        R, _ = all_rankings(G, X, rest)
        cand = R.drop(index=rest)                    # rank only among non-training nodes
        for m in methods:
            rank = int((cand[m] > cand.loc[s, m]).sum()) + 1
            out.append({"held_out": s, "method": m, "rank": rank, "n_candidates": len(cand)})
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# 5. SUBNETWORK + CLUSTERING
# ---------------------------------------------------------------------------
def elbow_cutoff(sorted_scores: np.ndarray, max_n: int = 300) -> int:
    """Geometric elbow: the point furthest from the straight line joining the two
    ends of the (descending) score curve."""
    y = np.asarray(sorted_scores[:max_n], float)
    x = np.arange(len(y))
    dx, dy = x[-1] - x[0], y[-1] - y[0]
    # perpendicular distance of every point (x, y) to the line through the two end points
    d = np.abs(dy * (x - x[0]) - dx * (y - y[0])) / np.hypot(dx, dy)
    return int(d.argmax()) + 1


def leiden_clusters(G: nx.Graph, seed: int = 42, min_size: int = 3) -> dict[str, int]:
    import igraph as ig
    import leidenalg
    g = ig.Graph.from_networkx(G)
    part = leidenalg.find_partition(g, leidenalg.ModularityVertexPartition, n_iterations=10, seed=seed)
    names = g.vs["_nx_name"]
    labels, k = {}, 0
    for comm in sorted(part, key=len, reverse=True):
        if len(comm) >= min_size:
            k += 1
            for v in comm:
                labels[names[v]] = k
    return labels


def mcl_clusters(G: nx.Graph, inflation: float = 2.0, iters: int = 100) -> dict[str, int]:
    """Markov clustering: alternate 'expansion' (M @ M) and 'inflation' (power + renormalise)."""
    nodes = list(G.nodes())
    M = nx.to_numpy_array(G, nodelist=nodes) + np.eye(len(nodes))
    M = M / M.sum(axis=0)
    for _ in range(iters):
        M2 = np.linalg.matrix_power(M, 2) ** inflation
        M2 = M2 / M2.sum(axis=0)
        if np.allclose(M, M2, atol=1e-8):
            break
        M = M2
    clusters = {}
    for i, row in enumerate(M):                          # attractor rows define clusters
        members = frozenset(np.where(row > 1e-6)[0])
        if members:
            clusters.setdefault(members, None)
    labels, k = {}, 0
    for members in sorted(clusters, key=len, reverse=True):
        if any(nodes[j] in labels for j in members):
            continue
        k += 1
        for j in members:
            labels[nodes[j]] = k
    return labels


# ---------------------------------------------------------------------------
# 6. ENRICHMENT with the STRING API
# ---------------------------------------------------------------------------
def string_ids(genes: list[str]) -> dict[str, str]:
    r = requests.post("https://string-db.org/api/json/get_string_ids",
                      data={"identifiers": "\r".join(genes), "species": 9606, "limit": 1,
                            "caller_identity": CALLER}, timeout=600)
    return {d["queryItem"]: d["stringId"] for d in r.json()}


def string_enrichment(genes: list[str], background_ids: list[str], tag: str) -> pd.DataFrame:
    """Over-representation analysis (Fisher test + Benjamini-Hochberg FDR inside STRING),
    background = all proteins of our network, as in the paper."""
    path = RAW / f"STRING_enrichment_{tag}.json"

    def fetch():
        r = requests.post("https://string-db.org/api/json/enrichment",
                          data={"identifiers": "\r".join(genes), "species": 9606,
                                "background_string_identifiers": "\r".join(background_ids),
                                "caller_identity": CALLER}, timeout=600)
        r.raise_for_status()
        return r.json()

    df = pd.DataFrame(_cached_json(path, fetch))
    if df.empty:
        return df
    keep = ["Process", "Function", "Component", "KEGG", "RCTM", "WikiPathways"]
    df = df[df["category"].isin(keep)]
    return df.sort_values("fdr")


# ---------------------------------------------------------------------------
# 7. EXTENSION (the gap): an independent gene-expression study (GEO GSE5281)
# ---------------------------------------------------------------------------
def load_gse5281() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (expression matrix probes x samples, sample metadata)."""
    path = RAW / "GSE5281_series_matrix.txt.gz"
    if not path.exists():
        url = "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE5nnn/GSE5281/matrix/GSE5281_series_matrix.txt.gz"
        path.write_bytes(requests.get(url, timeout=600).content)
    meta, samples = {}, None
    with gzip.open(path, "rt", encoding="latin-1") as f:
        for line in f:
            if line.startswith("!Sample_geo_accession"):
                samples = [x.strip('"') for x in line.rstrip("\n").split("\t")[1:]]
            if line.startswith("!Sample_characteristics_ch1"):
                vals = [x.strip('"') for x in line.rstrip("\n").split("\t")[1:]]
                key = vals[0].split(":")[0].strip()
                meta.setdefault(key, [v.split(":", 1)[-1] for v in vals])
            if line.startswith("!series_matrix_table_begin"):
                break
    meta = pd.DataFrame(meta, index=samples)
    expr = pd.read_csv(path, sep="\t", comment="!", index_col=0, encoding="latin-1")
    return expr, meta


def clean_metadata(meta: pd.DataFrame) -> pd.DataFrame:
    """Fix the problems we met: invisible non-breaking spaces (\\xa0), inconsistent
    case, and the typo 'Posterior Singulate'."""
    m = meta.apply(lambda c: c.str.replace(r"[^\x00-\x7f]", "", regex=True).str.strip())
    region = m["Organ Region"].str.lower().str.replace("singulate", "cingulate")
    return pd.DataFrame({"region": region,
                         "AD": m["Disease State"].str.lower().str.contains("alzheimer").astype(int),
                         "sex": m["Sex"].str.lower(), "age": m["Age"]}, index=meta.index)


def probe_to_gene(expr: pd.DataFrame) -> pd.DataFrame:
    """log2 transform, map Affymetrix probes to gene symbols, drop ambiguous probes
    ('///' = probe hits several genes), keep the most expressed probe per gene."""
    path = RAW / "GPL570.annot.gz"
    if not path.exists():
        url = "https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPLnnn/GPL570/annot/GPL570.annot.gz"
        path.write_bytes(requests.get(url, timeout=600).content)
    with gzip.open(path, "rt", encoding="latin-1") as f:
        lines = f.read().split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("ID\t"))
    ann = pd.read_csv(io.StringIO("\n".join(lines[start:])), sep="\t", usecols=["ID", "Gene symbol"],
                      dtype=str).dropna()
    ann = ann[~ann["Gene symbol"].str.contains("///")].set_index("ID")["Gene symbol"]
    logx = np.log2(expr.clip(lower=1.0))
    logx = logx.loc[logx.index.intersection(ann.index)].copy()
    order = logx.mean(axis=1).sort_values(ascending=False).index     # most expressed first
    genes = ann.loc[order]
    best = logx.loc[order][~genes.duplicated().values]
    best.index = genes[~genes.duplicated()].values
    best.index.name = "gene"
    return best


def differential_expression(G_expr: pd.DataFrame, meta: pd.DataFrame, min_log2: float = 6.0) -> pd.DataFrame:
    """Per-gene linear model  expression ~ AD + brain region  (ordinary least squares,
    vectorised over all genes). Region is a covariate because the six regions differ
    a lot in baseline expression. Benjamini-Hochberg FDR across genes."""
    from statsmodels.stats.multitest import multipletests
    Y = G_expr[meta.index]
    Y = Y[Y.mean(axis=1) >= min_log2]                         # drop barely expressed genes
    D = pd.get_dummies(meta["region"], drop_first=True).astype(float)
    Xd = np.column_stack([np.ones(len(meta)), meta["AD"].values, D.values])
    beta, *_ = np.linalg.lstsq(Xd, Y.values.T, rcond=None)
    resid = Y.values.T - Xd @ beta
    dof = Xd.shape[0] - Xd.shape[1]
    sigma2 = (resid ** 2).sum(axis=0) / dof
    se = np.sqrt(sigma2 * np.linalg.inv(Xd.T @ Xd)[1, 1])
    t = beta[1] / se
    p = 2 * stats.t.sf(np.abs(t), dof)
    res = pd.DataFrame({"log2FC": beta[1], "t": t, "p": p}, index=Y.index)
    res["fdr"] = multipletests(res["p"], method="fdr_bh")[1]
    return res.sort_values("p")


def map_to_string_names(symbols: list[str], tag: str) -> dict[str, str]:
    """Old array symbols (e.g. ATP5C1) -> current STRING/HGNC names (ATP5F1C)."""
    path = RAW / f"STRING_mapping_{tag}.json"

    def fetch():
        r = requests.post("https://string-db.org/api/json/get_string_ids",
                          data={"identifiers": "\r".join(symbols), "species": 9606, "limit": 1,
                                "caller_identity": CALLER}, timeout=600)
        r.raise_for_status()
        return {d["queryItem"]: d["preferredName"] for d in r.json()}

    return _cached_json(path, fetch)


def precision_at_k(scores: pd.Series, positives: set, ks) -> pd.Series:
    order = scores.sort_values(ascending=False).index
    return pd.Series({k: np.mean([g in positives for g in order[:k]]) for k in ks})
