import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, CheckCircle2, Loader2 } from "lucide-react";
import { fmt } from "../api.js";

// Live view while the backend works: progress, step log, and each algorithm's score as soon as it is known.
export default function RunProgress({ job }) {
  const failed = job.status === "error";
  const log = job.log || [];
  return (
    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}>
      <div className="section-title">
        <h2>{failed ? "Something went wrong" : "Analysing your dataset"}</h2>
        <p>{job.elapsed ? `${job.elapsed.toFixed(0)} s` : ""}</p>
      </div>
      {failed ? (
        <div className="err"><AlertTriangle size={17} />{job.error}</div>
      ) : (
        <div className="progress-wrap">
          <div className="card card-pad">
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10, fontSize: 14 }}>
              <b>{job.stage}</b><span style={{ color: "#94a3b8" }}>{Math.round((job.progress || 0) * 100)}%</span>
            </div>
            <div className="bar"><motion.div animate={{ width: `${Math.max(3, (job.progress || 0) * 100)}%` }} transition={{ duration: 0.6 }} /></div>
            <ul className="log">
              <AnimatePresence initial={false}>
                {log.map((l, i) => {
                  const cur = i === log.length - 1;
                  return (
                    <motion.li key={i} className={cur ? "cur" : ""} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}>
                      {cur ? <Loader2 size={15} className="spin" color="#2dd4bf" /> : <CheckCircle2 size={15} color="#2dd4bf" />}
                      {l.text}<span className="t">{l.t.toFixed(1)} s</span>
                    </motion.li>
                  );
                })}
              </AnimatePresence>
            </ul>
          </div>
          <div className="card card-pad">
            <h3>Accuracy so far</h3>
            <p className="sub">Cross-validation AUROC: hide part of the genes and see if the algorithm finds them (0.5 = random).</p>
            <div className="hbars">
              <AnimatePresence>
                {(job.accuracy || []).map((r) => (
                  <motion.div key={r.method} className="hbar" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
                    <span className="name">{r.label}</span>
                    <div className="track">
                      <div className="chance" style={{ left: "50%" }} />
                      <motion.div className="fill" style={{ background: r.color }} initial={{ width: 0 }}
                        animate={{ width: `${(r.cv_auroc || 0) * 100}%` }} transition={{ duration: 0.9, ease: "easeOut" }} />
                    </div>
                    <span className="val">{fmt(r.cv_auroc)}</span>
                  </motion.div>
                ))}
              </AnimatePresence>
              {!(job.accuracy || []).length && <div style={{ color: "#5b6b88", fontSize: 13.5 }}>Waiting for the first algorithm…</div>}
            </div>
          </div>
        </div>
      )}
    </motion.div>
  );
}
