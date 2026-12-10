# Submission checklist

## Included and executable

- [x] Group 8 scope: mock prescription refill request assistant.
- [x] Runnable Python code, browser/terminal interfaces and callable service.
- [x] Synthetic data; missing fields, correction and review flows.
- [x] Six main scenarios plus six edge scenarios; actual local transcripts/results.
- [x] Unit, integration, HTTP, rollback and concurrency tests.
- [x] Dependency statement, startup commands, verification command and lab notebook.
- [x] Technical report draft with architecture, interfaces, decisions and limitations.
- [x] Proposed four-member technical split and 16-minute demo plan.

## The team must finish before submitting

- [ ] Abul runs and accepts this integrated version; record and fix any issues.
- [ ] Obtain/record any required scope approval. The provided group allocation is not proof of faculty approval of this specific design.
- [ ] Enter four full names and registration numbers in the report.
- [ ] Complete genuine member work and record owned files/functions, challenge/resolution, commit/PR URLs.
- [ ] Develop/test the accepted version in BITS Prayogshala.
- [ ] Save actual lab outputs with `python3 -m tools.verify --output evidence/prayogshala --label BITS-Prayogshala`.
- [ ] Add lab screenshots with date, tested revision, command and visible outcome. Explain that local supplied screenshots are local.
- [ ] Replace/augment local performance results with the real lab measurements and environment details.
- [ ] Record a 12-20 minute screen-and-voice demo with meaningful time for every member.
- [ ] Upload to Microsoft Stream using the institution account; verify playback and faculty permissions.
- [ ] Add Stream/GitHub links and actual member timestamps to the report.
- [ ] Export the final edited Word report as PDF; check all placeholders are resolved and figures are legible.
- [ ] Commit the final code, tests and documents. Ensure there are no credentials, runtime databases or real patient data.
- [ ] Create the Phase I `assignment-1` tag and give faculty repository access.
- [ ] Keep the same project/repository for Phase II and preserve the submitted tag.

## Git sequence after the team's work is reviewed

Use your existing course repository if there is one. Preserve its history. Otherwise create a repository in your own GitHub account/team and follow its empty-repository setup instructions. Do not push a baseline under four invented authors.

After all member contributions have been merged and the final revision verified:

```bash
git status
git log --oneline -8
python3 -m tools.verify --output evidence/prayogshala --label BITS-Prayogshala
```

Run the verification above inside the lab. The verification records a source SHA-256; use it to tie the tested executable files to the delivered source even if a later documentation-only commit changes HEAD. Commit the completed report/evidence, then create the tag once:

```bash
git tag -a assignment-1 -m "Group 8 Phase I verified submission"
git push origin HEAD
git push origin assignment-1
```

If the tag already exists, inspect it first. Do not force-update a submitted tag. Check the repository at the tag in a fresh checkout and run the README commands. The report's contribution links and the recorded video must refer to real matching commits.
