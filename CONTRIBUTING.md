# Contributing / commit conventions
* Branch per milestone (`feat/slo-dashboards`), small PRs, one reviewer.
* Conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`, e.g. `feat(alerts): add latency fast-burn alert`.
* Run `make validate` before pushing. Never commit secrets (`.env`, webhook URLs, SMTP passwords).
* Dashboards are code: edit `tools/gen_dashboards.py`, run `make dashboards`, commit both.
* Alert changes require a matching case in `deploy/config/prometheus/tests/slo_alerts_test.yml`.
