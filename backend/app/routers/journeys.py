from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import User
from app.schemas import JourneyCreateIn, ProgressIn, ScanIn
from app.services.journey_service import (
    accept_reroute,
    build_plan,
    cancel_journey,
    confirm_current,
    create_journey,
    journey_detail,
    journey_summary,
    owned_journey,
    public_plan,
    scan_checkpoint,
    start_journey,
)

router = APIRouter(prefix="/api/journeys", tags=["journeys"])


@router.post("/generate")
def generate(body: JourneyCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = build_plan(db, user, body.institution_id, body.service_id)
    return public_plan(plan)


@router.post("", status_code=201)
def create(body: JourneyCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    journey = create_journey(db, user, body.institution_id, body.service_id)
    return journey_detail(db, journey)


@router.get("")
def list_journeys(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Journey

    rows = db.query(Journey).filter(Journey.user_id == user.id).order_by(Journey.created_at.desc()).all()
    return [journey_summary(db, row) for row in rows]


@router.get("/{journey_id}")
def get_journey(journey_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return journey_detail(db, owned_journey(db, user, journey_id))


@router.post("/{journey_id}/start")
def start(journey_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return journey_detail(db, start_journey(db, user, journey_id))


@router.post("/{journey_id}/scan")
def scan(journey_id: int, body: ScanIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return scan_checkpoint(db, user, journey_id, body.code)


@router.post("/{journey_id}/progress")
def progress(journey_id: int, body: ProgressIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = confirm_current(db, user, journey_id, body.checkpoint_code)
    result["journey"] = journey_detail(db, owned_journey(db, user, journey_id))
    return result


@router.post("/{journey_id}/complete")
def complete(journey_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    journey = owned_journey(db, user, journey_id)
    pending = [step for step in journey.steps if step.status != "completed"]
    if journey.status != "active":
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Only an active journey can be completed.")
    if len(pending) > 1:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Confirm the remaining steps before completing the journey.")
    if len(pending) == 1:
        confirm_current(db, user, journey_id, None)
    return journey_detail(db, owned_journey(db, user, journey_id))


@router.post("/{journey_id}/cancel")
def cancel(journey_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return journey_detail(db, cancel_journey(db, user, journey_id))


@router.post("/{journey_id}/accept-reroute")
def accept(journey_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return journey_detail(db, accept_reroute(db, user, journey_id))
