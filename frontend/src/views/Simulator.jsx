import { useMemo, useState } from "react";
import { api } from "../api.js";
import { useApi, Card, Loading, ErrorBox, InfoTip, fmt, fmt1, pct } from "../ui.jsx";
import NodeSearch from "../NodeSearch.jsx";

function Compare({ label, before, after, sub, info }) {
  const delta = after - before;
  const improved = delta < 0;
  return (
    <div className="card kpi">
      <div className="kpi-label">
        {label}
        {info && <InfoTip text={info} />}
      </div>
      <div className="flex acenter gap8 mt8">
        <span className="num" style={{ fontSize: 21, fontWeight: 800, color: "#9a9a9a" }}>
          {fmt(before)}
        </span>
        <span style={{ color: "#c4c1ba" }}>→</span>
        <span
          className="num"
          style={{ fontSize: 27, fontWeight: 800, color: improved ? "#1f8a52" : "#1a1a1a" }}
        >
          {fmt(after)}
        </span>
      </div>
      <div className="kpi-sub" style={{ color: improved ? "#1f8a52" : "#707070" }}>
        {delta === 0 ? "no change" : `${delta < 0 ? "−" : "+"}${fmt(Math.abs(delta))} ${sub || ""}`}
      </div>
    </div>
  );
}

