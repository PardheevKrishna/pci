"""Validate the graph build and the cycle -> DAG transformation."""
import networkx as nx


def test_dag_is_acyclic(state):
    assert nx.is_directed_acyclic_graph(state.pg.dag)


def test_no_system_is_dropped(state):
    # the DAG keeps every node from the full graph
    assert set(state.pg.dag.nodes()) == set(state.pg.G.nodes())


def test_back_edges_excluded_from_dag(state):
    for u, v in state.pg.back_edges:
        assert not state.pg.dag.has_edge(u, v)


def test_cycle_stats_consistent(state):
    stats = state.pg.cycle_stats()
    assert stats["is_dag"] is True
    # every original edge is either a DAG edge or a back-edge
    assert stats["dag_edges"] + stats["back_edges_resolved"] == stats["total_edges"]
    assert stats["dag_edges"] > 0


def test_back_edges_break_real_cycles(state):
    # restoring the back-edges must reintroduce at least one cycle
    if state.pg.back_edges:
        assert not nx.is_directed_acyclic_graph(state.pg.G)


def test_reach_is_consistent(state):
    # a node's downstream reach never exceeds the total node count
    n = state.pg.G.number_of_nodes()
    for node, reach in state.metrics.downstream_reach.items():
        assert 0 <= reach < n
