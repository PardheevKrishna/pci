import { Fragment, useState } from "react";
import { api } from "../api.js";
import { Card, Loading, ErrorBox, ConfBadge, InfoTip, Empty, fmt } from "../ui.jsx";
import NodeSearch from "../NodeSearch.jsx";

export default function Lineage() {
  const [source, setSource] = useState(null);
  const [target, setTarget] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState(null);

  const trace = () => {
    if (!source || !target) return;
    setLoading(true);
    setErr(null);
    setResult(null);
    api
      .lineage(source.id, target.id)
      .then(setResult)
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false));
  };

  return (
    <div className="view">
      <div className="view-head">
        <h1>PCI Lineage Path Tracer</h1>
        <p>
          Trace every way PCI data can travel between two systems — hop by hop —
          and see whether each path carries clear PAN and rests on authoritative
          BAM metadata or on inferred evidence.
        </p>
      </div>

      <Card
        title="Pick a source and target system"
        sub="Click the field to browse all systems, or start typing to filter"
        info="The tracer finds every path of 6 hops or fewer (shortest first) from the source to the target. Each arrow is one direct dependency."
        accent
        className="mb16"
      >
        <div className="flex gap12 wrap acenter">
          <div style={{ minWidth: 240 }}>
            <div className="card-sub mb8">
              Source <InfoTip text="The system where the PCI data originates in the trace — the one providing data." />
            </div>
            {source ? (
              <span className="chip">
                {source.id}
                <button onClick={() => setSource(null)}>×</button>
              </span>
            ) : (
              <NodeSearch placeholder="Click to browse — type to filter…" onPick={setSource} />
            )}
          </div>
          <div style={{ fontSize: 22, color: "#c4c1ba", marginTop: 18 }}>→</div>
          <div style={{ minWidth: 240 }}>
            <div className="card-sub mb8">
              Target <InfoTip text="The destination system you want to know the lineage to." />
            </div>
            {target ? (
              <span className="chip">
                {target.id}
                <button onClick={() => setTarget(null)}>×</button>
              </span>
            ) : (
              <NodeSearch placeholder="Click to browse — type to filter…" onPick={setTarget} />
            )}
          </div>
          <button
            className="btn btn-primary"
            style={{ marginTop: 18 }}
            onClick={trace}
            disabled={!source || !target}
          >
            Trace lineage →
          </button>
        </div>
      </Card>

      {loading && <Loading label="Tracing PCI data paths…" />}
      {err && <ErrorBox message={err} />}

      {result && (
        <Card
          title={`${result.source} → ${result.target}`}
          sub={`${result.source_name} → ${result.target_name}`}
        >
          {result.path_count === 0 ? (
            <Empty>
              No PCI data path of 6 hops or fewer connects these systems.
            </Empty>
          ) : (
            <>
              <div className="callout mb16">
                <b>{result.path_count}</b> data path
                {result.path_count > 1 ? "s" : ""} found
                {result.truncated ? " (showing the shortest 15)" : ""}. Paths
                that <b>carry clear PAN</b> are where tokenization at the source
                breaks the chain.
              </div>
              {result.paths.map((p, i) => (
                <div className="path-row" key={i}>
                  <div className="flex between wrap mb8">
                    <span style={{ fontSize: 12, fontWeight: 700 }}>
                      Path {i + 1} · {p.hops} hops
                    </span>
                    <span className="flex gap8">
                      {p.all_metadata ? (
                        <ConfBadge confidence="metadata" />
                      ) : (
                        <span className="badge badge-inferred">Has inferred edge</span>
                      )}
                      {p.carries_clear_pan ? (
                        <span className="badge badge-high">Carries clear PAN</span>
                      ) : (
                        <span className="badge badge-clean">CRN-safe</span>
                      )}
                    </span>
                  </div>
                  <div className="flowline">
                    {p.nodes.map((n, idx) => (
                      <Fragment key={idx}>
                        <span className="hop">{n}</span>
                        {idx < p.edges.length && (
                          <span
                            title={`${p.edges[idx].confidence} · strength ${p.edges[idx].strength}`}
                            style={{
                              color:
                                p.edges[idx].confidence === "inferred" ||
                                p.edges[idx].is_back_edge
                                  ? "#f2a900"
                                  : "#9a9a9a",
                              fontWeight: 700,
                            }}
                          >
                            {p.edges[idx].confidence === "inferred" ? "⇢" : "→"}
                          </span>
                        )}
                      </Fragment>
                    ))}
                  </div>
                </div>
              ))}
              <div className="legend mt12">
                <span>→ BAM metadata edge</span>
                <span style={{ color: "#f2a900" }}>⇢ inferred edge</span>
              </div>
            </>
          )}
        </Card>
      )}
    </div>
  );
}
