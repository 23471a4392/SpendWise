from tests.conftest import auth_headers, register_and_login


def test_custom_dashboard_layout_preferences(client):
    token, _ = register_and_login(client, email="layout_user@spendwise.test")
    headers = auth_headers(token)

    res1 = client.get("/api/settings/dashboard-layout", headers=headers)
    assert res1.status_code == 200
    widgets = res1.get_json()["widgets"]
    assert len(widgets) == 6
    assert all(w["visible"] is True for w in widgets)

    updated = [
        {**w, "visible": False} if w["id"] == "upcoming_payments" else w
        for w in widgets
    ]
    res2 = client.put("/api/settings/dashboard-layout", headers=headers, json={"widgets": updated})
    assert res2.status_code == 200

    res3 = client.get("/api/settings/dashboard-layout", headers=headers)
    assert res3.status_code == 200
    by_id = {w["id"]: w["visible"] for w in res3.get_json()["widgets"]}
    assert by_id["upcoming_payments"] is False
    assert by_id["kpis"] is True

    bad = client.put("/api/settings/dashboard-layout", headers=headers, json={"widgets": []})
    assert bad.status_code == 400
