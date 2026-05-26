import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useApi, Card, Loading, ErrorBox, ScopeBadge, InfoTip, fmt, fmt1 } from "../ui.jsx";
import GraphCanvas from "../GraphCanvas.jsx";
import NodeSearch from "../NodeSearch.jsx";

const MODES = [
  { id: "sources", label: "PCI sources & flow" },
  { id: "top", label: "Most connected" },
  { id: "all", label: "All systems" },
  { id: "focus", label: "Focused" },
];
const MODE_INFO =
  "PCI sources & flow — ~38 nodes: true PAN sources and their immediate consumers. " +
  "Most connected — ~30 nodes: the highest-influence hubs. " +
  "All systems — every system in the graph (large, force-directed). " +
  "Focused — the neighbourhood of one chosen system.";

export default function GraphExplorer({ focus, clearFocus, openNode }) {
  const [mode, setMode] = useState("sources");
  const [focusId, setFocusId] = useState(null);
  const [selected, setSelected] = useState(null);
  const [graph, setGraph] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const cache = useRef({});

  // a system opened from another view -> centre on it
  useEffect(() => {
    if (focus) {
      setMode("focus");
      setFocusId(focus);
      setSelected(focus);
      clearFocus();
    }
  }, [focus, clearFocus]);

  // load (and cache) the graph for the current view
  useEffect(() => {
    const key = `${mode}:${focusId || ""}`;
    if (cache.current[key]) {
      setGraph(cache.current[key]);
      return undefined;
    }
    let live = true;
    setBusy(true);
    setErr(null);
    const req =
      mode === "focus" && focusId
        ? api.graph("ego", focusId, 44)
        : mode === "top"
        ? api.graph("top", null, 30)
        : mode === "all"
        ? api.graph("all", null, 140)
        : api.graph("sources", null, 38);
    req
      .then((d) => {
        if (live) {
          cache.current[key] = d;
          setGraph(d);
        }
      })
      .catch((e) => live && setErr(e.message))
      .finally(() => live && setBusy(false));
    return () => {
      live = false;
    };
  }, [mode, focusId]);

  const { data: detail } = useApi(
    () => (selected ? api.node(selected) : Promise.resolve(null)),
    [selected]
  );

  const focusOn = (id) => {
    setMode("focus");
    setFocusId(id);
    setSelected(id);
  };

  return (
    <div className="view">
      <div className="view-head">
        <h1>PCI Data-Flow Graph Explorer</h1>
        <p>
          Arrows point the way PCI data flows (provider → consumer). Node colour
          shows scope; solid edges are authoritative BAM metadata, dashed are
          inferred. Click any system to inspect it; pick a system to centre the
          neighbourhood on it.
        </p>
      </div>

      <div className="explorer">
        <Card className="explorer-graph">
          <div className="explorer-toolbar">
            <div className="flex acenter gap8">
              <div className="seg">
                {MODES.map((m) => (
                  <button
                    key={m.id}
                    className={mode === m.id ? "on" : ""}
                    onClick={() => setMode(m.id)}
                    disabled={m.id === "focus" && !focusId}
                  >
                    {m.label}
                  </button>
                ))}
              </div>
              <InfoTip text={MODE_INFO} />
            </div>
            <div className="grow" style={{ minWidth: 210 }}>
              <NodeSearch
                placeholder="Search a system to centre on…"
                onPick={(r) => focusOn(r.id)}
              />
            </div>
            {busy && <span className="muted" style={{ fontSize: 12 }}>updating…</span>}
            {graph && (
              <span className="tag nowrap">
                {fmt(graph.shown)} of {fmt(graph.total)} systems
              </span>
            )}
          </div>
          <div className="explorer-canvas">
            {err && <ErrorBox message={err} />}
            {!graph && !err && <Loading label="Laying out graph…" />}
            {graph && !err && (
              <GraphCanvas
                nodes={graph.nodes}
                edges={graph.edges}
                onNodeClick={setSelected}
                selectedId={selected}
              />
            )}
          </div>
        </Card>

        <div className="side-panel">
          {detail && !detail.error ? (
            <NodeDetail detail={detail} onFocus={focusOn} />
          ) : (
            <InfluencePanel onPick={focusOn} />
          )}
        </div>
      </div>
    </div>
  );
}

/* ---- influence ranking (shown when no node is selected) --------------- */
const RANK_METRICS = [
  { id: "downstream_reach", label: "Downstream reach" },
  { id: "out_degree", label: "Direct consumers" },
  { id: "influence", label: "Influence score" },
  { id: "betweenness", label: "Betweenness" },
];

