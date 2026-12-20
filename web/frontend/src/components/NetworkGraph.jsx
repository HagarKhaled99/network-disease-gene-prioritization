import { useEffect, useMemo, useRef, useState } from "react";
import { forceCenter, forceCollide, forceLink, forceManyBody, forceSimulation, forceX, forceY } from "d3-force";
import { Maximize2, Minus, Plus } from "lucide-react";

const INPUT = "#3b82f6";
const CAND = "#f59e0b";

// Force-directed picture of your genes (blue) and the top candidates (orange).
// Drag a protein to move it, drag the background to pan, scroll to zoom, hover to see its links.
export default function NetworkGraph({ network, highlight, onHover }) {
  const box = useRef(null);
  const [size, setSize] = useState({ w: 600, h: 520 });
  const [, setTick] = useState(0);
  const [view, setView] = useState({ x: 0, y: 0, k: 1 });
  const [hover, setHover] = useState(null);
  const sim = useRef(null);
  const drag = useRef(null);
  const fitRef = useRef(null);

  const { nodes, links, adj } = useMemo(() => {
    // start on a circle so the very first frame already has positions; links point at the node objects
    const nodes = network.nodes.map((n, i, a) => ({ ...n, x: 300 + 160 * Math.cos((2 * Math.PI * i) / a.length),
      y: 260 + 160 * Math.sin((2 * Math.PI * i) / a.length) }));
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const links = network.links.filter((l) => byId.has(l.source) && byId.has(l.target))
      .map((l) => ({ source: byId.get(l.source), target: byId.get(l.target) }));
    const adj = new Map(nodes.map((n) => [n.id, new Set()]));
    links.forEach((l) => { adj.get(l.source.id).add(l.target.id); adj.get(l.target.id).add(l.source.id); });
    return { nodes, links, adj };
  }, [network]);

  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setSize({ w: e.contentRect.width, h: e.contentRect.height }));
    ro.observe(box.current);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    const { w, h } = size;
    // zoom so that every protein is visible once the layout has settled
    const fit = () => {
      if (!nodes.length) return;
      const xs = nodes.map((n) => n.x), ys = nodes.map((n) => n.y);
      const x0 = Math.min(...xs) - 30, x1 = Math.max(...xs) + 30, y0 = Math.min(...ys) - 34, y1 = Math.max(...ys) + 24;
      const k = Math.min(1.4, (w - 30) / (x1 - x0), (h - 70) / (y1 - y0));
      setView({ k, x: w / 2 - ((x0 + x1) / 2) * k, y: (h - 40) / 2 - ((y0 + y1) / 2) * k });
    };
    fitRef.current = fit;
    let ticks = 0;
    const s = forceSimulation(nodes)
      .force("link", forceLink(links).id((d) => d.id).distance(58).strength(0.35))
      .force("charge", forceManyBody().strength(-170))
      .force("center", forceCenter(w / 2, h / 2))
      .force("x", forceX(w / 2).strength(0.05))
      .force("y", forceY(h / 2).strength(0.07))
      .force("collide", forceCollide().radius((d) => r(d) + 6))
      .alpha(1).alphaDecay(0.03)
      .on("tick", () => { setTick((t) => t + 1); if (++ticks === 90) fit(); })
      .on("end", fit);
    sim.current = s;
    return () => s.stop();
  }, [nodes, links, size.w, size.h]);

  const r = (d) => (d.type === "candidate" ? 9 + (d.rank <= 3 ? 3 : 0) : 6.5);
  const focus = hover || highlight;
  const near = focus ? adj.get(focus) || new Set() : null;
  const isOn = (id) => !focus || id === focus || near.has(id);

  const toGraph = (e) => {
    const rect = box.current.getBoundingClientRect();
    return { x: (e.clientX - rect.left - view.x) / view.k, y: (e.clientY - rect.top - view.y) / view.k };
  };
  const onDown = (e, node) => {
    e.stopPropagation();
    e.currentTarget.setPointerCapture?.(e.pointerId);
    if (node) {
      drag.current = { node };
      sim.current.alphaTarget(0.3).restart();
      node.fx = node.x; node.fy = node.y;
    } else {
      drag.current = { pan: true, sx: e.clientX - view.x, sy: e.clientY - view.y };
    }
  };
  const onMove = (e) => {
    const d = drag.current;
    if (!d) return;
    if (d.node) { const p = toGraph(e); d.node.fx = p.x; d.node.fy = p.y; }
    else setView((v) => ({ ...v, x: e.clientX - d.sx, y: e.clientY - d.sy }));
  };
  const onUp = () => {
    const d = drag.current;
    if (d?.node) { sim.current.alphaTarget(0); d.node.fx = null; d.node.fy = null; }
    drag.current = null;
  };
  const zoom = (f, cx = size.w / 2, cy = size.h / 2) =>
    setView((v) => {
      const k = Math.max(0.35, Math.min(3, v.k * f));
      return { k, x: cx - ((cx - v.x) * k) / v.k, y: cy - ((cy - v.y) * k) / v.k };
    });
  const onWheel = (e) => {
    const rect = box.current.getBoundingClientRect();
    zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12, e.clientX - rect.left, e.clientY - rect.top);
  };
  useEffect(() => {        // stop the page from scrolling while zooming the picture
    const el = box.current;
    const block = (e) => e.preventDefault();
    el.addEventListener("wheel", block, { passive: false });
    return () => el.removeEventListener("wheel", block);
  }, []);

  const tipNode = focus ? nodes.find((n) => n.id === focus) : null;

  return (
    <div className="graph-box" ref={box}>
      <svg onPointerDown={(e) => onDown(e, null)} onPointerMove={onMove} onPointerUp={onUp} onPointerLeave={onUp} onWheel={onWheel}>
        <defs>
          <radialGradient id="gc" cx="35%" cy="35%"><stop offset="0%" stopColor="#ffd88a" /><stop offset="100%" stopColor={CAND} /></radialGradient>
          <radialGradient id="gi" cx="35%" cy="35%"><stop offset="0%" stopColor="#9cc3ff" /><stop offset="100%" stopColor={INPUT} /></radialGradient>
          <filter id="glow"><feGaussianBlur stdDeviation="3.5" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        <g transform={`translate(${view.x},${view.y}) scale(${view.k})`}>
          {links.map((l, i) => {
            const on = focus && (l.source.id === focus || l.target.id === focus);
            return (
              <line key={i} x1={l.source.x} y1={l.source.y} x2={l.target.x} y2={l.target.y}
                stroke={on ? "#2dd4bf" : "#3a4b6e"} strokeOpacity={focus ? (on ? 0.95 : 0.08) : 0.45} strokeWidth={on ? 1.8 : 1} />
            );
          })}
          {nodes.map((n) => {
            const on = isOn(n.id);
            const cand = n.type === "candidate";
            return (
              <g key={n.id} transform={`translate(${n.x},${n.y})`} style={{ cursor: "pointer", opacity: on ? 1 : 0.18, transition: "opacity .2s" }}
                onPointerDown={(e) => onDown(e, n)} onMouseEnter={() => { setHover(n.id); onHover?.(n.id); }}
                onMouseLeave={() => { setHover(null); onHover?.(null); }}>
                {focus === n.id && <circle r={r(n) + 7} fill="none" stroke="#2dd4bf" strokeOpacity={0.6} strokeWidth={2} />}
                <circle r={r(n)} fill={cand ? "url(#gc)" : "url(#gi)"} filter={cand ? "url(#glow)" : undefined}
                  stroke="#0a1120" strokeWidth={1.5} />
                <text y={-r(n) - 5} textAnchor="middle" fontSize={cand ? 11 : 9.5} fontWeight={cand ? 700 : 500}
                  fill={cand ? "#ffe2a8" : "#b9cdf2"} style={{ pointerEvents: "none", paintOrder: "stroke" }}
                  stroke="#070d1a" strokeWidth={3}>{n.id}</text>
              </g>
            );
          })}
        </g>
      </svg>
      {tipNode && (
        <div className="tooltip" style={{ left: Math.min(size.w - 190, tipNode.x * view.k + view.x + 14), top: Math.max(8, tipNode.y * view.k + view.y - 54) }}>
          <b>{tipNode.id}</b> · {tipNode.type === "candidate" ? `candidate #${tipNode.rank}` : "your gene"}<br />
          <span style={{ color: "#94a3b8" }}>{tipNode.degree} partners in STRING · {adj.get(tipNode.id)?.size || 0} links here</span>
        </div>
      )}
      <div className="graph-tools">
        <button className="icon-btn" onClick={() => zoom(1.2)} title="Zoom in"><Plus size={16} /></button>
        <button className="icon-btn" onClick={() => zoom(1 / 1.2)} title="Zoom out"><Minus size={16} /></button>
        <button className="icon-btn" onClick={() => fitRef.current?.()} title="Fit all proteins"><Maximize2 size={15} /></button>
      </div>
      <div className="legend">
        <span><i style={{ background: INPUT }} />your genes</span>
        <span><i style={{ background: CAND }} />new candidates</span>
        <span style={{ color: "#5b6b88" }}>drag · scroll to zoom · hover</span>
      </div>
    </div>
  );
}
