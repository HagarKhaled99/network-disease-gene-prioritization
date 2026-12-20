"""The web app backend (web/backend/server.py), run on the real STRING network.

The functions behind the API are called directly (same code the browser reaches through /api/...)."""
import time

import numpy as np
import pytest
from fastapi import HTTPException

from conftest import ROOT, real_data

pytestmark = real_data

HCM = ["MYH7", "MYBPC3", "TNNT2", "TNNI3", "TPM1", "MYL2", "MYL3", "ACTC1", "CSRP3", "TNNC1", "ACTN2", "PLN",
       "FHL1", "MYOZ2", "TCAP", "JPH2"]
FAST = ["rwr", "neighbors", "degree", "random"]


@pytest.fixture(scope="module")
def server():
    import server as srv
    srv.get_net()                                     # wait for the network to load
    return srv


def run_job(srv, **kw):
    body = dict(mode="genes", label="test", methods=FAST, folds=5, top_n=15) | kw
    jid = srv.start_job(srv.JobIn(**body))["id"]
    for _ in range(600):
        job = srv.get_job(jid)
        if job["status"] != "running":
            return job
        time.sleep(0.2)
    raise TimeoutError("job did not finish")


def test_status_reports_the_loaded_network(server):
    s = server.status()
    assert s["ready"] and s["proteins"] == 15882 and s["interactions"] == 236712


def test_all_seven_algorithms_are_offered(server):
    ids = [m["id"] for m in server.list_methods()]
    assert sorted(ids) == sorted(["rwr", "neighbors", "embed_lr", "diamond", "hybrid", "degree", "random"])


def test_benchmark_page_numbers_come_from_the_study(server):
    b = server.benchmark()
    assert len(b["diseases"]) == 14
    gwas = {m["id"]: m["gwas"] for m in b["methods"]}
    assert max(gwas, key=gwas.get) == "rwr"           # the paper's main result
    assert all(m[k] is not None for m in b["methods"] for k in ("cv", "gwas", "clinvar", "timesplit"))


def test_gene_list_job_runs_and_reports_every_algorithm(server):
    job = run_job(server, genes=HCM)
    assert job["status"] == "done", job.get("error")
    assert [r["method"] for r in job["accuracy"]] == FAST
    assert job["use_gwas"] is False and job["score_key"] == "cv_auroc"
    assert job["best"] != "random"


def test_candidates_never_include_input_genes(server):
    job = run_job(server, genes=HCM, top_n=50)
    inputs = set(job["dataset"]["seeds"])
    assert not inputs & {c["gene"] for c in job["candidates"]}
    assert not inputs & set(job["top100"])


def test_final_ranking_uses_all_input_genes(server):
    from netprio import methods
    job = run_job(server, genes=HCM, top_n=30)
    net = server.get_net()
    seeds = net.ids(job["dataset"]["seeds"])
    s = methods.run(job["best"], net, seeds)
    s[seeds] = -np.inf
    assert [net.nodes[i] for i in np.argsort(-s)[:30]] == [c["gene"] for c in job["candidates"]]


def test_gene_names_are_matched_case_insensitively(server):
    job = run_job(server, genes=[g.lower() for g in HCM])
    assert job["status"] == "done"
    assert job["dataset"]["n_in_network"] == len(HCM)


def test_unknown_genes_are_reported_not_used(server):
    job = run_job(server, genes=HCM + ["NOTAGENE1", "NOTAGENE2"])
    assert job["status"] == "done"
    assert job["dataset"]["n_missing"] == 2 and job["dataset"]["n_in_network"] == len(HCM)


def test_too_few_genes_is_a_clear_error(server):
    with pytest.raises(HTTPException):
        server.start_job(server.JobIn(mode="genes", genes=["MYH7", "TNNT2"]))
    job = run_job(server, genes=["MYH7", "TNNT2", "XX1", "XX2", "XX3", "XX4"])
    assert job["status"] == "error" and "At least 6 genes" in job["error"]


def test_same_input_is_reused_but_a_different_top_n_is_recomputed(server):
    a = run_job(server, genes=HCM, top_n=12)
    b = run_job(server, genes=HCM, top_n=12)
    c = run_job(server, genes=HCM, top_n=20)
    assert b.get("cached") is True
    assert len(a["candidates"]) == 12 and len(c["candidates"]) == 20


def test_downloads_are_csv(server):
    job = run_job(server, genes=HCM)
    csv = server.download(job["id"], "accuracy").body.decode()
    assert csv.splitlines()[0].startswith("method,label") and len(csv.splitlines()) == len(FAST) + 1


def test_example_datasets_exist_and_are_readable():
    import pandas as pd
    for f in ["psoriasis_GWAS_Catalog.csv", "bipolar_disorder_GWAS_Catalog.csv", "glaucoma_GWAS_before_2019.csv",
              "alzheimer_brain_DEGs_GSE5281.csv", "primary_ciliary_dyskinesia.csv"]:
        df = pd.read_csv(ROOT / "web" / "examples" / f)
        assert "gene" in df.columns and len(df) >= 6
