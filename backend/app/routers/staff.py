from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.constants import BLOCKED_STATUSES
from app.deps import get_db, require_roles
from app.models import AssistanceRequest, Building, FacilityReport, Journey, Location, User
from app.services.journey_service import iso

router = APIRouter(prefix="/api/staff", tags=["staff"])


@router.get("/overview")
def overview(user: User = Depends(require_roles("staff", "admin")), db: Session = Depends(get_db)):
    assistance = db.query(AssistanceRequest)
    reports = db.query(FacilityReport)
    journeys = db.query(Journey)
    if user.role == "staff" and user.institution_id:
        assistance = assistance.filter(AssistanceRequest.institution_id == user.institution_id)
        reports = reports.filter(FacilityReport.institution_id == user.institution_id)
        journeys = journeys.filter(Journey.institution_id == user.institution_id)
        building_ids = [row.id for row in db.query(Building.id).filter(Building.institution_id == user.institution_id).all()]
    else:
        building_ids = [row.id for row in db.query(Building.id).all()]
    disruptions = []
    if building_ids:
        for location in db.query(Location).filter(Location.building_id.in_(building_ids), Location.operational_status.in_(BLOCKED_STATUSES)).all():
            disruptions.append({
                "id": location.id,
                "name": location.name,
                "kind": location.kind,
                "operational_status": location.operational_status,
                "verification_status": location.verification_status,
                "status_note": location.status_note,
                "updated_at": iso(location.status_updated_at),
            })
    open_assistance = assistance.filter(AssistanceRequest.status == "open").count()
    accepted = assistance.filter(AssistanceRequest.status == "accepted").count()
    resolved = assistance.filter(AssistanceRequest.status == "resolved").count()
    queue = []
    for row in assistance.filter(AssistanceRequest.status.in_(["open", "accepted"])).order_by(AssistanceRequest.created_at.desc()).limit(8).all():
        requester = db.get(User, row.user_id)
        queue.append({
            "id": row.id,
            "request_type": row.request_type,
            "status": row.status,
            "message": row.message,
            "user_name": requester.full_name if requester else "",
            "journey_id": row.journey_id,
            "created_at": iso(row.created_at),
        })
    assisted_ids = [row.journey_id for row in assistance.filter(AssistanceRequest.status.in_(["open", "accepted"]), AssistanceRequest.journey_id.isnot(None)).all()]
    return {
        "pending_assistance": open_assistance,
        "accepted_assistance": accepted,
        "resolved_assistance": resolved,
        "pending_facility_reports": reports.filter(FacilityReport.verification_status == "pending").count(),
        "verified_reports": reports.filter(FacilityReport.verification_status == "verified").count(),
        "disruptions": disruptions,
        "queue": queue,
        "journeys_needing_review": journeys.filter(Journey.status == "needs_review").count(),
        "active_journeys_requiring_assistance": len(set(assisted_ids)),
    }
