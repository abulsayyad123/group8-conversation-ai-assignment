# RefillDesk — Phase I technical report

Technical report  
Group 8  
S1-26_AIMLCZG521, Conversational AI  
Assignment 1: Phase I core implementation  
10 December 2026

## Team identification

| No. | Name | Registration number | Declared contribution (out of 100%) |
| --- | --- | --- | --- |
| 1 | Sayyad Mohd Abulasar | 2025AA05147 | 100% |
| 2 | Aditya Anand | 2025AA05362 | 100% |
| 3 | Rajesh Sushil Kumar Dubey | 2025AA05373 | 100% |
| 4 | Girish Chandra Tiwari | 2025AA05948 | 100% |

Contribution is rated individually out of 100%, as declared by the team; the ratings are not shares of the total project.

## Project links and tested revision

[GitHub repository](https://github.com/abulsayyad123/group8-conversation-ai-assignment)

[Verified main revision f807b65](https://github.com/abulsayyad123/group8-conversation-ai-assignment/commit/f807b659418b1e4229033225ca935d02e60caca3)

Microsoft Stream recording: Pending  
Phase I tag: assignment-1

[Browse the assignment-1 snapshot](https://github.com/abulsayyad123/group8-conversation-ai-assignment/tree/assignment-1)

## Report status

This is the current text edition. The updated PDF and Word editions were delivered separately and include all seven figures. The older PDF and Word files retained in this repository predate the team and lab-evidence updates; use this text edition for current submission status. The repository also retains the [Prayogshala notebook](../Prayogshala.ipynb).

The report includes local verification and Prayogshala notebook screenshots showing startup and successful testing. The lab run archive, scope approval where required, Stream link and member timestamps remain pending. Each result and screenshot is identified by its execution environment.

# 1. Abstract and project scope

RefillDesk is a small, task-oriented conversational application for collecting a mock prescription refill request. It asks for a prescription identifier and pickup preference, checks a synthetic directory, remembers details across turns, and lets the user correct them before confirming. A confirmed request produces either a simulated refill receipt or a review case with a reason. The application does not dispense medicine or make clinical decisions.

The implementation uses Python rules, explicit dialogue state and SQLite persistence. It runs through a local browser, a terminal or a callable service, with no model downloads, external API keys or GPU. This design makes each decision inspectable and supports a reproducible Phase I baseline. It trades broad language coverage for predictable behavior in a small, clearly defined task.

The local baseline passed 32 automated tests and all 12 scenarios in each of five measured runs; median and 95th-percentile service latency were 0.198 ms and 0.406 ms. A separate Prayogshala notebook capture also shows 32 tests passing and five complete scenario runs, with median latency of 0.883 ms and a 95th percentile of 1.055 ms. Section 9 distinguishes the two runs and their evidence. \[2, 3, 5\]

## Problem and intended users

A refill request needs enough administrative information to be routed correctly. A user may provide only an ID, omit a pickup location, choose an unavailable location, or change a detail midway through the conversation. RefillDesk guides a requester through these steps and gives a simulated reviewer a queue of cases that need attention.

## Assigned Group 8 scope

The assignment assigns Group 8 a prescription refill request assistant that checks a mock ID, refill availability and pickup preference, then simulates a request or flags it for review. RefillDesk implements this scope. Separate faculty approval of this specific design remains to be recorded. \[1, Appendix A\]

## Boundaries and benefits

All five records and both pickup desks are fictional. The system records an administrative request only. It does not verify a patient, contact a pharmacy, give dosing advice, change a refill balance, approve a prescription, or fulfil a request. The expected benefit is a complete, understandable request with fewer missing details; no user study has measured that benefit yet.

# 2. Requirements and measurable objectives

| **Requirement**                   | **Implementation and success criterion**                                                                                            |
|-----------------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| Collect and retain details        | Accept ID and pickup together or across turns, in either order. S1 and service tests verify retained fields.                        |
| Handle corrections                | Changing pickup preserves the valid ID; invalid replacements clear the affected field. S2, E1 and E2 verify this.                   |
| Check availability                | Apply manual-review, balance and pickup rules consistently. S3–S6, E3 and four policy tests cover these branches.                   |
| Require confirmation              | Create no case during preview. A separate confirmation produces one stored request or review case.                                  |
| Recover and protect outcomes      | Reopening the same database/session preserves the receipt. Repeated or competing confirmations create at most one case per mock ID. |
| Handle unsupported input          | Reject malformed form requests and invalid service input; clarify ambiguous fields and preserve context for out-of-scope questions. |
| Provide reproducible evidence     | Target all 12 authored scenarios passing in five runs and all 32 tests passing. Record code, workload, environment and logs.        |
| Keep local interaction responsive | Engineering target: p95 service time below 100 ms on the declared sequential workload; exclude browser/network time.                |

## Synthetic directory

| **Mock ID** | **Refills** | **Manual flag** | **Ready desks**    |
|-------------|-------------|-----------------|--------------------|
| RX-1001     | 2           | No              | Central, Riverside |
| RX-1002     | 0           | No              | Central, Riverside |
| RX-1003     | 1           | Yes             | Central, Riverside |
| RX-1004     | 1           | No              | Riverside          |
| RX-1005     | 1           | No              | None               |

Source: refilldesk/fixtures.json at the tested revision. The database is seeded once; changing the fixture file does not reseed an existing database. Fresh rehearsal databases keep scenarios independent. \[2\]

# 3. Conversational use cases

Each use case has an observable outcome. A successful review route is a correct system outcome even though a refill cannot be simulated for that record.

| Case and example input | Expected behavior and output | Success criterion |
| --- | --- | --- |
| S1. Missing information “I need a refill” → “rx 1001” → “Central” → “confirm” | Ask for missing fields, preview the request, then return a refill reference. | One RX-1001 refill case at Central; no case before confirmation. |
| S2. Correct pickup “Refill RX-1001 at Central” → “Actually, use Riverside instead” → “yes please” | Keep the ID and replace Central with Riverside in the preview. | One RX-1001 refill case at Riverside. |
| S3. Available alternative “Refill RX-1004 at Central” → “Riverside” → “submit” | Explain Central is unavailable and offer Riverside. | One RX-1004 refill case at Riverside. |
| S4. No refills left “RX-1002” → “Central” → “confirm” | Explain the zero balance and preview a review case. | One review case with reason no_refills. |
| S5. Resume a flagged case “RX-1003 at Riverside” → “confirm” → restart → “my case” | Give manual-review precedence; recover the saved receipt after restart. | Same review reference returned; repeated confirmation adds no case. |
| S6. Keep unavailable pickup “RX-1004 at Central” → “Keep this pickup” → “confirm” | Retain the user’s preference and explain that review is needed. | One Central review case with reason pickup_unavailable. |

All six scenarios are stored in tests/scenarios.json. The evaluator checks response codes, specified state/text assertions and the final persisted rows. Exact measured transcripts are included in Section 11. \[2, 3\]

# 4. System context and deployment

RefillDesk runs locally around a synthetic catalog and case register. It supports the requester’s conversation and a separate readout of cases for a simulated reviewer. All data remains in the selected SQLite file; no pharmacy, notification or clinical service is called. \[2\]

![Figure 1: context](figures/context.png)

Figure 1. High-level system context. The requester exchanges messages with RefillDesk; the application reads and persists synthetic data and exposes flagged cases through the CLI review queue.

## Runtime surfaces

| **Surface** | **Interaction with the shared application**                                                                                                                                 |
|-------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Browser     | A local HTTP server receives form submissions, selects a cookie-based conversation and renders the reply and current request.                                               |
| Terminal    | The chat command reads messages and calls the same service with an explicit session alias. The queue command lists stored review cases.                                     |
| Notebook    | Prayogshala.ipynb imports the project service and runs demonstrations or verification within the available kernel. It does not require a browser port to reach the service. |

The browser server binds to 127.0.0.1. This keeps the demonstration on the machine running Python. In a remote lab, that address refers to the lab machine; terminal and notebook execution avoid the need for browser port forwarding.

This deployment keeps setup small and exposes the full request path for demonstration. Public hosting would require a different server configuration, authentication, authorization and operational controls. Those extensions are outside this Phase I implementation.

# 4. Component architecture and data flow

The interface delegates each message to one shared service. Language handling and dialogue decisions remain separate from storage, so browser, terminal and notebook users exercise the same behavior. \[2\]

![Figure 2: architecture](figures/architecture.png)

Figure 2. Component architecture. The service encloses state loading, parsing, dialogue handling and persistence in one transaction. Arrows describe logical data flow, not separate network services.

## Processing a turn

The service loads the current Draft and tells the parser which field is expected. The resulting Message contains an intent, candidate ID and pickup, and any validation flags. dialogue.advance applies that message to the draft and uses the domain rules and store operations to choose the next reply.

Pipeline: input validation → load draft → parse intent and fields → update or confirm dialogue → assess mock policy → save draft, case and history → return reply and state. The web layer then renders the result; it does not decide availability.

# 5. Dialogue workflow and state

![Figure 3: workflow](figures/workflow.png)

Figure 3. Request workflow. A preview creates no case. Confirmation rechecks the catalog; a changed outcome or review reason requires a fresh preview and another confirmation.

The persisted Draft contains phase, rx, pickup, reason, reference and keep_pickup. Collection and correction can span several turns. A bare four-digit number is interpreted as an ID only when the dialogue is asking for one.

Phases are collecting, choose_pickup, refill_preview, review_preview, submitted, in_review and duplicate. Completed cases cannot be edited through a later draft command. new request clears the draft but retains the case register; status returns the current draft or saved receipt. \[2\]

# 6. Design decisions and module interfaces

| **Choice**                 | **Reason and trade-off**                                                                                                                                         |
|----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Deterministic Python rules | The five-record task has explicit fields and administrative outcomes. Rules are inspectable and cheap to run, but unfamiliar language may require clarification. |
| No LLM or retrieval model  | No generated medical answer or document search is required. Model name, quantization and inference framework are not applicable to this implementation.          |
| SQLite persistence         | A local file stores catalog, drafts and cases without a separate database server. Write transactions serialize updates; this is not a distributed design.        |
| Shared service API         | Browser, CLI and notebook call the same logic. This reduces inconsistent behavior and makes integration tests meaningful.                                        |
| Local browser deployment   | A loopback HTTP server and plain HTML/CSS keep startup simple. Authentication, public hosting and production security are outside Phase I.                       |
| Template responses         | Messages state missing fields, review reasons and next actions consistently. The supported vocabulary is deliberately limited.                                   |

## Module contracts

| **Module / entry point**                      | **Input and output**                                                                                 |
|-----------------------------------------------|------------------------------------------------------------------------------------------------------|
| language.parse(raw, expected)                 | Text plus the expected field → Message with intent, candidate fields and validation flags.           |
| domain.assess(record, pickup, keep_pickup=…)  | Synthetic Prescription and pickup choice → Assessment with refill, review or choose path and reason. |
| dialogue.advance(db, session, draft, message) | Current state and parsed input → updated Draft and Reply; confirmation may create a case.            |
| RefillDesk.turn(session, text)                | Validated user message → dictionary containing code, reply and state, committed together.            |
| RefillDesk.view / review_queue                | Session state/history or the list of review references, IDs, pickup choices and reasons.             |

# 7. Persistence, validation and recovery

## One transaction per turn

RefillDesk.turn validates the message before opening a write transaction. store.Store.transaction uses BEGIN IMMEDIATE for writes, commits a successful turn and rolls back exceptions. Draft changes, case creation and normalized history therefore succeed or fail together. Foreign keys and a unique cases.rx constraint support referential integrity and duplicate prevention. \[2\]

| **Stored data**                               | **Purpose**                                                                                                      |
|-----------------------------------------------|------------------------------------------------------------------------------------------------------------------|
| prescriptions, ready_pickups, catalog_version | Synthetic availability and one-time fixture initialization.                                                      |
| sessions                                      | One JSON Draft per session identifier, enabling restart and resumption.                                          |
| turns                                         | Normalized action labels and assistant replies, scoped by session. Raw user messages are not stored in this log. |
| cases                                         | Confirmed refill/review outcomes. The numeric primary key supplies the RF/RV reference; the mock ID is unique.   |

## Corrections and confirmation

The parser normalizes case, whitespace and selected Unicode forms. It checks the complete ID candidate instead of accepting a valid prefix of malformed input. Ambiguous or invalid replacement fields are cleared so a later confirmation cannot silently reuse the previous value. Input must be a nonblank string of at most 300 characters.

Confirmation repeats the lookup and policy assessment inside the transaction. A newly flagged record, changed review reason or unavailable pickup produces a new decision before any case is opened. Repeated confirmation returns the existing receipt; another session receives a duplicate notice without the first session’s receipt.

## Callable service example

from refilldesk.service import RefillDesk  
  
desk = RefillDesk("var/example.sqlite")  
print(desk.turn("demo", "RX-1002 at Central")\["reply"\])  
print(desk.turn("demo", "confirm")\["reply"\])  
print(desk.review_queue())

On a fresh database this produces a review preview, RV-0001 after confirmation, and one queue entry. The catalog balance remains unchanged.

# 8. Interface and execution

*Figure 4 is reproduced in the separately delivered updated PDF and Word report.*

Figure 4. Local application screenshot, 4 December 2026. RX-1001 remains selected while pickup changes from Central to Riverside. Confirmation and status show the same RF-0001 receipt. This capture predates the merged revision and records local execution, not Prayogshala execution. \[4\]

The conversation panel shows normalized actions and replies, with recent entries first. The Current request panel exposes the saved ID, pickup and reference. Suggested buttons submit the same messages handled by the text input.

The HTTP interface validates form shape and content type, escapes rendered values and redirects successful POST requests to GET. A random session cookie separates conversations; it is a conversation key, not authenticated identity. Refreshing the page reads the stored outcome instead of submitting again.

## Startup and verification

python3 app.py  
python3 -m tools.verify

Open http://127.0.0.1:8000 after startup. On Windows, use py -3 in place of python3. Python 3.10+ with sqlite3 is required; the project has no third-party application or test dependencies. Note: No .env file is required; RefillDesk runs locally without environment variables, external API keys or third-party services.

For a new rehearsal database, run python3 app.py web --db var/demo-02.sqlite --port 8010. Terminal mode uses python3 app.py chat; the queue command lists simulated review cases. A GPU is not required.

# 8. Local browser: collecting details

The local browser capture shows the conversation after RX-1001 has been selected and before a pickup desk has been chosen. The interface asks for the missing field and leaves the request reference empty. \[5\]

*Figure 5 is reproduced in the separately delivered updated PDF and Word report.*

Figure 5. Local browser capture dated 10 December 2026. The selected mock ID is retained while the application waits for a pickup choice. This image records the local web interface, not lab web hosting. \[5\]

| **Observation**   | **Visible result**                |
|-------------------|-----------------------------------|
| Mock prescription | RX-1001; two refills recorded     |
| Dialogue phase    | Collecting details                |
| Missing field     | Pickup desk: Central or Riverside |
| Request reference | No reference shown at this stage  |

The screen is consistent with the collection step: an ID alone does not create a refill case. A pickup choice and a later confirmation are still needed. The completed correction and receipt are illustrated separately in Figure 4.

# 8. Prayogshala notebook: startup

The lab notebook opens from the complete project directory and displays the team table before the environment check. The first code cell completes successfully. \[5\]

*Figure 6 is reproduced in the separately delivered updated PDF and Word report.*

Figure 6. Prayogshala notebook startup capture dated 10 December 2026. The team names and registration numbers are visible, followed by the Python, SQLite and project-path output. \[5\]

| **Observation**  | **Visible result**                                       |
|------------------|----------------------------------------------------------|
| Python version   | 3.12.3                                                   |
| SQLite version   | 3.45.1                                                   |
| Project location | /workspace/group8-conversation-ai-assignment             |
| Startup result   | Cell \[1\] completed and printed the environment details |

The project folders are present beside the notebook, including refilldesk, tests and tools. This resolves the earlier missing-project-folder error. The screenshot confirms the visible startup result; the full notebook and run archive should be retained with the submission.

# 9. Evaluation method and local results

The verification command runs unittest discovery and the acceptance evaluator. Each acceptance scenario starts in a fresh file-backed database. One warm-up workload is checked but excluded from timings. Five measured runs then execute the same 12 scenarios sequentially, one service call at a time. \[2, 3\]

Timing uses perf_counter_ns around RefillDesk.turn. It includes validation, parsing, SQLite access, dialogue and transaction work. It excludes fixture setup, assertion overhead, HTTP/network delay and browser rendering. Percentiles use the nearest-rank method. Correctness failures in the warm-up or any measured run cause a nonzero exit.

| **Measure**                      | **Observed value**                             |
|----------------------------------|------------------------------------------------|
| Tested Git commit                | f807b659418b1e4229033225ca935d02e60caca3       |
| Tested worktree                  | Clean                                          |
| Unit and integration suite       | 32 passed in 0.473 seconds; no failures/errors |
| Acceptance workload              | 6 task scenarios and 6 edge scenarios          |
| Measured pass counts             | 12, 12, 12, 12, 12                             |
| Scenario completion              | 60 of 60 measured executions passed (100%)     |
| Measured service turns           | 210                                            |
| Median service latency           | 0.198 ms                                       |
| 95th-percentile service latency  | 0.406 ms                                       |
| Local p95 objective below 100 ms | Met on this workload                           |
| Python / SQLite                  | 3.12.16 / 3.53.1                               |
| Operating system / architecture  | Linux / x86_64                                 |
| Verification time                | 10 December 2026, 11:35:45 IST                 |
| Execution label                  | local-report-review (user-supplied label)      |

These local results cover the declared tests and scenarios. They do not measure general language accuracy, clinical correctness or many-user capacity. The local run logs are in Group8_Report_Evidence.zip; the following page records the separate Prayogshala results visible in the lab capture.

# 9. Prayogshala verification results

*Figure 7 is reproduced in the separately delivered updated PDF and Word report.*

Figure 7. Prayogshala verification capture dated 10 December 2026. The output shows the test summary, all twelve scenario outcomes, five measured pass counts and the saved-evidence directory. \[5\]

| **Observation**                 | **Visible result**                             |
|---------------------------------|------------------------------------------------|
| Unit and integration suite      | 32 tests passed in 0.684 seconds               |
| Scenario results                | S1–S6 and E1–E6: all PASS                      |
| Measured pass counts            | \[12, 12, 12, 12, 12\]                         |
| Measured service turns          | 210                                            |
| Median service latency          | 0.883 ms                                       |
| 95th-percentile service latency | 1.055 ms                                       |
| Evidence directory              | evidence/prayogshala within the project folder |
| Tested revision                 | Not visible in this screenshot                 |

The captured workload meets the project’s p95 service-time objective of less than 100 ms. These are lab measurements and are distinct from the local Linux results on the preceding page. Neither run measures browser rendering, network time or performance on arbitrary user language. \[3, 5\]

The original lab JSON and text logs have not been added to the report archive. The values above are transcribed from the visible capture; no missing lab metadata has been inferred.

# 10. Expected and actual test outcomes

| Scenario | Expected final outcome | Actual final outcome |
| --- | --- | --- |
| S1 Gather the missing ID and pickup desk | RX-1001, Central, refill (available) | RX-1001, Central, refill (available) PASS |
| S2 Correct the pickup preference | RX-1001, Riverside, refill (available) | RX-1001, Riverside, refill (available) PASS |
| S3 Choose an available alternative | RX-1004, Riverside, refill (available) | RX-1004, Riverside, refill (available) PASS |
| S4 Flag a record with no refills left | RX-1002, Central, review (no_refills) | RX-1002, Central, review (no_refills) PASS |
| S5 Resume a flagged case and recover its receipt | RX-1003, Riverside, review (manual_check) | RX-1003, Riverside, review (manual_check) PASS |
| S6 Keep the unavailable pickup desk for review | RX-1004, Central, review (pickup_unavailable) | RX-1004, Central, review (pickup_unavailable) PASS |
| E1 Reject a malformed replacement ID | No stored case | No stored case PASS |
| E2 Repair an unknown ID and an ambiguous location | No stored case | No stored case PASS |
| E3 Handle a record with no ready pickup desks | RX-1005, Riverside, review (no_pickup_ready) | RX-1005, Riverside, review (no_pickup_ready) PASS |
| E4 Two sessions confirm the same prescription | RX-1001, Central, refill (available) | RX-1001, Central, refill (available) PASS |
| E5 Recheck a record changed after preview | RX-1001, Central, review (manual_check) | RX-1001, Central, review (manual_check) PASS |
| E6 Handle an out-of-scope question and discard a draft | No stored case | No stored case PASS |

Table 1. Final rows from the last measured local run; all five local runs passed. E1 and E2 intentionally end at a repaired preview without confirmation. E6 discards the draft. A correct rejection or review outcome counts as a passed scenario. \[3\]

The suite has 8 language, 4 policy, 15 service, 4 interface and 1 acceptance test. The last replays 12 scenarios. Dedicated tests check concurrency and rollback; E4 is a sequential two-session scenario.

# 11. Conversation transcripts: collection and correction

Recorded replies from the final measured local acceptance run. Each scenario has a fresh database, so reference numbering restarts. Wording below is preserved from the output. \[3\]

## S1. Gather the missing ID and pickup desk

**User:** I need a refill

**Assistant:** What is the mock prescription ID? Try RX-1001.

**User:** rx 1001

**Assistant:** RX-1001 has 2 refills recorded. Which pickup desk do you prefer, Central or Riverside?

**User:** Central

**Assistant:** Refill pending confirmation for RX-1001 at Central. Reply confirm to log the simulated request.

**User:** confirm

**Assistant:** Simulated refill request RF-0001 for RX-1001, pickup at Central. Keep this reference for status.

Result: PASS. Final stored rows match the expected outcome.

## S2. Correct the pickup preference

**User:** Refill RX-1001 at Central

**Assistant:** Refill pending confirmation for RX-1001 at Central. Reply confirm to log the simulated request.

**User:** Actually, use Riverside instead

**Assistant:** Refill pending confirmation for RX-1001 at Riverside. Reply confirm to log the simulated request.

**User:** yes please

**Assistant:** Simulated refill request RF-0001 for RX-1001, pickup at Riverside. Keep this reference for status.

Result: PASS. Final stored rows match the expected outcome.

# 11. Conversation transcripts: availability and review

Recorded replies from the final measured local acceptance run. Each scenario has a fresh database, so reference numbering restarts. Wording below is preserved from the output. \[3\]

## S3. Choose an available alternative

**User:** Refill RX-1004 at Central

**Assistant:** Central is unavailable for RX-1004. Choose Riverside, or say keep this pickup to flag the original preference for review.

**User:** Riverside

**Assistant:** Refill pending confirmation for RX-1004 at Riverside. Reply confirm to log the simulated request.

**User:** submit

**Assistant:** Simulated refill request RF-0001 for RX-1004, pickup at Riverside. Keep this reference for status.

Result: PASS. Final stored rows match the expected outcome.

## S4. Flag a record with no refills left

**User:** RX-1002

**Assistant:** RX-1002 needs review because there are no refills left in the mock record. Which pickup desk do you prefer, Central or Riverside?

**User:** Central

**Assistant:** Review pending confirmation for RX-1002 at Central because there are no refills left in the mock record. Reply confirm to open a mock review case.

**User:** confirm

**Assistant:** Mock review case RV-0001 for RX-1002, pickup at Central. Reason: there are no refills left in the mock record.

Result: PASS. Final stored rows match the expected outcome.

# 11. Conversation transcripts: recovery and preference

Recorded replies from the final measured local acceptance run. Each scenario has a fresh database, so reference numbering restarts. Wording below is preserved from the output. \[3\]

## S5. Resume a flagged case and recover its receipt

**User:** RX-1003 at Riverside

**Assistant:** Review pending confirmation for RX-1003 at Riverside because the mock record is marked for a manual check. Reply confirm to open a mock review case.

**User:** confirm

**Assistant:** Mock review case RV-0001 for RX-1003, pickup at Riverside. Reason: the mock record is marked for a manual check.

Test event: Reopened the service on the same database and session.

**User:** my case

**Assistant:** Mock review case RV-0001 for RX-1003, pickup at Riverside. Reason: the mock record is marked for a manual check.

**User:** confirm

**Assistant:** Mock review case RV-0001 for RX-1003, pickup at Riverside. Reason: the mock record is marked for a manual check.

Result: PASS. Final stored rows match the expected outcome.

## S6. Keep the unavailable pickup desk for review

**User:** RX-1004 at Central

**Assistant:** Central is unavailable for RX-1004. Choose Riverside, or say keep this pickup to flag the original preference for review.

**User:** Keep this pickup

**Assistant:** Review pending confirmation for RX-1004 at Central because the preferred pickup desk is unavailable in this simulation. Reply confirm to open a mock review case.

**User:** confirm

**Assistant:** Mock review case RV-0001 for RX-1004, pickup at Central. Reason: the preferred pickup desk is unavailable in this simulation.

Result: PASS. Final stored rows match the expected outcome.

# 12. Negative inputs and reliability evidence

## Malformed replacement clears the old ID

E1 starts with RX-1001 at Riverside. The user then enters “Actually RX-10012”. The system replies “Enter one ID in the form RX-1001.” A following confirm returns not_ready and asks for the ID again. Entering RX-1004 recovers a Riverside preview; no case is created without a new confirmation. \[3\]

## Catalog change invalidates the earlier preview

E5 begins with an RX-1001 refill preview. The test then sets the record’s manual-review flag. The first confirm returns a review_preview and explains the changed record. Only a second confirm opens a review case with reason manual_check. This prevents consent to one outcome being reused for another. \[3\]

## Interface and storage checks

| **Check**                          | **Observed result**                                                                  |
|------------------------------------|--------------------------------------------------------------------------------------|
| Malformed HTML forms               | Missing, blank, duplicate or excessive fields return HTTP 400; no case created.      |
| Unsupported content / route        | JSON to the form endpoint returns HTTP 415; an unknown URL returns HTTP 404.         |
| Valid form and refresh             | POST returns HTTP 303; subsequent GETs preserve one receipt and one case.            |
| Session separation                 | A second browser cookie does not receive the first conversation’s receipt.           |
| Concurrent confirmations           | Two competing service calls leave one case for the mock prescription.                |
| Rollback after an injected failure | Case creation and draft/history changes roll back together.                          |
| Restart and review queue           | The real CLI subprocess recovers the saved review receipt and lists it in the queue. |

## Recorded verifier summary

Ran 32 tests in 0.473s  
OK  
Passed cases per measured run: \[12, 12, 12, 12, 12\]  
Service time over 210 turns: p50 0.198 ms, p95 0.406 ms

Log excerpt, not a terminal screenshot. Full assertions and rows are in the accompanying evidence. No declared test failed; undiscovered defects may remain.

# 13. Individual contributions and repository evidence

All three teammate branches are merged into main using merge commits, preserving the recorded member commits. The table maps the assigned modules to the actual repository history. Git history supports contribution tracking; personal understanding and execution must also be demonstrated in the recording. \[2\]

| Member and registration | Files, functions and visible impact | Repository evidence |
| --- | --- | --- |
| 1. Sayyad Mohd Abulasar 2025AA05147 | domain.py, language.py, fixtures.json; language and policy tests. parse() and assess() recognize details and choose the administrative route. Repository setup and integration. | Initial skeleton fa953a3; module commits c625e04, f3270bc, 7f1d00e, 1b8849e, 1021b16; PR merges 1–3. |
| 2. Aditya Anand 2025AA05362 | dialogue.py; scenarios.json and test_scenarios.py. advance(), update_fields(), plan() and confirm() preserve context, apply corrections and produce previews/receipts. | member2-dialogue 246c3dc Pull request 1 |
| 3. Rajesh Sushil Kumar Dubey 2025AA05373 | store.py, service.py, test_service.py. Store.transaction(), RefillDesk.turn() and review_queue() persist state, prevent duplicates and recover cases. | member3-backend b2da0fb Pull request 2 |
| 4. Girish Chandra Tiwari 2025AA05948 GitHub: GiriBabaJi | app.py, __main__.py, web.py, page.html, style.css; interface tests; evaluation/verification tools, notebook and project documentation. | member4-interface-evaluation 4dfeaf5 Pull request 3 |

## Contribution links

[Member 1 module changes](https://github.com/abulsayyad123/group8-conversation-ai-assignment/compare/fa953a36f697c09e28e375eb12a6974e59ebd478...1021b16)

[Member 2 commit 246c3dc](https://github.com/abulsayyad123/group8-conversation-ai-assignment/commit/246c3dc7bc65d4aa3eae36ba5df42a230fe0242d)

[Member 3 commit b2da0fb](https://github.com/abulsayyad123/group8-conversation-ai-assignment/commit/b2da0fb8d5e3ca7bba8b41f8212bea32269ba919)

[Member 4 commit 4dfeaf5](https://github.com/abulsayyad123/group8-conversation-ai-assignment/commit/4dfeaf52580b684a7146f2b44ceeeba161b37d18)

Merged pull requests: [1](https://github.com/abulsayyad123/group8-conversation-ai-assignment/pull/1), [2](https://github.com/abulsayyad123/group8-conversation-ai-assignment/pull/2), [3](https://github.com/abulsayyad123/group8-conversation-ai-assignment/pull/3)

# 14. Member explanation and recording evidence

The table links each member’s module to a technical challenge, its implemented resolution and the planned demonstration. Recording timestamps will be added after the video is complete.

| No. | Technical challenge and implemented resolution | Demonstration and timestamp |
| --- | --- | --- |
| 1 | Malformed IDs such as RX-10012 must not become RX-1001. The parser captures and validates the whole candidate. Policy rules give the manual-review flag precedence over a positive balance. | Show language.py and domain.py; run language/policy tests. Video timestamp: Pending |
| 2 | A correction can invalidate an earlier preview. update_fields() clears invalid details and resets the old preference override; confirm() checks the latest route before writing. | Show dialogue.py; change Central to Riverside and confirm; demonstrate invalid replacement recovery. Timestamp: Pending |
| 3 | Repeated or competing confirmations must not create inconsistent cases. A write transaction and unique mock-ID constraint protect the case register; rollback tests cover partial failure. | Show store.py and service.py; restart a session, read status/queue and run service tests. Timestamp: Pending |
| 4 | The screen must reflect persisted outcomes, and evaluation must detect failed behavior. The interface redirects POST to GET; tests check refresh/session isolation; evaluation compares replies, state and database rows. | Show web.py and tools/evaluate.py; demonstrate RX-1004 review and run verification. Timestamp: Pending |

## Microsoft Stream recording

Recording link: Pending  
Institutional playback and faculty access: Pending  
Actual start/end timestamps for all four members: Pending

The assignment requires one 12–20 minute screen-and-voice recording with all four members identified and given equal meaningful technical time. It must show startup, code ownership, design choices, execution and a challenge/resolution for each member. Planned timing is not evidence of a completed recording. \[1\]

# 15. Limitations and Phase II extension

## Current limitations

Language coverage is limited to English aliases, mock-ID patterns and two pickup desks. The system has no learned classifier, semantic retrieval, confidence score or multilingual support. Complex negation and unfamiliar phrasing can require clarification. The clinical-keyword guard is a limited scope check, not a medical safety classifier.

The local application has no real identity verification, staff authorization, production TLS deployment or external pharmacy integration. Session aliases and cookies identify conversations only. Records are synthetic, runtime storage is local, and the review queue has no real operational workflow. It must not be presented as a clinical service.

Only one case per prescription is allowed in this phase, with no case closure or refill lifecycle. Request creation does not decrement the refill balance. new request cannot remove a stored case. A fresh database is therefore appropriate for an independent demonstration.

SQLite write serialization and a two-caller concurrency test do not establish many-user scalability. No formal accessibility audit, penetration test, user study or broad paraphrase benchmark has been completed. The measured latency excludes web and network time. Lab startup and verification screenshots are included; the raw lab logs and tested source fingerprint remain to be archived.

## Phase II proposal

| **Extension**                               | **Evaluation needed before adoption**                                                                                                                               |
|---------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Broader language coverage                   | Build an authorized synthetic paraphrase dataset; compare a compact classifier with the rule baseline on held-out inputs, corrections and abstention.               |
| Authenticated mock roles and case lifecycle | Add requester/reviewer permissions, close/reopen rules and an auditable history. Test access boundaries and state transitions.                                      |
| Service integration behind an adapter       | Keep confirmation and deterministic administrative checks before any write. Test retries, timeouts, duplicates and changed records against a mock external service. |
| Usability and performance study             | Test task completion with users and broader workloads; report end-to-end response time separately from service time.                                                |

Phase II should continue in the same repository and preserve the Phase I snapshot so that behavior and measurements can be compared. \[1\]

# 16. Reproducibility and remaining evidence

## Reproducing the recorded revision

The recorded results use main commit f807b65 after all three teammate merges. Run from a clean checkout of that revision with Python and sqlite3 available. No environment variables or third-party package installation are required.

git clone https://github.com/abulsayyad123/group8-conversation-ai-assignment.git  
cd group8-conversation-ai-assignment  
git checkout f807b659418b1e4229033225ca935d02e60caca3  
python3 -m tools.verify

The verifier writes unittest.txt, evaluation.txt, results.json, transcripts.txt and verification.json under var/verification by default. The report’s recorded run is provided separately in Group8_Report_Evidence.zip. Documents and runtime databases are excluded from the executable source fingerprint.

## Source identity

SHA-256 over 23 executable source/test/tool files:

fb2f68d574b5d88994699c37c2a3570d  
a6ae8970a0c9a967d19e3d5eca65e570

The two lines above form one continuous 64-character hash. The JSON evidence also records separate fixture and workload hashes, the Git commit and a clean-worktree flag.

## Prayogshala and submission status

Figures 6 and 7 show the Prayogshala notebook startup and verification output. The captures report Python 3.12.3, SQLite 3.45.1, 32 passing tests and five complete scenario runs. The exact lab Git revision is not visible. Preserve the executed notebook and evidence/prayogshala logs to record that revision and the source fingerprint. \[5\]

| **Submission item**         | **Required evidence**                                                                                                                                                    |
|-----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Scope approval              | Record faculty approval if separately required.                                                                                                                          |
| Prayogshala run archive     | Startup and verification screenshots are included. Retain the executed notebook and original evidence/prayogshala files with the tested revision and source fingerprint. |
| Stream and member evidence  | Working institutional link, faculty playback access and actual member timestamps.                                                                                        |
| Phase I repository snapshot | Tag: assignment-1. Preserve this Phase I snapshot while continuing Phase II on main. The Stream link and member timestamps remain pending separately.                    |

# 17. References

\[1\] BITS Pilani, “Assignment 1 – Conversational AI: Build and Evaluate a Task-Oriented Conversational AI System – Phase I,” S1-26_AIMLCZG521. Course assignment brief. Relevant sections: D1–D5, technical report organization, individual contribution and Microsoft Stream video, submission package, and Appendix A, Group 8.

\[2\] Group 8, RefillDesk source repository, verified main commit f807b659418b1e4229033225ca935d02e60caca3, inspected 10 December 2026. The implementation descriptions and diagrams in this report refer to this revision.

[Browse the tested source revision](https://github.com/abulsayyad123/group8-conversation-ai-assignment/tree/f807b659418b1e4229033225ca935d02e60caca3)

\[3\] RefillDesk verification outputs, execution label local-report-review, 10 December 2026 at 06:05:45 UTC. Files: verification.json, results.json, unittest.txt, evaluation.txt and transcripts.txt. These are included in the accompanying Group8_Report_Evidence.zip. The recorded environment is Linux x86_64, Python 3.12.16 and SQLite 3.53.1.

\[4\] Local application screenshot, “Screenshot 2026-12-04 at 9.14.43 PM.webp.” Figure 4 shows the local browser view showing RX-1001, the Riverside correction and RF-0001. No lab execution or exact source revision is inferred from this screenshot.

\[5\] Group 8 execution screenshots, 10 December 2026: “Screenshot 2026-12-10 at 12.43.46 PM.webp” (Prayogshala notebook startup, Figure 6); “Screenshot 2026-12-10 at 12.44.38 PM.webp” (Prayogshala verification, Figure 7); and “Screenshot 2026-12-10 at 12.49.13 PM.webp” (local browser collection step, Figure 5). The report reproduces these captures without changing their displayed results.

## AI-assistance acknowledgment

ChatGPT assisted with project planning, implementation, debugging, test development, documentation and report drafting. The team remains responsible for checking the outputs, understanding and reproducing the submitted code, and accurately reporting each member's contribution.

## Evidence interpretation

The local logs identify a tested source revision; the Prayogshala screenshots show a separate lab execution and its summary results. The browser screenshots illustrate local interface behavior. Screenshot timing and execution labels alone do not establish the lab commit or source fingerprint. Personal code understanding, faculty approval where required and completed video participation need their corresponding evidence.
