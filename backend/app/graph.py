"""Unified PCI data-flow graph and its DAG (cycle-resolved) projection.

The source BAM data is not guaranteed to be acyclic (reciprocal and circular
dependencies exist). We transform it into a DAG with an explainable rule:

    For every cycle, the *weakest* dependency is designated a "back-edge".
    Weakness order: inferred-before-metadata, then weaker connection strength
    (Infrequent < Occasional < Cluster < Always), then staler `sys_updated_on`,
    then fewer recorded instances.

No system is dropped. Back-edges are preserved and flagged, never deleted, so
the transformation is fully transparent and reversible.
"""
from __future__ import annotations

import networkx as nx

from .config import STRENGTH_RANK
from .data_loader import Dataset


class PciGraph:
    def __init__(self, dataset: Dataset):
        self.ds = dataset
        self.edge_obj: dict[tuple, object] = {
            (e.provider, e.consumer): e for e in dataset.edges
        }
        # full data-flow graph: edge u -> v means u provides data to v
        self.G = nx.DiGraph()
        for nid, meta in dataset.nodes.items():
            self.G.add_node(nid, **meta)
        for e in dataset.edges:
            self.G.add_edge(e.provider, e.consumer)

        self.self_loops = [(u, v) for u, v in self.G.edges() if u == v]
        self.dag, self.back_edges, self.sccs = self._resolve_to_dag()

        # node -> cyclic-cluster index (-1 if not in a multi-node SCC)
        self.scc_of: dict[str, int] = {}
        for idx, scc in enumerate(self.sccs):
            for n in scc:
                self.scc_of[n] = idx

    # -- cycle resolution ---------------------------------------------------
    def _break_priority(self, u: str, v: str) -> tuple:
        """Lower tuple == weaker edge == break first."""
        e = self.edge_obj[(u, v)]
        conf = 0 if e.confidence == "inferred" else 1
        strength = STRENGTH_RANK.get(e.dominant_strength, 0)
        recency = e.last_updated.value if e.last_updated is not None else 0
        return (conf, strength, recency, e.instances)

    def _resolve_to_dag(self):
        back_edges: set[tuple] = set(self.self_loops)

        work = nx.DiGraph()
        work.add_nodes_from(self.G.nodes())
        work.add_edges_from((u, v) for u, v in self.G.edges() if u != v)

        sccs = [c for c in nx.strongly_connected_components(work) if len(c) > 1]
        for scc in sccs:
            sub = work.subgraph(scc).copy()
            while True:
                try:
                    cycle = nx.find_cycle(sub)
                except nx.NetworkXNoCycle:
                    break
                cyc_edges = [(e[0], e[1]) for e in cycle]
                weakest = min(cyc_edges, key=lambda uv: self._break_priority(*uv))
                back_edges.add(weakest)
                sub.remove_edge(*weakest)

        dag = nx.DiGraph()
        dag.add_nodes_from(self.G.nodes(data=True))
        for u, v in self.G.edges():
            if u != v and (u, v) not in back_edges:
                dag.add_edge(u, v)
        assert nx.is_directed_acyclic_graph(dag), "cycle resolution failed"
        return dag, back_edges, sccs

    # -- structural queries -------------------------------------------------
    def downstream(self, node: str) -> set:
        """All systems that (transitively) receive this node's data."""
        return nx.descendants(self.dag, node) if node in self.dag else set()

    def upstream(self, node: str) -> set:
        """All systems this node (transitively) depends on."""
        return nx.ancestors(self.dag, node) if node in self.dag else set()

    def topo_order(self) -> list:
        return list(nx.topological_sort(self.dag))

    def cycle_stats(self) -> dict:
        clustered = sum(len(s) for s in self.sccs)
        return {
            "total_edges": self.G.number_of_edges(),
            "total_nodes": self.G.number_of_nodes(),
            "cyclic_clusters": len(self.sccs),
            "systems_in_cycles": clustered,
            "largest_cluster": max((len(s) for s in self.sccs), default=0),
            "back_edges_resolved": len(self.back_edges),
            "self_loops": len(self.self_loops),
            "dag_edges": self.dag.number_of_edges(),
            "is_dag": nx.is_directed_acyclic_graph(self.dag),
        }
