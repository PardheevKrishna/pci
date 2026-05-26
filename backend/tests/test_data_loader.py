"""Validate that the six CSVs load and normalize as expected."""


def test_row_counts(state):
    rc = state.ds.row_counts
    assert rc == {"DS1": 4385, "DS2": 8270, "DS3": 9163,
                  "DS4": 529, "DS5": 1718, "DS6": 115}


def test_bam_inventory(state):
    assert len(state.ds.apps) == 529
    pci_yes = sum(1 for a in state.ds.apps.values() if a.pci_flag is True)
    assert pci_yes == 507


def test_edges_are_deduplicated(state):
    # 21,818 raw DS1-3 rows collapse to far fewer unique provider->consumer edges
    raw = 4385 + 8270 + 9163
    assert 0 < len(state.ds.edges) < raw
    for e in state.ds.edges:
        assert e.provider and e.consumer
        assert e.instances >= 1


def test_edge_confidence_classification(state):
    confidences = {e.confidence for e in state.ds.edges}
    assert confidences <= {"metadata", "inferred"}
    # DS1-DS3 produce authoritative metadata edges
    assert any(e.confidence == "metadata" for e in state.ds.edges)
    # DS5 / DS6 add inferred edges
    assert any(e.confidence == "inferred" for e in state.ds.edges)


def test_supplemental_records(state):
    assert len(state.ds.splunk) == 115
    assert len(state.ds.survey) == 1718
    # every splunk record carries the masked-PAN evidence field
    assert all("pan_example" in r for r in state.ds.splunk)
