from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), index=True, default="user")
    institution_id: Mapped[int | None] = mapped_column(ForeignKey("institutions.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    profile: Mapped["AccessibilityProfile"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")


class AccessibilityProfile(Base):
    __tablename__ = "accessibility_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    step_free_only: Mapped[bool] = mapped_column(Boolean, default=False)
    avoid_stairs: Mapped[bool] = mapped_column(Boolean, default=True)
    avoid_stairs_mandatory: Mapped[bool] = mapped_column(Boolean, default=False)
    prefer_ramps: Mapped[bool] = mapped_column(Boolean, default=True)
    prefer_elevators: Mapped[bool] = mapped_column(Boolean, default=True)
    minimize_walking: Mapped[bool] = mapped_column(Boolean, default=False)
    avoid_long_standing: Mapped[bool] = mapped_column(Boolean, default=False)
    prefer_accessible_waiting: Mapped[bool] = mapped_column(Boolean, default=True)
    staff_assistance: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="profile")


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(32), index=True)
    summary: Mapped[str] = mapped_column(Text)
    address: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40))
    hours: Mapped[str] = mapped_column(String(160))
    data_origin: Mapped[str] = mapped_column(String(32), default="sample")
    disclaimer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    buildings: Mapped[list["Building"]] = relationship(back_populates="institution", cascade="all, delete-orphan")
    services: Mapped[list["Service"]] = relationship(back_populates="institution", cascade="all, delete-orphan")


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    code: Mapped[str] = mapped_column(String(80))
    summary: Mapped[str] = mapped_column(Text, default="")

    institution: Mapped[Institution] = relationship(back_populates="buildings")
    floors: Mapped[list["Floor"]] = relationship(back_populates="building", cascade="all, delete-orphan")
    locations: Mapped[list["Location"]] = relationship(back_populates="building", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("institution_id", "code", name="uq_building_code"),)


class Floor(Base):
    __tablename__ = "floors"

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    level: Mapped[int] = mapped_column(Integer)

    building: Mapped[Building] = relationship(back_populates="floors")
    locations: Mapped[list["Location"]] = relationship(back_populates="floor")

    __table_args__ = (UniqueConstraint("building_id", "level", name="uq_floor_level"),)


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    floor_id: Mapped[int] = mapped_column(ForeignKey("floors.id"), index=True)
    code: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(160))
    short_name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(32), index=True)
    x: Mapped[float] = mapped_column(Float, default=100)
    y: Mapped[float] = mapped_column(Float, default=100)
    description: Mapped[str] = mapped_column(Text, default="")
    operational_status: Mapped[str] = mapped_column(String(40), default="available", index=True)
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified")
    status_note: Mapped[str] = mapped_column(Text, default="")
    status_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status_updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    building: Mapped[Building] = relationship(back_populates="locations")
    floor: Mapped[Floor] = relationship(back_populates="locations")

    __table_args__ = (UniqueConstraint("building_id", "code", name="uq_location_code"),)


class Connection(Base):
    __tablename__ = "connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    source_location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    destination_location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    reverse_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    distance_m: Mapped[int] = mapped_column(Integer)
    has_stairs: Mapped[bool] = mapped_column(Boolean, default=False)
    step_free: Mapped[bool] = mapped_column(Boolean, default=True)
    has_ramp: Mapped[bool] = mapped_column(Boolean, default=False)
    elevator_dependent: Mapped[bool] = mapped_column(Boolean, default=False)
    depends_on_location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id"), nullable=True, index=True)
    surface_condition: Mapped[str] = mapped_column(String(20), default="unknown")
    status: Mapped[str] = mapped_column(String(40), default="available")
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")

    __table_args__ = (UniqueConstraint("source_location_id", "destination_location_id", name="uq_connection_pair"),)


