from services.receipt_parser import parse_receipt_text
from tests.conftest import auth_headers, register_and_login


def test_receipt_parser_service_and_api(client):
    sample = """
    WHOLE FOODS MARKET #104
    Date: 2026-02-18
    Organic Apples       $6.50
    Almond Milk          $4.25
    Sales Tax            $0.86
    GRAND TOTAL:        $11.61
    Thank you for shopping!
    """
    parsed = parse_receipt_text(sample)
    assert parsed["merchant"] == "WHOLE FOODS MARKET #104"
    assert parsed["amount"] == 11.61
    assert parsed["tax_amount"] == 0.86
    assert parsed["transaction_date"] == "2026-02-18"
    assert parsed["suggested_category"] == "Groceries"
    assert parsed["confidence"] == "high"

    token, _ = register_and_login(client, email="ocr_user@spendwise.test")
    res = client.post(
        "/api/transactions/parse-receipt",
        headers=auth_headers(token),
        json={"text": sample},
    )
    assert res.status_code == 200
    body = res.get_json()["parsed"]
    assert body["amount"] == 11.61
    assert body["suggested_category"] == "Groceries"

    bad = client.post("/api/transactions/parse-receipt", headers=auth_headers(token), json={"text": ""})
    assert bad.status_code == 400
