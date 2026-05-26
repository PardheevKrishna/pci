// Type-ahead system picker. Clicking the field (before typing) shows a
// browsable dropdown of every system, ranked by influence; typing narrows it.
import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { ScopeBadge } from "./ui.jsx";

const RENDER_CAP = 400;        // light cap on visible rows for performance

export default function NodeSearch({ placeholder = "Click to browse or type to filter…", onPick }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const boxRef = useRef(null);

  // fetch whenever the dropdown is open (empty q = browse, typed q = filter)
  useEffect(() => {
    if (!open) return undefined;
    let live = true;
    setLoading(true);
    api
      .search(q)
      .then((d) => live && setResults(d.results || []))
      .catch(() => live && setResults([]))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [q, open]);

  // outside-click closes the dropdown
  useEffect(() => {
    const close = (e) => {
      if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const shown = results.slice(0, RENDER_CAP);

  return (
    <div className="search" ref={boxRef}>
      <input
        className="input"
        placeholder={placeholder}
        value={q}
        onChange={(e) => {
          setQ(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onClick={() => setOpen(true)}
      />
      {open && (
        <div className="search-results">
          {loading && <div className="search-foot">Loading systems…</div>}
          {!loading && shown.length === 0 && (
            <div className="search-foot">No matching systems.</div>
          )}
          {shown.map((r) => (
            <div
              key={r.id}
              className="search-item"
              onClick={() => {
                onPick(r);
                setQ("");
                setResults([]);
                setOpen(false);
              }}
            >
              <b>{r.id}</b>
              <span className="faint grow" style={{ fontSize: 12 }}>
                {r.name?.slice(0, 34)}
              </span>
              <ScopeBadge cls={r.scope_class} />
            </div>
          ))}
          {results.length > RENDER_CAP && (
            <div className="search-foot">
              Showing first {RENDER_CAP} of {results.length.toLocaleString()} —
              type to filter
            </div>
          )}
        </div>
      )}
    </div>
  );
}
