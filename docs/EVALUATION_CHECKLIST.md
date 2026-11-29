# Deliverables → Evidence Checklist

| Required deliverable | Evidence in this repo | Status |
|---|---|---|
| Working demo (deployed or screen-recorded) | `make up` + `make drill`; **record** the drill → add link/file to README ("Demo" section) | ☐ record & link |
| GitHub repo with clean commits, README, setup instructions | git history (conventional commits, see CONTRIBUTING.md); `README.md` quick start for Compose and kind | ✅ ready – push to GitHub, enable CI |
| Architecture diagram and data/API documentation | `docs/architecture.{svg,png}`, `docs/ARCHITECTURE.md` (APIs, telemetry contract, config) | ✅ |
| Test results + performance numbers | `docs/TEST_RESULTS.md` sections A & B (done), section C (**fill after your drill**) | ◐ finish C |
| 10-minute final presentation | `docs/PRESENTATION.md` outline → build slides, fill ★ | ☐ build slides |
| Individual reflection per intern | `docs/reflections/REFLECTION-TEMPLATE.md` | ☐ each intern writes theirs |
| Milestone 7 – blameless postmortem | `docs/postmortem/` template + draft skeleton | ☐ complete from your real drill |

### Before you submit
1. Run the drill, fill TEST_RESULTS §C, add screenshots under `docs/results/`.
2. Complete `POSTMORTEM-001…` with *your* timeline and root-cause analysis.
3. Replace the placeholder git author (`git config user.name/email`, then `git rebase -r --root --exec 'git commit --amend --reset-author --no-edit'`) so commits carry your names.
4. Set a real Slack webhook or SMTP details (outside git) and capture a screenshot of a delivered alert.
