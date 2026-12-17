import json
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.constants import BLOCKED_STATUSES, FACILITY_KINDS, SAMPLE_DISCLAIMER
from app.deps import get_db, require_roles
from app.models import (
    AccessibilityFeature,
    AssistanceRequest,
    Building,
    Connection,
    FacilityReport,
    Floor,
    Institution,
    Journey,
    Location,
    QRCheckpoint,
    Service,
    ServiceStep,
    User,
    utcnow,
)
from app.schemas import (
    BuildingIn,
    CheckpointIn,
    CheckpointPatch,
    ConnectionIn,
    FeatureIn,
    FloorIn,
    InstitutionIn,
    LocationIn,
    LocationPatch,
    ReorderIn,
    ServiceIn,
    ServiceStepIn,
    StatusChangeIn,
    VerifyReportIn,
)
from app.services.disruption_service import active_disruption_count, apply_facility_status
from app.services.journey_service import iso
from app.services.qr_codes import checkpoint_payload, qr_png
from app.routers.catalog import map_payload, service_payload
from app.routers.operations import report_payload

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_only = require_roles("admin")


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That record conflicts with existing data or is still in use.") from exc


def slugify(db: Session, name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "place"
    slug = base
    index = 2
    while db.query(Institution).filter(Institution.slug == slug).first():
        slug = f"{base}-{index}"
        index += 1
    return slug


@router.get("/analytics")
def analytics(db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    journeys = db.query(Journey).all()
    by_status: dict[str, int] = {}
    for journey in journeys:
        by_status[journey.status] = by_status.get(journey.status, 0) + 1
    institutions = db.query(Institution).all()
    by_kind: dict[str, int] = {}
    for institution in institutions:
        by_kind[institution.kind] = by_kind.get(institution.kind, 0) + 1
    assistance = db.query(AssistanceRequest).all()
    assistance_by_status: dict[str, int] = {}
    for row in assistance:
        assistance_by_status[row.status] = assistance_by_status.get(row.status, 0) + 1
    verified_pairs = set()
    for conn in db.query(Connection).filter(Connection.verification_status == "verified", Connection.step_free == True, Connection.has_stairs == False).all():  # noqa: E712
        verified_pairs.add(tuple(sorted((conn.source_location_id, conn.destination_location_id))))
    return {
        "users": db.query(User).count(),
        "institutions": len(institutions),
        "journeys": len(journeys),
        "completed_journeys": by_status.get("completed", 0),
        "active_journeys": by_status.get("active", 0),
        "journeys_by_status": by_status,
        "institutions_by_kind": by_kind,
        "active_disruptions": active_disruption_count(db),
        "pending_reports": db.query(FacilityReport).filter(FacilityReport.verification_status == "pending").count(),
        "pending_assistance": assistance_by_status.get("open", 0),
        "assistance_by_status": assistance_by_status,
        "verified_step_free_connections": len(verified_pairs),
    }


@router.get("/journeys")
def admin_journeys(db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    rows = []
    for journey in db.query(Journey).order_by(Journey.created_at.desc()).all():
        institution = db.get(Institution, journey.institution_id)
        service = db.get(Service, journey.service_id)
        rows.append({
            "id": journey.id,
            "status": journey.status,
            "validation_status": journey.validation_status,
            "institution_name": institution.name if institution else "",
            "service_name": service.name if service else "",
            "created_at": iso(journey.created_at),
            "total_distance_m": journey.total_distance_m,
        })
    return rows


@router.post("/institutions", status_code=201)
def create_institution(body: InstitutionIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = Institution(
        slug=slugify(db, body.name),
        name=body.name.strip(),
        kind=body.kind,
        summary=body.summary.strip(),
        address=body.address.strip(),
        city=body.city.strip(),
        phone=body.phone.strip(),
        hours=body.hours.strip(),
        data_origin=body.data_origin,
        disclaimer=SAMPLE_DISCLAIMER,
    )
    db.add(row)
    commit(db)
    db.refresh(row)
    return {"id": row.id, "slug": row.slug, "name": row.name}


@router.patch("/institutions/{institution_id}")
def update_institution(institution_id: int, body: InstitutionIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Institution, institution_id)
    if not row:
        raise HTTPException(status_code=404, detail="That institution was not found.")
    row.name = body.name.strip()
    row.kind = body.kind
    row.summary = body.summary.strip()
    row.address = body.address.strip()
    row.city = body.city.strip()
    row.phone = body.phone.strip()
    row.hours = body.hours.strip()
    row.data_origin = body.data_origin
    commit(db)
    return {"id": row.id, "name": row.name}


@router.delete("/institutions/{institution_id}")
def delete_institution(institution_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Institution, institution_id)
    if not row:
        raise HTTPException(status_code=404, detail="That institution was not found.")
    if db.query(Journey).filter(Journey.institution_id == institution_id).first():
        raise HTTPException(status_code=409, detail="This institution still has journeys. It was not deleted.")
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.post("/buildings", status_code=201)
def create_building(body: BuildingIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    if not db.get(Institution, body.institution_id):
        raise HTTPException(status_code=404, detail="That institution was not found.")
    row = Building(institution_id=body.institution_id, name=body.name.strip(), code=body.code.strip().lower(), summary=body.summary.strip())
    db.add(row)
    commit(db)
    db.refresh(row)
    return {"id": row.id, "name": row.name}


@router.patch("/buildings/{building_id}")
def update_building(building_id: int, body: BuildingIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Building, building_id)
    if not row:
        raise HTTPException(status_code=404, detail="That building was not found.")
    row.name = body.name.strip()
    row.code = body.code.strip().lower()
    row.summary = body.summary.strip()
    row.institution_id = body.institution_id
    commit(db)
    return {"id": row.id, "name": row.name}


@router.delete("/buildings/{building_id}")
def delete_building(building_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Building, building_id)
    if not row:
        raise HTTPException(status_code=404, detail="That building was not found.")
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.post("/floors", status_code=201)
def create_floor(body: FloorIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    if not db.get(Building, body.building_id):
        raise HTTPException(status_code=404, detail="That building was not found.")
    row = Floor(building_id=body.building_id, name=body.name.strip(), level=body.level)
    db.add(row)
    commit(db)
    db.refresh(row)
    return {"id": row.id, "name": row.name, "level": row.level}


@router.delete("/floors/{floor_id}")
def delete_floor(floor_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Floor, floor_id)
    if not row:
        raise HTTPException(status_code=404, detail="That floor was not found.")
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.post("/locations", status_code=201)
def create_location(body: LocationIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    floor = db.get(Floor, body.floor_id)
    if not floor or floor.building_id != body.building_id:
        raise HTTPException(status_code=400, detail="Choose a floor in this building.")
    row = Location(
        building_id=body.building_id,
        floor_id=body.floor_id,
        code=body.code.strip().lower(),
        name=body.name.strip(),
        short_name=body.short_name.strip(),
        kind=body.kind,
        x=body.x,
        y=body.y,
        description=body.description.strip(),
        operational_status=body.operational_status,
        verification_status=body.verification_status,
    )
    db.add(row)
    commit(db)
    db.refresh(row)
    return {"id": row.id, "code": row.code, "name": row.name}


@router.patch("/locations/{location_id}")
def update_location(location_id: int, body: LocationPatch, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Location, location_id)
    if not row:
        raise HTTPException(status_code=404, detail="That location was not found.")
    data = body.model_dump(exclude_unset=True)
    if "kind" in data and data["kind"] not in {"entrance", "corridor", "counter", "elevator", "stairs", "ramp", "waiting", "toilet", "department", "landmark"}:
        raise HTTPException(status_code=400, detail="Unknown location kind.")
    for key, value in data.items():
        setattr(row, key, value)
    commit(db)
    return {"id": row.id, "name": row.name, "x": row.x, "y": row.y}


@router.delete("/locations/{location_id}")
def delete_location(location_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Location, location_id)
    if not row:
        raise HTTPException(status_code=404, detail="That location was not found.")
    db.delete(row)
    commit(db)
    return {"ok": True}


def _connection_kwargs(body: ConnectionIn):
    return dict(
        distance_m=body.distance_m,
        has_stairs=body.has_stairs,
        step_free=False if body.has_stairs else body.step_free,
        has_ramp=body.has_ramp,
        elevator_dependent=body.elevator_dependent,
        depends_on_location_id=body.depends_on_location_id,
        surface_condition=body.surface_condition,
        status=body.status,
        verification_status=body.verification_status,
        notes=body.notes.strip(),
    )


@router.post("/connections", status_code=201)
def create_connection(body: ConnectionIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    source = db.get(Location, body.source_location_id)
    dest = db.get(Location, body.destination_location_id)
    if not source or not dest or source.building_id != body.building_id or dest.building_id != body.building_id:
        raise HTTPException(status_code=400, detail="Both locations must belong to this building.")
    if source.id == dest.id:
        raise HTTPException(status_code=400, detail="Choose two different locations.")
    if db.query(Connection).filter(Connection.source_location_id == source.id, Connection.destination_location_id == dest.id).first():
        raise HTTPException(status_code=409, detail="Those locations are already connected.")
    kwargs = _connection_kwargs(body)
    forward = Connection(building_id=body.building_id, source_location_id=source.id, destination_location_id=dest.id, **kwargs)
    backward = Connection(building_id=body.building_id, source_location_id=dest.id, destination_location_id=source.id, **kwargs)
    db.add_all([forward, backward])
    db.flush()
    forward.reverse_id = backward.id
    backward.reverse_id = forward.id
    commit(db)
    db.refresh(forward)
    return {"id": forward.id, "reverse_id": backward.id}


@router.patch("/connections/{connection_id}")
def update_connection(connection_id: int, body: ConnectionIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Connection, connection_id)
    if not row:
        raise HTTPException(status_code=404, detail="That connection was not found.")
    kwargs = _connection_kwargs(body)
    for key, value in kwargs.items():
        setattr(row, key, value)
    if row.reverse_id:
        other = db.get(Connection, row.reverse_id)
        if other:
            for key, value in kwargs.items():
                setattr(other, key, value)
    commit(db)
    return {"id": row.id}


@router.delete("/connections/{connection_id}")
def delete_connection(connection_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Connection, connection_id)
    if not row:
        raise HTTPException(status_code=404, detail="That connection was not found.")
    if row.reverse_id:
        other = db.get(Connection, row.reverse_id)
        if other:
            other.reverse_id = None
            db.flush()
            db.delete(other)
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.post("/services", status_code=201)
def create_service(body: ServiceIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    building = db.get(Building, body.building_id)
    if not building or building.institution_id != body.institution_id:
        raise HTTPException(status_code=400, detail="Choose a building in this institution.")
    row = Service(
        institution_id=body.institution_id,
        building_id=body.building_id,
        name=body.name.strip(),
        summary=body.summary.strip(),
        instructions=body.instructions.strip(),
        documents_json=json.dumps([item.strip() for item in body.documents if item.strip()]),
    )
    db.add(row)
    commit(db)
    db.refresh(row)
    return service_payload(db, row)


@router.patch("/services/{service_id}")
def update_service(service_id: int, body: ServiceIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Service, service_id)
    if not row:
        raise HTTPException(status_code=404, detail="That service was not found.")
    row.name = body.name.strip()
    row.summary = body.summary.strip()
    row.instructions = body.instructions.strip()
    row.documents_json = json.dumps([item.strip() for item in body.documents if item.strip()])
    row.building_id = body.building_id
    row.institution_id = body.institution_id
    commit(db)
    db.refresh(row)
    return service_payload(db, row)


@router.delete("/services/{service_id}")
def delete_service(service_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(Service, service_id)
    if not row:
        raise HTTPException(status_code=404, detail="That service was not found.")
    if db.query(Journey).filter(Journey.service_id == service_id).first():
        raise HTTPException(status_code=409, detail="This service is used by a journey and was not deleted.")
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.post("/services/{service_id}/steps", status_code=201)
def add_step(service_id: int, body: ServiceStepIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=404, detail="That service was not found.")
    location = db.get(Location, body.location_id)
    if not location or location.building_id != service.building_id:
        raise HTTPException(status_code=400, detail="Choose a location in the service building.")
    if body.include_when not in {"always", "accessible_waiting", "staff_assistance"}:
        raise HTTPException(status_code=400, detail="include_when must be always, accessible_waiting, or staff_assistance.")
    sequence = body.sequence or (max((step.sequence for step in service.steps), default=0) + 1)
    row = ServiceStep(service_id=service.id, sequence=sequence, location_id=location.id, title=body.title.strip(), instruction=body.instruction.strip(), include_when=body.include_when)
    db.add(row)
    commit(db)
    db.refresh(service)
    return service_payload(db, service)


@router.delete("/service-steps/{step_id}")
def delete_step(step_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(ServiceStep, step_id)
    if not row:
        raise HTTPException(status_code=404, detail="That service step was not found.")
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.post("/services/{service_id}/steps/reorder")
def reorder_steps(service_id: int, body: ReorderIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=404, detail="That service was not found.")
    by_id = {step.id: step for step in service.steps}
    if set(body.step_ids) != set(by_id):
        raise HTTPException(status_code=400, detail="Provide every step for this service, in the new order.")
    for index, step_id in enumerate(body.step_ids, start=1):
        by_id[step_id].sequence = index
    commit(db)
    db.refresh(service)
    return service_payload(db, service)


@router.post("/features", status_code=201)
def create_feature(body: FeatureIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    if not db.get(Location, body.location_id):
        raise HTTPException(status_code=404, detail="That location was not found.")
    row = AccessibilityFeature(location_id=body.location_id, name=body.name.strip(), description=body.description.strip(), status=body.status, verification_status=body.verification_status)
    db.add(row)
    commit(db)
    db.refresh(row)
    return {"id": row.id, "name": row.name}


@router.patch("/features/{feature_id}")
def update_feature(feature_id: int, body: FeatureIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(AccessibilityFeature, feature_id)
    if not row:
        raise HTTPException(status_code=404, detail="That feature was not found.")
    row.location_id = body.location_id
    row.name = body.name.strip()
    row.description = body.description.strip()
    row.status = body.status
    row.verification_status = body.verification_status
    commit(db)
    return {"id": row.id, "name": row.name}


@router.delete("/features/{feature_id}")
def delete_feature(feature_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(AccessibilityFeature, feature_id)
    if not row:
        raise HTTPException(status_code=404, detail="That feature was not found.")
    db.delete(row)
    commit(db)
    return {"ok": True}


@router.get("/checkpoints")
def list_checkpoints(db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    rows = []
    for checkpoint in db.query(QRCheckpoint).order_by(QRCheckpoint.id).all():
        location = db.get(Location, checkpoint.location_id)
        rows.append({
            "id": checkpoint.id,
            "code": checkpoint.code,
            "label": checkpoint.label,
            "active": checkpoint.active,
            "verification_status": checkpoint.verification_status,
            "location_id": checkpoint.location_id,
            "location_name": location.name if location else "",
            "building_id": checkpoint.building_id,
            "institution_id": checkpoint.institution_id,
            "payload": checkpoint_payload(checkpoint.code),
        })
    return rows


@router.post("/checkpoints", status_code=201)
def create_checkpoint(body: CheckpointIn, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    location = db.get(Location, body.location_id)
    if not location:
        raise HTTPException(status_code=404, detail="That location was not found.")
    building = db.get(Building, location.building_id)
    code = f"AF-{secrets.token_hex(4).upper()}"
    row = QRCheckpoint(
        institution_id=building.institution_id,
        building_id=building.id,
        location_id=location.id,
        code=code,
        label=body.label.strip(),
        active=body.active,
        verification_status=body.verification_status if body.verification_status in {"verified", "unverified"} else "unverified",
    )
    db.add(row)
    commit(db)
    db.refresh(row)
    return {"id": row.id, "code": row.code, "payload": checkpoint_payload(row.code)}


@router.patch("/checkpoints/{checkpoint_id}")
def update_checkpoint(checkpoint_id: int, body: CheckpointPatch, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(QRCheckpoint, checkpoint_id)
    if not row:
        raise HTTPException(status_code=404, detail="That checkpoint was not found.")
    if body.label is not None:
        row.label = body.label.strip()
    if body.active is not None:
        row.active = body.active
    if body.verification_status is not None:
        if body.verification_status not in {"verified", "unverified"}:
            raise HTTPException(status_code=400, detail="Verification must be verified or unverified.")
        row.verification_status = body.verification_status
    commit(db)
    return {"id": row.id, "active": row.active, "code": row.code}


@router.get("/checkpoints/{checkpoint_id}/qr")
def download_qr(checkpoint_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    row = db.get(QRCheckpoint, checkpoint_id)
    if not row:
        raise HTTPException(status_code=404, detail="That checkpoint was not found.")
    png = qr_png(checkpoint_payload(row.code))
    return Response(content=png, media_type="image/png", headers={"Content-Disposition": f'attachment; filename="{row.code}.png"'})


@router.post("/facilities/{location_id}/status")
def set_facility_status(location_id: int, body: StatusChangeIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    location = db.get(Location, location_id)
    if not location or location.kind not in FACILITY_KINDS:
        raise HTTPException(status_code=404, detail="That facility was not found.")
    building = db.get(Building, location.building_id)
    report = FacilityReport(
        location_id=location.id,
        building_id=location.building_id,
        institution_id=building.institution_id,
        status=body.status,
        description=body.description.strip(),
        verification_status="verified",
        reported_by_id=admin.id,
        verified_by_id=admin.id,
        verified_at=utcnow(),
    )
    location.operational_status = body.status
    location.status_note = body.description.strip()
    if body.status == "unknown":
        location.verification_status = "unverified"
    db.add(report)
    apply_facility_status(db, location, admin.id)
    commit(db)
    return {"id": location.id, "operational_status": location.operational_status, "verification_status": location.verification_status}


@router.post("/facility-reports/{report_id}/verify")
def verify_report(report_id: int, body: VerifyReportIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    report = db.get(FacilityReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="That report was not found.")
    if report.verification_status != "pending":
        raise HTTPException(status_code=400, detail="This report has already been reviewed.")
    report.verified_by_id = admin.id
    report.verified_at = utcnow()
    if not body.accept:
        report.verification_status = "rejected"
        commit(db)
        return report_payload(db, report)
    location = db.get(Location, report.location_id)
    report.verification_status = "verified"
    location.operational_status = report.status
    location.status_note = report.description
    if report.status == "unknown":
        location.verification_status = "unverified"
    elif report.status == "available":
        location.verification_status = "verified"
    apply_facility_status(db, location, admin.id)
    commit(db)
    return report_payload(db, report)


@router.get("/disruptions")
def disruptions(db: Session = Depends(get_db), _admin: User = Depends(admin_only)):
    rows = []
    for location in db.query(Location).filter(Location.operational_status.in_(tuple(BLOCKED_STATUSES) + ("restricted", "unknown"))).all():
        building = db.get(Building, location.building_id)
        institution = db.get(Institution, building.institution_id) if building else None
        affected = db.query(Journey).filter(Journey.building_id == location.building_id, Journey.status == "needs_review").count()
        rows.append({
            "location_id": location.id,
            "name": location.name,
            "kind": location.kind,
            "operational_status": location.operational_status,
            "verification_status": location.verification_status,
            "status_note": location.status_note,
            "status_updated_at": iso(location.status_updated_at),
            "building_name": building.name if building else "",
            "institution_name": institution.name if institution else "",
            "journeys_needing_review": affected,
        })
    pending = db.query(FacilityReport).filter(FacilityReport.verification_status == "pending").count()
    resolved = db.query(FacilityReport).filter(FacilityReport.verification_status == "verified", FacilityReport.status == "available").count()
    return {"facilities": rows, "pending_reports": pending, "verified_available_reports": resolved}
