import { useEffect, useState } from "react";
import { motion, animate } from "framer-motion";
import { AlertTriangle, Download, Info, Layers, Loader2, Trophy } from "lucide-react";
import { api, fmt } from "../api.js";
import NetworkGraph from "./NetworkGraph.jsx";

function CountUp({ to, decimals = 0 }) {
  const [v, setV] = useState(0);
  useEffect(() => {
    if (to === null || to === undefined || isNaN(to)) return;
    const c = animate(0, to, { duration: 1.1, ease: "easeOut", onUpdate: setV });
    return () => c.stop();
  }, [to]);
  if (to === null || to === undefined) return "—";
  return decimals ? v.toFixed(decimals) : Math.round(v).toLocaleString();
}

const fade = (i = 0) => ({ initial: { opacity: 0, y: 18 }, animate: { opacity: 1, y: 0 }, transition: { delay: 0.08 * i, duration: 0.45 } });

function Bars({ rows, field, best, title, note }) {
  const sorted = [...rows].filter((r) => r[field] !== null).sort((a, b) => b[field] - a[field]);
  const lo = 0.4, hi = 1.0;
  const pos = (x) => `${Math.max(0, Math.min(1, (x - lo) / (hi - lo))) * 100}%`;
  return (
    <div className="card card-pad">
      <h3>{title}</h3>
      <p className="sub">{note}</p>
      <div className="hbars">
        {sorted.map((r, i) => (
          <motion.div key={r.method} className="hbar" {...fade(i)}>
            <span className={`name ${r.method === best ? "win" : ""}`}>{r.method === best ? "★ " : ""}{r.label}</span>
            <div className="track">
              <div className="chance" style={{ left: pos(0.5) }} />
              <motion.div className="fill" style={{ background: r.color, opacity: r.method === best ? 1 : 0.75 }}
                initial={{ width: 0 }} animate={{ width: pos(r[field]) }} transition={{ delay: 0.15 + 0.07 * i, duration: 0.9, ease: "easeOut" }} />
            </div>
            <span className="val">{fmt(r[field])}</span>
          </motion.div>
        ))}
      </div>
      <div className="axis-note"><span>0.4</span><span>0.5 = random</span><span>1.0</span></div>
    </div>
  );
}

function Clusters({ jobId }) {
  const [state, setState] = useState("idle");
  const [data, setData] = useState([]);
  const [err, setErr] = useState("");
  const load = async () => {
    setState("loading");
    try { setData(await api.clusters(jobId)); setState("done"); }
    catch (e) { setErr(e.message); setState("error"); }
  };
  const colors = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#8b7cf6", "#2dd4bf", "#ef6461"];
  return (
    <>
      <div className="section-title">
        <h2>Functional modules</h2>
        <p>Leiden clusters of your genes + the top 100 candidates, each with its most enriched pathway (STRING).</p>
      </div>
      {state === "idle" && (
        <motion.button className="btn primary" onClick={load} whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>
          <Layers size={16} />Find clusters and pathways (~20 s)
        </motion.button>
      )}
      {state === "loading" && <div className="clusters">{[0, 1, 2].map((i) => <div key={i} className="skeleton" />)}</div>}
      {state === "error" && <div className="err"><AlertTriangle size={17} />{err}</div>}
      {state === "done" && (
        <div className="clusters">
          {data.map((c, i) => (
            <motion.div key={c.cluster} className="card cluster" {...fade(i)} style={{ borderTop: `3px solid ${colors[i % colors.length]}` }}>
              <div className="head">
                <b>Cluster {c.cluster}</b>
                <span style={{ color: "#94a3b8", fontSize: 13 }}>{c.size} proteins · {c.n_input} yours</span>
              </div>
              {c.terms.length ? c.terms.map((t, k) => (
                <div key={k} style={{ opacity: k ? 0.7 : 1 }}>
                  <div className="term" style={{ fontSize: k ? 13.5 : 15 }}>{t.term}</div>
                  <div className="fdr">{t.source} · FDR {t.fdr.toExponential(1)}</div>
                </div>
              )) : <div className="term" style={{ color: "#94a3b8" }}>No significant pathway</div>}
              <div className="genes-line">{c.genes.slice(0, 18).join(" · ")}{c.genes.length > 18 ? " …" : ""}</div>
            </motion.div>
          ))}
        </div>
      )}
    </>
  );
}