function InfluencePanel({ onPick }) {
  const [by, setBy] = useState("downstream_reach");
  const { data, loading } = useApi(() => api.heavyHitters(by, 14), [by]);
  return (
    <Card title="Most influential systems" sub="Click to centre the graph">
      <select className="select mb12" value={by} onChange={(e) => setBy(e.target.value)}>
        {RANK_METRICS.map((m) => (
          <option key={m.id} value={m.id}>
            Rank by — {m.label}
          </option>
        ))}
      </select>
      {loading && <div className="muted">Ranking…</div>}
      {data &&
        data.rows.map((r, i) => (
          <div className="rank-item" key={r.id} onClick={() => onPick(r.id)}>
            <span className="rk num">{i + 1}</span>
            <b>{r.id}</b>
            <ScopeBadge cls={r.scope_class} />
            <span className="rv num">
              {by === "betweenness" ? fmt1(r[by] * 1000) : fmt(r[by])}
            </span>
          </div>
        ))}
      <div className="legend mt16">
        <span><span className="dot" style={{ background: "#d71e28" }} /> True source</span>
        <span><span className="dot" style={{ background: "#e8833a" }} /> In scope</span>
        <span><span className="dot" style={{ background: "#7faa8c" }} /> Out of scope</span>
      </div>
      <div className="legend mt8">
        <span>──── BAM metadata</span>
        <span>– – – Inferred</span>
        <span style={{ color: "#f2a900" }}>···· Back-edge</span>
      </div>
    </Card>
  );
}

/* ---- selected-node detail (includes upstream / downstream lineage) ---- */
function NodeDetail({ detail, onFocus }) {
  const b = detail.brief;
  const r = detail.risk;
  const m = detail.metrics;
  const bam = detail.bam;
  return (
    <Card title={b.id} sub={b.name} accent right={<ScopeBadge cls={b.scope_class} />}>
      <div className="flex gap8 wrap mb12">
        {r.true_source && <span className="badge badge-source">True source</span>}
        {r.is_leak_node && <span className="badge badge-inferred">Splunk leak</span>}
        {r.emits_clear_pan && <span className="badge badge-high">Emits clear PAN</span>}
        {!b.in_bam && <span className="badge badge-high">Not in BAM</span>}
      </div>

      {r.exposed && (
        <>
          <div className="card-sub mb8">
            Risk weight — <b>{fmt1(r.risk_weight)}</b> points
          </div>
          {r.weight_breakdown.map((f) => (
            <div className="factor" key={f.factor}>
              <span>{f.factor}</span>
              <span className="pts">+{f.points}</span>
            </div>
          ))}
        </>
      )}

      <div className="card-sub mt16 mb8">Lineage &amp; influence</div>
      <div className="stat"><span className="k">Downstream reach</span><span className="v num">{fmt(m.downstream_reach)}</span></div>
      <div className="stat"><span className="k">Upstream reach</span><span className="v num">{fmt(m.upstream_reach)}</span></div>
      <div className="stat"><span className="k">Direct consumers</span><span className="v num">{fmt(detail.consumer_count)}</span></div>
      <div className="stat"><span className="k">Direct providers</span><span className="v num">{fmt(detail.provider_count)}</span></div>

      {bam && (
        <>
          <div className="card-sub mt16 mb8">BAM attestation</div>
          <div className="stat"><span className="k">Business group</span><span className="v" style={{ fontSize: 12 }}>{bam.business_group || "—"}</span></div>
          <div className="stat"><span className="k">Processes / transmits PAN</span><span className="v">{bam.pan_process ? "Yes" : "No"}</span></div>
          <div className="stat"><span className="k">Stores clear PAN</span><span className="v">{bam.pan_store ? "Yes" : "No"}</span></div>
          <div className="stat"><span className="k">PAN in clear-text logs</span><span className="v">{bam.pan_in_logs ? "Yes" : "No"}</span></div>
        </>
      )}

      {detail.providers.length > 0 && (
        <>
          <div className="card-sub mt16 mb8">Receives PAN from ({detail.provider_count})</div>
          <div className="chip-list">
            {detail.providers.slice(0, 10).map((c) => (
              <span key={c.id} className="chip" style={{ cursor: "pointer" }} onClick={() => onFocus(c.id)}>
                {c.id}
              </span>
            ))}
          </div>
        </>
      )}
      {detail.consumers.length > 0 && (
        <>
          <div className="card-sub mt16 mb8">Sends data to ({detail.consumer_count})</div>
          <div className="chip-list">
            {detail.consumers.slice(0, 10).map((c) => (
              <span key={c.id} className="chip" style={{ cursor: "pointer" }} onClick={() => onFocus(c.id)}>
                {c.id}
              </span>
            ))}
          </div>
        </>
      )}

      <button className="btn btn-primary mt16" onClick={() => onFocus(b.id)}>
        Centre graph on {b.id}
      </button>
    </Card>
  );
}
