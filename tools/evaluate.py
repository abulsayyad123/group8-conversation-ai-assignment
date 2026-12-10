"""Replay the checked-in acceptance cases and compare responses with database effects."""
import argparse
import hashlib
import json
import math
import platform
import sqlite3
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

from refilldesk.service import RefillDesk
from refilldesk.store import FIXTURE
from tools.provenance import source_identity


ROOT = Path(__file__).resolve().parents[1]
CASE_FILE = ROOT / "tests/scenarios.json"
CASES = json.loads(CASE_FILE.read_text(encoding="utf-8"))


def stored_rows(desk):
    with desk.store.transaction(write=False) as db:
        return [list(row) for row in db.execute(
            "SELECT session,rx,pickup,kind,reason FROM cases ORDER BY id")]


def run_case(case, path):
    desk = RefillDesk(path)
    steps = []
    for spec in case["steps"]:
        event = ""
        if spec.get("restart"):
            desk = RefillDesk(path)
            event = "Reopened the service on the same database and session."
        if "mark_for_review" in spec:
            with desk.store.transaction(write=True) as db:
                db.execute("UPDATE prescriptions SET manual_review=1 WHERE rx=?", (spec["mark_for_review"],))
            event = "Test fixture update: the directory now marks this ID for manual review."
        session = spec.get("session", "demo")
        start = perf_counter_ns()
        actual = desk.turn(session, spec["say"])
        ms = (perf_counter_ns() - start) / 1_000_000
        errors = []
        if actual["code"] != spec["code"]:
            errors.append(f"reply code: expected {spec['code']}, got {actual['code']}")
        for key, value in spec.get("state", {}).items():
            if actual["state"][key] != value:
                errors.append(f"{key}: expected {value}, got {actual['state'][key]}")
        for text in spec.get("contains", []):
            if text not in actual["reply"]:
                errors.append(f"missing reply text {text!r}")
        for text in spec.get("absent", []):
            if text in actual["reply"]:
                errors.append(f"unexpected reply text {text!r}")
        if "rows" in spec and len(stored_rows(desk)) != spec["rows"]:
            errors.append(f"expected {spec['rows']} stored case(s) after this turn")
        if "reviews" in spec and len(desk.review_queue()) != spec["reviews"]:
            errors.append(f"expected {spec['reviews']} review case(s) after this turn")
        steps.append({"user": spec["say"], "session": session, "event": event, "expected_code": spec["code"],
                      "actual_code": actual["code"], "state": actual["state"], "reply": actual["reply"],
                      "service_ms": ms, "errors": errors})
    rows = stored_rows(desk)
    return {"id": case["id"], "kind": case["kind"], "title": case["title"], "goal": case["goal"],
            "steps": steps, "expected_rows": case["rows"], "actual_rows": rows,
            "passed": rows == case["rows"] and all(not step["errors"] for step in steps)}


def run_batch(cases):
    with tempfile.TemporaryDirectory(prefix="refilldesk-") as tmp:
        return [run_case(case, Path(tmp) / (case["id"] + ".sqlite")) for case in cases]


def percentile(samples, pct):
    return round(sorted(samples)[math.ceil(pct * len(samples) / 100) - 1], 3)


def evaluate(cases, repeats):
    if not cases or not 1 <= repeats <= 100:
        raise ValueError("Provide at least one case and 1 to 100 measured runs.")
    warmup = run_batch(cases)  # Exclude warm-up timings, but retain correctness failures.
    scores = []
    times = []
    failed_runs = []
    for _ in range(repeats):
        final = run_batch(cases)
        scores.append(sum(c["passed"] for c in final))
        failures = [c for c in final if not c["passed"]]
        if failures:
            failed_runs.append({"run": len(scores), "cases": failures})
        times.extend(s["service_ms"] for c in final for s in c["steps"])
    return {
        "environment": {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
                        "system": platform.system(), "machine": platform.machine(),
                        "fixture_sha256": hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
                        "workload_sha256": hashlib.sha256(CASE_FILE.read_bytes()).hexdigest(),
                        **source_identity()},
        "warmup_passed": all(c["passed"] for c in warmup),
        "warmup_failures": [c for c in warmup if not c["passed"]], "failed_runs": failed_runs,
        "runs": repeats, "scores": scores, "samples": len(times),
        "p50_ms": percentile(times, 50), "p95_ms": percentile(times, 95), "cases": final,
    }


def transcript(case):
    lines = [f"{case['id']} | {case['title']}"]
    for step in case["steps"]:
        if step["event"]:
            lines.append("[" + step["event"] + "]")
        lines.append(f"{step['session']} > {step['user']}")
        lines.append(f"Desk > {step['reply']}")
    lines.append("Stored cases: " + json.dumps(case["actual_rows"]))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[c["id"] for c in CASES])
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--transcripts", type=Path)
    args = parser.parse_args()
    if not 1 <= args.runs <= 100:
        parser.error("--runs must be 1 to 100")
    cases = [c for c in CASES if args.case in (None, c["id"])]
    report = evaluate(cases, args.runs)
    chats = "\n\n".join(transcript(c) for c in report["cases"]) + "\n"
    if args.case:
        print(chats)
    for case in report["cases"]:
        print(f"{case['id']:>2}  {'PASS' if case['passed'] else 'FAIL'}  {case['title']}")
        if not case["passed"]:
            print(json.dumps(case, indent=2))
    print("Passed cases per measured run:", report["scores"])
    print(f"Service time over {report['samples']} turns: p50 {report['p50_ms']} ms, p95 {report['p95_ms']} ms")
    for path, content in ((args.output, json.dumps(report, indent=2) + "\n"), (args.transcripts, chats)):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    return 0 if report["warmup_passed"] and all(value == len(cases) for value in report["scores"]) else 1


if __name__ == "__main__":
    sys.exit(main())
