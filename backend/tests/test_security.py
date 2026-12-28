from utils.rate_limiter import reset_rate_limits


def test_security_headers_and_auth_rate_limiting(app, client):
    reset_rate_limits()
    app.config["RATE_LIMIT_AUTH_MAX"] = 3

    # Security headers present on health check
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert health.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    # First 3 login attempts allowed (401 invalid credentials), 4th hits 429 rate limit
    for _ in range(3):
        r = client.post("/api/auth/login", json={"email": "nobody@spendwise.test", "password": "WrongPassword1"})
        assert r.status_code == 401

    blocked = client.post("/api/auth/login", json={"email": "nobody@spendwise.test", "password": "WrongPassword1"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers

    reset_rate_limits()
    app.config.pop("RATE_LIMIT_AUTH_MAX", None)
