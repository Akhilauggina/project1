from tests.conftest import auth, institution_by_slug, service_by_name


def _started_consultation(client):
    headers = auth(client, "maya@accessflow.dev")
    client.put("/api/profile", headers=headers, json={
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
    service = service_by_name(client, hospital["id"], "Consultation")
    created = client.post("/api/journeys", headers=headers, json={"institution_id": hospital["id"], "service_id": service["id"]})
    assert created.status_code == 201, created.text
    started = client.post(f"/api/journeys/{created.json()['id']}/start", headers=headers)
    assert started.status_code == 200, started.text
    return headers, started.json()


def test_checkpoint_validation_cases(client):
    headers, journey = _started_consultation(client)
    journey_id = journey["id"]
    invalid = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "NO-SUCH-CODE"})
    assert invalid.status_code == 404
    wrong = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "BANK-SERVICE"})
    assert wrong.status_code == 400
    assert "different institution" in wrong.json()["detail"].lower()
    outside = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "HOSP-PHARM"})
    assert outside.status_code == 400
    assert "not part of your active journey" in outside.json()["detail"].lower()

    admin = auth(client, "priya@accessflow.dev")
    checkpoints = client.get("/api/admin/checkpoints", headers=admin).json()
    lab = next(row for row in checkpoints if row["code"] == "HOSP-LAB")
    turned_off = client.patch(f"/api/admin/checkpoints/{lab['id']}", headers=admin, json={"active": False})
    assert turned_off.status_code == 200
    inactive = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "AFCHK:HOSP-LAB"})
    assert inactive.status_code == 400
    assert "inactive" in inactive.json()["detail"].lower()

    before = client.get(f"/api/journeys/{journey_id}", headers=headers).json()
    first = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "HOSP-REG"})
    second = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "HOSP-REG"})
    assert first.status_code == 200 and second.status_code == 200
    assert first.json()["matches_current_step"] is False
    after_scans = client.get(f"/api/journeys/{journey_id}", headers=headers).json()
    assert after_scans["progress"] == before["progress"]

    manual = client.post(f"/api/journeys/{journey_id}/progress", headers=headers, json={})
    assert manual.status_code == 200
    assert manual.json()["journey"]["progress"]["completed"] == 1

    for _ in range(8):
        current = client.get(f"/api/journeys/{journey_id}", headers=headers).json()
        registration_steps = [step for step in current["steps"] if step["location_name"] == "Registration Counter 03"]
        if registration_steps and all(step["status"] == "completed" for step in registration_steps):
            break
        step = next(item for item in current["steps"] if item["status"] == "current")
        code = "HOSP-REG" if step["location_name"] == "Registration Counter 03" else None
        advanced = client.post(f"/api/journeys/{journey_id}/progress", headers=headers, json={"checkpoint_code": code} if code else {})
        assert advanced.status_code == 200, advanced.text
    duplicate = client.post(f"/api/journeys/{journey_id}/scan", headers=headers, json={"code": "HOSP-REG"})
    assert duplicate.status_code == 409

    persisted = client.get(f"/api/journeys/{journey_id}", headers=headers).json()
    assert persisted["progress"]["completed"] >= 2
    assert any(step["status"] == "completed" for step in persisted["steps"])


def test_qr_download_is_admin_only(client):
    user = auth(client, "maya@accessflow.dev")
    admin = auth(client, "priya@accessflow.dev")
    checkpoints = client.get("/api/admin/checkpoints", headers=admin).json()
    checkpoint_id = checkpoints[0]["id"]
    forbidden = client.get(f"/api/admin/checkpoints/{checkpoint_id}/qr", headers=user)
    assert forbidden.status_code == 403
    image = client.get(f"/api/admin/checkpoints/{checkpoint_id}/qr", headers=admin)
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    assert image.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_assistance_workflow_and_duplicates(client):
    headers, journey = _started_consultation(client)
    hospital = institution_by_slug(client, "city-hospital")
    created = client.post("/api/assistance", headers=headers, json={
        "institution_id": hospital["id"],
        "journey_id": journey["id"],
        "request_type": "route",
        "message": "I need help finding the step-free way to consultation.",
    })
    assert created.status_code == 201
    duplicate = client.post("/api/assistance", headers=headers, json={
        "institution_id": hospital["id"],
        "journey_id": journey["id"],
        "request_type": "route",
        "message": "I need help finding the step-free way to consultation.",
    })
    assert duplicate.status_code == 409
    staff = auth(client, "samuel@accessflow.dev")
    queue = client.get("/api/assistance", headers=staff).json()
    assert any(row["id"] == created.json()["id"] for row in queue)
    accepted = client.patch(f"/api/assistance/{created.json()['id']}", headers=staff, json={"status": "accepted", "response": "I am on the way to the accessible entrance."})
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    resolved = client.patch(f"/api/assistance/{created.json()['id']}", headers=staff, json={"status": "resolved", "response": "Met at the accessible entrance."})
    assert resolved.status_code == 200
    mine = client.get("/api/assistance", headers=headers).json()
    assert mine[0]["status"] == "resolved"
    notes = client.get("/api/notifications", headers=headers).json()
    assert any(note["kind"] == "assistance" for note in notes)
    user_cannot_accept = client.patch(f"/api/assistance/{created.json()['id']}", headers=headers, json={"status": "accepted"})
    assert user_cannot_accept.status_code == 403
