"""Fictional sample institutions for local development. Not real facilities."""

import json
import os

from sqlalchemy.orm import Session

from app.constants import SAMPLE_DISCLAIMER
from app.models import (
    AccessibilityFeature,
    AccessibilityProfile,
    Building,
    Connection,
    Floor,
    Institution,
    JourneyProgress,
    Location,
    QRCheckpoint,
    Service,
    ServiceStep,
    User,
    utcnow,
)
from app.security import hash_password

DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "AccessFlow123!")


def _building(db, institution, code, name, summary):
    row = Building(institution_id=institution.id, code=code, name=name, summary=summary)
    db.add(row)
    db.flush()
    return row


def _floors(db, building, pairs):
    created = {}
    for level, name in pairs:
        row = Floor(building_id=building.id, level=level, name=name)
        db.add(row)
        db.flush()
        created[level] = row
    return created


def _locations(db, building, floors, specs):
    created = {}
    for spec in specs:
        floor = floors[spec["floor"]]
        row = Location(
            building_id=building.id,
            floor_id=floor.id,
            code=spec["code"],
            name=spec["name"],
            short_name=spec["short"],
            kind=spec["kind"],
            x=spec["x"],
            y=spec["y"],
            description=spec.get("description", ""),
            operational_status=spec.get("status", "available"),
            verification_status=spec.get("verification", "verified"),
            status_note=spec.get("note", ""),
        )
        db.add(row)
        db.flush()
        created[spec["code"]] = row
    return created


def _link(db, building, locs, a, b, meters, **flags):
    stairs = flags.get("stairs", False)
    step_free = False if stairs else flags.get("step_free", True)
    depends = flags.get("depends")
    kwargs = dict(
        building_id=building.id,
        distance_m=meters,
        has_stairs=stairs,
        step_free=step_free,
        has_ramp=flags.get("ramp", False),
        elevator_dependent=flags.get("elevator", False),
        depends_on_location_id=locs[depends].id if depends else None,
        surface_condition=flags.get("surface", "smooth"),
        status=flags.get("status", "available"),
        verification_status=flags.get("verification", "verified"),
        notes=flags.get("notes", ""),
    )
    forward = Connection(source_location_id=locs[a].id, destination_location_id=locs[b].id, **kwargs)
    backward = Connection(source_location_id=locs[b].id, destination_location_id=locs[a].id, **kwargs)
    db.add_all([forward, backward])
    db.flush()
    forward.reverse_id = backward.id
    backward.reverse_id = forward.id


def _features(db, locs, rows):
    for code, name, description, status, verification in rows:
        db.add(AccessibilityFeature(location_id=locs[code].id, name=name, description=description, status=status, verification_status=verification))


def _checkpoints(db, institution, building, locs, rows):
    for code, location_code, label in rows:
        db.add(
            QRCheckpoint(
                institution_id=institution.id,
                building_id=building.id,
                location_id=locs[location_code].id,
                code=code,
                label=label,
                active=True,
                verification_status="verified",
            )
        )


def _service(db, institution, building, name, summary, instructions, documents, steps, locs):
    row = Service(
        institution_id=institution.id,
        building_id=building.id,
        name=name,
        summary=summary,
        instructions=instructions,
        documents_json=json.dumps(documents),
    )
    db.add(row)
    db.flush()
    for index, (location_code, title, instruction, include_when) in enumerate(steps, start=1):
        db.add(
            ServiceStep(
                service_id=row.id,
                sequence=index,
                location_id=locs[location_code].id,
                title=title,
                instruction=instruction,
                include_when=include_when,
            )
        )
    return row


