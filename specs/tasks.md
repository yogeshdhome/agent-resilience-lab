# Milestones and gates

| Milestone | Dependencies and work | Exit evidence |
|---|---|---|
| M0 research | Review comparators, scope and risks | User selects proceed/pivot/stop; no implementation |
| M1 contracts | M0 approval; lock versions/licenses, schema, event and supervisor spikes, CLI skeleton | T01–T03, owned process feasibility and lockfile |
| M2 service/oracle | M1; one-write then order fixture, separate read-only observer, A0/A1, commit barrier | T04–T05 and T08 control and mutated fixtures |
| M3 durable recovery | M2; synchronous checkpoints, A3 reconciliation/authorization/compensation and actual exit/restart | T06–T07, T10–T11 |
| M4 evidence readiness | M3; telemetry, artifact caps, exact reports, optional gated network/concurrency only if approved | T09, no-fault + deterministic fault + commit/crash smoke and cleanup |
| M5 development | M4; pilot comparator, grouped cases, applicable budgets, adversarial protocol pass | T12, frozen scorer/analysis and separate holdout approval |
| M6 holdout | Approved M5 freeze; run sealed groups and regenerate analysis | Raw/derived hashes, denominator audit, negative findings |
| M7 publication | M6 or approved limited report; clean checkout guide, paper, canonical narrative/platform versions | Claims audit, license/name review; separate external approval |

Planned verification after implementation: uv sync --locked, uv run ruff check ., uv run mypy src, uv run pytest (unit/integration/property/security/crash suites); future CLI smoke and benchmark commands must be named at M1 and verified at M4/M5. Document exact commands, exit codes and failures then. No dependency installs or project tests performed in Phase 0.

Approval questions: accept the narrowed conformance positioning and order slice? Approve the M1/M2 feasibility work including owned process supervision? Keep the full 120-case matrix as an extension target if network/concurrency/compound readiness lags? Approve a comparison-first upstream pivot criterion? Distribution license, final name, holdout, live models and public release remain separate decisions.
