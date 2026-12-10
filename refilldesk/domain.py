from dataclasses import dataclass
from typing import Literal


PICKUPS = ("Central", "Riverside")
MAX_MESSAGE = 300


@dataclass(frozen=True)
class Prescription:
    rx: str
    refills: int
    manual_review: bool
    ready_at: tuple[str, ...]


@dataclass
class Draft:
    phase: str = "collecting"
    rx: str | None = None
    pickup: str | None = None
    reason: str | None = None
    reference: str | None = None
    keep_pickup: bool = False


@dataclass(frozen=True)
class Assessment:
    path: Literal["refill", "review", "choose"]
    reason: str


REASONS = {
    "available": "a refill is available in the mock record",
    "manual_check": "the mock record is marked for a manual check",
    "no_refills": "there are no refills left in the mock record",
    "no_pickup_ready": "neither pickup desk is ready in this simulation",
    "pickup_unavailable": "the preferred pickup desk is unavailable in this simulation",
}


def assess(record: Prescription, pickup: str, *, keep_pickup: bool = False) -> Assessment:
    """The fixture supplies administrative flags. No medical decision is inferred."""
    if record.manual_review:
        return Assessment("review", "manual_check")
    if record.refills == 0:
        return Assessment("review", "no_refills")
    if not record.ready_at:
        return Assessment("review", "no_pickup_ready")
    if pickup not in record.ready_at:
        return Assessment("review" if keep_pickup else "choose", "pickup_unavailable")
    return Assessment("refill", "available")
