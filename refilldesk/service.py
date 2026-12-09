from dataclasses import asdict

from . import store
from .dialogue import advance, status
from .domain import MAX_MESSAGE
from .language import parse


ACTIONS = {
    "confirm": "Confirm", "status": "Check status", "new": "Start a new request",
    "discard": "Discard draft", "review_here": "Keep original pickup", "help": "Show examples",
    "locations": "List pickup desks", "begin": "Request a refill", "clinical": "Out-of-scope question",
    "unknown": "Unrecognized input", "clarify": "Ask for clarification",
}


def action_label(message, draft, reply):
    if message.intent in ACTIONS:
        return ACTIONS[message.intent]
    if reply.code == "invalid_fields":
        return "Update with an invalid or ambiguous detail"
    if reply.code == "closed":
        return "Attempt to edit a recorded case"
    parts = []
    if message.rx and draft.rx == message.rx:
        parts.append(message.rx)
    if message.pickup:
        parts.append(message.pickup)
    return "Update details" + (" · " + " / ".join(parts) if parts else "")


class RefillDesk:
    def __init__(self, database):
        self.store = store.Store(database)

    def turn(self, session, text):
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_MESSAGE:
            raise ValueError(f"Enter a message of 1 to {MAX_MESSAGE} characters.")
        with self.store.transaction(write=True) as db:
            draft = store.load(db, session)
            expected = "rx" if draft.rx is None else ("pickup" if draft.pickup is None else None)
            parsed = parse(text, expected)
            draft, reply = advance(db, session, draft, parsed)
            store.save(db, session, draft, action_label(parsed, draft, reply), reply.text)
        return {"code": reply.code, "reply": reply.text, "state": asdict(draft)}

    def view(self, session):
        with self.store.transaction(write=False) as db:
            draft = store.load(db, session)
            return {"state": asdict(draft), "summary": status(draft), "history": store.history(db, session)}

    def review_queue(self):
        with self.store.transaction(write=False) as db:
            rows = db.execute("SELECT * FROM cases WHERE kind='review' ORDER BY id")
            return [{"reference": store.reference(r), "rx": r["rx"], "pickup": r["pickup"], "reason": r["reason"]} for r in rows]
