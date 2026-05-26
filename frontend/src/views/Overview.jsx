import { api } from "../api.js";
import {
  useApi, Card, Kpi, Loading, ErrorBox, ScopeBadge, Meter, fmt, fmt1, pct,
} from "../ui.jsx";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";

const DS_LABELS = {
  DS1: "PCI ↔ PCI dependencies",
  DS2: "PCI downstream dependencies",
  DS3: "PCI upstream dependencies",
  DS4: "BAM application inventory",
  DS5: "CDE end-state survey",
  DS6: "Splunk PAN-in-logs findings",
};

export default function Overview({ openNode, goTo }) {
  const { data, err, loading } = useApi(
    () => Promise.all([api.overview(), api.risk()]),
    []
  );
  if (loading) return <Loading />;
  if (err) return <ErrorBox message={err} />;
  const [ov, rk] = data;
  const t = ov.totals;
  const s = ov.scope;
  const tg = ov.target;
  const dag = ov.dag;
  const reducibleShare = Math.round((s.reducible_systems / s.in_scope_systems) * 100);

  return (
    <div className="view">
      <div className="view-head">
        <h1>PCI Cardholder-Data Exposure — Current State</h1>
        <p>
          A current-state, explainable view of how PCI (cardholder) data moves
          across {fmt(t.systems)} enterprise systems — and where tokenizing the
          true source systems removes the most scope and risk.
        </p>
      </div>

      {/* headline KPIs */}
      <div className="grid cols-4 mb16">
        <Kpi
          label="Current PCI Risk Score"
          value={fmt(s.risk_score)}
          tone="red"
          sub={`${fmt(s.node_risk)} system + ${fmt(s.flow_risk)} data-flow`}
          info="Sum of (a) a per-system weight for every system currently holding clear PAN and (b) a per-edge weight for every dependency still carrying clear PAN. Higher = more exposure."
        />
        <Kpi
          label="Systems in PCI / CDE Scope"
          value={fmt(s.in_scope_systems)}
          sub={`${fmt(s.source_systems)} true sources · ${fmt(s.reducible_systems)} reducible`}
          info="Every system that currently holds clear card data. True sources are irreducible; reducible systems only have PAN because it flowed to them — they can leave scope once their inflows are tokenized."
        />
        <Kpi
          label="Clear-PAN Data Flows"
          value={fmt(s.clear_pan_edges)}
          sub={`of ${fmt(t.dependencies)} mapped dependencies`}
          info="Edges in the graph that currently carry clear card numbers. Tokenizing a system turns all of its outgoing flows from PAN into CRN, removing them from this count."
        />
        <Kpi
          label="Achievable Risk Reduction"
          value={pct(tg.reduction_pct)}
          tone="green"
          sub={`target score ${fmt(tg.risk_score)}`}
          bar={tg.reduction_pct}
          info="Reduction achieved by tokenizing every true source (the target state). Sources stay in scope; everything else that received clear PAN only through them falls out of scope."
        />
      </div>

      {/* the opportunity */}
      <Card
        title="The tokenization opportunity"
        sub="Where a single, targeted intervention de-scopes many systems"
        gold
        className="mb16"
      >
        <div className="grid cols-2" style={{ gridTemplateColumns: "1fr 1.05fr" }}>
          <div>
            <div className="callout mb12">
              <b>
                {fmt(s.reducible_systems)} of {fmt(s.in_scope_systems)} in-scope
                systems ({reducibleShare}%)
              </b>{" "}
              hold clear card data <i>only because it flows to them</i> — not
              because the business needs it there. Tokenizing the{" "}
              <b>{fmt(tg.sources_to_tokenize)} true source systems</b> converts
              PAN → CRN at origin, letting those downstream systems leave the
              Cardholder Data Environment.
            </div>
            <div className="stat">
              <span className="k">Current enterprise risk</span>
              <span className="v num">{fmt(rk.current.risk_score)}</span>
            </div>
            <div className="stat">
              <span className="k">Target risk (source programme)</span>
              <span className="v num" style={{ color: "#1f8a52" }}>
                {fmt(rk.target.risk_score)}
              </span>
            </div>
            <div className="stat">
              <span className="k">Systems that can exit the CDE</span>
              <span className="v num">
                {fmt(rk.current.in_scope_systems - rk.target.in_scope_systems)}
              </span>
            </div>
            <div className="stat">
              <span className="k">Clear-PAN flows eliminated</span>
              <span className="v num">
                {fmt(rk.current.clear_pan_edges - rk.target.clear_pan_edges)}
              </span>
            </div>
            <button
              className="btn btn-primary mt12"
              onClick={() => goTo("simulator")}
            >
              Open the tokenization simulator →
            </button>
          </div>
          <div>
            <div className="card-sub mb8">
              Risk reduction as true source systems are tokenized, in priority
              order
            </div>
            <div style={{ height: 230 }}>
              <ResponsiveContainer>
                <AreaChart
                  data={rk.reduction_curve}
                  margin={{ top: 6, right: 10, bottom: 0, left: -16 }}
                >
                  <defs>
                    <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#d71e28" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#d71e28" stopOpacity={0.03} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="#ece9e3" vertical={false} />
                  <XAxis
                    dataKey="sources_tokenized"
                    tick={{ fontSize: 11, fill: "#707070" }}
                    label={{
                      value: "Source systems tokenized",
                      position: "insideBottom",
                      offset: -3,
                      fontSize: 11,
                      fill: "#707070",
                    }}
                  />
                  <YAxis
                    tick={{ fontSize: 11, fill: "#707070" }}
                    unit="%"
                    domain={[0, 100]}
                  />
                  <Tooltip
                    formatter={(v) => [`${v}% risk reduction`, ""]}
                    labelFormatter={(l) => `${l} sources`}
                  />
                  <Area
                    type="monotone"
                    dataKey="reduction_pct"
                    stroke="#d71e28"
                    strokeWidth={2}
                    fill="url(#g1)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </Card>

      <div className="grid cols-2 mb16">
        {/* top distributors */}
        <Card
          title="Primary PCI data distributors"
          sub="Systems whose data reaches the most others — start tokenization here"
          accent
        >
          <table className="table">
            <thead>
              <tr>
                <th>System</th>
                <th>Role</th>
                <th className="right">Downstream reach</th>
              </tr>
            </thead>
            <tbody>
              {ov.top_distributors.map((d) => (
                <tr
                  key={d.id}
                  className="clickable"
                  onClick={() => openNode(d.id)}
                >
                  <td>
                    <b>{d.id}</b>
                    <div className="faint" style={{ fontSize: 11 }}>
                      {d.name?.slice(0, 38)}
                    </div>
                  </td>
                  <td>
                    <ScopeBadge cls={d.scope_class} />
                  </td>
                  <td className="right num">
                    <b>{fmt(d.downstream_reach)}</b>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        {/* scope composition */}
        <Card title="PCI scope composition">
          <div className="flex between mb8" style={{ fontSize: 13 }}>
            <span>
              <span className="dot" style={{ background: "#d71e28" }} />{" "}
              True sources <b>{fmt(s.source_systems)}</b>
            </span>
            <span>
              <span className="dot" style={{ background: "#e8833a" }} />{" "}
              Reducible <b>{fmt(s.reducible_systems)}</b>
            </span>
            <span>
              <span className="dot" style={{ background: "#7faa8c" }} />{" "}
              Out of scope <b>{fmt(s.clean_systems)}</b>
            </span>
          </div>
          <div style={{ display: "flex", height: 26, borderRadius: 6, overflow: "hidden" }}>
            <div style={{ background: "#d71e28", width: `${(s.source_systems / t.systems) * 100}%` }} />
            <div style={{ background: "#e8833a", width: `${(s.reducible_systems / t.systems) * 100}%` }} />
            <div style={{ background: "#7faa8c", flex: 1 }} />
          </div>
          <div className="note mt12">
            Only true-source systems are irreducible — every reducible system
            can leave PCI scope once its inbound clear-PAN flows are tokenized.
            The dependency data contained {fmt(dag.systems_in_cycles)} systems
            in circular dependencies; these were resolved into a clean DAG by
            flagging {fmt(dag.back_edges_resolved)} weakest-link back-edges.
          </div>
        </Card>
      </div>

      {/* dataset provenance */}
      <Card
        title="Authoritative inputs"
        sub={`${fmt(t.metadata_edges)} BAM-metadata dependencies · ${fmt(t.inferred_edges)} inferred (survey / Splunk)`}
      >
        <div className="grid cols-3">
          {Object.entries(ov.datasets).map(([k, v]) => (
            <div key={k} className="flex acenter gap12">
              <span
                className="tag"
                style={{ background: "#fbe7e8", color: "#b31217", borderColor: "#f3c7c9" }}
              >
                {k}
              </span>
              <div>
                <div style={{ fontWeight: 600 }}>{fmt(v)} rows</div>
                <div className="faint" style={{ fontSize: 11.5 }}>
                  {DS_LABELS[k]}
                </div>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
