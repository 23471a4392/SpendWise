from tests.conftest import auth_headers, register_and_login


def test_supported_currencies_and_preferences_api(client):
    token, _ = register_and_login(client, email="curr_meta@spendwise.test")
    res = client.get("/api/settings/currencies", headers=auth_headers(token))
    assert res.status_code == 200
    data = res.get_json()
    codes = {c["code"] for c in data["currencies"]}
    assert {"USD", "EUR", "GBP", "INR", "JPY"}.issubset(codes)
    jpy = next(c for c in data["currencies"] if c["code"] == "JPY")
    assert jpy["decimals"] == 0
    assert "YYYY-MM-DD" in data["date_formats"]
    assert "charcoal-emerald" in data["themes"]
    assert "UPI" in data["payment_methods"]
