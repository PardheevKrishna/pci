// Shared UI primitives, formatters and the data-fetching hook.
import { useEffect, useState } from "react";

/* ---- formatters --------------------------------------------------------- */
export const fmt = (n) =>
  n == null || Number.isNaN(n) ? "—" : Number(n).toLocaleString("en-US");
export const fmt1 = (n) =>
  n == null ? "—" : Number(n).toLocaleString("en-US", { maximumFractionDigits: 1 });
export const pct = (n) => (n == null ? "—" : `${n > 0 ? "" : ""}${fmt1(n)}%`);

/* ---- data hook ---------------------------------------------------------- */
export function useApi(fn, deps = []) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let live = true;
    setLoading(true);
    Promise.resolve(fn())
      .then((d) => live && (setData(d), setErr(null)))
      .catch((e) => live && setErr(e.message))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return { data, err, loading };
}

/* ---- brand logo --------------------------------------------------------- */
export function Logo({ size = 24 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <path
        d="M7.4 10.7 16.5 6 M7.4 13.3 16.5 18 M8.6 12 H12.2"
        stroke="#d71e28"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
      <circle cx="5" cy="12" r="3.1" fill="#d71e28" />
      <circle cx="18" cy="5.4" r="2.7" fill="#d71e28" />
      <circle cx="18" cy="18.6" r="2.7" fill="#d71e28" />
      <circle cx="12.5" cy="12" r="1.7" fill="#f2a900" />
    </svg>
  );
}

/* ---- layout primitives -------------------------------------------------- */
export function Card({ title, sub, right, accent, gold, info, children, className = "" }) {
  return (
    <div className={`card ${accent ? "card-accent" : ""} ${gold ? "card-gold" : ""} ${className}`}>
      {title && (
        <div className="card-head">
          <div>
            <div className="card-title">
              {title}
              {info && <InfoTip text={info} />}
            </div>
            {sub && <div className="card-sub">{sub}</div>}
          </div>
          {right}
        </div>
      )}
      <div className="card-body">{children}</div>
    </div>
  );
}

export function Kpi({ label, value, sub, tone, bar, info }) {
  return (
    <div className="card kpi">
      <div className="kpi-label">
        {label}
        {info && <InfoTip text={info} />}
      </div>
      <div className={`kpi-value ${tone || ""}`}>{value}</div>
      {sub && <div className="kpi-sub">{sub}</div>}
      {bar && <div className="kpi-bar" style={{ width: `${Math.min(100, bar)}%` }} />}
    </div>
  );
}

export function Loading({ label = "Loading PCI model…" }) {
  return (
    <div className="loading">
      <div className="spinner" />
      <div>{label}</div>
    </div>
  );
}

export function ErrorBox({ message }) {
  return (
    <div className="callout" style={{ borderLeftColor: "#d71e28", background: "#fbe7e8" }}>
      <b>Could not reach the API.</b> {message}
      <div className="muted mt8">
        Start the backend:&nbsp;
        <span className="mono">uvicorn app.main:app --port 8000</span>
      </div>
    </div>
  );
}

export function Empty({ children }) {
  return <div className="empty">{children}</div>;
}

export function Meter({ value, max, color = "#d71e28" }) {
  const w = max ? Math.max(2, Math.min(100, (value / max) * 100)) : 0;
  return (
    <div className="meter">
      <span style={{ width: `${w}%`, background: color }} />
    </div>
  );
}

/* ---- badges ------------------------------------------------------------- */
const SCOPE = {
  source: ["badge-source", "True source"],
  downstream: ["badge-downstream", "In scope"],
  clean: ["badge-clean", "Out of scope"],
};
export function ScopeBadge({ cls }) {
  const [c, label] = SCOPE[cls] || ["badge-clean", cls];
  return <span className={`badge ${c}`}>{label}</span>;
}

export function ConfBadge({ confidence }) {
  return (
    <span className={`badge badge-${confidence === "metadata" ? "metadata" : "inferred"}`}>
      {confidence === "metadata" ? "BAM metadata" : "Inferred"}
    </span>
  );
}

export function SevBadge({ severity }) {
  return <span className={`badge badge-${severity}`}>{severity.toUpperCase()}</span>;
}

export function Bool({ value, trueLabel = "Yes", falseLabel = "No" }) {
  if (value == null) return <span className="faint">—</span>;
  return (
    <span style={{ color: value ? "#d71e28" : "#1f8a52", fontWeight: 600 }}>
      {value ? trueLabel : falseLabel}
    </span>
  );
}

/* ---- hover info icon ---------------------------------------------------- */
export function InfoTip({ text, side = "bottom" }) {
  return (
    <span className={`infotip ${side === "top" ? "infotip-top" : ""}`} tabIndex={0}>
      <span className="infotip-icon">i</span>
      <span className="infotip-bubble">{text}</span>
    </span>
  );
}
