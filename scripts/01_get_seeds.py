"""
Step 1 - seed genes and independent GWAS genes for every disease.

For each disease in config/diseases.csv:
  * fuse DISEASES (3 channels) + Open Targets with noisy-OR under 5 weightings
  * stable seeds = score >= 0.7 in all 5 weightings (Bonomi et al. 2026)
  * if fewer than 10 are stable -> top 10 by minimum score, flagged 'relaxed'
  * GWAS Catalog genes at p <= 5e-8 (independent test set)

Usage:   python scripts/01_get_seeds.py                 (all diseases in the config)
         python scripts/01_get_seeds.py "Parkinson"     (any disease name -> resolved via Open Targets)
Output:  results/seeds/<disease>.csv, results/seeds_summary.csv
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd                                   # noqa: E402
from netprio import data                              # noqa: E402

OUT = ROOT / "results" / "seeds"
OUT.mkdir(parents=True, exist_ok=True)


def slug(name: str) -> str:
    return name.lower().replace(" ", "_").replace("/", "_")


def process(name: str, ot_id: str, doid: str) -> dict:
    s = data.build_seeds(doid, ot_id)
    g = data.fetch_gwas_genes(ot_id)
    t = s["table"].copy()
    t["seed"] = t.index.isin(s["seeds"])
    t["gwas"] = t.index.isin(g.gene)
    t.to_csv(OUT / f"{slug(name)}.csv")
    g.to_csv(OUT / f"{slug(name)}_gwas.csv", index=False)
    return {"disease": name, "ot_id": ot_id, "doid": doid, "n_stable": s["n_stable"],
            "relaxed": s["relaxed"], "n_seeds": len(s["seeds"]),
            "n_curated": s["source_sizes"]["DISEASES_Knowledge"],
            "n_gwas_exp": s["source_sizes"]["DISEASES_Experiments"],
            "n_textmining": s["source_sizes"]["DISEASES_TextMining"],
            "n_opentargets": s["source_sizes"]["OpenTargets"],
            "n_gwas_genes": len(g), "seeds": ";".join(s["seeds"])}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        d = data.resolve_disease(" ".join(sys.argv[1:]))
        print(d)
        print(process(d["name"], d["ot_id"], d["doid"]))
    else:
        cfg = pd.read_csv(ROOT / "config" / "diseases.csv")
        rows = []
        for r in cfg.itertuples():
            rows.append({**process(r.name, r.ot_id, r.doid), "category": r.category})
            print(f"{r.name:32s} stable={rows[-1]['n_stable']:3d} seeds={rows[-1]['n_seeds']:3d} gwas={rows[-1]['n_gwas_genes']}")
        pd.DataFrame(rows).to_csv(ROOT / "results" / "seeds_summary.csv", index=False)
