from tests.conftest import auth, institution_by_slug, service_by_name


def _profile(client, headers, **overrides):
    body = {
        "step_free_only": False,
        "avoid_stairs": False,
        "avoid_stairs_mandatory": False,
        "prefer_ramps": False,
        "prefer_elevators": False,
        "minimize_walking": False,
        "avoid_long_standing": False,
        "prefer_accessible_waiting": False,
        "staff_assistance": False,
        "notes": "",
    }
    body.update(overrides)
    response = client.put("/api/profile", headers=headers, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def _generate(client, headers, service_name):
    hospital = institution_by_slug(client, "city-hospital")
    service = service_by_name(client, hospital["id"], service_name)
    response = client.post("/api/journeys/generate", headers=headers, json={"institution_id": hospital["id"], "service_id": service["id"]})
    assert response.status_code == 200, response.text
    return response.json(), hospital, service


def _set_elevator(client, status):
    admin = auth(client, "priya@accessflow.dev")
    hospital = institution_by_slug(client, "city-hospital")
    facilities = client.get("/api/facilities", headers=admin, params={"institution_id": hospital["id"]}).json()
    elevator = next(row for row in facilities if row["code"] == "elevator-g")
    response = client.post(
        f"/api/admin/facilities/{elevator['id']}/status",
        headers=admin,
        json={"status": status, "description": "Elevator Bank A is out of service for the sample scenario."},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_step_free_route_excludes_stairs(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_accessible_waiting=False)
    plan, _hospital, _service = _generate(client, headers, "Registration")
    assert plan["ok"] is True
    assert plan["can_start"] is True
    assert plan["uses_stairs"] is False
    assert all(not step["has_stairs"] for step in plan["steps"])
    assert plan["validation_status"] == "verified_accessible"


def test_shorter_preference_selects_the_shorter_valid_route(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_accessible_waiting=False)
    longer, _hospital, _service = _generate(client, headers, "Registration")
    _profile(client, headers, minimize_walking=True, prefer_accessible_waiting=False)
    shorter, _h, _s = _generate(client, headers, "Registration")
    assert shorter["ok"] is True
    assert shorter["uses_stairs"] is True
    assert shorter["total_distance_m"] < longer["total_distance_m"]


def test_unavailable_elevator_is_rejected(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_elevators=True, prefer_ramps=True, prefer_accessible_waiting=False)
    before, *_rest = _generate(client, headers, "Consultation")
    assert before["uses_elevator"] is True
    _set_elevator(client, "temporarily_unavailable")
    after, *_rest = _generate(client, headers, "Consultation")
    assert after["ok"] is True
    assert after["uses_elevator"] is False
    assert after["uses_ramp"] is True
    assert after["uses_stairs"] is False
    assert all(not step["elevator_dependent"] for step in after["steps"])


def test_no_verified_route_is_explained(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_accessible_waiting=False)
    _set_elevator(client, "temporarily_unavailable")
    plan, hospital, service = _generate(client, headers, "Laboratory")
    assert plan["ok"] is False
    assert plan["can_start"] is False
    assert plan["validation_status"] == "no_verified_route"
    assert plan["contact_staff"] is True
    explanation = plan["explanation"].lower()
    assert "not verified" in explanation or "not confirmed accessible" in explanation
    assert "unknown" in explanation
    saved = client.post("/api/journeys", headers=headers, json={"institution_id": hospital["id"], "service_id": service["id"]})
    assert saved.status_code == 422


def test_profile_change_changes_the_next_journey(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_elevators=True, prefer_ramps=True, prefer_accessible_waiting=False)
    first, *_rest = _generate(client, headers, "Consultation")
    assert first["uses_elevator"] is True
    _profile(client, headers, minimize_walking=True, prefer_accessible_waiting=False)
    second, *_rest = _generate(client, headers, "Consultation")
    assert second["uses_stairs"] is True
    assert second["total_distance_m"] < first["total_distance_m"]


def test_unknown_waiting_area_is_not_called_accessible(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_accessible_waiting=True)
    plan, *_rest = _generate(client, headers, "Registration")
    assert plan["validation_status"] == "verified_with_unknowns"
    assert any("unknown" in warning.lower() for warning in plan["warnings"])
    waiting = next(step for step in plan["steps"] if "waiting" in step["location_name"].lower())
    assert "unknown" in waiting["facility_note"].lower()


def test_bank_and_government_journeys_generate(client):
    headers = auth(client, "maya@accessflow.dev")
    _profile(client, headers, step_free_only=True, prefer_elevators=True, prefer_ramps=True)
    for slug, service_name, expect_elevator in (
        ("demo-bank", "Open an account", False),
        ("citizen-centre", "Certificate request", True),
    ):
        institution = institution_by_slug(client, slug)
        service = service_by_name(client, institution["id"], service_name)
        plan = client.post("/api/journeys/generate", headers=headers, json={"institution_id": institution["id"], "service_id": service["id"]}).json()
        assert plan["ok"] is True, plan
        assert plan["uses_stairs"] is False
        assert plan["uses_elevator"] is expect_elevator
        assert plan["sample_data"] is True
