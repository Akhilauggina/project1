import json
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import (
    AccessibilityProfile,
    Building,
    Connection,
    Floor,
    Institution,
    Journey,
    JourneyProgress,
    JourneyStep,
    Location,
    QRCheckpoint,
    Service,
    ServiceStep,
    User,
    utcnow,
)
from app.services.routing import EdgeView, NodeView, ProfileView, describe_edge, plan_route


def loads(value, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def profile_view(profile: AccessibilityProfile) -> ProfileView:
    step_free = bool(profile.step_free_only)
    avoid_mandatory = bool(profile.avoid_stairs_mandatory or step_free)
    return ProfileView(
        step_free_only=step_free,
        avoid_stairs=True if avoid_mandatory else bool(profile.avoid_stairs),
        avoid_stairs_mandatory=avoid_mandatory,
        prefer_ramps=bool(profile.prefer_ramps),
        prefer_elevators=bool(profile.prefer_elevators),
        minimize_walking=bool(profile.minimize_walking),
        avoid_long_standing=bool(profile.avoid_long_standing),
        prefer_accessible_waiting=bool(profile.prefer_accessible_waiting),
        staff_assistance=bool(profile.staff_assistance),
    )


def normalize_profile_flags(step_free_only: bool, avoid_stairs: bool, avoid_stairs_mandatory: bool):
    if step_free_only:
        return True, True, True
    if avoid_stairs_mandatory:
        return False, True, True
    return step_free_only, avoid_stairs, False


def _building_graph(db: Session, building_id: int):
    locations = db.query(Location).filter(Location.building_id == building_id).all()
    floors = {floor.id: floor for floor in db.query(Floor).filter(Floor.building_id == building_id).all()}
    connections = db.query(Connection).filter(Connection.building_id == building_id).all()
    nodes = {}
    for loc in locations:
        floor = floors.get(loc.floor_id)
        nodes[loc.id] = NodeView(
            id=loc.id,
            code=loc.code,
            name=loc.name,
            short_name=loc.short_name,
            kind=loc.kind,
            floor_name=floor.name if floor else "",
            floor_level=floor.level if floor else 0,
            operational_status=loc.operational_status,
            verification_status=loc.verification_status,
        )
    edges = [
        EdgeView(
            id=conn.id,
            source_id=conn.source_location_id,
            dest_id=conn.destination_location_id,
            distance_m=conn.distance_m,
            has_stairs=conn.has_stairs,
            step_free=conn.step_free,
            has_ramp=conn.has_ramp,
            elevator_dependent=conn.elevator_dependent,
            depends_on_location_id=conn.depends_on_location_id,
            surface_condition=conn.surface_condition,
            status=conn.status,
            verification_status=conn.verification_status,
        )
        for conn in connections
    ]
    entrances = [loc.id for loc in locations if loc.kind == "entrance"]
    return nodes, edges, entrances


def _facility_note(node: NodeView | None) -> str:
    if node is None:
        return ""
    if node.operational_status == "unknown":
        return f"{node.name} has unknown status. Unknown is not treated as accessible."
    if node.verification_status != "verified":
        return f"{node.name} is not verified in the sample records."
    if node.operational_status != "available":
        return f"{node.name} is {node.operational_status.replace('_', ' ')}."
    return ""


def _step_from_edge(edge: EdgeView, nodes: dict[int, NodeView], sequence: int):
    src = nodes[edge.source_id]
    dst = nodes[edge.dest_id]
    note = _facility_note(dst)
    if edge.surface_condition == "unknown":
        extra = f"The surface between {src.name} and {dst.name} is unknown."
        note = f"{note} {extra}".strip()
    if edge.verification_status != "verified":
        note = f"{note} This connection is not verified.".strip()
    return {
        "sequence": sequence,
        "step_type": "travel",
        "title": f"Go to {dst.short_name}",
        "instruction": describe_edge(edge, src, dst),
        "location_id": dst.id,
        "from_location_id": src.id,
        "location_name": dst.name,
        "location_kind": dst.kind,
        "floor_name": dst.floor_name,
        "from_location_name": src.name,
        "distance_m": edge.distance_m,
        "has_stairs": edge.has_stairs or not edge.step_free,
        "step_free": edge.step_free and not edge.has_stairs,
        "has_ramp": edge.has_ramp,
        "elevator_dependent": edge.elevator_dependent,
        "verification_status": edge.verification_status,
        "facility_note": note,
        "connection_ids": [edge.id],
    }


def _step_from_service(service_step: ServiceStep, nodes: dict[int, NodeView], sequence: int):
    node = nodes.get(service_step.location_id)
    return {
        "sequence": sequence,
        "step_type": "service",
        "title": service_step.title,
        "instruction": service_step.instruction,
        "location_id": service_step.location_id,
        "from_location_id": None,
        "location_name": node.name if node else "",
        "location_kind": node.kind if node else "",
        "floor_name": node.floor_name if node else "",
        "from_location_name": "",
        "distance_m": 0,
        "has_stairs": False,
        "step_free": True,
        "has_ramp": False,
        "elevator_dependent": False,
        "verification_status": node.verification_status if node else "unverified",
        "facility_note": _facility_note(node),
        "connection_ids": [],
    }


def included_service_steps(service: Service, profile: ProfileView):
    chosen = []
    for step in sorted(service.steps, key=lambda item: item.sequence):
        if step.include_when == "always":
            chosen.append(step)
        elif step.include_when == "accessible_waiting" and profile.prefer_accessible_waiting:
            chosen.append(step)
        elif step.include_when == "staff_assistance" and profile.staff_assistance:
            chosen.append(step)
    return chosen


def steps_for_plan(plan: dict, service_steps: list[ServiceStep], nodes: dict[int, NodeView]):
    by_location: dict[int, list] = {}
    for step in service_steps:
        by_location.setdefault(step.location_id, []).append(step)
    edges = plan.get("edges") or []
    start_id = edges[0].source_id if edges else (plan.get("location_ids") or [None])[0]
    assembled = []
    if start_id in by_location and not any(edge.dest_id == start_id for edge in edges):
        while by_location.get(start_id):
            assembled.append(_step_from_service(by_location[start_id].pop(0), nodes, 0))
    for edge in edges:
        assembled.append(_step_from_edge(edge, nodes, 0))
        queue = by_location.get(edge.dest_id) or []
        if queue:
            assembled.append(_step_from_service(queue.pop(0), nodes, 0))
    if not edges and plan.get("ok"):
        for step in service_steps:
            assembled.append(_step_from_service(step, nodes, 0))
    for index, row in enumerate(assembled, start=1):
        row["sequence"] = index
    return assembled


def build_plan(db: Session, user: User, institution_id: int, service_id: int, *, start_location_id: int | None = None, waypoint_ids: list[int] | None = None):
    institution = db.get(Institution, institution_id)
    service = db.get(Service, service_id)
    if not institution or not service or service.institution_id != institution.id:
        raise HTTPException(status_code=404, detail="That institution or service was not found.")
    profile = user.profile
    if profile is None:
        raise HTTPException(status_code=400, detail="Save an accessibility profile before planning a journey.")
    prefs = profile_view(profile)
    building = db.get(Building, service.building_id)
    nodes, edges, entrances = _building_graph(db, service.building_id)
    service_steps = included_service_steps(service, prefs)
    if waypoint_ids is None:
        waypoints = [step.location_id for step in service_steps]
    else:
        waypoints = list(waypoint_ids)
        service_steps = [step for step in service_steps if step.location_id in waypoints]
    if not waypoints:
        raise HTTPException(status_code=400, detail="This service has no steps in the sample data.")
    plan = plan_route(nodes, edges, entrances, waypoints, prefs, fixed_start=start_location_id)
    step_rows = steps_for_plan(plan, service_steps, nodes) if plan["ok"] else []
    # A verified walk can still arrive at an unknown facility. Surface that on the service step.
    warnings = list(plan["warnings"])
    for row in step_rows:
        if row["facility_note"] and row["facility_note"] not in warnings:
            warnings.append(row["facility_note"])
    if warnings and plan["validation_status"] == "verified_accessible":
        plan["validation_status"] = "verified_with_unknowns"
        plan["explanation"] = "A route meets your mandatory requirements, but some facilities on it are unknown or unverified. Those places are not marked accessible."
    return {
        **plan,
        "warnings": warnings,
        "steps": step_rows,
        "institution_id": institution.id,
        "service_id": service.id,
        "building_id": building.id if building else service.building_id,
        "documents": loads(service.documents_json, []),
        "service_instructions": service.instructions,
        "service_name": service.name,
        "institution_name": institution.name,
        "sample_data": institution.data_origin == "sample",
        "edges": plan.get("edges", []),
    }


def _write_steps(db: Session, journey: Journey, step_rows: list[dict]):
    for row in step_rows:
        db.add(
            JourneyStep(
                journey_id=journey.id,
                sequence=row["sequence"],
                step_type=row["step_type"],
                status="pending",
                title=row["title"],
                instruction=row["instruction"],
                location_id=row["location_id"],
                from_location_id=row["from_location_id"],
                location_name=row["location_name"],
                location_kind=row["location_kind"],
                floor_name=row["floor_name"],
                from_location_name=row["from_location_name"],
                distance_m=row["distance_m"],
                has_stairs=row["has_stairs"],
                step_free=row["step_free"],
                has_ramp=row["has_ramp"],
                elevator_dependent=row["elevator_dependent"],
                verification_status=row["verification_status"],
                facility_note=row["facility_note"],
                connection_ids_json=json.dumps(row["connection_ids"]),
            )
        )


def apply_plan_fields(journey: Journey, plan: dict):
    journey.validation_status = plan["validation_status"]
    journey.total_distance_m = plan["total_distance_m"]
    journey.uses_stairs = plan["uses_stairs"]
    journey.uses_elevator = plan["uses_elevator"]
    journey.uses_ramp = plan["uses_ramp"]
    journey.explanation = plan["explanation"]
    journey.warnings_json = json.dumps(plan["warnings"])
    journey.notes_json = json.dumps(plan["notes"])
    journey.building_id = plan["building_id"]
    journey.updated_at = utcnow()


def create_journey(db: Session, user: User, institution_id: int, service_id: int) -> Journey:
    plan = build_plan(db, user, institution_id, service_id)
    if not plan["can_start"]:
        raise HTTPException(status_code=422, detail=plan["explanation"])
    journey = Journey(
        user_id=user.id,
        institution_id=institution_id,
        service_id=service_id,
        building_id=plan["building_id"],
        status="planned",
    )
    apply_plan_fields(journey, plan)
    db.add(journey)
    db.flush()
    _write_steps(db, journey, plan["steps"])
    db.add(JourneyProgress(journey_id=journey.id, event="created", note="Journey saved from the current accessibility profile."))
    db.commit()
    db.refresh(journey)
    return journey


def owned_journey(db: Session, user: User, journey_id: int) -> Journey:
    journey = db.get(Journey, journey_id)
    if not journey or journey.user_id != user.id:
        raise HTTPException(status_code=404, detail="That journey was not found.")
    return journey


def start_journey(db: Session, user: User, journey_id: int) -> Journey:
    journey = owned_journey(db, user, journey_id)
    if journey.status == "active":
        return journey
    if journey.status != "planned":
        raise HTTPException(status_code=400, detail="Only a planned journey can be started.")
    if journey.validation_status not in {"verified_accessible", "verified_with_unknowns"}:
        raise HTTPException(status_code=400, detail="This journey is not verified for starting.")
    steps = list(journey.steps)
    if not steps:
        raise HTTPException(status_code=400, detail="This journey has no steps.")
    steps[0].status = "current"
    journey.status = "active"
    journey.current_step_index = 0
    journey.started_at = utcnow()
    journey.updated_at = utcnow()
    db.add(JourneyProgress(journey_id=journey.id, step_id=steps[0].id, event="started", note="Journey started."))
    db.commit()
    db.refresh(journey)
    return journey


def _ordered_steps(journey: Journey):
    return sorted(journey.steps, key=lambda step: step.sequence)


def current_step(journey: Journey):
    steps = _ordered_steps(journey)
    for step in steps:
        if step.status == "current":
            return step
    return None


def confirm_current(db: Session, user: User, journey_id: int, checkpoint_code: str | None = None) -> dict:
    journey = owned_journey(db, user, journey_id)
    if journey.status == "needs_review":
        raise HTTPException(status_code=409, detail="Review the route update before continuing.")
    if journey.status != "active":
        raise HTTPException(status_code=400, detail="Start the journey before confirming a step.")
    step = current_step(journey)
    if step is None:
        raise HTTPException(status_code=400, detail="This journey has no current step.")
    if checkpoint_code:
        checkpoint = _checkpoint_for_journey(db, journey, checkpoint_code)
        if checkpoint.location_id != step.location_id:
            raise HTTPException(status_code=400, detail="That checkpoint is not the next stop. Confirm steps in order, or use the manual arrival control for the current step.")
    step.status = "completed"
    steps = _ordered_steps(journey)
    nxt = next((item for item in steps if item.sequence > step.sequence), None)
    if nxt:
        nxt.status = "current"
        journey.current_step_index = nxt.sequence - 1
        event = "advanced"
        message = f"Arrival confirmed at {step.location_name}. Next: {nxt.title}."
    else:
        journey.status = "completed"
        journey.completed_at = utcnow()
        journey.current_step_index = step.sequence - 1
        event = "completed"
        message = f"Arrival confirmed at {step.location_name}. This journey is complete."
    journey.updated_at = utcnow()
    db.add(JourneyProgress(journey_id=journey.id, step_id=step.id, event=event, note=message))
    db.commit()
    db.refresh(journey)
    return {"message": message, "journey_id": journey.id, "status": journey.status}


def parse_checkpoint_code(raw: str) -> str:
    text = (raw or "").strip()
    if text.upper().startswith("AFCHK:"):
        text = text.split(":", 1)[1].strip()
    return text.upper()


def _checkpoint_for_journey(db: Session, journey: Journey, raw: str) -> QRCheckpoint:
    code = parse_checkpoint_code(raw)
    checkpoint = db.query(QRCheckpoint).filter(QRCheckpoint.code == code).first()
    if not checkpoint:
        raise HTTPException(status_code=404, detail="That checkpoint code is not valid.")
    if not checkpoint.active:
        raise HTTPException(status_code=400, detail="This checkpoint is inactive.")
    if checkpoint.institution_id != journey.institution_id:
        raise HTTPException(status_code=400, detail="This checkpoint belongs to a different institution.")
    on_journey = any(step.location_id == checkpoint.location_id for step in journey.steps)
    if not on_journey:
        raise HTTPException(status_code=400, detail="This checkpoint is not part of your active journey.")
    return checkpoint


def scan_checkpoint(db: Session, user: User, journey_id: int, raw: str) -> dict:
    journey = owned_journey(db, user, journey_id)
    if journey.status not in {"active", "needs_review"}:
        raise HTTPException(status_code=400, detail="Start the journey before scanning a checkpoint.")
    checkpoint = _checkpoint_for_journey(db, journey, raw)
    location = db.get(Location, checkpoint.location_id)
    steps = _ordered_steps(journey)
    matching = [step for step in steps if step.location_id == checkpoint.location_id]
    if matching and all(step.status == "completed" for step in matching):
        raise HTTPException(status_code=409, detail=f"You already confirmed {location.name if location else 'that location'}.")
    current = current_step(journey)
    matches = bool(current and current.location_id == checkpoint.location_id and current.status == "current")
    next_title = current.title if current else "Review your route"
    if journey.status == "needs_review":
        message = "This checkpoint is valid, but your route needs review before you continue."
        matches = False
    elif matches:
        message = f"You scanned {location.name if location else 'this checkpoint'}. Confirm arrival when you are ready. Scanning does not complete the step by itself."
    else:
        message = f"{location.name if location else 'This checkpoint'} is on your journey, but it is not the next stop. Next: {next_title}."
    return {
        "valid": True,
        "matches_current_step": matches,
        "already_confirmed": False,
        "checkpoint_id": checkpoint.id,
        "code": checkpoint.code,
        "location_id": checkpoint.location_id,
        "location_name": location.name if location else "",
        "message": message,
        "next_step": next_title,
    }


def cancel_journey(db: Session, user: User, journey_id: int) -> Journey:
    journey = owned_journey(db, user, journey_id)
    if journey.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=400, detail="This journey is already closed.")
    journey.status = "cancelled"
    journey.updated_at = utcnow()
    db.add(JourneyProgress(journey_id=journey.id, event="cancelled", note="Journey cancelled by the user."))
    db.commit()
    db.refresh(journey)
    return journey


