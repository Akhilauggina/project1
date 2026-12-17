from app.security import create_access_token
from tests.conftest import auth, institution_by_slug, login


def test_register_login_and_me(client):
    created = client.post("/api/auth/register", json={"full_name": "Noah Adeyemi", "email": "noah@example.com", "password": "correct-horse"})
    assert created.status_code == 201
    token = created.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "user"
    assert "password" not in me.json()
    again = client.post("/api/auth/login", json={"email": "noah@example.com", "password": "correct-horse"})
    assert again.status_code == 200
    assert again.json()["user"]["email"] == "noah@example.com"


def test_invalid_login_and_short_password(client):
    bad = client.post("/api/auth/login", json={"email": "maya@accessflow.dev", "password": "wrong-password"})
    assert bad.status_code == 401
    assert "incorrect" in bad.json()["detail"].lower()
    short = client.post("/api/auth/register", json={"full_name": "Ada", "email": "ada@example.com", "password": "short"})
    assert short.status_code == 422


def test_duplicate_email(client):
    response = client.post("/api/auth/register", json={"full_name": "Maya Copy", "email": "maya@accessflow.dev", "password": "correct-horse"})
    assert response.status_code == 409


def test_expired_token(client):
    headers, user = login(client, "maya@accessflow.dev")
    token = create_access_token(user["id"], user["role"], expired=True)
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert "session" in response.json()["detail"].lower()


def test_role_authorization(client):
    user_headers = auth(client, "maya@accessflow.dev")
    staff_headers = auth(client, "samuel@accessflow.dev")
    admin_headers = auth(client, "priya@accessflow.dev")
    assert client.get("/api/admin/analytics", headers=user_headers).status_code == 403
    assert client.get("/api/admin/analytics", headers=staff_headers).status_code == 403
    analytics = client.get("/api/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert analytics.json()["institutions"] == 3
    assert analytics.json()["completed_journeys"] == 1
    hospital = institution_by_slug(client, "city-hospital")
    blocked = client.delete(f"/api/admin/institutions/{hospital['id']}", headers=staff_headers)
    assert blocked.status_code == 403


def test_institutions_are_sample_data_and_unknown_is_not_accessible(client):
    hospital = institution_by_slug(client, "city-hospital")
    assert hospital["data_origin"] == "sample"
    assert hospital["unknown_facilities"] >= 1
    assert "accessible" not in hospital
    detail = client.get(f"/api/institutions/{hospital['id']}").json()
    toilet = next(feature for feature in detail["features"] if "toilet" in feature["name"].lower())
    assert toilet["status"] == "unknown"
    assert toilet["verification_status"] == "unverified"
    kinds = {row["kind"] for row in client.get("/api/institutions").json()}
    assert kinds == {"hospital", "bank", "government"}


def test_search_filter(client):
    rows = client.get("/api/institutions", params={"q": "civic", "kind": "government"}).json()
    assert len(rows) == 1
    assert rows[0]["slug"] == "citizen-centre"
    assert client.get("/api/institutions", params={"q": "does-not-exist"}).json() == []


def test_profile_update_persists(client):
    headers = auth(client, "maya@accessflow.dev")
    saved = client.put("/api/profile", headers=headers, json={
        "step_free_only": False,
        "avoid_stairs": False,
        "avoid_stairs_mandatory": False,
        "prefer_ramps": False,
        "prefer_elevators": False,
        "minimize_walking": True,
        "avoid_long_standing": True,
        "prefer_accessible_waiting": False,
        "staff_assistance": True,
        "notes": "Shorter walks today.",
    })
    assert saved.status_code == 200
    assert saved.json()["minimize_walking"] is True
    assert saved.json()["notes"] == "Shorter walks today."
    again = client.get("/api/profile", headers=headers)
    assert again.json()["minimize_walking"] is True
    forced = client.put("/api/profile", headers=headers, json={
        "step_free_only": True,
        "avoid_stairs": False,
        "avoid_stairs_mandatory": False,
        "prefer_ramps": True,
        "prefer_elevators": True,
        "minimize_walking": False,
        "avoid_long_standing": False,
        "prefer_accessible_waiting": False,
        "staff_assistance": False,
        "notes": "",
    })
    assert forced.json()["avoid_stairs_mandatory"] is True


def test_user_cannot_read_another_users_journey(client):
    headers = auth(client, "maya@accessflow.dev")
    journeys = client.get("/api/journeys", headers=headers).json()
    assert journeys
    other = client.post("/api/auth/register", json={"full_name": "Imani Cole", "email": "imani@example.com", "password": "correct-horse"})
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    hidden = client.get(f"/api/journeys/{journeys[0]['id']}", headers=other_headers)
    assert hidden.status_code == 404
    assert client.get("/api/journeys", headers=other_headers).json() == []
