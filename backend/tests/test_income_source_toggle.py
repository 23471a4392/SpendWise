from tests.conftest import auth_headers, register_and_login


def test_income_source_active_toggle(client):
    token, _ = register_and_login(client, email="inctog@spendwise.test")
    headers = auth_headers(token)

    cr = client.post(
        "/api/income/sources",
        headers=headers,
        json={"name": "Consulting", "category": "Freelancing", "expected_monthly_amount": 1500, "pay_frequency": "monthly"},
    )
    assert cr.status_code == 201
    sid = cr.get_json()["source"]["id"]

    t1 = client.post(f"/api/income/sources/{sid}/toggle", headers=headers)
    assert t1.status_code == 200
    assert t1.get_json()["status"] == "inactive"
    assert t1.get_json()["source"]["is_active"] is False

    t2 = client.post(f"/api/income/sources/{sid}/toggle", headers=headers)
    assert t2.status_code == 200
    assert t2.get_json()["status"] == "active"
    assert t2.get_json()["source"]["is_active"] is True
