"""Validate the FastAPI endpoints end-to-end via the test client."""


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["model_loaded"] is True


def test_overview(client):
    body = client.get("/api/overview").json()
    assert body["totals"]["systems"] > 0
    assert body["target"]["reduction_pct"] > 0
    assert set(body["datasets"]) == {"DS1", "DS2", "DS3", "DS4", "DS5", "DS6"}


def test_graph_endpoint(client):
    body = client.get("/api/graph?mode=top&limit=80").json()
    assert 0 < len(body["nodes"]) <= 80
    node_ids = {n["id"] for n in body["nodes"]}
    for e in body["edges"]:
        assert e["source"] in node_ids and e["target"] in node_ids
        assert e["confidence"] in ("metadata", "inferred")


def test_node_detail_and_404(client):
    hh = client.get("/api/heavy-hitters?limit=1").json()
    nid = hh["rows"][0]["id"]
    detail = client.get(f"/api/nodes/{nid}").json()
    assert detail["brief"]["id"] == nid
    assert "weight_breakdown" in detail["risk"]
    assert client.get("/api/nodes/___unknown___").status_code == 404


def test_risk_endpoint(client):
    body = client.get("/api/risk").json()
    assert body["current"]["risk_score"] > body["target"]["risk_score"]
    assert len(body["recommendations"]) > 0
    assert len(body["reduction_curve"]) > 1


def test_simulate_endpoint(client):
    recs = [s["app_id"] for s in client.get("/api/risk").json()["recommendations"]]
    body = client.post("/api/simulate", json={"tokenized": recs}).json()
    assert body["risk_reduction"] > 0
    assert body["after"]["risk_score"] < body["before"]["risk_score"]


def test_simulate_empty_set_is_baseline(client):
    body = client.post("/api/simulate", json={"tokenized": []}).json()
    assert body["risk_reduction"] == 0.0


def test_leakage_signals_dag(client):
    assert client.get("/api/leakage").json()["summary"]["leak_systems"] == 115
    assert client.get("/api/signals").json()["summary"]["total_signals"] >= 0
    assert client.get("/api/dag").json()["stats"]["is_dag"] is True