class AccessibilityFeature(Base):
    __tablename__ = "accessibility_features"

    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(40), default="unknown")
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified")


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    summary: Mapped[str] = mapped_column(Text)
    instructions: Mapped[str] = mapped_column(Text, default="")
    documents_json: Mapped[str] = mapped_column(Text, default="[]")

    institution: Mapped[Institution] = relationship(back_populates="services")
    steps: Mapped[list["ServiceStep"]] = relationship(back_populates="service", cascade="all, delete-orphan", order_by="ServiceStep.sequence")


class ServiceStep(Base):
    __tablename__ = "service_steps"

    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    instruction: Mapped[str] = mapped_column(Text)
    include_when: Mapped[str] = mapped_column(String(40), default="always")

    service: Mapped[Service] = relationship(back_populates="steps")


class Journey(Base):
    __tablename__ = "journeys"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"), index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), index=True, default="planned")
    validation_status: Mapped[str] = mapped_column(String(40), default="unknown")
    total_distance_m: Mapped[int] = mapped_column(Integer, default=0)
    uses_stairs: Mapped[bool] = mapped_column(Boolean, default=False)
    uses_elevator: Mapped[bool] = mapped_column(Boolean, default=False)
    uses_ramp: Mapped[bool] = mapped_column(Boolean, default=False)
    explanation: Mapped[str] = mapped_column(Text, default="")
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    notes_json: Mapped[str] = mapped_column(Text, default="[]")
    disruption_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_step_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    steps: Mapped[list["JourneyStep"]] = relationship(back_populates="journey", cascade="all, delete-orphan", order_by="JourneyStep.sequence")


class JourneyStep(Base):
    __tablename__ = "journey_steps"

    id: Mapped[int] = mapped_column(primary_key=True)
    journey_id: Mapped[int] = mapped_column(ForeignKey("journeys.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    step_type: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    title: Mapped[str] = mapped_column(String(160))
    instruction: Mapped[str] = mapped_column(Text)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id"), nullable=True)
    from_location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id"), nullable=True)
    location_name: Mapped[str] = mapped_column(String(160), default="")
    location_kind: Mapped[str] = mapped_column(String(32), default="")
    floor_name: Mapped[str] = mapped_column(String(80), default="")
    from_location_name: Mapped[str] = mapped_column(String(160), default="")
    distance_m: Mapped[int] = mapped_column(Integer, default=0)
    has_stairs: Mapped[bool] = mapped_column(Boolean, default=False)
    step_free: Mapped[bool] = mapped_column(Boolean, default=True)
    has_ramp: Mapped[bool] = mapped_column(Boolean, default=False)
    elevator_dependent: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_status: Mapped[str] = mapped_column(String(20), default="verified")
    facility_note: Mapped[str] = mapped_column(Text, default="")
    connection_ids_json: Mapped[str] = mapped_column(Text, default="[]")

    journey: Mapped[Journey] = relationship(back_populates="steps")


class JourneyProgress(Base):
    __tablename__ = "journey_progress"

    id: Mapped[int] = mapped_column(primary_key=True)
    journey_id: Mapped[int] = mapped_column(ForeignKey("journeys.id"), index=True)
    step_id: Mapped[int | None] = mapped_column(ForeignKey("journey_steps.id", ondelete="SET NULL"), nullable=True)
    event: Mapped[str] = mapped_column(String(40))
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QRCheckpoint(Base):
    __tablename__ = "qr_checkpoints"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    label: Mapped[str] = mapped_column(String(160))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    verification_status: Mapped[str] = mapped_column(String(20), default="verified")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FacilityReport(Base):
    __tablename__ = "facility_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), index=True)
    status: Mapped[str] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    reported_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssistanceRequest(Base):
    __tablename__ = "assistance_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), index=True)
    journey_id: Mapped[int | None] = mapped_column(ForeignKey("journeys.id"), nullable=True, index=True)
    request_type: Mapped[str] = mapped_column(String(32))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)
    response: Mapped[str] = mapped_column(Text, default="")
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(40), default="info")
    journey_id: Mapped[int | None] = mapped_column(ForeignKey("journeys.id"), nullable=True)
    data_json: Mapped[str] = mapped_column(Text, default="{}")
    read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