def accept_reroute(db: Session, user: User, journey_id: int) -> Journey:
    journey = owned_journey(db, user, journey_id)
    if not journey.proposed_json:
        raise HTTPException(status_code=409, detail="There is no verified alternative to accept.")
    proposed = loads(journey.proposed_json, {})
    new_rows = proposed.get("steps") or []
    if not new_rows:
        raise HTTPException(status_code=409, detail="There is no verified alternative to accept.")
    removable = [step.id for step in journey.steps if step.status != "completed"]
    if removable:
        db.query(JourneyProgress).filter(JourneyProgress.step_id.in_(removable)).update({JourneyProgress.step_id: None}, synchronize_session=False)
    for step in list(journey.steps):
        if step.id in removable:
            db.delete(step)
    db.flush()
    db.expire(journey, ["steps"])
    kept = list(journey.steps)
    start_seq = max((step.sequence for step in kept), default=0)
    for offset, row in enumerate(new_rows, start=1):
        row = dict(row)
        row["sequence"] = start_seq + offset
        _write_steps(db, journey, [row])
    db.flush()
    db.refresh(journey)
    journey.validation_status = proposed.get("validation_status", journey.validation_status)
    journey.total_distance_m = proposed.get("total_distance_m", journey.total_distance_m)
    journey.uses_stairs = proposed.get("uses_stairs", False)
    journey.uses_elevator = proposed.get("uses_elevator", False)
    journey.uses_ramp = proposed.get("uses_ramp", False)
    journey.explanation = proposed.get("explanation", journey.explanation)
    journey.warnings_json = json.dumps(proposed.get("warnings") or [])
    journey.notes_json = json.dumps(proposed.get("notes") or [])
    journey.proposed_json = None
    journey.disruption_json = json.dumps({
        **(loads(journey.disruption_json, {}) or {}),
        "resolved_by": "reroute_accepted",
    })
    pending = [step for step in _ordered_steps(journey) if step.status != "completed"]
    if journey.started_at:
        journey.status = "active"
        if pending:
            pending[0].status = "current"
            for extra in pending[1:]:
                extra.status = "pending"
            journey.current_step_index = pending[0].sequence - 1
        else:
            journey.status = "completed"
            journey.completed_at = utcnow()
    else:
        journey.status = "planned"
        journey.current_step_index = None
        for step in pending:
            step.status = "pending"
    journey.updated_at = utcnow()
    db.add(JourneyProgress(journey_id=journey.id, event="reroute_accepted", note="The user accepted the updated route."))
    db.commit()
    db.refresh(journey)
    return journey


