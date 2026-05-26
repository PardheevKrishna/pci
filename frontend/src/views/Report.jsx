import { api } from "../api.js";
import { useApi, Loading, ErrorBox, Logo, fmt, pct } from "../ui.jsx";

export default function Report() {
  const { data, err, loading } = useApi(() => api.report(), []);
  if (loading) return <Loading />;
  if (err) return <ErrorBox message={err} />;

  const { overview: ov, risk: rk, leakage: lk, signals: sg } = data;
  const s = ov.scope;
  const today = new Date().toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  return (
    <div className="view" style={{ maxWidth: 920 }}>
      <div className="flex between acenter mb16 no-print">
        <div className="view-head" style={{ margin: 0 }}>
          <h1>Executive Report</h1>
          <p>A board-ready summary — print or save as PDF.</p>
        </div>
        <button className="btn btn-primary" onClick={() => window.print()}>
          Print / Save as PDF
        </button>
      </div>

      <div className="card" style={{ padding: "34px 40px" }}>
        {/* letterhead */}
        <div
          className="flex between acenter"
          style={{ borderBottom: "3px solid #d71e28", paddingBottom: 14 }}
        >
          <div className="flex acenter gap12">
            <Logo size={34} />
            <div>
              <div style={{ fontSize: 19, fontWeight: 800, color: "#1a1a1a" }}>
                PCI DataFlow — Executive Report
              </div>
              <div className="muted" style={{ fontSize: 12.5 }}>
                Cardholder-Data Exposure, Risk &amp; Tokenization Opportunity
              </div>
            </div>
          </div>
          <div style={{ textAlign: "right", fontSize: 12 }}>
            <div style={{ fontWeight: 700 }}>{today}</div>
            <div className="muted">Internal Use Only</div>
          </div>
        </div>

        {/* 1. executive summary */}
        <h2 style={{ fontSize: 15, marginTop: 22 }}>1 · Executive Summary</h2>
        <p style={{ marginTop: 8 }}>
          Across <b>{fmt(ov.totals.systems)}</b> enterprise systems and{" "}
          <b>{fmt(ov.totals.dependencies)}</b> mapped dependencies,{" "}
          <b>{fmt(s.in_scope_systems)}</b> systems currently hold clear
          cardholder data (PAN), carried by <b>{fmt(s.clear_pan_edges)}</b>{" "}
          clear-PAN data flows. Only <b>{fmt(s.source_systems)}</b> are true
          sources where card data originates; the remaining{" "}
          <b>{fmt(s.reducible_systems)}</b> are in scope solely because PAN
          propagates to them. Tokenizing the {fmt(rk.source_count)} true source
          systems (PAN → CRN) would cut enterprise PCI risk by{" "}
          <b>{pct(rk.risk_reduction_pct)}</b> and allow{" "}
          <b>
            {fmt(rk.current.in_scope_systems - rk.target.in_scope_systems)}
          </b>{" "}
          systems to exit the Cardholder Data Environment.
        </p>

        {/* 2. current state */}
        <h2 style={{ fontSize: 15, marginTop: 22 }}>2 · Current-State Exposure</h2>
        <table className="table" style={{ marginTop: 8 }}>
          <tbody>
            <Row k="Enterprise PCI risk score" v={fmt(s.risk_score)} />
            <Row k="Systems in PCI / CDE scope" v={fmt(s.in_scope_systems)} />
            <Row k="True source systems (irreducible)" v={fmt(s.source_systems)} />
            <Row k="Reducible systems (scope from propagation)" v={fmt(s.reducible_systems)} />
            <Row k="Clear-PAN data flows" v={fmt(s.clear_pan_edges)} />
            <Row k="Confirmed PAN-leak systems (Splunk)" v={fmt(lk.leak_systems)} />
          </tbody>
        </table>

        {/* 3. recommendation */}
        <h2 style={{ fontSize: 15, marginTop: 22 }}>
          3 · Recommended Action &amp; Target State
        </h2>
        <p style={{ marginTop: 8 }}>
          Adopt a source-tokenization programme. The risk model ranks every
          source by impact; the ten highest-priority systems are below. Target
          enterprise risk is <b>{fmt(rk.target.risk_score)}</b> (from{" "}
          {fmt(rk.current.risk_score)} today — a {pct(rk.risk_reduction_pct)}{" "}
          reduction).
        </p>
        <table className="table" style={{ marginTop: 8 }}>
          <thead>
            <tr>
              <th>#</th>
              <th>System</th>
              <th className="right">Downstream reach</th>
              <th className="right">Risk reduction</th>
              <th className="right">Cumulative</th>
            </tr>
          </thead>
          <tbody>
            {rk.recommendations.slice(0, 10).map((r) => (
              <tr key={r.app_id}>
                <td className="num faint">{r.rank}</td>
                <td>
                  <b>{r.app_id}</b> — {r.app_name?.slice(0, 34)}
                </td>
                <td className="right num">{fmt(r.downstream_reach)}</td>
                <td className="right num">−{fmt(r.risk_reduction)}</td>
                <td className="right num">{pct(r.cumulative_reduction_pct)}</td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* 4. data quality */}
        <h2 style={{ fontSize: 15, marginTop: 22 }}>
          4 · Data Quality &amp; Leakage Findings
        </h2>
        <p style={{ marginTop: 8 }}>
          BAM is self-reported and incomplete. <b>{fmt(lk.flagged_non_pci)}</b>{" "}
          systems are flagged <i>PCI = No</i> yet Splunk found real card numbers
          in their logs; <b>{fmt(lk.not_in_bam)}</b> leak systems are absent
          from the BAM inventory entirely. Of {fmt(lk.survey_flows)}{" "}
          survey-reported PAN inflows, <b>{fmt(lk.survey_uncorroborated)}</b>{" "}
          have no corroborating BAM dependency and were treated as inferred,
          lower-confidence relationships.
        </p>

        {/* 5. signals */}
        <h2 style={{ fontSize: 15, marginTop: 22 }}>5 · Emerging-Scope Signals</h2>
        <p style={{ marginTop: 8 }}>
          {fmt(sg.total_signals)} change signals were raised —{" "}
          <b>{fmt(sg.high)}</b> high severity (confirmed leaks),{" "}
          {fmt(sg.medium)} medium (uncorroborated PAN inflows) and {fmt(sg.low)}{" "}
          low. {fmt(sg.recent_dependency_changes)} dependencies changed in the
          last 180 days and should be reviewed for newly introduced exposure.
        </p>

        {/* 6. methodology */}
        <h2 style={{ fontSize: 15, marginTop: 22 }}>6 · Methodology</h2>
        <ul style={{ marginTop: 8, paddingLeft: 20, fontSize: 13 }}>
          <li>
            Dependencies from BAM extracts (DS1–DS3) are authoritative metadata;
            survey (DS5) and Splunk (DS6) relationships are inferred and clearly
            distinguished throughout.
          </li>
          <li>
            Circular dependencies are resolved into a DAG by designating the
            weakest edge of each cycle a back-edge (inferred before metadata,
            then weaker connection strength, then staler records).{" "}
            {fmt(ov.dag.back_edges_resolved)} back-edges were flagged; no system
            was removed.
          </li>
          <li>
            Risk = system weight (per cardholder-data attestation) + data-flow
            weight (per clear-PAN edge). Tokenization re-propagates clear PAN
            across the DAG; systems with no remaining clear inflow leave scope.
          </li>
        </ul>

        <div
          className="muted"
          style={{
            marginTop: 24,
            paddingTop: 12,
            borderTop: "1px solid #e4e2dd",
            fontSize: 11,
          }}
        >
          Generated by PCI DataFlow · Wells Fargo Internal Use Only · {today}
        </div>
      </div>
    </div>
  );
}

function Row({ k, v }) {
  return (
    <tr>
      <td>{k}</td>
      <td className="right num">
        <b>{v}</b>
      </td>
    </tr>
  );
}
