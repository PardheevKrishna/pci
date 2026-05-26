import { useState, useEffect } from "react";
import { Logo } from "./ui.jsx";
import Overview from "./views/Overview.jsx";
import GraphExplorer from "./views/GraphExplorer.jsx";
import Lineage from "./views/Lineage.jsx";
import Simulator from "./views/Simulator.jsx";
import Leakage from "./views/Leakage.jsx";
import AiAssistant from "./views/AiAssistant.jsx";
import Report from "./views/Report.jsx";

const TABS = [
  { id: "overview", label: "Overview", view: Overview },
  { id: "graph", label: "Graph Explorer", view: GraphExplorer },
  { id: "lineage", label: "Lineage Tracer", view: Lineage },
  { id: "simulator", label: "Tokenization Simulator", view: Simulator },
  { id: "leakage", label: "Leakage & Signals", view: Leakage },
  { id: "ai", label: "AI Assistant", view: AiAssistant },
  { id: "report", label: "Executive Report", view: Report },
];

const initialTab = () => {
  const h = window.location.hash.replace(/^#/, "");
  return TABS.some((t) => t.id === h) ? h : "overview";
};

export default function App() {
  const [tab, setTab] = useState(initialTab);
  const [focus, setFocus] = useState(null);

  // hash routing — deep-linkable tabs that survive a reload
  useEffect(() => {
    const onHash = () => setTab(initialTab());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  useEffect(() => {
    if (window.location.hash.replace(/^#/, "") !== tab)
      window.location.hash = tab;
  }, [tab]);

  const openNode = (id) => {
    setFocus(id);
    setTab("graph");
  };
  const Active = TABS.find((t) => t.id === tab).view;

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-logo">
            <Logo size={26} />
          </div>
          <div className="brand-text">
            <div className="brand-title">PCI DataFlow</div>
            <div className="brand-sub">Cardholder Data Lineage &amp; Risk Console</div>
          </div>
        </div>
        <div className="topbar-meta">
          <span className="topbar-team">Team FinCards</span>
          <span className="topbar-org">Internal Use Only</span>
        </div>
      </header>

      <nav className="navbar">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`nav-tab ${tab === t.id ? "active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <main className="main">
        <Active
          openNode={openNode}
          goTo={setTab}
          focus={focus}
          clearFocus={() => setFocus(null)}
        />
      </main>
    </div>
  );
}
