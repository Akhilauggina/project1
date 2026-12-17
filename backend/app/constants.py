ROLES = ("user", "staff", "admin")
INSTITUTION_KINDS = ("hospital", "bank", "government")
LOCATION_KINDS = (
    "entrance",
    "corridor",
    "counter",
    "elevator",
    "stairs",
    "ramp",
    "waiting",
    "toilet",
    "department",
    "landmark",
)
FACILITY_KINDS = (
    "elevator",
    "ramp",
    "entrance",
    "corridor",
    "toilet",
    "counter",
    "waiting",
    "stairs",
)
FACILITY_STATUSES = (
    "available",
    "temporarily_unavailable",
    "restricted",
    "under_maintenance",
    "unknown",
)
BLOCKED_STATUSES = ("temporarily_unavailable", "under_maintenance")
VERIFICATION = ("verified", "unverified")
ASSISTANCE_TYPES = ("entrance", "counter", "waiting", "route", "other")
ASSISTANCE_STATUSES = ("open", "accepted", "resolved", "cancelled")
JOURNEY_STATUSES = ("planned", "active", "needs_review", "completed", "cancelled")
SURFACES = ("smooth", "uneven", "unknown")
DATA_ORIGINS = ("sample", "unverified_entry")

SAMPLE_DISCLAIMER = (
    "Sample data. This institution is fictional and exists only for demonstration. "
    "Accessibility details describe these sample records, not a real building."
)