export default function Simulator({ openNode }) {
  const [selected, setSelected] = useState([]);
  const key = useMemo(() => [...selected].sort().join(","), [selected]);

  const { data: risk } = useApi(() => api.risk(), []);
  const { data: sim, err, loading } = useApi(() => api.simulate(selected), [key]);

  const add = (id) => setSelected((s) => (s.includes(id) ? s : [...s, id]));
  const remove = (id) => setSelected((s) => s.filter((x) => x !== id));

  const applyRecommended = () =>
    risk && setSelected(risk.recommendations.map((r) => r.app_id));
  const applyAllSources = () => sim && setSelected(sim.all_sources);

  return (
    <div className="view">
      <div className="view-head">
        <h1>Tokenization What-If Simulator</h1>
        <p>
          Select systems to tokenize (convert PAN → CRN at the source). The
          model re-propagates clear card data across the DAG and shows the
          “clean-stream” effect — which downstream systems leave PCI scope.
        </p>
      </div>

      {/* scenario builder */}
      <Card
        title="Build a tokenization scenario"
        info="Pick which systems to tokenize (convert their PAN output to CRN). The model recomputes which downstream systems still receive clear PAN, the new risk score and which systems leave the CDE entirely. Nothing real is changed — this is a sandbox."
        accent
        className="mb16"
      >
        <div className="flex gap12 wrap acenter mb12">
          <div style={{ minWidth: 260 }}>
            <NodeSearch
              placeholder="Click to browse — type to filter…"
              onPick={(r) => add(r.id)}
            />
          </div>
          <button className="btn btn-gold" onClick={applyRecommended} disabled={!risk}>
            ★ Apply recommended roadmap ({risk?.recommendations.length || 20})
            <InfoTip text="Pre-fills the selection with the model's top 20 highest-impact true-source systems (the priority roadmap). One click to see that scenario's combined effect." />
          </button>
          <button className="btn" onClick={applyAllSources} disabled={!sim}>
            Tokenize all true sources (target)
            <InfoTip text="Selects every true-source system in the enterprise (~160). This is the target state — the maximum safe reduction (~94.5%)." />
          </button>
          {selected.length > 0 && (
            <button className="btn" onClick={() => setSelected([])}>
              Clear
            </button>
          )}
        </div>
        {selected.length === 0 ? (
          <div className="note">
            No systems selected — start from a preset or search above. The
            recommended roadmap is the greedy, highest-impact tokenization
            order.
          </div>
        ) : (
          <div className="chip-list">
            {selected.map((id) => (
              <span key={id} className="chip">
                {id}
                <button onClick={() => remove(id)}>×</button>
              </span>
            ))}
          </div>
        )}
      </Card>

      {loading && <Loading label="Re-propagating clear PAN…" />}
      {err && <ErrorBox message={err} />}

      {sim && !loading && (
        <>
          <div className="grid cols-4 mb16">
            <div className="card kpi">
              <div className="kpi-label">
                Risk Reduction
                <InfoTip text="Percentage drop in total enterprise PCI risk (node weight of in-scope systems + flow weight of clear-PAN edges) under this scenario." />
              </div>
              <div className="kpi-value green">{pct(sim.risk_reduction_pct)}</div>
              <div className="kpi-sub">
                {fmt(sim.before.risk_score)} → {fmt(sim.after.risk_score)}
              </div>
              <div className="kpi-bar" style={{ width: `${Math.min(100, sim.risk_reduction_pct)}%` }} />
            </div>
            <Compare
              label="Systems in PCI Scope"
              before={sim.before.in_scope_systems}
              after={sim.after.in_scope_systems}
              sub="systems"
              info="Count of systems that still hold clear card data — irreducible true sources plus any system still receiving clear PAN downstream."
            />
            <Compare
              label="Clear-PAN Data Flows"
              before={sim.before.clear_pan_edges}
              after={sim.after.clear_pan_edges}
              sub="flows"
              info="Number of edges in the graph still carrying clear PAN (the provider is not tokenized)."
            />
            <div className="card kpi">
              <div className="kpi-label">
                Systems De-scoped
                <InfoTip text="Systems that were exposed in the baseline and now no longer receive any clear PAN — they can leave the CDE." />
              </div>
              <div className="kpi-value">{fmt(sim.systems_descoped)}</div>
              <div className="kpi-sub">
                now receive only CRN — can exit the CDE
              </div>
            </div>
          </div>

          <div className="grid cols-2 mb16">
            <Card title="Scenario outcome">
              <div className="stat">
                <span className="k">Systems tokenized in this scenario</span>
                <span className="v num">{fmt(sim.tokenized.length)}</span>
              </div>
              <div className="stat">
                <span className="k">Clear-PAN flows eliminated</span>
                <span className="v num">{fmt(sim.edges_cleaned)}</span>
              </div>
              <div className="stat">
                <span className="k">Systems removed from PCI scope</span>
                <span className="v num">{fmt(sim.systems_descoped)}</span>
              </div>
              <div className="stat">
                <span className="k">Enterprise risk score</span>
                <span className="v num">
                  {fmt(sim.before.risk_score)} → {fmt(sim.after.risk_score)}
                </span>
              </div>
              {sim.tokenized.length === 0 && (
                <div className="note mt12">
                  This is the current (baseline) state. Apply a preset to see
                  the clean-stream effect.
                </div>
              )}
              {sim.tokenized.length >= sim.all_sources.length &&
                sim.all_sources.length > 0 && (
                  <div className="callout mt12">
                    <b>Target state reached.</b> Every true source emits CRN —
                    this is the maximum safe scope reduction.
                  </div>
                )}
            </Card>

            <Card
              title="Systems that exit the CDE"
              sub={`${fmt(sim.systems_descoped)} systems de-scoped`}
            >
              {sim.descoped_systems.length === 0 ? (
                <div className="empty">No systems de-scoped yet.</div>
              ) : (
                <div className="chip-list" style={{ maxHeight: 210, overflowY: "auto" }}>
                  {sim.descoped_systems.slice(0, 160).map((id) => (
                    <span
                      key={id}
                      className="chip"
                      style={{ cursor: "pointer", background: "#e3f3ea", borderColor: "#bfe2cd" }}
                      onClick={() => openNode(id)}
                    >
                      {id}
                    </span>
                  ))}
                  {sim.descoped_systems.length > 160 && (
                    <span className="chip faint">
                      +{fmt(sim.descoped_systems.length - 160)} more
                    </span>
                  )}
                </div>
              )}
            </Card>
          </div>
        </>
      )}

      {/* priority roadmap */}
      {risk && (
        <Card
          title="Recommended tokenization roadmap"
          sub="Greedy priority order — each step is the highest-impact remaining source"
          gold
        >
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>System</th>
                  <th className="right">Downstream reach</th>
                  <th className="right">Risk reduction</th>
                  <th className="right">Flows cleaned</th>
                  <th className="right">Cumulative</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {risk.recommendations.map((r) => (
                  <tr key={r.app_id}>
                    <td className="num faint">{r.rank}</td>
                    <td>
                      <b>{r.app_id}</b>
                      <div className="faint" style={{ fontSize: 11 }}>
                        {r.app_name?.slice(0, 36)}
                      </div>
                    </td>
                    <td className="right num">{fmt(r.downstream_reach)}</td>
                    <td className="right num">−{fmt(r.risk_reduction)}</td>
                    <td className="right num">{fmt(r.edges_cleaned)}</td>
                    <td className="right num">
                      <b>{pct(r.cumulative_reduction_pct)}</b>
                    </td>
                    <td className="right">
                      <button
                        className="btn btn-sm"
                        onClick={() => add(r.app_id)}
                        disabled={selected.includes(r.app_id)}
                      >
                        {selected.includes(r.app_id) ? "Added" : "+ Add"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
