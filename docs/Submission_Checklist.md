# Phase I submission checklist

## Included in the assignment-1 snapshot

- [x] Group 8 mock prescription refill request assistant and synthetic records.
- [x] Runnable browser/terminal interfaces and callable service.
- [x] Integrated contributions from the three teammate branches and the project owner.
- [x] 32 unit/integration tests and 12 acceptance scenarios.
- [x] Five measured acceptance runs passed in the local tag review.
- [x] README setup/run commands, dependency statement and lab notebook.
- [x] Updated report text with four team identities, contribution links, diagrams, screenshot descriptions, results, limitations and AI-assistance acknowledgment; the PDF and Word editions with all figures are supplied separately.
- [x] Phase I source snapshot named `assignment-1`.

The application uses no environment variables, external API keys or third-party services. The assignment requires `.env.example` only if configuration is required; no `.env` file is needed here.

## Evidence still to complete or verify

- [ ] Record any separately required faculty scope approval.
- [ ] Retain original Prayogshala logs and the executed lab notebook with the tested revision and source fingerprint.
- [ ] Record a 12-20 minute demonstration with an equal share of technical explanation and execution for all four members.
- [ ] Upload the recording to Microsoft Stream and verify institutional/faculty playback access.
- [ ] Add the working Stream link and actual member timestamps to the submission report.
- [ ] Check faculty access to the repository and the final report/video links.

The tag preserves a project snapshot. It does not certify completion of the outstanding video or approval evidence above.

## Inspect the preserved snapshot

```bash
git fetch origin --tags
git show --no-patch assignment-1
git switch --detach assignment-1
python3 -m tools.verify
```

Return to development with `git switch main`. Keep the same repository for Phase II. Do not delete or force-update the published `assignment-1` tag. Identify any later documentation revisions separately.

## Capture supplementary lab evidence

Inside Prayogshala, record the revision and working-tree status immediately before a fresh verification run:

```bash
git rev-parse HEAD
git status --short
python3 -m tools.verify --output evidence/prayogshala --label BITS-Prayogshala
```

Capture the actual lab page with the commands and results visible, and keep the generated verification.json. A revision captured later cannot retroactively establish the revision used for an earlier screenshot. Use the BITS-Prayogshala label only for an actual lab run.

## Report editions

Use `docs/Group8_Technical_Report.md` for the current repository report. The updated PDF and Word report, including all seven figures, are supplied separately; upload those updated files with the submission. The older repository PDF and Word files are historical drafts.
