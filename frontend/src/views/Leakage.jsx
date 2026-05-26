import { Fragment, useState } from "react";
import { api } from "../api.js";
import { useApi, Card, Kpi, Loading, ErrorBox, SevBadge, Bool, Empty, fmt } from "../ui.jsx";

const SEV = [
  { id: "all", label: "All" },
  { id: "high", label: "High" },
  { id: "medium", label: "Medium" },
  { id: "low", label: "Low" },
];

export default function Leakage({ openNode }) {
  const { data, err, loading } = useApi(
    () => Promise.all([api.leakage(), api.signals()]),
    []
  );
  const [section, setSection] = useState("blindspots");
  const [expanded, setExpanded] = useState(null);
  const [sev, setSev] = useState("all");

  if (loading) return <Loading />;
  if (err) return <ErrorBox message={err} />;
  const [lk, sg] = data;
  const shownSignals = sg.signals.filter((s) => sev === "all" || s.severity === sev);

  return (
    <div className="view">
      <div className="view-head">
        <h1>Leakage &amp; Change Signals</h1>
        <p>
          Where PCI data has reached systems that should not have it, and
          early-warning signals of newly emerging PCI scope — BAM self-reports
          cross-referenced against Splunk and survey evidence.
        </p>
      </div>

      <div className="grid cols-4 mb16">
        <Kpi
          label="Confirmed PAN-Leak Systems"
          value={fmt(lk.summary.leak_systems)}
          tone="red"
          info="Systems where Splunk caught real card numbers in clear-text log output (DS6 dataset)."
        />
        <Kpi
          label="Not in BAM Inventory"
          value={fmt(lk.summary.not_in_bam)}
          sub="unmanaged blind spots"
          info="Leak systems that don't appear in the authoritative BAM inventory at all — they're completely off the books."
        />
        <Kpi
          label="Flagged Non-PCI but Leaking"
          value={fmt(lk.summary.flagged_non_pci)}
          sub="BAM self-report is wrong"
          info="Systems flagged PCI = No in BAM, but Splunk found real PAN in their logs. BAM is self-reported and these are the discrepancies."
        />
        <Kpi
          label="High-Severity Signals"
          value={fmt(sg.summary.high)}
          tone="red"
          sub={`${fmt(sg.summary.total_signals)} signals total`}
          info="Change signals classed high severity (confirmed PAN leaks). Medium = uncorroborated PAN inflows; low = recent dependency changes near a PCI source."
        />
      </div>

      <Card
        accent
        right={
          <div className="seg">
            <button
              className={section === "blindspots" ? "on" : ""}
              onClick={() => setSection("blindspots")}
            >
              Blind spots ({fmt(lk.summary.leak_systems)})
            </button>
            <button
              className={section === "signals" ? "on" : ""}
              onClick={() => setSection("signals")}
            >
              Change signals ({fmt(sg.summary.total_signals)})
            </button>
          </div>
        }
        title={section === "blindspots" ? "Splunk PAN-in-logs findings" : "Emerging-scope change signals"}
        sub={
          section === "blindspots"
            ? "Click a row for the masked-PAN evidence"
            : `Reference date ${sg.summary.reference_date} · ranked by severity`
        }
      >
        {section === "blindspots" ? (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>System</th>
                  <th>In BAM?</th>
                  <th>BAM PCI flag</th>
                  <th>Finding</th>
                  <th>NGDC zone</th>
                  <th>Stated source</th>
                  <th>Documented?</th>
                </tr>
              </thead>
              <tbody>
                {lk.leak_records.map((r, i) => (
                  <Fragment key={`${r.app_id}__${i}`}>
                    <tr className="clickable" onClick={() => setExpanded(expanded === i ? null : i)}>
                      <td><b>{r.app_id}</b></td>
                      <td><Bool value={r.in_bam} /></td>
                      <td>
                        {r.bam_pci_flag == null ? <span className="faint">—</span> : <Bool value={r.bam_pci_flag} />}
                      </td>
                      <td>{r.finding}</td>
                      <td className="faint" style={{ fontSize: 12 }}>{r.ngdc_neighborhood || "—"}</td>
                      <td>{r.stated_source || <span className="faint">unknown</span>}</td>
                      <td>
                        {r.bam_edge_exists ? (
                          <span className="badge badge-metadata">In BAM</span>
                        ) : (
                          <span className="badge badge-high">No BAM edge</span>
                        )}
                      </td>
                    </tr>
                    {expanded === i && (
                      <tr>
                        <td colSpan={7} style={{ background: "#faf9f7" }}>
                          <div className="grid cols-2" style={{ gap: 14 }}>
                            <div>
                              <div className="card-sub mb8">Masked-PAN evidence (Splunk log)</div>
                              <div
                                className="mono"
                                style={{
                                  background: "#fff",
                                  border: "1px solid #e4e2dd",
                                  borderRadius: 6,
                                  padding: 10,
                                  whiteSpace: "pre-wrap",
                                  wordBreak: "break-all",
                                }}
                              >
                                {r.pan_example || "—"}
                              </div>
                            </div>
                            <div>
                              <div className="stat"><span className="k">Line of business</span><span className="v">{r.lob || "—"}</span></div>
                              <div className="stat"><span className="k">Stated upstream source</span><span className="v">{r.stated_source || "—"}</span></div>
                              <div className="stat"><span className="k">Source is a PCI system</span><span className="v"><Bool value={r.source_is_pci} /></span></div>
                              <div className="stat"><span className="k">Exposed in the flow graph</span><span className="v"><Bool value={r.exposed_in_graph} /></span></div>
                              {r.exposed_in_graph && (
                                <button className="btn btn-sm btn-primary mt12" onClick={() => openNode(r.app_id)}>
                                  Inspect in graph explorer →
                                </button>
                              )}
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <>
            <div className="seg mb12">
              {SEV.map((f) => (
                <button key={f.id} className={sev === f.id ? "on" : ""} onClick={() => setSev(f.id)}>
                  {f.label}
                </button>
              ))}
            </div>
            {shownSignals.length === 0 ? (
              <Empty>No signals at this severity.</Empty>
            ) : (
              shownSignals.map((s, i) => (
                <div
                  key={i}
                  className="flex gap12 acenter"
                  style={{ padding: "11px 4px", borderBottom: "1px solid var(--border)" }}
                >
                  <SevBadge severity={s.severity} />
                  <div className="grow">
                    <div style={{ fontWeight: 600, color: "#1a1a1a" }}>{s.type}</div>
                    <div className="muted" style={{ fontSize: 12.5 }}>{s.detail}</div>
                  </div>
                  {s.date && <span className="tag nowrap">{s.date}</span>}
                  <button className="btn btn-sm" onClick={() => openNode(s.app_id)}>
                    {s.app_id}
                  </button>
                </div>
              ))
            )}
            <div className="note mt12">
              Showing {fmt(shownSignals.length)} of {fmt(sg.summary.total_signals)} signals.
              High = confirmed PAN leak · Medium = uncorroborated PAN inflow ·
              Low = recent dependency change near a PCI source.
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