def _hospital(db):
    institution = Institution(
        slug="city-hospital",
        name="AccessFlow City Hospital",
        kind="hospital",
        summary="A fictional hospital for demonstrating step-free routing, elevator disruptions, and service journeys.",
        address="100 Harbour Square",
        city="AccessFlow City",
        phone="555-0140",
        hours="Open 24 hours in this sample",
        data_origin="sample",
        disclaimer=SAMPLE_DISCLAIMER,
    )
    db.add(institution)
    db.flush()
    building = _building(db, institution, "main-block", "Main Block", "Sample hospital block with a ground floor, clinic level, and laboratory level.")
    floors = _floors(db, building, [(0, "Ground"), (1, "Level 1"), (2, "Level 2")])
    locs = _locations(db, building, floors, [
        {"code": "main-entrance", "name": "Main entrance", "short": "Main entrance", "kind": "entrance", "floor": 0, "x": 70, "y": 80},
        {"code": "accessible-entrance", "name": "Accessible entrance", "short": "Accessible entrance", "kind": "entrance", "floor": 0, "x": 70, "y": 400},
        {"code": "stair-cut", "name": "Stair shortcut", "short": "Stair shortcut", "kind": "stairs", "floor": 0, "x": 190, "y": 80},
        {"code": "stairwell-g", "name": "Stairwell A", "short": "Stairwell", "kind": "stairs", "floor": 0, "x": 430, "y": 70},
        {"code": "west-corridor", "name": "Ground corridor", "short": "Corridor", "kind": "corridor", "floor": 0, "x": 300, "y": 250},
        {"code": "registration", "name": "Registration Counter 03", "short": "Registration", "kind": "counter", "floor": 0, "x": 480, "y": 250},
        {"code": "pharmacy", "name": "Pharmacy counter", "short": "Pharmacy", "kind": "counter", "floor": 0, "x": 300, "y": 410},
        {"code": "elevator-g", "name": "Elevator Bank A", "short": "Elevator", "kind": "elevator", "floor": 0, "x": 660, "y": 250},
        {"code": "ramp-access", "name": "Ramp to Level 1", "short": "Ramp", "kind": "ramp", "floor": 0, "x": 480, "y": 440},
        {"code": "waiting", "name": "Accessible waiting area", "short": "Waiting", "kind": "waiting", "floor": 0, "x": 660, "y": 80, "status": "unknown", "verification": "unverified", "note": "No verified condition is recorded for this waiting area."},
        {"code": "toilet", "name": "Accessible toilet", "short": "Toilet", "kind": "toilet", "floor": 0, "x": 660, "y": 430, "status": "unknown", "verification": "unverified", "note": "No verified condition is recorded for this toilet."},
        {"code": "elevator-l1", "name": "Elevator Bank A, Level 1", "short": "Elevator L1", "kind": "elevator", "floor": 1, "x": 660, "y": 250},
        {"code": "stairwell-l1", "name": "Stairwell A, Level 1", "short": "Stairwell L1", "kind": "stairs", "floor": 1, "x": 430, "y": 70},
        {"code": "ramp-l1", "name": "Ramp landing, Level 1", "short": "Ramp landing", "kind": "ramp", "floor": 1, "x": 480, "y": 440},
        {"code": "north-corridor", "name": "Level 1 corridor", "short": "L1 corridor", "kind": "corridor", "floor": 1, "x": 540, "y": 150},
        {"code": "consultation", "name": "Consultation Room 12", "short": "Consultation", "kind": "department", "floor": 1, "x": 730, "y": 150},
        {"code": "stairwell-l2", "name": "Stairwell A, Level 2", "short": "Stairwell L2", "kind": "stairs", "floor": 2, "x": 250, "y": 80},
        {"code": "lab-vestibule", "name": "Laboratory vestibule", "short": "Lab vestibule", "kind": "corridor", "floor": 2, "x": 460, "y": 250},
        {"code": "laboratory", "name": "Laboratory", "short": "Laboratory", "kind": "department", "floor": 2, "x": 700, "y": 250},
    ])
    pairs = [
        ("main-entrance", "stair-cut", 8, {"stairs": True}),
        ("stair-cut", "registration", 10, {"stairs": True}),
        ("main-entrance", "west-corridor", 34, {}),
        ("accessible-entrance", "west-corridor", 22, {}),
        ("west-corridor", "registration", 14, {}),
        ("west-corridor", "pharmacy", 14, {}),
        ("registration", "elevator-g", 16, {}),
        ("registration", "waiting", 12, {}),
        ("west-corridor", "toilet", 20, {}),
        ("registration", "ramp-access", 16, {"ramp": True}),
        ("west-corridor", "ramp-access", 18, {"ramp": True}),
        ("registration", "stairwell-g", 14, {}),
        ("elevator-g", "elevator-l1", 6, {"elevator": True, "depends": "elevator-g"}),
        ("elevator-g", "lab-vestibule", 8, {"elevator": True, "depends": "elevator-g"}),
        ("stairwell-g", "stairwell-l1", 8, {"stairs": True}),
        ("ramp-access", "ramp-l1", 50, {"ramp": True, "depends": "ramp-access"}),
        ("elevator-l1", "north-corridor", 14, {}),
        ("stairwell-l1", "north-corridor", 16, {}),
        ("ramp-l1", "north-corridor", 18, {"ramp": True}),
        ("north-corridor", "consultation", 16, {}),
        ("stairwell-l1", "stairwell-l2", 8, {"stairs": True}),
        ("stairwell-l2", "lab-vestibule", 14, {}),
        ("lab-vestibule", "laboratory", 12, {}),
        ("north-corridor", "lab-vestibule", 30, {"status": "unknown", "verification": "unverified", "surface": "unknown", "notes": "Sample link with no verified access condition."}),
    ]
    for a, b, meters, flags in pairs:
        _link(db, building, locs, a, b, meters, **flags)
    _features(db, locs, [
        ("accessible-entrance", "Automatic entrance door", "Recorded as available in the sample data.", "available", "verified"),
        ("ramp-access", "Step-free ramp", "Connects the ground floor to Level 1 in the sample plan.", "available", "verified"),
        ("elevator-g", "Elevator Bank A", "Serves Level 1 and the laboratory level in the sample plan.", "available", "verified"),
        ("registration", "Low counter position", "A low section is recorded at Registration Counter 03.", "available", "verified"),
        ("waiting", "Accessible waiting area", "Status is unknown. It is not marked accessible.", "unknown", "unverified"),
        ("toilet", "Accessible toilet", "Status is unknown. It is not marked accessible.", "unknown", "unverified"),
    ])
    _checkpoints(db, institution, building, locs, [
        ("HOSP-ENTRY", "accessible-entrance", "Accessible entrance"),
        ("HOSP-REG", "registration", "Registration Counter 03"),
        ("HOSP-ELEV", "elevator-g", "Elevator Bank A"),
        ("HOSP-CONSULT", "consultation", "Consultation Room 12"),
        ("HOSP-PHARM", "pharmacy", "Pharmacy counter"),
        ("HOSP-LAB", "laboratory", "Laboratory"),
        ("HOSP-WAIT", "waiting", "Waiting area"),
    ])
    registration = _service(
        db, institution, building, "Registration",
        "Check in for a visit and wait to be called.",
        "Bring photo identification. Staff can explain the queue if you need to sit down.",
        ["Photo identification", "Appointment confirmation"],
        [
            ("registration", "Check in", "Hand your photo identification to Registration Counter 03 and confirm your appointment.", "always"),
            ("waiting", "Wait to be called", "Use the waiting area only if you choose it. Its status is stored separately and may be unknown.", "accessible_waiting"),
        ],
        locs,
    )
    consultation = _service(
        db, institution, building, "Consultation",
        "Check in, then go to Consultation Room 12 on Level 1.",
        "The sample building has an elevator, a ramp, and stairs between the ground floor and Level 1.",
        ["Photo identification", "Referral letter", "Insurance or payment card"],
        [
            ("registration", "Check in", "Check in at Registration Counter 03 before going to the clinic.", "always"),
            ("consultation", "Consultation", "Consultation Room 12 is on Level 1. Follow the route that matches your access requirements.", "always"),
        ],
        locs,
    )
    laboratory = _service(
        db, institution, building, "Laboratory",
        "Check in, then go to the laboratory on Level 2.",
        "The verified step-free route to the laboratory uses Elevator Bank A. The ramp does not reach Level 2.",
        ["Photo identification", "Lab request form"],
        [
            ("registration", "Check in", "Check in at Registration Counter 03 with your lab request form.", "always"),
            ("laboratory", "Sample collection", "The laboratory is on Level 2.", "always"),
        ],
        locs,
    )
    pharmacy = _service(
        db, institution, building, "Pharmacy",
        "Collect medication from the ground-floor pharmacy counter.",
        "The pharmacy is on the ground floor. A step-free route is recorded from the accessible entrance.",
        ["Photo identification", "Prescription or collection slip"],
        [("pharmacy", "Collect medication", "The pharmacy counter is on the ground floor, off the main corridor.", "always")],
        locs,
    )
    return institution, {"registration": registration, "consultation": consultation, "laboratory": laboratory, "pharmacy": pharmacy}