def public_plan(plan: dict) -> dict:
    return {
        "ok": plan["ok"],
        "can_start": plan["can_start"],
        "validation_status": plan["validation_status"],
        "explanation": plan["explanation"],
        "warnings": plan["warnings"],
        "notes": plan["notes"],
        "total_distance_m": plan["total_distance_m"],
        "uses_stairs": plan["uses_stairs"],
        "uses_elevator": plan["uses_elevator"],
        "uses_ramp": plan["uses_ramp"],
        "documents": plan.get("documents", []),
        "service_instructions": plan.get("service_instructions", ""),
        "service_name": plan.get("service_name", ""),
        "institution_name": plan.get("institution_name", ""),
        "institution_id": plan.get("institution_id"),
        "service_id": plan.get("service_id"),
        "building_id": plan.get("building_id"),
        "sample_data": plan.get("sample_data", True),
        "contact_staff": plan.get("contact_staff", False),
        "steps": plan.get("steps", []),
        "route_location_ids": plan.get("location_ids", []),
        "route_connection_ids": [edge.id for edge in plan.get("edges", [])],
    }


def step_dict(step: JourneyStep) -> dict:
    return {
        "id": step.id,
        "sequence": step.sequence,
        "step_type": step.step_type,
        "status": step.status,
        "title": step.title,
        "instruction": step.instruction,
        "location_id": step.location_id,
        "from_location_id": step.from_location_id,
        "location_name": step.location_name,
        "location_kind": step.location_kind,
        "floor_name": step.floor_name,
        "from_location_name": step.from_location_name,
        "distance_m": step.distance_m,
        "has_stairs": step.has_stairs,
        "step_free": step.step_free,
        "has_ramp": step.has_ramp,
        "elevator_dependent": step.elevator_dependent,
        "verification_status": step.verification_status,
        "facility_note": step.facility_note,
        "connection_ids": loads(step.connection_ids_json, []),
    }


