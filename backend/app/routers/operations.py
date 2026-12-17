from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.constants import FACILITY_KINDS
from app.deps import get_current_user, get_db, require_roles
from app.models import AssistanceRequest, Building, FacilityReport, Institution, Journey, Location, Notification, Service, User, utcnow
from app.schemas import AssistanceIn, AssistanceUpdateIn, FacilityReportIn
from app.services.journey_service import iso

router = APIRouter(prefix="/api", tags=["operations"])


def assistance_payload(db: Session, row: AssistanceRequest) -> dict:
    user = db.get(User, row.user_id)
    institution = db.get(Institution, row.institution_id)
    service_name = ""
    if row.journey_id:
        journey = db.get(Journey, row.journey_id)
        if journey:
            service = db.get(Service, journey.service_id)
            service_name = service.name if service else ""
    return {
        "id": row.id,
        "user_id": row.user_id,
        "user_name": user.full_name if user else "",
        "institution_id": row.institution_id,
        "institution_name": institution.name if institution else "",
        "journey_id": row.journey_id,
        "service_name": service_name,
        "request_type": row.request_type,
        "message": row.message,
        "status": row.status,
        "response": row.response,
        "staff_id": row.staff_id,
        "created_at": iso(row.created_at),
        "updated_at": iso(row.updated_at),
    }


def report_payload(db: Session, row: FacilityReport) -> dict:
    location = db.get(Location, row.location_id)
    reporter = db.get(User, row.reported_by_id)
    verifier = db.get(User, row.verified_by_id) if row.verified_by_id else None
    return {
        "id": row.id,
        "location_id": row.location_id,
        "location_name": location.name if location else "",
        "location_kind": location.kind if location else "",
        "operational_status": location.operational_status if location else "unknown",
        "building_id": row.building_id,
        "institution_id": row.institution_id,
        "status": row.status,
        "description": row.description,
        "verification_status": row.verification_status,
        "reported_by": reporter.full_name if reporter else "",
        "reported_by_role": reporter.role if reporter else "",
        "verified_by": verifier.full_name if verifier else "",
        "created_at": iso(row.created_at),
        "verified_at": iso(row.verified_at),
    }


