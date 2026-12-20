// Small wrapper around the Python backend (web/backend/server.py).
async function call(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch { /* keep the status text */ }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  status: () => call("/api/status"),
  methods: () => call("/api/methods"),
  search: (q) => call(`/api/search?q=${encodeURIComponent(q)}`),
  benchmark: () => call("/api/benchmark"),
  startJob: (body) => call("/api/jobs", { method: "POST", body: JSON.stringify(body) }),
  job: (id) => call(`/api/jobs/${id}`),
  clusters: (id) => call(`/api/jobs/${id}/clusters`, { method: "POST" }),
  downloadUrl: (id, what) => `/api/jobs/${id}/download/${what}`,
};

// Turn pasted text or an uploaded file into a clean list of gene symbols.
export function parseGenes(text) {
  return [...new Set(
    text.replace(/[,;\t|]/g, "\n").split(/\s*\n\s*|\s+/)
      .map((g) => g.trim().toUpperCase().replace(/^"|"$/g, ""))
      .filter((g) => g && /^[A-Z0-9][A-Z0-9\-.]*$/.test(g) && g !== "GENE" && g !== "SYMBOL"),
  )];
}

// ---- uploaded tables (GWAS Catalog, Open Targets, GEO2R, ClinVar exports ...): find the gene column ----
const GENE_RE = /^[A-Z0-9][A-Z0-9-]{1,14}$/;
const NAME_PRIORITY = [/^mapped[ _]?genes?$/i, /^gene\.?symbol$/i, /^(approved[ _]?)?symbol$/i, /^gene[ _]?symbols?$/i,
  /^(gene|genes|gene\(s\)|gene name|target)$/i, /^reported gene/i, /gene/i, /symbol/i];

function splitRow(line, sep) {
  if (sep !== ",") return line.split(sep);
  const out = []; let cur = "", q = false;              // CSV with quoted fields
  for (const ch of line) {
    if (ch === '"') q = !q;
    else if (ch === "," && !q) { out.push(cur); cur = ""; }
    else cur += ch;
  }
  out.push(cur);
  return out;
}

// Returns { genes, column } — column is the header that was used (null for plain lists).
export function parseUpload(raw, fileName = "") {
  const lines = raw.replace(/\r/g, "").split("\n").filter((l) => l.trim());
  const sep = /\.tsv$|\.txt$/i.test(fileName) && lines[0]?.includes("\t") ? "\t"
    : lines[0]?.includes("\t") ? "\t" : lines[0]?.includes(",") ? "," : null;
  if (!sep || lines.length < 2) return { genes: parseGenes(raw), column: null };
  const rows = lines.map((l) => splitRow(l, sep).map((c) => c.trim().replace(/^"|"$/g, "")));
  const header = rows[0];
  const score = (i) => {                                // share of cells that look like gene symbols
    const vals = rows.slice(1, 200).map((r) => (r[i] || "").split(/\s*[-,;/]\s*|\s+/)[0].toUpperCase());
    return vals.filter((v) => GENE_RE.test(v) && !/^\d+$/.test(v)).length / Math.max(1, vals.length);
  };
  let col = -1;
  for (const re of NAME_PRIORITY) {
    col = header.findIndex((h, i) => re.test(h) && score(i) > 0.3);
    if (col >= 0) break;
  }
  if (col < 0) {                                        // no telling header: pick the most gene-like column
    const scores = header.map((_, i) => score(i));
    col = scores.indexOf(Math.max(...scores));
    if (scores[col] < 0.3) return { genes: parseGenes(raw), column: null };
  }
  const cells = rows.slice(1).map((r) => r[col] || "")
    .flatMap((c) => c.split(/\s+-\s+|[,;/]|\s+/))        // "A - B", "A, B", "A///B" -> two genes
    .map((g) => g.trim().toUpperCase())
    .filter((g) => GENE_RE.test(g) && !/^\d+$/.test(g) && !/^(NR|NA|INTERGENIC)$/.test(g));
  return { genes: [...new Set(cells)], column: header[col] };
}

export const fmt =(x, d = 3) => (x === null || x === undefined ? "—" : Number(x).toFixed(d));
