from tests.conftest import auth_headers, register_and_login


def test_split_groups_equal_split_and_settlement(client):
    token_a, _ = register_and_login(client, email="splitter@spendwise.test")
    token_b, _ = register_and_login(client, email="other_split@spendwise.test")

    # Create group
    g_res = client.post(
        "/api/splits/groups",
        headers=auth_headers(token_a),
        json={"name": "Weekend Cabin Trip", "members": ["Alex", "Jordan", "Sam"]},
    )
    assert g_res.status_code == 201
    grp = g_res.get_json()["group"]

    # Add $300 equal expense paid by Alex -> Jordan owes 100, Sam owes 100
    exp_res = client.post(
        f"/api/splits/groups/{grp['id']}/expenses",
        headers=auth_headers(token_a),
        json={"title": "Cabin Rental", "amount": 300, "paid_by": "Alex"},
    )
    assert exp_res.status_code == 201
    updated = exp_res.get_json()["group"]
    assert updated["balances"]["Alex"] == 200.0
    assert updated["balances"]["Jordan"] == -100.0
    assert updated["balances"]["Sam"] == -100.0

    # Settle Jordan's share
    jordan_share = [s for s in updated["expenses"][0]["shares"] if s["member_name"] == "Jordan"][0]
    s_res = client.post(f"/api/splits/shares/{jordan_share['id']}/settle", headers=auth_headers(token_a))
    assert s_res.status_code == 200
    settled_grp = s_res.get_json()["group"]
    assert settled_grp["balances"]["Jordan"] == 0.0
    assert settled_grp["balances"]["Alex"] == 100.0

    # User B cannot see User A's split groups
    b_res = client.get("/api/splits/groups", headers=auth_headers(token_b)).get_json()
    assert len(b_res["groups"]) == 0
