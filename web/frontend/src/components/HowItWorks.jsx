import { motion } from "framer-motion";

const STEPS = [
  ["Your genes", "A disease name (known genes come from DISEASES + Open Targets, fused with noisy-OR) or your own gene list."],
  ["The network", "Genes are placed on the human STRING v12 protein network: 15,882 proteins, 236,712 high-confidence interactions."],
  ["Test every algorithm", "Part of your genes is hidden and each algorithm must find them again. For diseases, independent GWAS genes are a second, harder test."],
  ["Rank and explain", "The most accurate algorithm ranks all proteins. You get the candidates, their links to your genes, the network and pathway clusters."],
];

export default function HowItWorks({ methods }) {
  return (
    <div>
      <header className="hero" style={{ paddingBottom: 10 }}>
        <span className="eyebrow">How it works</span>
        <h1>Four steps from a disease name <span className="grad">to ranked candidates</span></h1>
        <p>Proteins linked to the same disease tend to sit close together in the protein interaction network. Every algorithm
          below uses that idea differently, so the app tests them all on your data instead of trusting one.</p>
      </header>
      <div className="how">
        {STEPS.map(([h, p], i) => (
          <motion.div key={h} className="card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 * i }}>
            <div className="n">{i + 1}</div><h4>{h}</h4><p>{p}</p>
          </motion.div>
        ))}
      </div>
      <div className="section-title"><h2>The algorithms</h2><p>Same input for all: your genes + the network.</p></div>
      <div className="method-list">
        {methods.map((m, i) => (
          <motion.div key={m.id} className="card method-item" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 * i }}>
            <span className="sw" style={{ background: m.color }} />
            <div><b>{m.label}</b><span>{m.what}</span></div>
          </motion.div>
        ))}
      </div>
      <div className="section-title"><h2>How accuracy is measured</h2></div>
      <div className="two">
        <div className="card card-pad">
          <h3>AUROC</h3>
          <p className="sub" style={{ margin: 0 }}>The chance that a true disease gene is ranked above a random other protein. 0.5 = random guessing, 1 = perfect.</p>
        </div>
        <div className="card card-pad">
          <h3>Why two tests?</h3>
          <p className="sub" style={{ margin: 0 }}>Hidden known genes are similar to the ones the algorithm sees, so cross-validation looks easy. Independent GWAS
            genes come from a different kind of evidence and show how well an algorithm discovers something new.</p>
        </div>
      </div>
    </div>
  );
}