def _bank(db):
    institution = Institution(
        slug="demo-bank",
        name="AccessFlow Demo Bank",
        kind="bank",
        summary="A fictional bank branch with a step-free lobby route and a shorter stair shortcut.",
        address="20 Market Lane",
        city="AccessFlow City",
        phone="555-0162",
        hours="Monday to Friday, 09:00–16:00",
        data_origin="sample",
        disclaimer=SAMPLE_DISCLAIMER,
    )
    db.add(institution)
    db.flush()
    building = _building(db, institution, "banking-hall", "Banking Hall", "Single-floor sample branch.")
    floors = _floors(db, building, [(0, "Ground")])
    locs = _locations(db, building, floors, [
        {"code": "main-entrance", "name": "Main entrance", "short": "Main entrance", "kind": "entrance", "floor": 0, "x": 70, "y": 90},
        {"code": "accessible-entrance", "name": "Accessible entrance", "short": "Accessible entrance", "kind": "entrance", "floor": 0, "x": 70, "y": 380},
        {"code": "stair-spur", "name": "Entrance steps", "short": "Steps", "kind": "stairs", "floor": 0, "x": 190, "y": 90},
        {"code": "lobby", "name": "Branch lobby", "short": "Lobby", "kind": "corridor", "floor": 0, "x": 340, "y": 240},
        {"code": "customer-service", "name": "Customer service", "short": "Customer service", "kind": "counter", "floor": 0, "x": 560, "y": 150},
        {"code": "account-services", "name": "Account services", "short": "Accounts", "kind": "counter", "floor": 0, "x": 730, "y": 150},
        {"code": "cash-services", "name": "Cash services", "short": "Cash", "kind": "counter", "floor": 0, "x": 560, "y": 370},
        {"code": "toilet", "name": "Accessible toilet", "short": "Toilet", "kind": "toilet", "floor": 0, "x": 730, "y": 390, "status": "unknown", "verification": "unverified", "note": "No verified condition is recorded for this toilet."},
    ])
    for a, b, meters, flags in [
        ("main-entrance", "stair-spur", 6, {"stairs": True}),
        ("stair-spur", "lobby", 6, {"stairs": True}),
        ("main-entrance", "lobby", 28, {}),
        ("accessible-entrance", "lobby", 16, {}),
        ("lobby", "customer-service", 12, {}),
        ("customer-service", "account-services", 10, {}),
        ("lobby", "cash-services", 14, {}),
    ]:
        _link(db, building, locs, a, b, meters, **flags)
    _features(db, locs, [
        ("accessible-entrance", "Step-free entrance", "Recorded as a step-free way into the sample branch.", "available", "verified"),
        ("customer-service", "Low counter", "A low counter position is recorded at customer service.", "available", "verified"),
        ("toilet", "Accessible toilet", "Status is unknown. It is not marked accessible.", "unknown", "unverified"),
    ])
    _checkpoints(db, institution, building, locs, [
        ("BANK-ENTRY", "accessible-entrance", "Accessible entrance"),
        ("BANK-SERVICE", "customer-service", "Customer service"),
        ("BANK-CASH", "cash-services", "Cash services"),
    ])
    _service(db, institution, building, "Customer service", "Speak with the customer service desk.", "Bring photo identification.", ["Photo identification"], [("customer-service", "Customer service", "The customer service desk is ahead of the lobby.", "always")], locs)
    _service(db, institution, building, "Open an account", "Start at customer service, then go to account services.", "Bring photo identification and proof of address.", ["Photo identification", "Proof of address"], [
        ("customer-service", "Reception", "Tell customer service that you want to open an account.", "always"),
        ("account-services", "Account services", "Account services completes the sample application.", "always"),
    ], locs)
    _service(db, institution, building, "Cash service", "Use the cash services counter.", "Bring photo identification and your card or passbook.", ["Photo identification", "Debit card or passbook"], [("cash-services", "Cash services", "Cash services is on the ground floor, past the lobby.", "always")], locs)
    return institution


