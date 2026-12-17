from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import (
    AccessibilityFeature,
    AccessibilityProfile,
    Building,
    Connection,
    Floor,
    Institution,
    Location,
    QRCheckpoint,
    Service,
    ServiceStep,
    User,
    utcnow,
)
from app.schemas import ProfileIn
from app.services.journey_service import loads, normalize_profile_flags

router = APIRouter(prefix="/api", tags=["catalog"])


def coverage(db: Session, institution_id: int):
    building_ids = [row.id for row in db.query(Building.id).filter(Building.institution_id == institution_id).all()]
    if not building_ids:
        return {"verified_step_free_connections": 0, "unverified_connections": 0, "unknown_facilities": 0}
    connections = db.query(Connection).filter(Connection.building_id.in_(building_ids)).all()
    seen = set()
    verified = 0
    unverified = 0
    for conn in connections:
        key = tuple(sorted((conn.source_location_id, conn.destination_location_id)))
        if key in seen:
            continue
        seen.add(key)
        if conn.verification_status != "verified" or conn.status == "unknown":
            unverified += 1
        elif conn.step_free and not conn.has_stairs:
            verified += 1
    unknown = db.query(Location).filter(Location.building_id.in_(building_ids), Location.operational_status == "unknown").count()
    return {
        "verified_step_free_connections": verified,
        "unverified_connections": unverified,
        "unknown_facilities": unknown,
    }


def institution_card(db: Session, institution: Institution) -> dict:
    return {
        "id": institution.id,
        "slug": institution.slug,
        "name": institution.name,
        "kind": institution.kind,
        "summary": institution.summary,
        "address": institution.address,
        "city": institution.city,
        "phone": institution.phone,
        "hours": institution.hours,
        "data_origin": institution.data_origin,
        "disclaimer": institution.disclaimer,
        "service_count": db.query(Service).filter(Service.institution_id == institution.id).count(),
        "building_count": db.query(Building).filter(Building.institution_id == institution.id).count(),
        **coverage(db, institution.id),
    }


def service_payload(db: Session, service: Service) -> dict:
    steps = []
    for step in sorted(service.steps, key=lambda item: item.sequence):
        location = db.get(Location, step.location_id)
        floor = db.get(Floor, location.floor_id) if location else None
        steps.append({
            "id": step.id,
            "sequence": step.sequence,
            "title": step.title,
            "instruction": step.instruction,
            "location_id": step.location_id,
            "location_name": location.name if location else "",
            "location_kind": location.kind if location else "",
            "floor_name": floor.name if floor else "",
            "include_when": step.include_when,
        })
    return {
        "id": service.id,
        "institution_id": service.institution_id,
        "building_id": service.building_id,
        "name": service.name,
        "summary": service.summary,
        "instructions": service.instructions,
        "documents": loads(service.documents_json, []),
        "steps": steps,
    }


@router.get("/institutions")
def list_institutions(kind: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Institution)
    if kind:
        query = query.filter(Institution.kind == kind)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((Institution.name.ilike(like)) | (Institution.summary.ilike(like)) | (Institution.city.ilike(like)))
    rows = query.order_by(Institution.name).all()
    return [institution_card(db, row) for row in rows]


@router.get("/institutions/{institution_id}")
def get_institution(institution_id: int, db: Session = Depends(get_db)):
    institution = db.get(Institution, institution_id)
    if not institution:
        raise HTTPException(status_code=404, detail="That institution was not found.")
    buildings = []
    for building in institution.buildings:
        floors = [{"id": floor.id, "name": floor.name, "level": floor.level} for floor in sorted(building.floors, key=lambda item: item.level)]
        buildings.append({"id": building.id, "name": building.name, "code": building.code, "summary": building.summary, "floors": floors})
    features = []
    building_ids = [building.id for building in institution.buildings]
    if building_ids:
        location_ids = [row.id for row in db.query(Location.id).filter(Location.building_id.in_(building_ids)).all()]
        if location_ids:
            for feature in db.query(AccessibilityFeature).filter(AccessibilityFeature.location_id.in_(location_ids)).all():
                location = db.get(Location, feature.location_id)
                features.append({
                    "id": feature.id,
                    "name": feature.name,
                    "description": feature.description,
                    "status": feature.status,
                    "verification_status": feature.verification_status,
                    "location_id": feature.location_id,
                    "location_name": location.name if location else "",
                })
    payload = institution_card(db, institution)
    payload["buildings"] = buildings
    payload["services"] = [service_payload(db, service) for service in institution.services]
    payload["features"] = features
    return payload


@router.get("/services")
def list_services(institution_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Service)
    if institution_id:
        query = query.filter(Service.institution_id == institution_id)
    return [service_payload(db, service) for service in query.order_by(Service.name).all()]


