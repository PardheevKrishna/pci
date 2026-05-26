"""Validate the leakage, lineage and change-signal insight modules."""


def test_leakage_finds_every_splunk_record(state):
    lk = state.leakage()
    assert lk["summary"]["leak_systems"] == 115
    assert len(lk["leak_records"]) == 115
    # the dataset is built so most leak systems are not flagged PCI in BAM
    assert lk["summary"]["flagged_non_pci"] > 50


def test_signals_sorted_by_severity(state):
    sg = state.signals()
    order = {"high": 0, "medium": 1, "low": 2}
    sev = [order[s["severity"]] for s in sg["signals"]]
    assert sev == sorted(sev)
    assert sg["summary"]["total_signals"] == len(sg["signals"]) or \
        sg["summary"]["total_signals"] >= len(sg["signals"])


def test_lineage_paths_are_valid_walks(state):
    r = state.risk
    src = r.rec_steps[0]["app_id"]
    tgt = r.rec_steps[4]["app_id"]
    ln = state.lineage(src, tgt)
    for path in ln["paths"]:
        nodes = path["nodes"]
        assert nodes[0] == src and nodes[-1] == tgt
        # consecutive nodes are connected by a real edge in the graph
        for u, v in zip(nodes, nodes[1:]):
            assert state.pg.G.has_edge(u, v)
        assert path["hops"] == len(nodes) - 1


def test_lineage_unknown_system(state):
    ln = state.lineage("___nope___", "___nope2___")
    assert ln["paths"] == []
