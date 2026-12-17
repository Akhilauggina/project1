from tests.conftest import auth, institution_by_slug, service_by_name


def test_disruption_flow_updates_only_affected_journeys(client):
    user = auth(client, "maya@accessflow.dev")
    client.put("/api/profile", headers=user, json={
        "step_free_only": True,
        "avoid_stairs": True,
        "avoid_stairs_mandatory": True,
        "prefer_ramps": True,
        "prefer_elevators": True,
        "minimize_walking": False,
        "avoid_long_standing": False,
        "prefer_accessible_waiting": False,
        "staff_assistance": False,
        "notes": "",
    })
    hospital = institution_by_slug(client, "city-hospital")
    consultation = service_by_name(client, hospital["id"], "Consultation")
    created = client.post("/api/journeys", headers=user, json={"institution_id": hospital["id"], "service_id": consultation["id"]})
    assert created.status_code == 201, created.text
    assert created.json()["uses_elevator"] is True
    started = client.post(f"/api/journeys/{created.json()['id']}/start", headers=user)
    assert started.status_code == 200
    pharmacy = next(row for row in client.get("/api/journeys", headers=user).json() if row["service_name"] == "Pharmacy")
    assert pharmacy["status"] == "completed"

    staff = auth(client, "samuel@accessflow.dev")
    facilities = client.get("/api/facilities", headers=staff).json()
    elevator = next(row for row in facilities if row["code"] == "elevator-g")
    report = client.post("/api/facility-reports", headers=staff, json={
        "location_id": elevator["id"],
        "status": "temporarily_unavailable",
        "description": "Elevator Bank A is not running.",
    })
    assert report.status_code == 201
    assert report.json()["verification_status"] == "pending"
    assert "pending" in report.json()["notice"].lower()
    unchanged = client.get(f"/api/journeys/{created.json()['id']}", headers=user).json()
    assert unchanged["status"] == "active"

    cannot_verify = client.post(f"/api/admin/facility-reports/{report.json()['id']}/verify", headers=staff, json={"accept": True})
    assert cannot_verify.status_code == 403

    admin = auth(client, "priya@accessflow.dev")
    verified = client.post(f"/api/admin/facility-reports/{report.json()['id']}/verify", headers=admin, json={"accept": True})
    assert verified.status_code == 200
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["operational_status"] == "temporarily_unavailable"

    flagged = client.get(f"/api/journeys/{created.json()['id']}", headers=user).json()
    assert flagged["status"] == "needs_review"
    assert flagged["proposed_route"]["uses_ramp"] is True
    assert flagged["proposed_route"]["uses_elevator"] is False
    assert flagged["proposed_route"]["uses_stairs"] is False
    assert flagged["disruption"]["alternative_found"] is True

    still_complete = client.get(f"/api/journeys/{pharmacy['id']}", headers=user).json()
    assert still_complete["status"] == "completed"

    notes = client.get("/api/notifications", headers=user).json()
    assert any(note["title"] == "Route update required" and note["journey_id"] == flagged["id"] for note in notes)

    blocked = client.post(f"/api/journeys/{flagged['id']}/progress", headers=user, json={})
    assert blocked.status_code == 409

    accepted = client.post(f"/api/journeys/{flagged['id']}/accept-reroute", headers=user)
    assert accepted.status_code == 200, accepted.text
    updated = accepted.json()
    assert updated["status"] == "active"
    assert updated["uses_elevator"] is False
    assert updated["uses_ramp"] is True
    assert all(not step["elevator_dependent"] for step in updated["steps"])

    restored = client.post(f"/api/admin/facilities/{elevator['id']}/status", headers=admin, json={
        "status": "available",
        "description": "Elevator Bank A is running again in the sample data.",
    })
    assert restored.status_code == 200
    # The accepted ramp route does not depend on the elevator, so it stays active.
    current = client.get(f"/api/journeys/{flagged['id']}", headers=user).json()
    assert current["status"] == "active"
    assert current["uses_ramp"] is True


def test_no_alternative_when_laboratory_elevator_fails(client):
    user = auth(client, "maya@accessflow.dev")
    client.put("/api/profile", headers=user, json={
        "step_free_only": True,
        "avoid_stairs": True,
        "avoid_stairs_mandatory": True,
        "prefer_ramps": True,
        "prefer_elevators": True,
        "minimize_walking": False,
        "avoid_long_standing": False,
        "prefer_accessible_waiting": False,
        "staff_assistance": False,
        "notes": "",
    })
    hospital = institution_by_slug(client, "city-hospital")
    laboratory = service_by_name(client, hospital["id"], "Laboratory")
    created = client.post("/api/journeys", headers=user, json={"institution_id": hospital["id"], "service_id": laboratory["id"]})
    assert created.status_code == 201, created.text
    client.post(f"/api/journeys/{created.json()['id']}/start", headers=user)
    admin = auth(client, "priya@accessflow.dev")
    facilities = client.get("/api/facilities", headers=admin, params={"institution_id": hospital["id"]}).json()
    elevator = next(row for row in facilities if row["code"] == "elevator-g")
    response = client.post(f"/api/admin/facilities/{elevator['id']}/status", headers=admin, json={
        "status": "temporarily_unavailable",
        "description": "Elevator Bank A is not running, and the laboratory has no verified ramp.",
    })
    assert response.status_code == 200
    flagged = client.get(f"/api/journeys/{created.json()['id']}", headers=user).json()
    assert flagged["status"] == "needs_review"
    assert flagged["proposed_route"] is None
    assert flagged["disruption"]["alternative_found"] is False
    assert "not" in flagged["disruption"]["message"].lower()
    rejected = client.post(f"/api/journeys/{flagged['id']}/accept-reroute", headers=user)
    assert rejected.status_code == 409
