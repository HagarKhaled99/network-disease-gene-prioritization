import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Network } from "lucide-react";
import { api } from "./api.js";
import Background from "./components/Background.jsx";
import InputPanel from "./components/InputPanel.jsx";
import RunProgress from "./components/RunProgress.jsx";
import Results from "./components/Results.jsx";
import Benchmark from "./components/Benchmark.jsx";
import HowItWorks from "./components/HowItWorks.jsx";

const TABS = [
  ["analyze", "Analyze"],
  ["benchmark", "Benchmark"],
  ["how", "How it works"],
];

export default function App() {
  const [tab, setTab] = useState("analyze");
  const [status, setStatus] = useState(null);
  const [methods, setMethods] = useState([]);
  const [job, setJob] = useState(null);        // live job object from the backend
  const [error, setError] = useState("");
  const timer = useRef(null);
  const resultsRef = useRef(null);

  // network status (the backend loads the 16,000-protein network in the background)
  useEffect(() => {
    let alive = true;
    const poll = async () => {
      try {
        const s = await api.status();
        if (!alive) return;
        setStatus(s);
        if (!s.ready) setTimeout(poll, 1500);
      } catch {
        if (alive) setTimeout(poll, 2500);
      }
    };
    poll();
    api.methods().then(setMethods).catch(() => {});
    return () => { alive = false; };
  }, []);

  const run = async (body) => {
    setError("");
    clearTimeout(timer.current);
    try {
      const { id } = await api.startJob(body);
      setJob({ id, status: "running", progress: 0, stage: "Starting", log: [], accuracy: [] });
      const tick = async () => {
        try {
          const j = await api.job(id);
          setJob(j);
          if (j.status === "running") timer.current = setTimeout(tick, 700);
          if (j.status === "done") setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth" }), 250);
        } catch (e) {
          setError(e.message);
        }
      };
      tick();
      setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 150);
    } catch (e) {
      setError(e.message);
    }
  };

  const running = job?.status === "running";

  return (
    <>
      <Background />
      <div className="glow a" />
      <div className="glow b" />
      <div className="page">
        <nav className="nav">
          <div className="brand">
            <div className="brand-logo"><Network size={18} color="#2dd4bf" /></div>
            Disease Network Explorer
          </div>
          <div className="tabs">
            {TABS.map(([k, label]) => (
              <button key={k} className={`tab ${tab === k ? "active" : ""}`} onClick={() => setTab(k)}>
                {tab === k && <motion.span layoutId="tabpill" className="tab-pill" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                {label}
              </button>
            ))}
          </div>
          <div className={`status-dot ${status?.ready ? "ok" : ""}`}>
            <i />
            {status?.ready ? `${status.proteins.toLocaleString()} proteins loaded` : "Loading network…"}
          </div>
        </nav>

        <AnimatePresence mode="wait">
          {tab === "analyze" && (
            <motion.div key="analyze" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.35 }}>
              <header className="hero">
                <motion.span className="eyebrow" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
                  Protein network · 7 algorithms · tested on your data
                </motion.span>
                <motion.h1 initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 }}>
                  Find the next disease genes, <span className="grad">and know how far to trust them.</span>
                </motion.h1>
                <motion.p initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.16 }}>
                  Enter a disease or your own gene list. Every algorithm is tested on your dataset, the most accurate one
                  ranks all 15,882 human proteins, and you get the candidates, their network and their pathways.
                </motion.p>
                <motion.div className="hero-stats" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
                  <div><b>15,882</b><span>human proteins (STRING v12)</span></div>
                  <div><b>7</b><span>algorithms compared</span></div>
                  <div><b>14</b><span>diseases benchmarked</span></div>
                </motion.div>
              </header>

              <InputPanel methods={methods} onRun={run} running={running} ready={status?.ready} error={error} />

              <div ref={resultsRef} style={{ scrollMarginTop: 20 }}>
                <AnimatePresence>
                  {job && job.status !== "done" && (
                    <RunProgress key="progress" job={job} methods={methods} />
                  )}
                </AnimatePresence>
                {job?.status === "done" && <Results key={job.id} job={job} methods={methods} />}
              </div>
            </motion.div>
          )}
          {tab === "benchmark" && (
            <motion.div key="bench" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.35 }}>
              <Benchmark />
            </motion.div>
          )}
          {tab === "how" && (
            <motion.div key="how" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.35 }}>
              <HowItWorks methods={methods} />
            </motion.div>
          )}
        </AnimatePresence>

        <footer className="footer">
          <span>Hagar Khaled · MennatAllah Hussien · Shahd Rafaat — Bioinformatics course project 2026</span>
          <span>Data: Open Targets · DISEASES · STRING v12 · GWAS Catalog. For research and teaching, not clinical use.</span>
        </footer>
      </div>
    </>
  );
}
