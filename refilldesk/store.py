"""SQLite storage for synthetic records, draft context and simulated cases."""
import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from .domain import Draft, PICKUPS, Prescription


FIXTURE = Path(__file__).with_name("fixtures.json")
SCHEMA = """
CREATE TABLE IF NOT EXISTS catalog_version(version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS prescriptions(
    rx TEXT PRIMARY KEY, refills INTEGER NOT NULL CHECK(refills >= 0),
    manual_review INTEGER NOT NULL CHECK(manual_review IN (0,1))
);
CREATE TABLE IF NOT EXISTS ready_pickups(
    rx TEXT NOT NULL REFERENCES prescriptions, pickup TEXT NOT NULL,
    PRIMARY KEY(rx,pickup)
);
CREATE TABLE IF NOT EXISTS sessions(session TEXT PRIMARY KEY, draft TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS turns(
    id INTEGER PRIMARY KEY, session TEXT NOT NULL, action TEXT NOT NULL, reply TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS turns_session ON turns(session,id);
CREATE TABLE IF NOT EXISTS cases(
    id INTEGER PRIMARY KEY, rx TEXT NOT NULL UNIQUE REFERENCES prescriptions,
    session TEXT NOT NULL, pickup TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('refill','review')), reason TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)
        with self.transaction(write=True) as db:
            if not db.execute("SELECT version FROM catalog_version").fetchone():
                fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
                for item in fixture["prescriptions"]:
                    db.execute("INSERT INTO prescriptions VALUES(?,?,?)",
                               (item["rx"], item["refills"], item["manual_review"]))
                    db.executemany("INSERT INTO ready_pickups VALUES(?,?)",
                                   [(item["rx"], pickup) for pickup in item["ready_at"]])
                db.execute("INSERT INTO catalog_version VALUES(?)", (fixture["version"],))

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @contextmanager
    def transaction(self, *, write):
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise


def prescription(db, rx):
    row = db.execute("SELECT * FROM prescriptions WHERE rx=?", (rx,)).fetchone()
    if row is None:
        return None
    ready = {r["pickup"] for r in db.execute("SELECT pickup FROM ready_pickups WHERE rx=?", (rx,))}
    return Prescription(rx, row["refills"], bool(row["manual_review"]), tuple(s for s in PICKUPS if s in ready))


def load(db, session):
    row = db.execute("SELECT draft FROM sessions WHERE session=?", (session,)).fetchone()
    return Draft(**json.loads(row["draft"])) if row else Draft()


def save(db, session, draft, action, reply):
    db.execute("""INSERT INTO sessions VALUES(?,?) ON CONFLICT(session)
                  DO UPDATE SET draft=excluded.draft""", (session, json.dumps(asdict(draft))))
    # Actions are normalized labels. Raw user messages are never written to the log.
    db.execute("INSERT INTO turns(session,action,reply) VALUES(?,?,?)", (session, action, reply))


def history(db, session):
    rows = db.execute("SELECT action,reply FROM turns WHERE session=? ORDER BY id DESC LIMIT 12", (session,))
    return [dict(row) for row in reversed(rows.fetchall())]


def case_for(db, rx):
    return db.execute("SELECT * FROM cases WHERE rx=?", (rx,)).fetchone()


def reference(row):
    prefix = "RF" if row["kind"] == "refill" else "RV"
    return f"{prefix}-{row['id']:04d}"


def open_case(db, session, draft, decision):
    db.execute("INSERT INTO cases(session,rx,pickup,kind,reason) VALUES(?,?,?,?,?)",
               (session, draft.rx, draft.pickup, decision.path, decision.reason))
    return case_for(db, draft.rx)
