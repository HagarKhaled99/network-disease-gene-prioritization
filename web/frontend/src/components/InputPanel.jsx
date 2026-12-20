import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, Dna, FileUp, Loader2, Play, Search, Sparkles, Stethoscope } from "lucide-react";
import { api, parseGenes, parseUpload } from "../api.js";

const EXAMPLE = "LRRK2, SNCA, PRKN, PINK1, PARK7, GBA1, VPS35, ATP13A2, DNAJC6, FBXO7, PLA2G6, SYNJ1, UCHL1, MAPT";

export default function InputPanel({ methods, onRun, running, ready, error }) {
  const [mode, setMode] = useState("disease");
  const [q, setQ] = useState("Parkinson disease");
  const [hits, setHits] = useState([]);
  const [searching, setSearching] = useState(false);
  const [open, setOpen] = useState(false);
  const [disease, setDisease] = useState(null);
  const [text, setText] = useState(EXAMPLE);
  const [label, setLabel] = useState("my gene list");
  const [chosen, setChosen] = useState(null);
  const [folds, setFolds] = useState(5);
  const [topN, setTopN] = useState(15);
  const fileRef = useRef(null);
  const [uploadNote, setUploadNote] = useState("");

  useEffect(() => { if (methods.length && !chosen) setChosen(methods.map((m) => m.id)); }, [methods, chosen]);

  // debounced disease search
  useEffect(() => {
    if (mode !== "disease" || q.trim().length < 3 || (disease && disease.name === q)) return;
    setSearching(true);
    const t = setTimeout(async () => {
      try { const h = await api.search(q); setHits(h); setOpen(true); }
      catch { setHits([]); }
      finally { setSearching(false); }
    }, 380);
    return () => clearTimeout(t);
  }, [q, mode]);

  // pick the first exact match automatically on first load
  useEffect(() => {
    if (!disease && hits.length) {
      const exact = hits.find((h) => h.name.toLowerCase() === q.toLowerCase());
      if (exact) { setDisease(exact); setOpen(false); }
    }
  }, [hits]);

  const genes = useMemo(() => parseGenes(text), [text]);
  const readFile = async (file) => {
    if (!file) return;
    const raw = await file.text();
    const { genes: g, column } = parseUpload(raw, file.name);
    setText(g.join(", "));
    setLabel(file.name.replace(/\.[^.]+$/, ""));
    setUploadNote(column ? `${g.length} genes read from the column "${column}" of ${file.name}`
      : `${g.length} genes read from ${file.name}`);
  };

  const canRun = ready && !running && chosen?.length &&
    (mode === "disease" ? !!disease : genes.length >= 6);

  const submit = () => {
    if (!canRun) return;
    onRun(mode === "disease"
      ? { mode, label: disease.name, doid: disease.doid, ot_id: disease.ot_id, methods: chosen, folds, top_n: topN }
      : { mode, label: label || "my gene list", genes, methods: chosen, folds, top_n: topN });
  };

  const toggle = (id) => setChosen((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]));

  return (
    <motion.div className="input-grid" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
      {/* ---------------- dataset */}
      <div className="card card-pad">
        <h3>1 · Your dataset</h3>
        <p className="sub">A disease name (known genes are collected for you) or any gene list you have.</p>
        <div className="seg">
          {[["disease", "Disease name", Stethoscope], ["genes", "My gene list", Dna]].map(([k, l, Icon]) => (
            <button key={k} className={mode === k ? "on" : ""} onClick={() => setMode(k)}>
              {mode === k && <motion.span layoutId="segpill" className="pill" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
              <Icon size={15} /><span>{l}</span>
            </button>
          ))}
        </div>

        <AnimatePresence mode="wait">
          {mode === "disease" ? (
            <motion.div key="d" initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 10 }}>
              <div className="label">Disease</div>
              <div className="field">
                <Search size={17} className="icon" />
                <input className="input" value={q} placeholder="e.g. asthma, Crohn disease, schizophrenia"
                  onChange={(e) => { setQ(e.target.value); setDisease(null); }}
                  onFocus={() => hits.length && setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)} />
                {searching && <Loader2 size={16} className="spin" style={{ position: "absolute", right: 14, top: 15, color: "#5b6b88" }} />}
                <AnimatePresence>
                  {open && hits.length > 0 && (
                    <motion.div className="dropdown" initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }}>
                      {hits.map((h) => (
                        <button key={h.ot_id} onMouseDown={() => { setDisease(h); setQ(h.name); setOpen(false); }}>
                          <span>{h.name}</span><small>{h.ot_id} · {h.doid}</small>
                        </button>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
              <AnimatePresence>
                {disease && (
                  <motion.div className="chosen" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}>
                    <CheckCircle2 size={18} color="#2dd4bf" />
                    <div><b>{disease.name}</b><br /><small>{disease.ot_id} · {disease.doid} — known genes from DISEASES + Open Targets; GWAS Catalog genes as an independent test</small></div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          ) : (
            <motion.div key="g" initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -10 }}
              onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); readFile(e.dataTransfer.files[0]); }}>
              <div className="label">Gene symbols</div>
              <textarea className="textarea" value={text} onChange={(e) => { setText(e.target.value); setUploadNote(""); }}
                placeholder="Paste gene symbols (comma, space or one per line), or drop a .txt / .csv file here" />
              <div className="dropzone">
                <span><b style={{ color: genes.length >= 6 ? "#2dd4bf" : "#f59e0b" }}>{genes.length}</b> genes recognised{genes.length < 6 && " · at least 6 needed"}</span>
                <span style={{ display: "flex", gap: 16 }}>
                  <button className="link-btn" onClick={() => setText(EXAMPLE)}><Sparkles size={14} />Example</button>
                  <button className="link-btn" onClick={() => fileRef.current.click()}><FileUp size={14} />Upload file</button>
                  <input ref={fileRef} type="file" accept=".txt,.csv,.tsv,.tab" hidden onChange={(e) => readFile(e.target.files[0])} />
                </span>
              </div>
              {uploadNote && <div style={{ marginTop: 10, fontSize: 13, color: "#2dd4bf" }}>✓ {uploadNote}</div>}
              <input className="text-input" value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Name of this dataset" />
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* ---------------- algorithms */}
      <div className="card card-pad">
        <h3>2 · Algorithms</h3>
        <p className="sub">Each one is tested on your data; the most accurate one ranks the candidates.</p>
        <div className="chips">
          {methods.map((m) => (
            <motion.button key={m.id} whileTap={{ scale: 0.95 }} className={`chip ${chosen?.includes(m.id) ? "on" : ""}`}
              onClick={() => toggle(m.id)} title={m.what}>
              <span className="dot" style={{ background: chosen?.includes(m.id) ? m.color : "#2c3c5e" }} />{m.label}
            </motion.button>
          ))}
        </div>
        <div className="row">
          <div>
            <div className="label">Cross-validation folds</div>
            <div className="small-seg">
              {[3, 5].map((k) => <button key={k} className={folds === k ? "on" : ""} onClick={() => setFolds(k)}>{k}-fold</button>)}
            </div>
          </div>
          <div>
            <div className="label">Top candidates · {topN}</div>
            <input type="range" className="range" min={5} max={50} value={topN} onChange={(e) => setTopN(+e.target.value)} />
          </div>
        </div>
        <motion.button className="run-btn" disabled={!canRun} onClick={submit} whileHover={canRun ? { scale: 1.015 } : {}} whileTap={canRun ? { scale: 0.985 } : {}}>
          {running ? <Loader2 size={18} className="spin" /> : <Play size={18} fill="currentColor" />}
          {running ? "Running…" : !ready ? "Loading the protein network…" : "Run analysis"}
        </motion.button>
        <div className="hint">All 7 algorithms take about 2–4 minutes (DIAMOnD is the slowest). Re-running the same dataset is instant.</div>
        {error && <div className="err"><AlertTriangle size={17} />{error}</div>}
      </div>
    </motion.div>
  );
}
