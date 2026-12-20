"""
Step 2 - the benchmark: every method x every disease, two evaluations, plus data richness.

  network 0.7 (main):  all 7 methods, 5-fold cross-validation + GWAS test
  network 0.9 (check): fast methods only (random, degree, neighbors, rwr), cross-validation

Resumable: a disease already in the output files is skipped, so the script can be stopped
and restarted. Runtime ~40 min for 14 diseases (DIAMOnD is the slow method).
Output: results/benchmark_cv.csv, results/benchmark_gwas.csv, results/richness.csv
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd                                     # noqa: E402
from netprio import data, methods, evaluate             # noqa: E402

RES = ROOT / "results"
FAST = ["random", "degree", "neighbors", "rwr"]


def append(df: pd.DataFrame, path: Path):
    df.to_csv(path, mode="a", header=not path.exists(), index=False)


def done(path: Path, disease: str, network: str) -> bool:
    if not path.exists():
        return False
    d = pd.read_csv(path)
    return ((d.disease == disease) & (d.network == network)).any()


if __name__ == "__main__":
    summary = pd.read_csv(RES / "seeds_summary.csv")
    for score, meths in [(700, methods.METHODS), (900, FAST)]:
        net = methods.Net(data.load_string_network(score), data.CACHE, str(score))
        tag = f"STRING>={score / 1000:.1f}"
        for r in summary.itertuples():
            if done(RES / "benchmark_cv.csv", r.disease, tag):
                continue
            t0 = time.time()
            seeds = net.ids(r.seeds.split(";"))
            gwas = net.ids(pd.read_csv(RES / "seeds" / f"{r.disease.lower().replace(' ', '_')}_gwas.csv").gene)
            rich = evaluate.richness(net, seeds)
            append(pd.DataFrame([{"disease": r.disease, "network": tag, **rich,
                                  "n_gwas_in_net": len(gwas)}]), RES / "richness.csv")
            if score == 700:
                gv = evaluate.gwas_validate(net, seeds, gwas, meths)
                if len(gv):
                    append(gv.assign(disease=r.disease, network=tag), RES / "benchmark_gwas.csv")
            cv = evaluate.cross_validate(net, seeds, meths)
            append(cv.assign(disease=r.disease, network=tag), RES / "benchmark_cv.csv")
            print(f"{tag} {r.disease:32s} seeds={len(seeds):3d}  {time.time() - t0:5.0f}s", flush=True)
