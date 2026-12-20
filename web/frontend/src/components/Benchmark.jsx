import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Loader2 } from "lucide-react";
import { api, fmt } from "../api.js";

const TESTS = [
  ["cv", "Cross-validation", "hidden known genes, 14 diseases"],
  ["gwas", "GWAS test", "independent GWAS genes, 14 diseases"],
  ["clinvar", "ClinVar seeds", "rare-variant seeds → GWAS genes, 11 diseases"],
  ["timesplit", "Time split", "genes known before 2019 → genes found later, 12 diseases"],
];
const CAT = { immune: "#f59e0b", neurodegenerative: "#8b7cf6", "neurodevelopmental/psychiatric": "#e87ba4",
  "metabolic/cardiovascular": "#1baf7a", cancer: "#3b82f6" };

export default function Benchmark() {
  const [d, setD] = useState(null);
  const [test, setTest] = useState("gwas");
  const [err, setErr] = useState("");
  useEffect(() => { api.benchmark().then(setD).catch((e) => setErr(e.message)); }, []);
  if (err) return <div className="err">{err}</div>;
  if (!d) return <div style={{ padding: 60, textAlign: "center", color: "#94a3b8" }}><Loader2 className="spin" /></div>;

  const meth = [...d.methods].sort((a, b) => (b[test] ?? 0) - (a[test] ?? 0));
  const lo = test === "cv" ? 0.4 : 0.45, hi = test === "cv" ? 1 : 0.65;
  const pos = (x) => `${Math.max(0, Math.min(1, (x - lo) / (hi - lo))) * 100}%`;
  const dis = [...d.diseases].sort((a, b) => b.gwas - a.gwas);
  const dl = 0.5, dh = 1.0;
  const dpos = (x) => `${((x - dl) / (dh - dl)) * 100}%`;

  return (
    <div>
      <header className="hero" style={{ paddingBottom: 10 }}>
        <span className="eyebrow">Our study · 14 diseases · 6 methods · 4 tests</span>
        <h1>When does network gene prioritization <span className="grad">actually work?</span></h1>
        <p>The numbers behind the app: every method tested on 14 diseases, from data-rich (Parkinson's, breast cancer) to data-poor (dyslexia).</p>
      </header>

      <div className="findings">
        {[
          ["0.925 → 0.605", "Cross-validation overstates discovery", "RWR re-finds hidden known genes almost perfectly, but scores only 0.60 on independent GWAS genes.", "#ef6461"],
          ["RWR", "A plain random walk wins every test", "Best in 12 of 14 diseases on GWAS genes. The more complex DisGraph hybrid ranks fifth.", "#2dd4bf"],
          ["0.66 vs 0.58", "Immune diseases are easiest", "Their genes sit in dense, well-mapped pathways (cytokines, JAK-STAT, HLA). p = 0.001.", "#f59e0b"],
        ].map(([n, h, p, c], i) => (
          <motion.div key={h} className="card finding" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 * i }}>
            <div className="num" style={{ color: c }}>{n}</div><h4>{h}</h4><p>{p}</p>
          </motion.div>
        ))}
      </div>

      <div className="section-title"><h2>Method ranking</h2><p>Mean AUROC over diseases (0.5 = random)</p></div>
      <div className="card card-pad">
        <div className="seg" style={{ flexWrap: "wrap" }}>
          {TESTS.map(([k, l]) => (
            <button key={k} className={test === k ? "on" : ""} onClick={() => setTest(k)}>
              {test === k && <motion.span layoutId="testpill" className="pill" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
              <span>{l}</span>
            </button>
          ))}
        </div>
        <p className="sub" style={{ marginTop: -6 }}>{TESTS.find((t) => t[0] === test)[2]}</p>
        <div className="hbars">
          {meth.map((m, i) => (
            <motion.div key={m.id} layout className="hbar" transition={{ type: "spring", stiffness: 300, damping: 30 }}>
              <span className={`name ${i === 0 ? "win" : ""}`}>{i === 0 ? "★ " : ""}{m.label}</span>
              <div className="track">
                <motion.div className="fill" style={{ background: m.color }} animate={{ width: pos(m[test] ?? lo) }} transition={{ duration: 0.8, ease: "easeOut" }} />
              </div>
              <span className="val">{fmt(m[test])}</span>
            </motion.div>
          ))}
        </div>
        <div className="axis-note"><span>{lo}</span><span>scale {lo} – {hi}</span><span>{hi}</span></div>
      </div>

      <div className="section-title"><h2>Every disease drops on independent genes</h2>
        <p><span style={{ color: "#3b82f6" }}>●</span> cross-validation &nbsp; <span style={{ color: "#f59e0b" }}>●</span> GWAS test (RWR)</p></div>
      <div className="card card-pad">
        {dis.map((x, i) => (
          <motion.div key={x.disease} className="dumb" initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.03 * i }}>
            <div className="lab"><span style={{ color: CAT[x.category] }}>■ </span><b>{x.disease}</b></div>
            <div className="lane">
              <div className="ln" style={{ left: dpos(x.gwas), width: `calc(${dpos(x.cv)} - ${dpos(x.gwas)})` }} />
              <motion.div className="pt" style={{ background: "#f59e0b" }} initial={{ left: dpos(x.cv) }} animate={{ left: dpos(x.gwas) }}
                transition={{ delay: 0.3 + 0.03 * i, duration: 0.9, ease: "easeOut" }} title={`GWAS ${fmt(x.gwas)}`} />
              <div className="pt" style={{ background: "#3b82f6", left: dpos(x.cv) }} title={`CV ${fmt(x.cv)}`} />
            </div>
          </motion.div>
        ))}
        <div className="axis-note" style={{ paddingLeft: 200, paddingRight: 0 }}><span>0.5 = random</span><span>0.75</span><span>1.0</span></div>
        <div className="chips" style={{ marginTop: 16 }}>
          {Object.entries(CAT).map(([k, c]) => <span key={k} className="chip on" style={{ cursor: "default" }}><span className="dot" style={{ background: c }} />{k}</span>)}
        </div>
      </div>
    </div>
  );
}