export default function Results({ job }) {
  const ds = job.dataset || {};
  const best = job.accuracy.find((r) => r.method === job.best);
  const [selected, setSelected] = useState(null);
  const bestScore = best?.[job.score_key];
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
      <div className="section-title">
        <h2>Results for {ds.label}</h2>
        <p>{job.cached ? "Reused from an earlier run" : `Finished in ${job.elapsed?.toFixed(0)} s`}</p>
      </div>

      <div className="stats">
        {[
          ["Input genes", ds.n_input, "#8b7cf6"],
          ["Found in the network", ds.n_in_network, "#2dd4bf"],
          ["Independent GWAS test genes", ds.n_gwas_test, "#f59e0b"],
          ["Algorithms compared", job.accuracy.length, "#3b82f6"],
        ].map(([k, v, c], i) => (
          <motion.div key={k} className="card stat" {...fade(i)}>
            <div className="accent" style={{ background: c }} />
            <div className="v">{v === null || v === undefined ? "n/a" : <CountUp to={v} />}</div>
            <div className="k">{k}</div>
          </motion.div>
        ))}
      </div>

      {ds.relaxed && (
        <motion.div className="note" {...fade(2)}><AlertTriangle size={17} style={{ flex: "none" }} />
          Data-poor disease: only {ds.n_stable} genes are supported by every evidence source, so the 10 best-supported genes were used.
          In our benchmark such gene sets made cross-validation look better than real discovery — trust the GWAS test more.
        </motion.div>
      )}
      {Object.keys(ds.renamed || {}).length > 0 && (
        <motion.div className="note info" {...fade(2)}><Info size={17} style={{ flex: "none" }} />
          Renamed to STRING names: {Object.entries(ds.renamed).map(([a, b]) => `${a} → ${b}`).join(", ")}
        </motion.div>
      )}
      {ds.n_missing > 0 && (
        <motion.div className="note info" {...fade(2)}><Info size={17} style={{ flex: "none" }} />
          Not in the network (ignored): {ds.missing.join(", ")}{ds.n_missing > ds.missing.length ? " …" : ""}
        </motion.div>
      )}

      <motion.div className="card best" {...fade(3)}>
        <div className="trophy"><Trophy size={24} /></div>
        <div>
          <h3>{job.use_gwas ? "Best-performing algorithm on independent GWAS genes" : "Best-performing algorithm in cross-validation"}:{" "}
            <span className="grad">{best?.label}</span></h3>
          <p>
            {job.use_gwas ? "GWAS" : "Cross-validation"} AUROC <b style={{ color: "#eef2f8" }}>{fmt(bestScore)}</b>
            {job.use_gwas ? " on independent GWAS genes" : " on your hidden genes"} — it ranks the candidates below.
            {" "}In our 14-disease benchmark RWR averaged {fmt(job.benchmark?.cv, 2)} in cross-validation but {fmt(job.benchmark?.gwas, 2)} on
            independent genes: a high cross-validation score alone does not promise new discoveries.
          </p>
          <p style={{ fontSize: 13, color: "#8a9ab8" }}>
            {job.use_gwas
              ? "Selected based on AUROC on independent GWAS genes that are not in your input (genes found by a different kind of study), not on cross-validation."
              : "Selected based on cross-validation AUROC on your input genes. This measures recovery of held-out genes, not independently validated gene discovery accuracy."}
          </p>
        </div>
      </motion.div>

      <div className="section-title"><h2>How accurate is each algorithm?</h2><p>Measured on your own dataset. ★ = best.</p></div>
      <div className="note info" style={{ marginTop: -4, marginBottom: 14 }}>
        <Info size={17} style={{ flex: "none" }} />
        AUROC measures how well an algorithm ranks held-out known genes. A score of 0.82 does not mean 82% prediction accuracy.
      </div>
      {!job.use_gwas && (
        <div className="note" style={{ marginTop: 0, marginBottom: 14 }}>
          <AlertTriangle size={17} style={{ flex: "none" }} />
          Independent GWAS validation is unavailable for this dataset. Algorithm selection is based on cross-validation only.
        </div>
      )}
      <div className={job.use_gwas ? "two" : ""}>
        <Bars rows={job.accuracy} field="cv_auroc" best={job.best} title="Re-finding your hidden genes"
          note="Cross-validation: part of your genes is hidden; can the algorithm find them again?" />
        {job.use_gwas && (
          <Bars rows={job.accuracy} field="gwas_auroc" best={job.best} title="Finding independent GWAS genes"
            note="Harder and more realistic: genes from genome-wide association studies that are not in your input." />
        )}
      </div>

      <div className="section-title">
        <h2>Top {job.candidates.length} new candidates</h2>
        <div style={{ display: "flex", gap: 10 }}>
          <a className="btn" href={api.downloadUrl(job.id, "top500")}><Download size={15} />Top 500 (CSV)</a>
          <a className="btn" href={api.downloadUrl(job.id, "accuracy")}><Download size={15} />Accuracy table</a>
        </div>
      </div>
      <div className="two" style={{ alignItems: "start" }}>
        <motion.div className="card" {...fade(1)} style={{ overflow: "hidden" }}>
          <div style={{ maxHeight: 560, overflowY: "auto" }}>
            <table>
              <thead><tr><th>#</th><th>Protein</th><th>Partners</th><th title="How many algorithms also put it in their top 100">Agree</th><th>Linked input genes</th></tr></thead>
              <tbody>
                {job.candidates.map((c, i) => (
                  <motion.tr key={c.gene} className={`clickable ${selected === c.gene ? "sel" : ""}`}
                    onMouseEnter={() => setSelected(c.gene)} onMouseLeave={() => setSelected(null)}
                    initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.03 * i }}>
                    <td><div className={`rank ${c.rank <= 3 ? "top" : ""}`}>{c.rank}</div></td>
                    <td><span className="gene">{c.gene}</span>{c.gwas && <> <span className="badge">GWAS</span></>}</td>
                    <td style={{ color: "#94a3b8" }}>{c.partners}</td>
                    <td><span className="agree" title={`${c.agree} of ${c.agree_of} algorithms`}>
                      {Array.from({ length: c.agree_of }).map((_, k) => <i key={k} className={k < c.agree ? "on" : ""} />)}
                    </span></td>
                    <td>{c.linked.slice(0, 4).map((g) => <span key={g} className="mini-chip">{g}</span>)}{c.linked.length > 4 && <span style={{ color: "#5b6b88", fontSize: 12 }}>+{c.linked.length - 4}</span>}</td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </motion.div>
        <motion.div {...fade(2)}>
          <NetworkGraph network={job.network} highlight={selected} onHover={setSelected} />
        </motion.div>
      </div>

      <Clusters jobId={job.id} />
    </motion.div>
  );
}