def iso(value: datetime | None):
    if value is None:
        return None
    return value.isoformat()


def journey_summary(db: Session, journey: Journey) -> dict:
    institution = db.get(Institution, journey.institution_id)
    service = db.get(Service, journey.service_id)
    steps = _ordered_steps(journey)
    completed = sum(1 for step in steps if step.status == "completed")
    total = len(steps)
    return {
        "id": journey.id,
        "status": journey.status,
        "validation_status": journey.validation_status,
        "total_distance_m": journey.total_distance_m,
        "uses_stairs": journey.uses_stairs,
        "uses_elevator": journey.uses_elevator,
        "uses_ramp": journey.uses_ramp,
        "institution_id": journey.institution_id,
        "institution_name": institution.name if institution else "",
        "institution_kind": institution.kind if institution else "",
        "data_origin": institution.data_origin if institution else "sample",
        "service_id": journey.service_id,
        "service_name": service.name if service else "",
        "building_id": journey.building_id,
        "created_at": iso(journey.created_at),
        "started_at": iso(journey.started_at),
        "completed_at": iso(journey.completed_at),
        "progress": {"completed": completed, "total": total, "fraction": (completed / total) if total else 0},
        "needs_review": journey.status == "needs_review",
    }


def journey_detail(db: Session, journey: Journey) -> dict:
    service = db.get(Service, journey.service_id)
    institution = db.get(Institution, journey.institution_id)
    steps = _ordered_steps(journey)
    connection_ids = []
    location_ids = []
    for step in steps:
        connection_ids.extend(loads(step.connection_ids_json, []))
        if step.from_location_id and step.from_location_id not in location_ids:
            location_ids.append(step.from_location_id)
        if step.location_id and step.location_id not in location_ids:
            location_ids.append(step.location_id)
    checkpoints = []
    if location_ids:
        rows = db.query(QRCheckpoint).filter(QRCheckpoint.location_id.in_(location_ids), QRCheckpoint.institution_id == journey.institution_id).all()
        checkpoints = [
            {
                "id": row.id,
                "code": row.code,
                "label": row.label,
                "location_id": row.location_id,
                "active": row.active,
                "verification_status": row.verification_status,
            }
            for row in rows
        ]
    summary = journey_summary(db, journey)
    summary.update({
        "explanation": journey.explanation,
        "warnings": loads(journey.warnings_json, []),
        "notes": loads(journey.notes_json, []),
        "disruption": loads(journey.disruption_json, None),
        "proposed_route": loads(journey.proposed_json, None),
        "steps": [step_dict(step) for step in steps],
        "route_connection_ids": connection_ids,
        "route_location_ids": location_ids,
        "documents": loads(service.documents_json, []) if service else [],
        "service_instructions": service.instructions if service else "",
        "disclaimer": institution.disclaimer if institution else "",
        "checkpoints": checkpoints,
        "sample_data": True if not institution else institution.data_origin == "sample",
        "current_step_index": journey.current_step_index,
    })
    return summary
