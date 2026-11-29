# Postmortem: <short title> — <date>
**Status:** draft | reviewed   **Authors:** <names>   **Severity:** SEV<1-3>   **Duration:** <mm:ss>   **Budget consumed:** <x % of 30-day budget>

> Blameless: we describe what the *system and process* allowed, never who "should have known". People acted reasonably on the information they had.

## Summary
2–3 sentences: what users experienced, for how long, how it was fixed.

## Impact
* Users/requests affected (from dashboards, with numbers) • SLO impact • Business impact (simulated)

## Timeline (UTC) — facts from dashboards/alerts/logs, each with a source
| Time | Event | Source |
|---|---|---|
| | Fault begins | chaos/drill log |
| | First symptom visible in metrics | Grafana panel |
| | Alert pending / firing / delivered | Prometheus / alert-sink |
| | Responder acknowledged; first hypothesis | |
| | Culprit identified (how: trace/log) | Tempo / Loki |
| | Mitigation applied | |
| | Recovery confirmed; alert resolved | |

## Root cause
Technical chain of causation ("5 whys"). Distinguish **trigger** (what started it) from **contributing factors** (why it hurt).

## Detection
Time to detect (TTD) = ___ ; time to mitigate (TTM) = ___ . Did alerts fire before users noticed? Any noise or gaps?

## What went well / What went poorly / Where we got lucky

## Action items
| # | Action | Type (prevent / detect / mitigate) | Owner | Priority | Due | Ticket |
|---|---|---|---|---|---|---|

## Lessons learned
## Appendix: screenshots, queries used, trace IDs