@router.post("/assistance", status_code=201)
def create_assistance(body: AssistanceIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "user":
        raise HTTPException(status_code=403, detail="Assistance requests are submitted from a user account.")
    institution = db.get(Institution, body.institution_id)
    if not institution:
        raise HTTPException(status_code=404, detail="That institution was not found.")
    if body.journey_id:
        journey = db.get(Journey, body.journey_id)
        if not journey or journey.user_id != user.id:
            raise HTTPException(status_code=404, detail="That journey was not found.")
        if journey.institution_id != institution.id:
            raise HTTPException(status_code=400, detail="That journey belongs to a different institution.")
    duplicate = (
        db.query(AssistanceRequest)
        .filter(
            AssistanceRequest.user_id == user.id,
            AssistanceRequest.journey_id == body.journey_id,
            AssistanceRequest.request_type == body.request_type,
            AssistanceRequest.status.in_(["open", "accepted"]),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="You already have an open request of this type for this journey.")
    row = AssistanceRequest(
        user_id=user.id,
        institution_id=institution.id,
        journey_id=body.journey_id,
        request_type=body.request_type,
        message=body.message.strip(),
        status="open",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return assistance_payload(db, row)


@router.get("/assistance")
def list_assistance(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(AssistanceRequest)
    if user.role == "user":
        query = query.filter(AssistanceRequest.user_id == user.id)
    elif user.role == "staff" and user.institution_id:
        query = query.filter(AssistanceRequest.institution_id == user.institution_id)
    rows = query.order_by(AssistanceRequest.created_at.desc()).all()
    return [assistance_payload(db, row) for row in rows]


@router.patch("/assistance/{request_id}")
def update_assistance(request_id: int, body: AssistanceUpdateIn, user: User = Depends(require_roles("staff", "admin")), db: Session = Depends(get_db)):
    row = db.get(AssistanceRequest, request_id)
    if not row:
        raise HTTPException(status_code=404, detail="That assistance request was not found.")
    if user.role == "staff" and user.institution_id and row.institution_id != user.institution_id:
        raise HTTPException(status_code=403, detail="You can only manage requests for your institution.")
    if body.status == "resolved" and not (body.response or row.response):
        raise HTTPException(status_code=400, detail="Add a response before resolving the request.")
    if body.status:
        row.status = body.status
        if body.status == "accepted":
            row.staff_id = user.id
        if body.status == "resolved":
            row.staff_id = row.staff_id or user.id
    if body.response is not None:
        row.response = body.response.strip()
    row.updated_at = utcnow()
    db.add(
        Notification(
            user_id=row.user_id,
            title="Assistance request updated",
            body=f"Your {row.request_type.replace('_', ' ')} request is now {row.status}." + (f" {row.response}" if row.response else ""),
            kind="assistance",
            journey_id=row.journey_id,
        )
    )
    db.commit()
    db.refresh(row)
    return assistance_payload(db, row)


@router.post("/assistance/{request_id}/cancel")
def cancel_assistance(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(AssistanceRequest, request_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="That assistance request was not found.")
    if row.status == "resolved":
        raise HTTPException(status_code=400, detail="A resolved request cannot be cancelled.")
    row.status = "cancelled"
    row.updated_at = utcnow()
    db.commit()
    db.refresh(row)
    return assistance_payload(db, row)


def notification_payload(row: Notification) -> dict:
    from app.services.journey_service import loads

    return {
        "id": row.id,
        "title": row.title,
        "body": row.body,
        "kind": row.kind,
        "journey_id": row.journey_id,
        "data": loads(row.data_json, {}),
        "read": row.read,
        "created_at": iso(row.created_at),
    }


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return [notification_payload(row) for row in rows]


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="That notification was not found.")
    row.read = True
    db.commit()
    return notification_payload(row)


@router.post("/notifications/read-all")
def read_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.read == False).update({"read": True})  # noqa: E712
    db.commit()
    return {"ok": True}


@router.get("/facilities")
def list_facilities(building_id: int | None = None, institution_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "staff" and user.institution_id:
        if institution_id and institution_id != user.institution_id:
            raise HTTPException(status_code=403, detail="You can only view facilities at your institution.")
        institution_id = user.institution_id
    query = db.query(Location).filter(Location.kind.in_(FACILITY_KINDS))
    if building_id:
        query = query.filter(Location.building_id == building_id)
    if institution_id:
        building_ids = [row.id for row in db.query(Building.id).filter(Building.institution_id == institution_id).all()]
        if not building_ids:
            return []
        query = query.filter(Location.building_id.in_(building_ids))
    rows = query.order_by(Location.name).all()
    payload = []
    for loc in rows:
        building = db.get(Building, loc.building_id)
        pending = db.query(FacilityReport).filter(FacilityReport.location_id == loc.id, FacilityReport.verification_status == "pending").count()
        payload.append({
            "id": loc.id,
            "code": loc.code,
            "name": loc.name,
            "kind": loc.kind,
            "building_id": loc.building_id,
            "building_name": building.name if building else "",
            "institution_id": building.institution_id if building else None,
            "operational_status": loc.operational_status,
            "verification_status": loc.verification_status,
            "status_note": loc.status_note,
            "status_updated_at": iso(loc.status_updated_at),
            "pending_reports": pending,
        })
    return payload


@router.post("/facility-reports", status_code=201)
def create_report(body: FacilityReportIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    location = db.get(Location, body.location_id)
    if not location:
        raise HTTPException(status_code=404, detail="That facility was not found.")
    building = db.get(Building, location.building_id)
    if user.role == "staff" and user.institution_id and building.institution_id != user.institution_id:
        raise HTTPException(status_code=403, detail="You can only report facilities at your institution.")
    row = FacilityReport(
        location_id=location.id,
        building_id=location.building_id,
        institution_id=building.institution_id,
        status=body.status,
        description=body.description.strip(),
        verification_status="pending",
        reported_by_id=user.id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    payload = report_payload(db, row)
    payload["notice"] = "This report is pending administrator verification. It does not change routes until it is verified."
    return payload


@router.get("/facility-reports")
def list_reports(verification_status: str | None = None, user: User = Depends(require_roles("staff", "admin")), db: Session = Depends(get_db)):
    query = db.query(FacilityReport)
    if user.role == "staff" and user.institution_id:
        query = query.filter(FacilityReport.institution_id == user.institution_id)
    if verification_status:
        query = query.filter(FacilityReport.verification_status == verification_status)
    rows = query.order_by(FacilityReport.created_at.desc()).all()
    return [report_payload(db, row) for row in rows]
