"""
API tests for the FastAPI dashboard backend (ASGI TestClient - no server needed).
"""

from __future__ import annotations


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_overview_lists_five_activities(client):
    resp = client.get("/api/overview")
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["total"] == 5
    assert body["summary"]["ready"] == 5
    keys = {a["key"] for a in body["activities"]}
    assert keys == {"hive", "kafka", "flink", "mongo", "analytics"}
    # every activity must disclose its execution mode
    assert all(a["mode"] not in (None, "", "UNKNOWN") for a in body["activities"])


def test_hive_endpoints(client):
    full = client.get("/api/hive").json()
    assert full["totals"]["queries_failed"] == 0
    assert len(full["queries"]) >= 8

    queries = client.get("/api/hive/queries").json()
    assert any(q["id"] == "Q1" for q in queries)

    q1 = client.get("/api/hive/queries/Q1").json()
    assert q1["rows"], "Q1 should return rows"

    assert client.get("/api/hive/queries/NOPE").status_code == 404

    summary = client.get("/api/hive/summary").json()
    assert summary["query_count"] >= 8

    category = client.get("/api/hive/chart/category").json()
    assert {"category", "revenue"} <= set(category[0])
    channel = client.get("/api/hive/chart/channel").json()
    assert len(channel) >= 3
    assert client.get("/api/hive/chart/nope").status_code == 404


def test_kafka_endpoints(client):
    summary = client.get("/api/kafka/summary").json()
    assert summary["mode"] in {"REAL_KAFKA", "SIMULATED"}
    # The one-command runner uses a fresh, isolated topic per execution
    # (traffic_events_run_<run-id>) so stale events cannot inflate counts.
    assert summary["topic"].startswith("traffic_events")

    windows = client.get("/api/kafka/windows").json()
    assert len(windows) >= 50
    assert {"window_start", "avg_speed_kmh", "events"} <= set(windows[0])

    segments = client.get("/api/kafka/segments").json()
    assert len(segments) == 10

    incidents = client.get("/api/kafka/incidents").json()
    assert isinstance(incidents, list)


def test_flink_endpoints(client):
    summary = client.get("/api/flink/summary").json()
    assert summary["window"]["size_sec"] == 60

    alerts = client.get("/api/flink/alerts").json()
    assert len(alerts) >= 50
    critical = client.get("/api/flink/alerts", params={"severity": "critical"}).json()
    assert len(critical) < len(alerts)
    assert all(a["severity"] == "critical" for a in critical)

    windows = client.get("/api/flink/windows", params={"patient_id": "P004"}).json()
    assert windows and all(w["patient_id"] == "P004" for w in windows)

    by_type = client.get("/api/flink/chart/alerts_by_type").json()
    assert {r["type"] for r in by_type} >= {"tachycardia", "hypoxia"}


def test_mongo_endpoints(client):
    summary = client.get("/api/mongo/summary").json()
    assert summary["mode"] in {"REAL_MONGODB", "SIMULATED"}
    assert summary["operations"]["inserted"] == 300

    aggs = client.get("/api/mongo/aggregations").json()
    assert len(aggs) == 4

    docs = client.get("/api/mongo/documents", params={"limit": 5}).json()
    assert len(docs) == 5
    assert "_id" not in docs[0]                      # projection applied

    ward = client.get("/api/mongo/chart/ward").json()
    assert {"label", "value"} <= set(ward[0])


def test_analytics_endpoints(client):
    summary = client.get("/api/analytics/summary").json()
    assert summary["totals"]["requests"] == 10000

    hourly = client.get("/api/analytics/hourly").json()
    assert len(hourly) > 100

    status = client.get("/api/analytics/status").json()
    assert sum(r["count"] for r in status) == 10000

    top = client.get("/api/analytics/top-pages", params={"limit": 5}).json()
    assert len(top) == 5

    mr = client.get("/api/analytics/mapreduce").json()
    assert mr["mappers"] >= 2 and mr["reducers"] == 1

    uas = client.get("/api/analytics/chart/user_agents").json()
    assert any(r["family"] == "Googlebot" for r in uas)


def test_unknown_route_returns_404(client):
    assert client.get("/api/does-not-exist").status_code == 404
