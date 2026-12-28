from tests.conftest import auth_headers, register_and_login


def test_fx_custom_rate_conversion_and_isolation(client):
    token_a, _ = register_and_login(client, email="fx_a@spendwise.test")
    token_b, _ = register_and_login(client, email="fx_b@spendwise.test")

    # Set custom USD -> EUR rate
    r_res = client.put(
        "/api/fx/rates",
        headers=auth_headers(token_a),
        json={"base_currency": "USD", "quote_currency": "EUR", "rate": 0.95},
    )
    assert r_res.status_code == 200
    assert r_res.get_json()["rate"]["rate"] == 0.95

    # Convert 1000 USD -> 950 EUR and save to ledger
    c_res = client.post(
        "/api/fx/convert",
        headers=auth_headers(token_a),
        json={"from_currency": "USD", "to_currency": "EUR", "from_amount": 1000, "note": "Vendor wire"},
    )
    assert c_res.status_code == 201
    entry = c_res.get_json()["entry"]
    assert entry["to_amount"] == 950.0
    assert entry["rate_used"] == 0.95

    # User B has 0 FX entries
    ov_b = client.get("/api/fx", headers=auth_headers(token_b)).get_json()
    assert ov_b["total_converted_entries"] == 0

    # Delete entry
    del_res = client.delete(f"/api/fx/entries/{entry['id']}", headers=auth_headers(token_a))
    assert del_res.status_code == 200
