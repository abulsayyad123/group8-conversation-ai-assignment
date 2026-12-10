# Four members, four technical sections

This is the proposed split for the integrated code. The four source chunks will be packaged **after Abul verifies the full version**. The table assigns a complete technical responsibility to each member; it does not claim that a member has already implemented it.

| Member | Proposed files | Technical responsibility | Individual execution |
| --- | --- | --- | --- |
| 1 | `language.py`, `domain.py`, `fixtures.json`, `test_language.py`, `test_policy.py` | Interpret input and evaluate mock availability rules | Run parser/policy tests; explain a malformed ID, normalization and policy precedence |
| 2 | `dialogue.py`, `scenarios.json`, `test_scenarios.py` | Maintain context, correct fields, preview and confirm actions | Run S1, S2 and S3; show that changing pickup preserves the ID |
| 3 | `store.py`, `service.py`, `test_service.py` | Persist context and cases, prevent duplicates, expose the review queue | Show S4 and S5; restart a session; run rollback and concurrent confirmation tests |
| 4 | `app.py`, `__main__.py`, `web.py`, HTML/CSS, `test_interfaces.py`, `tools/`, notebook | Integrate CLI/browser interfaces and reproducible evaluation | Start the app; show S6 and invalid input; run HTTP tests and evaluation |

All paths above are relative to `refilldesk/` or `tests/` where appropriate. Each member also reviews the matching report section. These are proposed ownership boundaries; adjust work based on actual effort rather than file counts.

## Suggested 16-minute recording

| Planned time | Presenter | What to show |
| --- | --- | --- |
| 00:00-01:00 | Member 4, with all names visible | Group number, four member identities, scope, repository tree, actual tested revision and application startup |
| 01:00-04:30 | Member 1 | Show owned files/commit; explain normalization and rules; run language/policy tests; demonstrate unknown or malformed ID repair |
| 04:30-08:00 | Member 2 | Show owned files/commit; run S1 and S2 live; run S3 to show an unavailable desk alternative; explain how a corrected field invalidates the previous preview |
| 08:00-11:30 | Member 3 | Show owned files/commit; demonstrate zero-refill review, saved state/restart and queue; run transaction rollback and concurrent-confirmation tests |
| 11:30-15:00 | Member 4 | Show owned files/commit; demonstrate keeping an unavailable pickup for review; run interface checks and full evaluation; explain service timing measurement |
| 15:00-16:00 | Shared closing | Show actual Prayogshala evidence, limitations, Phase II direction and required repository tag |

These are **planned times**, not recorded timestamps. Replace them in the report after editing the actual video. Keep the finished recording between 12 and 20 minutes. Give each member at least 3.5 minutes of meaningful explanation and execution.

## Exact commands for each member

### Member 1: input and rules

```bash
python3 -m unittest tests.test_language tests.test_policy -v
```

Explain that a command is an intent, while RX-1001 and Central are extracted fields. Show why RX-10012 cannot silently become RX-1001. Explain why a manual review flag takes precedence over a positive refill balance. Suggested challenge to investigate and discuss truthfully: Unicode normalization and malformed suffixes. Do not claim personal authorship of an existing fix unless that matches the work performed.

### Member 2: context and correction

```bash
python3 app.py chat --db var/member2-demo.sqlite --session member2
```

Send `I need a refill`, `RX-1001`, `Central`, `Actually, use Riverside instead`, `confirm`, `status`. Then replay the unavailable-desk case independently:

```bash
python3 -m tools.evaluate --case S3 --runs 1
```

Explain the difference between collecting, previewing and submitting. Inspect `update_fields`, `plan` and `confirm`. Suggested challenge to investigate: a rejected correction must clear the old value so a later confirmation cannot submit stale details.

### Member 3: persistence and backend

```bash
python3 app.py chat --db var/member3-demo.sqlite --session member3
```

Send `RX-1002`, `Central`, `confirm`, `/quit`. Rerun the same command and send `status` to show persistence. Inspect the review queue:

```bash
python3 app.py queue --db var/member3-demo.sqlite
python3 -m unittest tests.test_service.ServiceTests.test_concurrent_confirmations_allow_one_case tests.test_service.ServiceTests.test_case_and_draft_roll_back_together -v
python3 -m tools.evaluate --case S5 --runs 1
```

Explain `BEGIN IMMEDIATE`, the unique constraint on prescription ID, and why saving a case and draft in the same transaction matters. Suggested challenge to investigate: two users confirm an earlier preview at the same time.

### Member 4: interface and evaluation

```bash
python3 app.py web --db var/member4-demo.sqlite --port 8010
```

Send `RX-1004 at Central`, `keep this pickup`, `confirm`. Show that refreshing does not submit another request. Use another terminal:

```bash
python3 -m unittest tests.test_interfaces -v
python3 -m tools.verify --output evidence/prayogshala --label BITS-Prayogshala
```

Use that final label only when actually running in Prayogshala. Explain the browser cookie, POST/redirect/GET, and why p95 service latency excludes rendering and network time. Suggested challenge to investigate: keeping CLI and browser behavior consistent through a shared service.

## How to prepare real contribution evidence

1. Run and review the integrated version first. Record any defects found.
2. Agree on the final ownership split. Each member works under their own GitHub identity.
3. Each member reads, tests and, where appropriate, improves their module. Keep actual issues, review notes and test evidence. A pasted chunk by itself does not demonstrate understanding or equal contribution.
4. Use a branch per member and review pull requests. Add the real commit/PR URLs, actual challenge/resolution and tested commands to the contribution matrix.
5. Re-run the complete suite after integration. Keep the report, video and repository consistent.

Do not manufacture four authors or rewrite timestamps. Each student should be able to reproduce the demonstrated behavior and explain the code without relying on the recording script.
