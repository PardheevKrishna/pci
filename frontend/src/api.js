// Thin client for the PCI DataFlow API.
async function j(url, opts) {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error(`${r.status} — ${url}`);
  return r.json();
}
const post = (url, body) =>
  j(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const api = {
  overview: () => j("/api/overview"),
  graph: (mode = "top", focus = null, limit = 140) =>
    j(`/api/graph?mode=${mode}&limit=${limit}${focus ? `&focus=${encodeURIComponent(focus)}` : ""}`),
  node: (id) => j(`/api/nodes/${encodeURIComponent(id)}`),
  search: (q) => j(`/api/search?q=${encodeURIComponent(q)}&limit=60`),
  heavyHitters: (by = "influence", limit = 25) =>
    j(`/api/heavy-hitters?by=${by}&limit=${limit}`),
  risk: () => j("/api/risk"),
  simulate: (tokenized) => post("/api/simulate", { tokenized }),
  dag: () => j("/api/dag"),
  leakage: () => j("/api/leakage"),
  signals: () => j("/api/signals"),
  lineage: (s, t) =>
    j(`/api/lineage?source=${encodeURIComponent(s)}&target=${encodeURIComponent(t)}`),
  report: () => j("/api/report"),
};