@router.get("/services/{service_id}")
def get_service(service_id: int, db: Session = Depends(get_db)):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=404, detail="That service was not found.")
    return service_payload(db, service)


def map_payload(db: Session, building: Building) -> dict:
    floors = [{"id": floor.id, "name": floor.name, "level": floor.level} for floor in sorted(building.floors, key=lambda item: item.level)]
    locations = []
    for loc in building.locations:
        locations.append({
            "id": loc.id,
            "code": loc.code,
            "name": loc.name,
            "short_name": loc.short_name,
            "kind": loc.kind,
            "floor_id": loc.floor_id,
            "x": loc.x,
            "y": loc.y,
            "description": loc.description,
            "operational_status": loc.operational_status,
            "verification_status": loc.verification_status,
            "status_note": loc.status_note,
        })
    connections = []
    for conn in db.query(Connection).filter(Connection.building_id == building.id).all():
        connections.append({
            "id": conn.id,
            "source_location_id": conn.source_location_id,
            "destination_location_id": conn.destination_location_id,
            "reverse_id": conn.reverse_id,
            "distance_m": conn.distance_m,
            "has_stairs": conn.has_stairs,
            "step_free": conn.step_free,
            "has_ramp": conn.has_ramp,
            "elevator_dependent": conn.elevator_dependent,
            "depends_on_location_id": conn.depends_on_location_id,
            "surface_condition": conn.surface_condition,
            "status": conn.status,
            "verification_status": conn.verification_status,
            "notes": conn.notes,
        })
    checkpoints = [
        {
            "id": row.id,
            "code": row.code,
            "label": row.label,
            "location_id": row.location_id,
            "active": row.active,
            "verification_status": row.verification_status,
        }
        for row in db.query(QRCheckpoint).filter(QRCheckpoint.building_id == building.id).all()
    ]
    features = []
    location_ids = [loc.id for loc in building.locations]
    if location_ids:
        for feature in db.query(AccessibilityFeature).filter(AccessibilityFeature.location_id.in_(location_ids)).all():
            features.append({
                "id": feature.id,
                "location_id": feature.location_id,
                "name": feature.name,
                "description": feature.description,
                "status": feature.status,
                "verification_status": feature.verification_status,
            })
    institution = db.get(Institution, building.institution_id)
    return {
        "building": {
            "id": building.id,
            "name": building.name,
            "code": building.code,
            "summary": building.summary,
            "institution_id": building.institution_id,
            "institution_name": institution.name if institution else "",
            "data_origin": institution.data_origin if institution else "sample",
            "disclaimer": institution.disclaimer if institution else "",
        },
        "floors": floors,
        "locations": locations,
        "connections": connections,
        "checkpoints": checkpoints,
        "features": features,
    }


@router.get("/buildings/{building_id}")
def get_building(building_id: int, db: Session = Depends(get_db)):
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status_code=404, detail="That building was not found.")
    return map_payload(db, building)["building"] | {"floors": map_payload(db, building)["floors"]}


@router.get("/buildings/{building_id}/map")
def get_building_map(building_id: int, db: Session = Depends(get_db)):
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status_code=404, detail="That building was not found.")
    return map_payload(db, building)


def profile_payload(profile: AccessibilityProfile) -> dict:
    return {
        "step_free_only": profile.step_free_only,
        "avoid_stairs": profile.avoid_stairs,
        "avoid_stairs_mandatory": profile.avoid_stairs_mandatory,
        "prefer_ramps": profile.prefer_ramps,
        "prefer_elevators": profile.prefer_elevators,
        "minimize_walking": profile.minimize_walking,
        "avoid_long_standing": profile.avoid_long_standing,
        "prefer_accessible_waiting": profile.prefer_accessible_waiting,
        "staff_assistance": profile.staff_assistance,
        "notes": profile.notes or "",
        "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
    }


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user)):
    if not user.profile:
        raise HTTPException(status_code=404, detail="No accessibility profile exists for this account.")
    return profile_payload(user.profile)


@router.put("/profile")
def update_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    step_free, avoid, mandatory = normalize_profile_flags(body.step_free_only, body.avoid_stairs, body.avoid_stairs_mandatory)
    profile = user.profile
    if profile is None:
        profile = AccessibilityProfile(user_id=user.id)
        db.add(profile)
    profile.step_free_only = step_free
    profile.avoid_stairs = avoid
    profile.avoid_stairs_mandatory = mandatory
    profile.prefer_ramps = body.prefer_ramps
    profile.prefer_elevators = body.prefer_elevators
    profile.minimize_walking = body.minimize_walking
    profile.avoid_long_standing = body.avoid_long_standing
    profile.prefer_accessible_waiting = body.prefer_accessible_waiting
    profile.staff_assistance = body.staff_assistance
    profile.notes = body.notes.strip()
    profile.updated_at = utcnow()
    db.commit()
    db.refresh(profile)
    return profile_payload(profile)
