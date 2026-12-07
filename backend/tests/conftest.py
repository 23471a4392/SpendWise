import os
import sys
import tempfile
import pytest

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from config import TestConfig
from extensions import db
from models.user import User


@pytest.fixture
def app():
    tmp_uploads = tempfile.mkdtemp(prefix="spendwise_test_uploads_")

    class LocalTestConfig(TestConfig):
        UPLOAD_FOLDER = tmp_uploads

    application = create_app(LocalTestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_and_login(client, email="alex@spendwise.test", password="Password123", full_name="Alex Mercer"):
    res = client.post(
        "/api/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert res.status_code == 201, res.get_json()
    data = res.get_json()
    return data["token"], data["user"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
