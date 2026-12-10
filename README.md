# RefillDesk - Group 8

Prescription refill request assistant for Conversational AI, Phase I.

The four member branches are integrated into this project. Module responsibilities and demonstration guidance are documented in `docs/Team_Demo_Plan.md`.

## Phase I snapshot

The assignment requires the Git tag **`assignment-1`**. It identifies the preserved Phase I source snapshot. Continue Phase II on `main`; keep this tag unchanged.

- [Browse the tagged source](https://github.com/abulsayyad123/group8-conversation-ai-assignment/tree/assignment-1)
- [Phase I release](https://github.com/abulsayyad123/group8-conversation-ai-assignment/releases/tag/assignment-1)

To inspect the snapshot from an existing clone:

```bash
git fetch origin --tags
git switch --detach assignment-1
python3 -m tools.verify
```

Return to development with `git switch main`. The tag identifies the code and documents; video completion and faculty access must still be checked separately.

## Run it first

Use **Python 3.10 or newer**, with the standard `sqlite3` module. Python 3.12 is the recommended version for reproducing the supplied run. The application and tests have **no third-party dependencies**, no API key and no GPU requirement.

Clone this repository or extract its ZIP, open a terminal in the project folder, then run:

```bash
python3 app.py
```

Open **http://127.0.0.1:8000** in your browser. Leave the terminal running. Press Ctrl+C in that terminal when finished. On Windows, use `py -3` instead of `python3` if needed.

If port 8000 is occupied:

```bash
python3 app.py web --port 8010
```

For a terminal conversation instead of a browser:

```bash
python3 app.py chat
```

### Your first check

Send these messages **one at a time**:

```text
I need a refill
RX-1001
Central
Actually, use Riverside instead
confirm
status
```

Expected: the assistant asks for the missing ID and pickup, remembers RX-1001 while changing the pickup, and returns a simulated refill reference for Riverside. On a fresh database the reference is RF-0001. Status and another confirmation return the same reference; they do not create another request.

Then send:

```text
new request
RX-1002
Central
confirm
```

Expected: a **review case** because that synthetic record has no refills left. In this sequence its reference is RV-0002. IDs count all cases, so your number may differ.

The default database is `var/refilldesk.sqlite`. To rehearse from fresh data without deleting earlier work:

```bash
python3 app.py web --db var/rehearsal-02.sqlite --port 8010
```

Browser cookies identify a conversation. Terminal conversations use `--session`, for example:

```bash
python3 app.py chat --db var/rehearsal-03.sqlite --session member2
```

Reuse the same database path and session to resume. CLI and browser sessions are separate; their cases share the same database if you select the same path. `new request` clears the draft, not the existing case register. Only one open case per mock prescription is allowed in this phase.

## Run the checks

```bash
python3 -m tools.verify
```

This runs the unit/integration suite, then six task scenarios and six edge scenarios five times after one warm-up. It exits with an error if a check fails. It saves logs, JSON results, exact conversation transcripts and a source fingerprint in `var/verification/`.

Individual commands:

```bash
python3 -m unittest discover -v
python3 -m tools.evaluate --runs 5
python3 -m tools.evaluate --case S4 --runs 1
python3 app.py queue
```

`evidence/local/` contains an actual run performed while preparing this package. It is **not BITS Prayogshala evidence**. Scenario pass rate describes the authored workload, not general natural-language accuracy.

## Mock directory

| ID | Refills | Manual review | Ready pickup desks | Expected behavior |
| --- | ---: | --- | --- | --- |
| RX-1001 | 2 | No | Central, Riverside | Preview a simulated refill |
| RX-1002 | 0 | No | Central, Riverside | Preview review for zero balance |
| RX-1003 | 1 | Yes | Central, Riverside | Preview manual review |
| RX-1004 | 1 | No | Riverside | Offer Riverside if Central is chosen |
| RX-1005 | 1 | No | None | Preview review for unavailable pickup |

All records and locations are invented. The system does not dispense medicine, approve prescriptions, send notifications or contact a pharmacy. Recording a request does not decrement the fixture's refill balance.

## Supported conversation behavior

- Collect ID and pickup in any order, together or across turns.
- Accept `RX-1001`, `rx1001`, `rx 1001`, and `1001` when asked for an ID.
- Change details before confirming, for example `Actually, use Riverside instead` or `change to RX-1002 instead`.
- Ask for a replacement after malformed/unknown IDs and ambiguous/unknown pickup names.
- Offer an available pickup alternative. `keep this pickup` preserves the unavailable preference for review.
- Require a separate `confirm`, `yes please` or `submit` turn before creating a case.
- Recheck the mock record when confirming; if the outcome or review reason changed, show a new preview.
- Recover draft state after restart; prevent duplicate cases and isolate session histories.
- Use `help`, `locations`, `status`, `new request`, `discard draft`, and `/quit` in terminal mode.

This is an English **rule-based task dialogue system**, not an LLM chatbot. It has explicit intents, entity extraction, dialogue state, policy decisions and response templates. Unknown wording is clarified. Clinical keyword handling is a limited scope guard, not a medical classifier. Complex negation and open-ended questions are not supported.

## BITS Prayogshala

The assignment requires development/testing there and real screenshots. Upload the whole extracted folder. Open its terminal, change into the project folder and run:

```bash
python3 --version
python3 app.py chat --db var/lab-demo.sqlite --session lab-demo
python3 -m tools.verify --output evidence/prayogshala --label BITS-Prayogshala
```

The label is a user-supplied note, not proof of platform execution. Capture the actual lab interface with the command, output and tested revision visible. Take screenshots of startup, refill/correction, review and verification. The included local HTTP logs are not lab screenshots.

If only Jupyter is available, open `Prayogshala.ipynb` and run its cells in order. It uses the existing notebook kernel and works without browser port forwarding. The localhost URL refers to the machine running Python; it does not automatically open a remote lab server from your laptop.

## Project map

| Path | Purpose |
| --- | --- |
| `app.py` | Simple launcher; browser by default |
| `refilldesk/language.py` | Normalization, intent and entity extraction |
| `refilldesk/domain.py` | Data structures and mock availability rules |
| `refilldesk/dialogue.py` | Multi-turn state, correction and confirmation |
| `refilldesk/store.py` | SQLite schema, transactions and persistence |
| `refilldesk/service.py` | Callable API, action history and review queue |
| `refilldesk/web.py`, `page.html`, `style.css` | Local browser interface |
| `refilldesk/__main__.py` | CLI, web and queue commands |
| `refilldesk/fixtures.json` | Five synthetic prescriptions |
| `tests/` | Functional, negative, concurrency, rollback and interface tests |
| `tools/` | Evaluation, verification and source identity |
| `docs/` | Current report text, historical PDF/Word drafts, run/demo/contribution guidance |
| `evidence/local/` | Actual local results and transcripts |

Callable API:

```python
from refilldesk.service import RefillDesk

desk = RefillDesk("var/example.sqlite")
print(desk.turn("example", "RX-1002 at Central")["reply"])
print(desk.turn("example", "confirm")["reply"])
print(desk.review_queue())
```

## Submission status

The `assignment-1` release preserves the Phase I snapshot and links to the updated report text. The report records the four team identities, contribution links, local verification and the supplied Prayogshala screenshots. The Microsoft Stream link, actual member timestamps and faculty playback access remain to be completed. Preserve the original lab logs and the tested lab revision.

Use `docs/Submission_Checklist.md` to track the remaining evidence. Do not force-update the published tag. If later submission documents are revised, identify their revision explicitly and keep the source snapshot available. Continue Phase II in this repository.

## AI-assistance acknowledgment

ChatGPT assisted with project planning, implementation, debugging, test development, documentation and report drafting. The team remains responsible for checking the outputs, understanding and reproducing the submitted code, and accurately reporting each member's contribution.

## Limitations

The HTTP server is for local demonstrations. There is no real identity verification, authorization, TLS deployment, prescription system integration, fulfilment/case closure or broad natural-language understanding. A session alias is not a patient identity. Do not expose it publicly or enter real patient information. SQLite serializes writes; the timings are for sequential local service calls and do not establish production scalability.

No environment variables are required, so an `.env.example` is unnecessary. `requirements.txt` intentionally contains no external packages.

## Current report editions

The [current technical report](docs/Group8_Technical_Report.md) records the team, verified behavior, lab results, AI-assistance acknowledgment and `assignment-1` snapshot. Updated PDF and Word editions with all seven figures are supplied separately. The older PDF and Word files in `docs/` predate those updates and are retained as historical drafts.
