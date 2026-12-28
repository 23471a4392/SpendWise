from datetime import date
from tests.conftest import auth_headers, register_and_login


def test_global_search_across_modules_and_isolation(client):
    token_a, _ = register_and_login(client, email="gsearch_a@spendwise.test")
    token_b, _ = register_and_login(client, email="gsearch_b@spendwise.test")

    client.post(
        "/api/transactions",
        headers=auth_headers(token_a),
        json={
            "type": "expense",
            "category": "Travel",
            "amount": 350,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Credit Card",
            "description": "Kyoto Flight Deposit",
        },
    )
    client.post(
        "/api/goals",
        headers=auth_headers(token_a),
        json={"title": "Kyoto Vacation Fund", "target_amount": 4000, "current_amount": 500},
    )

    res = client.get("/api/search?q=Kyoto", headers=auth_headers(token_a))
    assert res.status_code == 200
    body = res.get_json()
    assert body["total"] == 2
    kinds = {r["kind"] for r in body["results"]}
    assert kinds == {"transaction", "goal"}

    # User B sees 0 results
    res_b = client.get("/api/search?q=Kyoto", headers=auth_headers(token_b)).get_json()
    assert res_b["total"] == 0
