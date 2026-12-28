def test_response_timing_header_and_metrics_endpoint(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert "X-Response-Time-Ms" in health.headers
    assert float(health.headers["X-Response-Time-Ms"]) >= 0.0

    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    body = metrics.get_json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["uptime_seconds"] >= 0.0
