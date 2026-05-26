"""Validate the risk model and clean-stream tokenization simulation."""


def test_sources_are_exposed(state):
    r = state.risk
    for n, is_src in r.is_source.items():
        if is_src:
            assert r.base_exposed[n] is True


def test_weight_breakdown_sums_to_weight(state):
    r = state.risk
    for n in state.pg.dag.nodes():
        total = sum(f["points"] for f in r.breakdown[n])
        assert total == r.weight[n]


def test_tokenization_never_increases_risk(state):
    """Tokenizing any set of systems can only reduce (or hold) enterprise risk."""
    r = state.risk
    base = r.current_risk
    for sample in (r.recommended[:1], r.recommended[:5], r.recommended):
        exposed, emits = r.propagate(frozenset(sample))
        assert r._risk(exposed, emits) <= base + 1e-6


def test_target_is_meaningful_reduction(state):
    r = state.risk
    assert r.target_risk < r.current_risk
    reduction = 100 * (r.current_risk - r.target_risk) / r.current_risk
    assert reduction > 50          # tokenizing every source is a large win


def test_tokenizing_all_sources_matches_target(state):
    r = state.risk
    exposed, emits = r.propagate(frozenset(r.all_sources))
    assert abs(r._risk(exposed, emits) - r.target_risk) < 1e-6


def test_clean_stream_descopes_systems(state):
    """Tokenizing the recommended roadmap removes systems from PCI scope."""
    sim = state.simulate(state.risk.recommended)
    assert sim["systems_descoped"] > 0
    assert sim["after"]["in_scope_systems"] < sim["before"]["in_scope_systems"]
    assert sim["edges_cleaned"] > 0


def test_recommendation_steps_are_positive_and_ordered(state):
    steps = state.risk.rec_steps
    assert len(steps) > 0
    cum = 0.0
    for s in steps:
        assert s["risk_reduction"] > 0
        assert s["cumulative_reduction_pct"] >= cum
        cum = s["cumulative_reduction_pct"]


def test_reduction_curve_is_monotonic(state):
    curve = state.risk.reduction_curve
    risks = [c["risk_score"] for c in curve]
    assert risks == sorted(risks, reverse=True)        # risk only falls
    assert curve[-1]["reduction_pct"] > curve[0]["reduction_pct"]
