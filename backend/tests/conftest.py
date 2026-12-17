import os
import tempfile
from pathlib import Path

_root = Path(tempfile.mkdtemp(prefix="accessflow-tests-"))
os.environ["DATABASE_URL"] = "sqlite:///" + (_root / "bootstrap.db").as_posix()
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["AUTO_SEED"] = "0"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"
os.environ["DEMO_PASSWORD"] = "AccessFlow123!"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

import pytest
from fastapi.testclient import TestClient

from app.database import init_db, open_session, reset_engine
from app.main import app
from app.seed import DEMO_PASSWORD, seed_demo


@pytest.fixture()
def client(tmp_path):
    os.environ["DATABASE_URL"] = "sqlite:///" + (tmp_path / "case.db").as_posix()
    reset_engine()
    init_db()
    session = open_session()
    try:
        seed_demo(session)
    finally:
        session.close()
    with TestClient(app) as test_client:
        yield test_client
    reset_engine()


def login(client, email, password=DEMO_PASSWORD):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    body = response.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def auth(client, email):
    headers, _user = login(client, email)
    return headers


def institution_by_slug(client, slug):
    rows = client.get("/api/institutions").json()
    return next(row for row in rows if row["slug"] == slug)


def service_by_name(client, institution_id, name):
    rows = client.get("/api/services", params={"institution_id": institution_id}).json()
    return next(row for row in rows if row["name"] == name)
