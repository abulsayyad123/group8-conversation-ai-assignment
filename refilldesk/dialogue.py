"""Choose the next reply and apply an explicitly confirmed simulated action."""
from dataclasses import dataclass

from . import store
from .domain import Draft, REASONS, assess

ASK_ID = "What is the mock prescription ID? Try RX-1001."
ASK_PICKUP = "Which pickup desk do you prefer, Central or Riverside?"
CLOSED = {"submitted", "in_review"}
PREVIEWS = {"refill_preview", "review_preview"}


@dataclass(frozen=True)
class Reply:
    code: str
    text: str


def receipt(draft):
    if draft.phase == "submitted":
        return f"Simulated refill request {draft.reference} for {draft.rx}, pickup at {draft.pickup}. Keep this reference for status."
    return f"Mock review case {draft.reference} for {draft.rx}, pickup at {draft.pickup}. Reason: {REASONS[draft.reason]}."


def attach(draft, row):
    draft.rx, draft.pickup = row["rx"], row["pickup"]
    draft.reason = row["reason"]
    draft.reference = store.reference(row)
    draft.phase = "submitted" if row["kind"] == "refill" else "in_review"
    draft.keep_pickup = False


def status(draft):
    if draft.phase in CLOSED:
        return receipt(draft)
    if draft.phase == "duplicate":
        return "A case for this mock ID is already open in another session. Use new request to try a different demo ID."
    if not draft.rx:
        return (f"Pickup preference saved as {draft.pickup}. " if draft.pickup else "") + ASK_ID
    if not draft.pickup:
        return f"Draft for {draft.rx}. " + ASK_PICKUP
    if draft.phase == "choose_pickup":
        return f"Your draft is for {draft.rx} at {draft.pickup}. Choose an offered desk or say keep this pickup to request review."
    if draft.phase == "review_preview":
        return f"Review pending confirmation for {draft.rx} at {draft.pickup} because {REASONS[draft.reason]}. Reply confirm to open a mock review case."
    return f"Refill pending confirmation for {draft.rx} at {draft.pickup}. Reply confirm to log the simulated request."


def plan(db, session, draft):
    """Look up the record again, even when the caller already has a preview."""
    draft.reason = None
    if not draft.rx:
        draft.phase = "collecting"
        return Reply("ask_id", status(draft))
    existing = store.case_for(db, draft.rx)
    if existing:
        if existing["session"] == session:
            attach(draft, existing)
            return Reply("already_open", receipt(draft))
        draft.phase = "duplicate"
        return Reply("duplicate", status(draft))
    record = store.prescription(db, draft.rx)
    if record is None:
        draft.rx = None
        draft.phase = "collecting"
        return Reply("unknown_id", "That ID is absent from the mock directory. " + ASK_ID)
    if not draft.pickup:
        draft.phase = "collecting"
        if record.manual_review or not record.refills or not record.ready_at:
            reason = assess(record, "Central").reason
            detail = f"{draft.rx} needs review because {REASONS[reason]}."
        else:
            unit = "refill" if record.refills == 1 else "refills"
            detail = f"{draft.rx} has {record.refills} {unit} recorded."
        return Reply("ask_pickup", detail + " " + ASK_PICKUP)
    decision = assess(record, draft.pickup, keep_pickup=draft.keep_pickup)
    draft.reason = decision.reason
    if decision.path == "choose":
        draft.phase = "choose_pickup"
        ready = " or ".join(record.ready_at)
        return Reply("offer_pickup", f"{draft.pickup} is unavailable for {draft.rx}. Choose {ready}, or say keep this pickup to flag the original preference for review.")
    if decision.path == "review":
        draft.phase = "review_preview"
        return Reply("review_preview", status(draft))
    draft.phase = "refill_preview"
    return Reply("refill_preview", status(draft))


def confirm(db, session, draft):
    if draft.phase in CLOSED:
        return Reply("already_open", receipt(draft))
    if draft.phase not in PREVIEWS:
        return Reply("not_ready", "There is no preview ready to confirm. " + status(draft))
    previous = (draft.phase, draft.reason)
    fresh = plan(db, session, draft)
    if draft.phase not in PREVIEWS or (draft.phase, draft.reason) != previous:
        return Reply(fresh.code, "The record changed before confirmation. " + fresh.text)
    decision = assess(store.prescription(db, draft.rx), draft.pickup, keep_pickup=draft.keep_pickup)
    row = store.open_case(db, session, draft, decision)
    attach(draft, row)
    return Reply(draft.phase, receipt(draft))


def update_fields(db, session, draft, message):
    errors = []
    draft.keep_pickup = False
    draft.reason = None
    if message.rx_error:
        draft.rx = None
        errors.append("Enter one ID in the form RX-1001.")
    elif message.rx:
        if store.prescription(db, message.rx):
            draft.rx = message.rx
        else:
            draft.rx = None
            errors.append("That ID is absent from the mock directory. Try RX-1001.")
    if message.pickup_error:
        draft.pickup = None
        errors.append("Choose one pickup desk: Central or Riverside.")
    elif message.pickup:
        draft.pickup = message.pickup
    if errors:
        draft.phase = "collecting"
        return Reply("invalid_fields", " ".join(errors))
    return plan(db, session, draft)


def advance(db, session, draft, message):
    intent = message.intent
    if intent == "help":
        return draft, Reply("help", "Try 'refill RX-1001 at Central'. Use RX-1002 for zero refills, RX-1003 for a flagged record, RX-1004 for a pickup change, or RX-1005 for no ready desks. Say status to resume.")
    if intent == "locations":
        return draft, Reply("locations", "The two simulated pickup desks are Central and Riverside.")
    if intent == "clinical":
        return draft, Reply("scope", "I can help with refill paperwork. Please direct medicine or dosing questions to a pharmacist. Your draft is unchanged.")
    if intent == "status":
        return draft, Reply("status", status(draft))
    if intent == "new":
        return Draft(), Reply("new", "New draft started. " + ASK_ID)
    if intent == "confirm":
        return draft, confirm(db, session, draft)
    if intent == "discard" and draft.phase not in CLOSED:
        return Draft(), Reply("discarded", "Draft discarded. No case was opened by this turn.")
    if draft.phase in CLOSED:
        return draft, Reply("closed", receipt(draft) + " Say new request to begin another.")
    if intent == "review_here":
        if draft.phase != "choose_pickup":
            return draft, Reply("unavailable_action", "That choice applies when a pickup alternative is offered. " + status(draft))
        draft.keep_pickup = True
        return draft, plan(db, session, draft)
    if intent == "fields":
        return draft, update_fields(db, session, draft, message)
    if intent == "begin":
        return draft, plan(db, session, draft)
    if intent == "clarify":
        return draft, Reply("clarify", "Please state the ID or pickup desk you want to use. Your draft is unchanged.")
    return draft, Reply("fallback", "I couldn't identify a refill action. " + status(draft))
