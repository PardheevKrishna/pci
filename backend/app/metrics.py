"""Structural influence metrics for the PCI data-flow graph.

These are explainable, graph-theoretic measures of how influential a system is
in the spread of PCI data:
  * out_degree        - direct downstream consumers (a primary distributor)
  * downstream_reach  - every system that transitively receives its data
  * betweenness       - how often it sits on the path between other systems
  * pagerank          - eigenvector-style influence in the dependency network
"""
from __future__ import annotations

import networkx as nx


class Metrics:
    def __init__(self, pcigraph):
        self.pg = pcigraph
        G, dag = pcigraph.G, pcigraph.dag
        self.nodes = list(dag.nodes())

        self.out_degree = {n: G.out_degree(n) for n in self.nodes}
        self.in_degree = {n: G.in_degree(n) for n in self.nodes}
        self.downstream_reach, self.upstream_reach = self._reach(dag)

        # betweenness is sampled (k pivots) so startup stays fast
        k = min(300, max(2, len(self.nodes)))
        self.betweenness = nx.betweenness_centrality(G, k=k, seed=42,
                                                     normalized=True)
        self.pagerank = nx.pagerank(G, alpha=0.85)
        self.influence = self._influence()

    # -- transitive reach via bitset DP over the DAG (fast) -----------------
    def _reach(self, dag):
        idx = {n: i for i, n in enumerate(self.nodes)}
        topo = list(nx.topological_sort(dag))

        down: dict[str, int] = {}
        for n in reversed(topo):
            bits = 0
            for c in dag.successors(n):
                bits |= (1 << idx[c]) | down[c]
            down[n] = bits

        up: dict[str, int] = {}
        for n in topo:
            bits = 0
            for p in dag.predecessors(n):
                bits |= (1 << idx[p]) | up[p]
            up[n] = bits

        dcount = {n: bin(down[n]).count("1") for n in self.nodes}
        ucount = {n: bin(up[n]).count("1") for n in self.nodes}
        return dcount, ucount

    # -- blended influence score (0-100) ------------------------------------
    def _influence(self):
        def norm(d):
            mx = max(d.values()) if d else 0
            mx = mx or 1
            return {k: v / mx for k, v in d.items()}

        reach = norm(self.downstream_reach)
        odeg = norm(self.out_degree)
        btw = norm(self.betweenness)
        pr = norm(self.pagerank)
        return {
            n: round(100 * (0.45 * reach[n] + 0.25 * odeg[n]
                            + 0.15 * btw[n] + 0.15 * pr[n]), 1)
            for n in self.nodes
        }

    def node(self, n: str) -> dict:
        return {
            "out_degree": self.out_degree.get(n, 0),
            "in_degree": self.in_degree.get(n, 0),
            "downstream_reach": self.downstream_reach.get(n, 0),
            "upstream_reach": self.upstream_reach.get(n, 0),
            "betweenness": round(self.betweenness.get(n, 0.0), 5),
            "pagerank": round(self.pagerank.get(n, 0.0), 6),
            "influence": self.influence.get(n, 0.0),
        }

    def ranked(self, by: str = "influence", limit: int = 25) -> list:
        source = {
            "influence": self.influence,
            "downstream_reach": self.downstream_reach,
            "out_degree": self.out_degree,
            "betweenness": self.betweenness,
            "pagerank": self.pagerank,
        }.get(by, self.influence)
        order = sorted(self.nodes, key=lambda n: source[n], reverse=True)
        return order[:limit]
