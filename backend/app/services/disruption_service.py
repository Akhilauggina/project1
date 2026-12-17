import json

from sqlalchemy.orm import Session

from app.constants import BLOCKED_STATUSES
from app.models import Building, Connection, Journey, JourneyProgress, Location, Notification, User, utcnow
from app.services.journey_service import _building_graph, _ordered_steps, build_plan, loads, profile_view
from app.services.routing import edge_cost


def _touching_connection_ids(db: Session, location_id: int) -> set[int]:
    rows = (
        db.query(Connection)
        .filter(
            (Connection.depends_on_location_id == location_id)
            | (Connection.source_location_id == location_id)
            | (Connection.destination_location_id == location_id)
        )
        .all()
    )
    return {row.id for row in rows}


def _pending_connection_ids(journey: Journey) -> list[int]:
    found = []
    for step in _ordered_steps(journey):
        if step.status == "completed":
            continue
        found.extend(loads(step.connection_ids_json, []))
    return found


def _journey_mentions(journey: Journey, location_id: int, connection_ids: set[int]) -> bool:
    disruption = loads(journey.disruption_json, None) or {}
    if disruption.get("location_id") == location_id and journey.status == "needs_review":
        return True
    for step in journey.steps:
        if step.status == "completed":
            continue
        if step.location_id == location_id or step.from_location_id == location_id:
            return True
        if any(item in connection_ids for item in loads(step.connection_ids_json, [])):
            return True
    return False


def _route_still_valid(db: Session, journey: Journey) -> bool:
    user = db.get(User, journey.user_id)
    if not user or not user.profile:
        return False
    nodes, edges, _entrances = _building_graph(db, journey.building_id)
    profile = profile_view(user.profile)
    by_id = {edge.id: edge for edge in edges}
    pending = _pending_connection_ids(journey)
    if not pending and journey.status != "needs_review":
        return True
    for connection_id in pending:
        edge = by_id.get(connection_id)
        if edge is None:
            return False
        if edge_cost(edge, nodes, profile, require_verified=True, allow_unknown=False) is None:
            return False
    return True


def _notify(db: Session, user_id: int, title: str, body: str, journey: Journey, location: Location, alternative: bool):
    db.add(
        Notification(
            user_id=user_id,
            title=title,
            body=body,
            kind="disruption",
            journey_id=journey.id,
            data_json=json.dumps({
                "location_id": location.id,
                "facility": location.name,
                "status": location.operational_status,
                "journey_id": journey.id,
                "alternative": alternative,
                "action": "Review the journey" if alternative or journey.status == "needs_review" else "Continue",
            }),
        )
    )


def _status_phrase(status: str) -> str:
    return status.replace("_", " ")


def revalidate_journey(db: Session, journey: Journey, location: Location):
    if journey.status in {"completed", "cancelled"}:
        return
    user = db.get(User, journey.user_id)
    if not user:
        return
    still_valid = _route_still_valid(db, journey)
    phrase = _status_phrase(location.operational_status)
    if still_valid and journey.status != "needs_review":
        return
    if still_valid and journey.status == "needs_review":
        journey.status = "active" if journey.started_at else "planned"
        journey.proposed_json = None
        journey.disruption_json = json.dumps({
            "location_id": location.id,
            "location_name": location.name,
            "status": location.operational_status,
            "alternative_found": False,
            "resolved": True,
            "message": f"{location.name} is {phrase}. Your existing route is valid again.",
        })
        journey.updated_at = utcnow()
        db.add(JourneyProgress(journey_id=journey.id, event="disruption_resolved", note=f"{location.name} no longer blocks this route."))
        _notify(
            db,
            user.id,
            "Route restored",
            f"{location.name} is {phrase}. Your existing route is valid again.",
            journey,
            location,
            False,
        )
        return

    steps = _ordered_steps(journey)
    completed = [step for step in steps if step.status == "completed"]
    if completed:
        start_id = completed[-1].location_id
        waypoints = [step.location_id for step in steps if step.step_type == "service" and step.status != "completed"]
        if not waypoints:
            waypoints = [step.location_id for step in steps if step.status != "completed" and step.location_id]
        plan = build_plan(db, user, journey.institution_id, journey.service_id, start_location_id=start_id, waypoint_ids=waypoints or None)
    else:
        plan = build_plan(db, user, journey.institution_id, journey.service_id)

    journey.updated_at = utcnow()
    if plan["can_start"]:
        proposed = {
            "validation_status": plan["validation_status"],
            "explanation": f"{location.name} is {phrase}. {plan['explanation']}",
            "warnings": plan["warnings"],
            "notes": plan["notes"],
            "total_distance_m": plan["total_distance_m"],
            "uses_stairs": plan["uses_stairs"],
            "uses_elevator": plan["uses_elevator"],
            "uses_ramp": plan["uses_ramp"],
            "steps": plan["steps"],
            "route_connection_ids": [edge.id for edge in plan["edges"]],
        }
        journey.status = "needs_review"
        journey.proposed_json = json.dumps(proposed)
        journey.disruption_json = json.dumps({
            "location_id": location.id,
            "location_name": location.name,
            "status": location.operational_status,
            "alternative_found": True,
            "message": f"{location.name} is {phrase}. A verified alternative is ready to review.",
        })
        db.add(JourneyProgress(journey_id=journey.id, event="disruption", note=proposed["explanation"]))
        _notify(
            db,
            user.id,
            "Route update required",
            f"{location.name} on your planned route is currently {phrase}. Your journey has been flagged for review. A verified alternative is ready.",
            journey,
            location,
            True,
        )
        return

    journey.status = "needs_review"
    journey.proposed_json = None
    message = f"{location.name} is {phrase}. {plan['explanation']}"
    journey.disruption_json = json.dumps({
        "location_id": location.id,
        "location_name": location.name,
        "status": location.operational_status,
        "alternative_found": False,
        "message": message,
    })
    journey.explanation = message
    db.add(JourneyProgress(journey_id=journey.id, event="disruption", note=message))
    _notify(
        db,
        user.id,
        "Route update required",
        f"{location.name} on your planned route is currently {phrase}. Your journey has been flagged for review. No verified alternative is available. You can request staff assistance.",
        journey,
        location,
        False,
    )


def apply_facility_status(db: Session, location: Location, actor_id: int | None = None):
    location.status_updated_at = utcnow()
    if actor_id:
        location.status_updated_by_id = actor_id
    connection_ids = _touching_connection_ids(db, location.id)
    journeys = (
        db.query(Journey)
        .filter(Journey.status.in_(["planned", "active", "needs_review"]))
        .all()
    )
    for journey in journeys:
        if journey.building_id != location.building_id:
            continue
        if not _journey_mentions(journey, location.id, connection_ids):
            continue
        revalidate_journey(db, journey, location)


def active_disruption_count(db: Session, institution_id: int | None = None) -> int:
    query = db.query(Location).join(Building, Building.id == Location.building_id).filter(Location.operational_status.in_(BLOCKED_STATUSES))
    if institution_id:
        query = query.filter(Building.institution_id == institution_id)
    return query.count()