def _government(db):
    institution = Institution(
        slug="citizen-centre",
        name="AccessFlow Citizen Service Centre",
        kind="government",
        summary="A fictional civic office with registration, document verification, and a certificate counter on Level 1.",
        address="1 Civic Plaza",
        city="AccessFlow City",
        phone="555-0190",
        hours="Monday to Friday, 08:30–17:00",
        data_origin="sample",
        disclaimer=SAMPLE_DISCLAIMER,
    )
    db.add(institution)
    db.flush()
    building = _building(db, institution, "civic-hall", "Civic Hall", "Sample civic building with a ground floor and a certificate floor.")
    floors = _floors(db, building, [(0, "Ground"), (1, "Level 1")])
    locs = _locations(db, building, floors, [
        {"code": "main-entrance", "name": "Main entrance", "short": "Main entrance", "kind": "entrance", "floor": 0, "x": 70, "y": 80},
        {"code": "accessible-entrance", "name": "Accessible entrance", "short": "Accessible entrance", "kind": "entrance", "floor": 0, "x": 70, "y": 400},
        {"code": "stair-cut", "name": "Entrance steps", "short": "Steps", "kind": "stairs", "floor": 0, "x": 190, "y": 80},
        {"code": "lobby", "name": "Public lobby", "short": "Lobby", "kind": "corridor", "floor": 0, "x": 320, "y": 240},
        {"code": "registration", "name": "Registration", "short": "Registration", "kind": "counter", "floor": 0, "x": 520, "y": 140},
        {"code": "document-verification", "name": "Document verification", "short": "Documents", "kind": "counter", "floor": 0, "x": 520, "y": 360},
        {"code": "elevator-g", "name": "Public elevator", "short": "Elevator", "kind": "elevator", "floor": 0, "x": 720, "y": 240},
        {"code": "stairwell-g", "name": "Public stairs", "short": "Stairs", "kind": "stairs", "floor": 0, "x": 320, "y": 70},
        {"code": "ramp-access", "name": "Ramp to Level 1", "short": "Ramp", "kind": "ramp", "floor": 0, "x": 180, "y": 440},
        {"code": "elevator-l1", "name": "Public elevator, Level 1", "short": "Elevator L1", "kind": "elevator", "floor": 1, "x": 720, "y": 240},
        {"code": "stairwell-l1", "name": "Public stairs, Level 1", "short": "Stairs L1", "kind": "stairs", "floor": 1, "x": 320, "y": 70},
        {"code": "ramp-l1", "name": "Ramp landing", "short": "Ramp landing", "kind": "ramp", "floor": 1, "x": 180, "y": 440},
        {"code": "upper-hall", "name": "Level 1 hall", "short": "Level 1 hall", "kind": "corridor", "floor": 1, "x": 500, "y": 180},
        {"code": "certificate-counter", "name": "Certificate counter", "short": "Certificates", "kind": "counter", "floor": 1, "x": 720, "y": 120},
    ])
    for a, b, meters, flags in [
        ("main-entrance", "stair-cut", 8, {"stairs": True}),
        ("stair-cut", "registration", 8, {"stairs": True}),
        ("accessible-entrance", "lobby", 18, {}),
        ("main-entrance", "lobby", 30, {}),
        ("lobby", "registration", 14, {}),
        ("lobby", "document-verification", 14, {}),
        ("registration", "document-verification", 16, {}),
        ("lobby", "elevator-g", 18, {}),
        ("registration", "elevator-g", 16, {}),
        ("lobby", "ramp-access", 20, {"ramp": True}),
        ("lobby", "stairwell-g", 14, {}),
        ("elevator-g", "elevator-l1", 6, {"elevator": True, "depends": "elevator-g"}),
        ("stairwell-g", "stairwell-l1", 8, {"stairs": True}),
        ("ramp-access", "ramp-l1", 42, {"ramp": True, "depends": "ramp-access"}),
        ("elevator-l1", "upper-hall", 14, {}),
        ("stairwell-l1", "upper-hall", 16, {}),
        ("ramp-l1", "upper-hall", 18, {"ramp": True}),
        ("upper-hall", "certificate-counter", 14, {}),
    ]:
        _link(db, building, locs, a, b, meters, **flags)
    _features(db, locs, [
        ("accessible-entrance", "Step-free public entrance", "Recorded as step-free in the sample plan.", "available", "verified"),
        ("elevator-g", "Public elevator", "Connects the lobby to Level 1 in the sample plan.", "available", "verified"),
        ("ramp-access", "Public ramp", "A longer step-free route to Level 1.", "available", "verified"),
    ])
    _checkpoints(db, institution, building, locs, [
        ("GOV-ENTRY", "accessible-entrance", "Accessible entrance"),
        ("GOV-REG", "registration", "Registration"),
        ("GOV-CERT", "certificate-counter", "Certificate counter"),
        ("GOV-ELEV", "elevator-g", "Public elevator"),
    ])
    _service(db, institution, building, "Document verification", "Register, then verify your documents on the ground floor.", "Bring photo identification and your application reference.", ["Photo identification", "Application reference"], [
        ("registration", "Registration", "Take a case number at registration.", "always"),
        ("document-verification", "Document verification", "Document verification is on the ground floor.", "always"),
    ], locs)
    _service(db, institution, building, "Certificate request", "Register, verify documents, then collect a certificate on Level 1.", "Level 1 can be reached by elevator, ramp, or stairs in the sample plan.", ["Photo identification", "Completed application", "Supporting documents"], [
        ("registration", "Registration", "Start at registration.", "always"),
        ("document-verification", "Document verification", "Have the documents checked before going upstairs.", "always"),
        ("certificate-counter", "Certificate counter", "The certificate counter is on Level 1.", "always"),
    ], locs)
    return institution


