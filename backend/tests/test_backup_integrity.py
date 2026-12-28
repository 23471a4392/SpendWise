import json
from tests.conftest import auth_headers, register_and_login


def test_backup_checksum_and_integrity_verification(client):
    token, _ = register_and_login(client, email="backup_sha@spendwise.test")
    headers = auth_headers(token)

    exp = client.get("/api/settings/backup", headers=headers)
    assert exp.status_code == 200
    payload = json.loads(exp.data.decode("utf-8"))
    assert "checksum_sha256" in payload

    ver_ok = client.post("/api/settings/backup/verify", headers=headers, json=payload)
    assert ver_ok.status_code == 200
    assert ver_ok.get_json()["valid"] is True
    assert ver_ok.get_json()["checksum_valid"] is True

    # Tamper with payload
    payload["profile"]["currency"] = "EUR"
    ver_bad = client.post("/api/settings/backup/verify", headers=headers, json=payload)
    assert ver_bad.status_code == 400
    assert ver_bad.get_json()["valid"] is False

    res_bad = client.post("/api/settings/restore", headers=headers, json=payload)
    assert res_bad.status_code == 400
