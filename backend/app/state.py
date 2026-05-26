"""Application state: builds the full PCI model once and answers API queries.

Everything downstream of the CSVs is computed at startup and held in memory,
so every endpoint is a fast read.
"""
from __future__ import annotations

from .data_loader import load_dataset
from .graph import PciGraph
from .metrics import Metrics
from .risk import RiskModel
from .insights import Insights


class AppState:
    def __init__(self):
        self.ds = load_dataset()
        self.pg = PciGraph(self.ds)
        self.metrics = Metrics(self.pg)
        self.risk = RiskModel(self.pg, self.ds, self.metrics)
        self.insights = Insights(self.ds, self.pg, self.risk)

    # -- node serialization -------------------------------------------------
    def _node_brief(self, nid: str) -> dict:
        meta = self.ds.nodes.get(nid, {})
        app = self.ds.apps.get(nid)
        return {
            "id": nid,
            "name": meta.get("name", nid),
            "in_bam": meta.get("in_bam", False),
            "pci_flag": app.pci_flag if app else None,
            "business_group": app.business_group if app else "",
            "scope_class": self.risk.scope_class(nid),
            "is_source": self.risk.is_source.get(nid, False),
            "is_leak": nid in self.risk.leak_ids,
            "emits_clear_pan": self.risk.base_emits.get(nid, False),
            "influence": self.metrics.influence.get(nid, 0.0),
            "downstream_reach": self.metrics.downstream_reach.get(nid, 0),
            "risk_weight": self.risk.weight.get(nid, 0.0),
        }

    # -- overview -----------------------------------------------------------
    def overview(self) -> dict:
        scope = self.risk.scope_summary(self.risk.base_exposed,
                                        self.risk.base_emits)
        pci_apps = sum(1 for a in self.ds.apps.values() if a.pci_flag is True)
        meta_edges = sum(1 for e in self.ds.edges if e.confidence == "metadata")
        top = self.metrics.ranked("downstream_reach", 6)
        reduction = (100 * (self.risk.current_risk - self.risk.target_risk)
                     / self.risk.current_risk) if self.risk.current_risk else 0
        return {
            "datasets": self.ds.row_counts,
            "totals": {
                "systems": self.pg.G.number_of_nodes(),
                "dependencies": self.pg.G.number_of_edges(),
                "bam_apps": len(self.ds.apps),
                "pci_apps": pci_apps,
                "leak_systems": len(self.ds.splunk),
                "survey_responses": len(self.ds.survey),
                "metadata_edges": meta_edges,
                "inferred_edges": len(self.ds.edges) - meta_edges,
            },
            "scope": scope,
            "target": {
                "risk_score": self.risk.target_risk,
                "reduction_pct": round(reduction, 1),
                "sources_to_tokenize": len(self.risk.all_sources),
            },
            "dag": self.pg.cycle_stats(),
            "top_distributors": [self._node_brief(n) for n in top],
        }

    # -- graph view ---------------------------------------------------------
    def graph(self, mode: str = "top", focus: str | None = None,
              limit: int = 140) -> dict:
        G = self.pg.G
        if mode == "all":
            nodes = set(G.nodes())
        else:
            limit = max(10, min(limit, 400))
            if mode == "ego" and focus in G:
                chosen = {focus}
                chosen |= set(G.predecessors(focus)) | set(G.successors(focus))
                for n in list(chosen):
                    chosen |= set(G.successors(n))
                ranked = sorted(chosen,
                                key=lambda n: self.metrics.influence.get(n, 0),
                                reverse=True)
                nodes = set(ranked[:limit]) | {focus}
            elif mode == "sources":
                srcs = sorted((n for n in self.risk.all_sources),
                              key=lambda n: self.metrics.downstream_reach.get(n, 0),
                              reverse=True)[:limit // 2]
                nodes = set(srcs)
                for s in srcs:
                    for c in list(G.successors(s))[:4]:
                        nodes.add(c)
                nodes = set(sorted(nodes,
                                   key=lambda n: self.metrics.influence.get(n, 0),
                                   reverse=True)[:limit])
            else:  # "top"
                nodes = set(self.metrics.ranked("influence", limit))

        sub = G.subgraph(nodes)
        edges = []
        for u, v in sub.edges():
            if u == v:
                continue
            e = self.pg.edge_obj.get((u, v))
            edges.append({
                "source": u, "target": v,
                "confidence": e.confidence if e else "inferred",
                "strength": e.dominant_strength if e else "Unknown",
                "datasets": sorted(e.datasets) if e else [],
                "back_edge": (u, v) in self.pg.back_edges,
                "clear_pan": self.risk.base_emits.get(u, False),
            })
        return {
            "mode": mode, "focus": focus,
            "nodes": [self._node_brief(n) for n in sub.nodes()],
            "edges": edges,
            "truncated": len(nodes) < G.number_of_nodes(),
            "shown": len(nodes), "total": G.number_of_nodes(),
        }

    # -- node detail --------------------------------------------------------
    def node(self, nid: str) -> dict:
        if nid not in self.pg.G:
            return {"error": "unknown system", "id": nid}
        app = self.ds.apps.get(nid)
        G = self.pg.G
        providers = sorted(G.predecessors(nid),
                           key=lambda n: self.metrics.influence.get(n, 0),
                           reverse=True)
        consumers = sorted(G.successors(nid),
                           key=lambda n: self.metrics.influence.get(n, 0),
                           reverse=True)
        detail = {
            "brief": self._node_brief(nid),
            "metrics": self.metrics.node(nid),
            "risk": self.risk.node_detail(nid),
            "in_cycle_cluster": self.pg.scc_of.get(nid, -1) >= 0,
            "providers": [self._node_brief(n) for n in providers[:15]],
            "consumers": [self._node_brief(n) for n in consumers[:15]],
            "provider_count": len(providers),
            "consumer_count": len(consumers),
        }
        if app is not None:
            detail["bam"] = {
                "name": app.name, "lifecycle": app.lifecycle,
                "business_group": app.business_group,
                "line_of_business": app.line_of_business,
                "tech_area": app.tech_area, "tech_group": app.tech_group,
                "data_classification": app.data_classification,
                "deployment_type": app.deployment_type,
                "pci_flag": app.pci_flag,
                "pan_process": app.pan_process, "pan_store": app.pan_store,
                "crn_process": app.crn_process, "crn_store": app.crn_store,
                "detokenizes": app.detokenizes,
                "fulltrack": bool(app.fulltrack_process or app.fulltrack_store),
                "pin": bool(app.pin_process or app.pin_store),
                "pan_in_logs": app.pan_in_logs, "feeds_splunk": app.feeds_splunk,
                "sends_external": app.sends_external,
            }
        leak = next((r for r in self.ds.splunk if r["app_id"] == nid), None)
        if leak:
            detail["leak"] = leak
        return detail

    # -- search -------------------------------------------------------------
    def search(self, q: str, limit: int = 20) -> list:
        """Empty q -> every system (most influential first) so the field can be
        used as a browsable dropdown.  Typed q -> top `limit` matches."""
        q = (q or "").strip().lower()
        if not q:
            ids = sorted(self.ds.nodes.keys(),
                         key=lambda n: self.metrics.influence.get(n, 0),
                         reverse=True)
            return [self._node_brief(n) for n in ids]
        hits = []
        for nid, meta in self.ds.nodes.items():
            if q in nid.lower() or q in meta.get("name", "").lower():
                hits.append(nid)
        hits.sort(key=lambda n: self.metrics.influence.get(n, 0), reverse=True)
        return [self._node_brief(n) for n in hits[:limit]]

    # -- heavy hitters ------------------------------------------------------
    def heavy_hitters(self, by: str = "influence", limit: int = 25) -> dict:
        ids = self.metrics.ranked(by, limit)
        rows = []
        for n in ids:
            brief = self._node_brief(n)
            brief.update(self.metrics.node(n))
            brief["outbound_clear_edges"] = self.risk.out_clear.get(n, 0)
            rows.append(brief)
        return {"ranked_by": by, "rows": rows}

    # -- risk ---------------------------------------------------------------
    def risk_summary(self) -> dict:
        cur = self.risk.scope_summary(self.risk.base_exposed,
                                      self.risk.base_emits)
        tgt = self.risk.scope_summary(self.risk.target_exposed,
                                      self.risk.target_emits)
        reduction = cur["risk_score"] - tgt["risk_score"]
        return {
            "current": cur,
            "target": tgt,
            "risk_reduction": round(reduction, 1),
            "risk_reduction_pct": (round(100 * reduction / cur["risk_score"], 1)
                                   if cur["risk_score"] else 0.0),
            "source_count": len(self.risk.all_sources),
            "recommendations": self.risk.rec_steps,
            "reduction_curve": self.risk.reduction_curve,
            "weight_model": {
                "node_factors": [
                    {"factor": "Base - in PCI/CDE scope", "points": 10},
                    {"factor": "Stores clear PAN at rest", "points": 8},
                    {"factor": "Handles full track data", "points": 12},
                    {"factor": "Handles PIN / security code", "points": 6},
                    {"factor": "Can detokenize CRN to PAN", "points": 5},
                    {"factor": "Writes PAN to clear-text logs", "points": 7},
                    {"factor": "Confirmed PAN in Splunk logs", "points": 12},
                    {"factor": "Not in BAM inventory (blind spot)", "points": 6},
                    {"factor": "Data classified RESTRICTED", "points": 2},
                ],
                "flow_factors": [
                    {"factor": "Clear-PAN edge, strength Always", "points": 4},
                    {"factor": "Clear-PAN edge, strength Cluster", "points": 3},
                    {"factor": "Clear-PAN edge, strength Occasional", "points": 2},
                    {"factor": "Clear-PAN edge, strength Infrequent", "points": 1},
                ],
            },
        }

    def simulate(self, tokenized: list[str]) -> dict:
        result = self.risk.simulate(tokenized)
        result["recommended_set"] = self.risk.recommended
        result["all_sources"] = self.risk.all_sources
        return result

    # -- dag / cycles -------------------------------------------------------
    def dag_info(self) -> dict:
        stats = self.pg.cycle_stats()
        sample_back = []
        for (u, v) in list(self.pg.back_edges)[:40]:
            if u == v:
                continue
            e = self.pg.edge_obj.get((u, v))
            sample_back.append({
                "source": u, "target": v,
                "confidence": e.confidence if e else "inferred",
                "strength": e.dominant_strength if e else "Unknown",
            })
        clusters = sorted((len(s) for s in self.pg.sccs), reverse=True)[:10]
        return {
            "stats": stats,
            "cluster_sizes": clusters,
            "sample_back_edges": sample_back,
            "rule": ("Each cycle is broken at its weakest edge: inferred before "
                     "metadata, then weaker connection strength, then staler "
                     "records. No system is removed; back-edges are flagged."),
        }

    # -- delegated insight modules -----------------------------------------
    def leakage(self) -> dict:
        return self.insights.leakage()

    def signals(self) -> dict:
        return self.insights.signals()

    def lineage(self, source: str, target: str) -> dict:
        return self.insights.lineage(source, target)

    # -- executive report ---------------------------------------------------
    def report(self) -> dict:
        ov = self.overview()
        rk = self.risk_summary()
        lk = self.insights.leakage()["summary"]
        sg = self.insights.signals()["summary"]
        return {
            "overview": ov,
            "risk": rk,
            "leakage": lk,
            "signals": sg,
            "top_distributors": [
                {**self._node_brief(n), **self.metrics.node(n)}
                for n in self.metrics.ranked("downstream_reach", 10)
            ],
        }