def seed_demo(db: Session):
    hospital, services = _hospital(db)
    _bank(db)
    _government(db)
    password_hash = hash_password(DEMO_PASSWORD)
    maya = User(full_name="Maya Chen", email="maya@accessflow.dev", password_hash=password_hash, role="user")
    samuel = User(full_name="Samuel Okonkwo", email="samuel@accessflow.dev", password_hash=password_hash, role="staff", institution_id=hospital.id)
    priya = User(full_name="Priya Nair", email="priya@accessflow.dev", password_hash=password_hash, role="admin")
    db.add_all([maya, samuel, priya])
    db.flush()
    db.add(
        AccessibilityProfile(
            user_id=maya.id,
            step_free_only=True,
            avoid_stairs=True,
            avoid_stairs_mandatory=True,
            prefer_ramps=True,
            prefer_elevators=True,
            minimize_walking=False,
            avoid_long_standing=False,
            prefer_accessible_waiting=True,
            staff_assistance=False,
            notes="Demo profile: step-free routes are mandatory.",
        )
    )
    db.add(AccessibilityProfile(user_id=samuel.id, avoid_stairs=False, prefer_ramps=False, prefer_elevators=False, prefer_accessible_waiting=False))
    db.add(AccessibilityProfile(user_id=priya.id, avoid_stairs=False, prefer_ramps=False, prefer_elevators=False, prefer_accessible_waiting=False))
    db.commit()
    db.refresh(maya)

    from app.services.journey_service import create_journey

    journey = create_journey(db, maya, hospital.id, services["pharmacy"].id)
    for step in journey.steps:
        step.status = "completed"
    journey.status = "completed"
    journey.started_at = utcnow()
    journey.completed_at = utcnow()
    journey.current_step_index = max(len(journey.steps) - 1, 0)
    db.add(JourneyProgress(journey_id=journey.id, event="completed", note="Sample completed pharmacy visit."))
    db.commit()
    return {"hospital_id": hospital.id, "password": DEMO_PASSWORD}


def main():
    import sys

    from app.database import drop_db, init_db, open_session
    from app.models import User

    force = "--force" in sys.argv
    init_db()
    if force:
        drop_db()
        init_db()
    db = open_session()
    try:
        if not force and db.query(User).count():
            print("Database already has users. Run with --force to reset sample data.")
            return
        seed_demo(db)
        print("Seeded sample data.")
        print("Demo password:", DEMO_PASSWORD)
        print("User:  maya@accessflow.dev")
        print("Staff: samuel@accessflow.dev")
        print("Admin: priya@accessflow.dev")
    finally:
        db.close()


if __name__ == "__main__":
    main()
