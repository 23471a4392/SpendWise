def test_readiness_probe_and_timing_header(client):
    res = client.get("/api/health/ready")
    assert res.status_code == 200
    assert "X-Process-Time-Ms" in res.headers
    body = res.get_json()
    assert body["status"] == "ready"
    assert body["database"] == "ok"
    assert body["db_latency_ms"] >= 0
    assert body["uptime_seconds"] >= 0
