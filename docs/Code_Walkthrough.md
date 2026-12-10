# Read the implementation in this order

This guide follows one actual request so each module has a clear purpose.

## 1. Start with a record

Open `refilldesk/fixtures.json`. RX-1001 has two mock refills and both pickup desks ready. RX-1002 has zero refills. These values are invented; they are administrative flags, not medical recommendations.

`Store.__init__` creates the SQLite tables and loads this directory once for a new database. It does not overwrite an existing database whenever the app starts.

## 2. Understand one message

`RefillDesk.turn("demo", "RX-1001 at Central")` validates the text, opens a write transaction and loads the session's `Draft`.

`language.parse` normalizes Unicode, letter case and spaces. It looks for exact command aliases, then extracts an ID and pickup. The result is a `Message` object, for example:

```python
Message(intent="fields", rx="RX-1001", pickup="Central")
```

This is rule-based input understanding. No LLM generates the fields.

## 3. Follow the conversation

`dialogue.advance` sends a fields message to `update_fields`. That function changes the draft and calls `plan`.

`plan` checks for an existing case, retrieves the mock record and asks for missing details. Once the fields are complete, it calls `domain.assess`.

`assess` selects `refill`, `review` or `choose`. In this example the result is `refill`, so the draft becomes `refill_preview`. The reply asks for confirmation. No case has been written yet.

## 4. Apply a correction

Send `Actually, use Riverside instead`. The parser extracts only a pickup, so the existing ID is preserved. `update_fields` resets any earlier reason/keep-pickup choice and runs the policy again.

If the replacement ID is malformed, the old ID is cleared. This matters: a later `confirm` must not submit an ID the user was trying to replace.

## 5. Confirm atomically

A standalone `confirm` reaches `dialogue.confirm`. It reruns `plan` inside the same transaction. If the route or review reason changed, it returns a fresh preview instead of writing a case.

Otherwise `store.open_case` inserts the case. `attach` updates the draft with the reference. `store.save` writes that draft and the normalized action history. The transaction commits only after all these steps succeed.

If saving the draft fails, the earlier case insert rolls back. If another session confirmed first, the later session receives a duplicate notice instead of a second case or the first session's receipt.

## 6. Return a result

The service returns a dictionary with `code`, `reply` and `state`. The terminal prints the reply. The browser posts an HTML form, calls the same service and redirects to GET. GET renders saved state without submitting another request.

`view` reads one session's saved context and up to twelve recent actions. `review_queue` reads only cases whose kind is `review`.

## 7. Verify the behavior

Read `tests/scenarios.json` before the evaluator. Each case declares inputs, expected reply codes, selected state values and final database rows. The evaluator compares actual behavior with these declarations and records the outputs.

`tests/test_service.py` goes beyond conversations: it checks rollback, concurrent confirmations, persistence and invalid corrections. `tests/test_interfaces.py` checks real HTTP and CLI entry points. See the report for measured results and remaining verification work.
