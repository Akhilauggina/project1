from pydantic import BaseModel, EmailStr, Field

from app.constants import (
    ASSISTANCE_STATUSES,
    ASSISTANCE_TYPES,
    DATA_ORIGINS,
    FACILITY_STATUSES,
    INSTITUTION_KINDS,
    LOCATION_KINDS,
    SURFACES,
    VERIFICATION,
)


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileIn(BaseModel):
    step_free_only: bool = False
    avoid_stairs: bool = True
    avoid_stairs_mandatory: bool = False
    prefer_ramps: bool = True
    prefer_elevators: bool = True
    minimize_walking: bool = False
    avoid_long_standing: bool = False
    prefer_accessible_waiting: bool = True
    staff_assistance: bool = False
    notes: str = Field(default="", max_length=500)


class JourneyCreateIn(BaseModel):
    institution_id: int
    service_id: int


class ScanIn(BaseModel):
    code: str = Field(min_length=3, max_length=80)


class ProgressIn(BaseModel):
    checkpoint_code: str | None = None


class AssistanceIn(BaseModel):
    institution_id: int
    journey_id: int | None = None
    request_type: str
    message: str = Field(min_length=10, max_length=500)

    def model_post_init(self, _context):
        if self.request_type not in ASSISTANCE_TYPES:
            raise ValueError("Choose a valid assistance type.")


class AssistanceUpdateIn(BaseModel):
    status: str | None = None
    response: str | None = Field(default=None, max_length=500)

    def model_post_init(self, _context):
        if self.status is not None and self.status not in ASSISTANCE_STATUSES:
            raise ValueError("Choose a valid request status.")


class FacilityReportIn(BaseModel):
    location_id: int
    status: str
    description: str = Field(min_length=8, max_length=500)

    def model_post_init(self, _context):
        if self.status not in FACILITY_STATUSES:
            raise ValueError("Choose a valid facility status.")


class VerifyReportIn(BaseModel):
    accept: bool = True


class InstitutionIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    kind: str
    summary: str = Field(min_length=8, max_length=800)
    address: str = Field(min_length=4, max_length=255)
    city: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=3, max_length=40)
    hours: str = Field(min_length=3, max_length=160)
    data_origin: str = "sample"

    def model_post_init(self, _context):
        if self.kind not in INSTITUTION_KINDS:
            raise ValueError("Kind must be hospital, bank, or government.")
        if self.data_origin not in DATA_ORIGINS:
            raise ValueError("Data origin must be sample or unverified_entry.")


class BuildingIn(BaseModel):
    institution_id: int
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=80)
    summary: str = Field(default="", max_length=500)


class FloorIn(BaseModel):
    building_id: int
    name: str = Field(min_length=2, max_length=80)
    level: int = Field(ge=0, le=40)


class LocationIn(BaseModel):
    building_id: int
    floor_id: int
    code: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=160)
    short_name: str = Field(min_length=1, max_length=80)
    kind: str
    x: float = 100
    y: float = 100
    description: str = Field(default="", max_length=500)
    operational_status: str = "unknown"
    verification_status: str = "unverified"

    def model_post_init(self, _context):
        if self.kind not in LOCATION_KINDS:
            raise ValueError("Unknown location kind.")
        if self.operational_status not in FACILITY_STATUSES:
            raise ValueError("Unknown facility status.")
        if self.verification_status not in VERIFICATION:
            raise ValueError("Verification must be verified or unverified.")


class LocationPatch(BaseModel):
    name: str | None = None
    short_name: str | None = None
    kind: str | None = None
    x: float | None = None
    y: float | None = None
    description: str | None = None
    floor_id: int | None = None
    operational_status: str | None = None
    verification_status: str | None = None


class ConnectionIn(BaseModel):
    building_id: int
    source_location_id: int
    destination_location_id: int
    distance_m: int = Field(ge=1, le=5000)
    has_stairs: bool = False
    step_free: bool = True
    has_ramp: bool = False
    elevator_dependent: bool = False
    depends_on_location_id: int | None = None
    surface_condition: str = "unknown"
    status: str = "available"
    verification_status: str = "unverified"
    notes: str = Field(default="", max_length=400)

    def model_post_init(self, _context):
        if self.surface_condition not in SURFACES:
            raise ValueError("Unknown surface condition.")
        if self.status not in FACILITY_STATUSES:
            raise ValueError("Unknown connection status.")
        if self.verification_status not in VERIFICATION:
            raise ValueError("Verification must be verified or unverified.")
        if self.elevator_dependent and not self.depends_on_location_id:
            raise ValueError("An elevator-dependent connection must name the elevator it depends on.")
        if self.has_stairs and self.step_free:
            raise ValueError("A connection with stairs cannot be marked step-free.")


class ServiceIn(BaseModel):
    institution_id: int
    building_id: int
    name: str = Field(min_length=2, max_length=160)
    summary: str = Field(min_length=4, max_length=800)
    instructions: str = Field(default="", max_length=800)
    documents: list[str] = Field(default_factory=list)


class ServiceStepIn(BaseModel):
    location_id: int
    title: str = Field(min_length=2, max_length=160)
    instruction: str = Field(min_length=4, max_length=800)
    include_when: str = "always"
    sequence: int | None = None


class ReorderIn(BaseModel):
    step_ids: list[int] = Field(min_length=1)


class FeatureIn(BaseModel):
    location_id: int
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=500)
    status: str = "unknown"
    verification_status: str = "unverified"

    def model_post_init(self, _context):
        if self.status not in FACILITY_STATUSES:
            raise ValueError("Unknown feature status.")
        if self.verification_status not in VERIFICATION:
            raise ValueError("Verification must be verified or unverified.")


class CheckpointIn(BaseModel):
    location_id: int
    label: str = Field(min_length=2, max_length=160)
    active: bool = True
    verification_status: str = "verified"


class CheckpointPatch(BaseModel):
    label: str | None = None
    active: bool | None = None
    verification_status: str | None = None


class StatusChangeIn(BaseModel):
    status: str
    description: str = Field(min_length=8, max_length=500)

    def model_post_init(self, _context):
        if self.status not in FACILITY_STATUSES:
            raise ValueError("Choose a valid facility status.")
