"""Analytical insight modules: leakage detection, lineage tracing, signals.

These turn the graph + supplemental datasets (DS5 survey, DS6 Splunk) into
decision-support views, always distinguishing authoritative BAM metadata from
inferred / self-reported evidence.
"""
from __future__ import annotations

import networkx as nx
import pandas as pd

LINEAGE_CUTOFF = 6        # max hops shown
LINEAGE_MAX_PATHS = 15


class Insights:
    def __init__(self, dataset, pcigraph, risk):
        self.ds = dataset
        self.pg = pcigraph
        self.risk = risk
        self.edge_obj = pcigraph.edge_obj
        # reference "now" = newest timestamp seen in the BAM extracts
        stamps = [e.last_updated for e in dataset.edges if e.last_updated is not None]
        self.latest = max(stamps) if stamps else pd.Timestamp("2026-01-01")
        self.recent_cutoff = self.latest - pd.Timedelta(days=180)

    # -- helper -------------------------------------------------------------
    def _bam_edge(self, provider, consumer) -> bool:
        e = self.edge_obj.get((provider, consumer))
        return bool(e and e.confidence == "metadata")

    # ------------------------------------------------------------------ #
    # 1. Leakage / blind-spot detector                                   #
    # ------------------------------------------------------------------ #
    def leakage(self) -> dict:
        leak_records, not_in_bam, flagged_non_pci, undocumented = [], 0, 0, 0
        for rec in self.ds.splunk:
            app_id = rec["app_id"]
            app = self.ds.apps.get(app_id)
            in_bam = app is not None
            bam_pci = app.pci_flag if app else None
            src = rec["stated_source_resolved"]
            bam_edge = self._bam_edge(src, app_id) if src else False
            src_app = self.ds.apps.get(src) if src else None

            if not in_bam:
                not_in_bam += 1
            if bam_pci is False or (rec["pci_flag"] is False):
                flagged_non_pci += 1
            if not bam_edge:
                undocumented += 1

            leak_records.append({
                "app_id": app_id,
                "name": self.ds.nodes.get(app_id, {}).get("name", app_id),
                "in_bam": in_bam,
                "bam_pci_flag": bam_pci,
                "ds6_pci_flag": rec["pci_flag"],
                "finding": rec["finding"],
                "ngdc_neighborhood": rec["ngdc_neighborhood"],
                "lob": rec["lob"],
                "stated_source": rec["stated_source_raw"],
                "source_resolved": src,
                "source_is_pci": bool(src_app and src_app.pci_flag),
                "bam_edge_exists": bam_edge,
                "exposed_in_graph": self.risk.base_exposed.get(app_id, False),
                "pan_example": rec["pan_example"],
            })

        # DS5 survey flows not corroborated by authoritative BAM edges
        survey_disc, uncorroborated = [], 0
        for s in self.ds.survey:
            up = s["upstream_resolved"]
            if not up:
                continue
            corrob = self._bam_edge(up, s["respondent"])
            if not corrob:
                uncorroborated += 1
            resp_app = self.ds.apps.get(s["respondent"])
            survey_disc.append({
                "respondent": s["respondent"],
                "respondent_pci": resp_app.pci_flag if resp_app else None,
                "claimed_upstream": s["upstream_raw"],
                "upstream_resolved": up,
                "corroborated_by_bam": corrob,
            })

        return {
            "summary": {
                "leak_systems": len(self.ds.splunk),
                "not_in_bam": not_in_bam,
                "flagged_non_pci": flagged_non_pci,
                "undocumented_inflows": undocumented,
                "survey_flows": len(survey_disc),
                "survey_uncorroborated": uncorroborated,
            },
            "leak_records": leak_records,
            "survey_discrepancies": survey_disc[:400],
        }

    # ------------------------------------------------------------------ #
    # 2. Lineage path tracer                                             #
    # ------------------------------------------------------------------ #
    def lineage(self, source: str, target: str) -> dict:
        G = self.pg.G
        if source not in G or target not in G:
            return {"source": source, "target": target, "error": "unknown system",
                    "paths": [], "path_count": 0, "truncated": False}

        # k-shortest simple paths (Yen's algorithm): yields shortest-first and
        # stays polynomial, unlike all_simple_paths which explodes on a dense
        # graph.  Stop once paths grow past the hop cut-off.
        collected = []
        try:
            for nodes in nx.shortest_simple_paths(G, source, target):
                if len(nodes) - 1 > LINEAGE_CUTOFF:
                    break
                collected.append(nodes)
                if len(collected) > LINEAGE_MAX_PATHS:
                    break
        except nx.NetworkXNoPath:
            pass
        truncated = len(collected) > LINEAGE_MAX_PATHS
        collected = collected[:LINEAGE_MAX_PATHS]

        paths = []
        for nodes in collected:
            edges, carries = [], True
            for u, v in zip(nodes, nodes[1:]):
                e = self.edge_obj.get((u, v))
                edges.append({
                    "from": u, "to": v,
                    "confidence": e.confidence if e else "inferred",
                    "strength": e.dominant_strength if e else "Unknown",
                    "datasets": sorted(e.datasets) if e else [],
                    "is_back_edge": (u, v) in self.pg.back_edges,
                })
                if not self.risk.base_emits.get(u):
                    carries = False
            paths.append({
                "nodes": nodes,
                "hops": len(nodes) - 1,
                "edges": edges,
                "carries_clear_pan": carries,
                "all_metadata": all(e["confidence"] == "metadata" for e in edges),
            })
        paths.sort(key=lambda p: (p["hops"], not p["all_metadata"]))
        return {
            "source": source, "target": target,
            "source_name": self.ds.nodes.get(source, {}).get("name", source),
            "target_name": self.ds.nodes.get(target, {}).get("name", target),
            "paths": paths, "path_count": len(paths), "truncated": truncated,
        }

    # ------------------------------------------------------------------ #
    # 3. Change-signal monitor (emerging-scope detection)                #
    # ------------------------------------------------------------------ #
    def signals(self) -> dict:
        signals = []

        # (a) confirmed PAN leaks - highest-severity signal
        for rec in self.ds.splunk:
            app = self.ds.apps.get(rec["app_id"])
            if app is None or app.pci_flag is not True:
                signals.append({
                    "type": "Confirmed PAN leak",
                    "severity": "high",
                    "app_id": rec["app_id"],
                    "detail": (f"PAN found in Splunk logs of {rec['app_id']} "
                               f"({rec['ngdc_neighborhood'] or 'unknown zone'}) "
                               f"- not flagged PCI in BAM."),
                    "date": None,
                })

        # (b) inferred flows into systems not flagged PCI -> emerging scope
        for s in self.ds.survey:
            up = s["upstream_resolved"]
            if not up:
                continue
            if not self._bam_edge(up, s["respondent"]):
                resp = self.ds.apps.get(s["respondent"])
                if resp is None or resp.pci_flag is not True:
                    signals.append({
                        "type": "Uncorroborated PAN inflow",
                        "severity": "medium",
                        "app_id": s["respondent"],
                        "detail": (f"{s['respondent']} self-reports receiving "
                                   f"PAN from {up}, with no BAM edge and no PCI "
                                   f"flag - possible emerging scope."),
                        "date": None,
                    })

        # (c) recently-updated dependencies feeding true-source systems
        recent = 0
        for e in self.ds.edges:
            if e.last_updated is None or e.last_updated < self.recent_cutoff:
                continue
            recent += 1
            if self.risk.is_source.get(e.consumer) or \
                    self.risk.is_source.get(e.provider):
                signals.append({
                    "type": "Recent dependency change",
                    "severity": "low",
                    "app_id": e.consumer,
                    "detail": (f"Dependency {e.provider} -> {e.consumer} updated "
                               f"{e.last_updated.date()} touches a PCI source "
                               f"system."),
                    "date": str(e.last_updated.date()),
                })

        order = {"high": 0, "medium": 1, "low": 2}
        signals.sort(key=lambda s: (order[s["severity"]], s["app_id"]))
        return {
            "summary": {
                "total_signals": len(signals),
                "high": sum(1 for s in signals if s["severity"] == "high"),
                "medium": sum(1 for s in signals if s["severity"] == "medium"),
                "low": sum(1 for s in signals if s["severity"] == "low"),
                "recent_dependency_changes": recent,
                "reference_date": str(self.latest.date()),
            },
            "signals": signals[:300],
        }
