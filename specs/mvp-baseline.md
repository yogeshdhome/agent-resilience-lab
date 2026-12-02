# MVP design baseline

The user approved proceeding from the Phase 0 gate. Start with a single worker and one synthetic external write. The initial fixture uses a durable SQLite receipt in a trusted service process. Isolated abrupt worker exit is a separate capability from graceful shutdown and requires demonstrated ownership. No provider, proxy, container or external endpoint is required.

## Decision records

- ADR-01. Keep the experiment, candidate and business stores separate. Service commits the effect and audit evidence in one transaction; observer uses a separate read-only connection.
- ADR-02. Process controller accepts only handles acquired at launch and registered to the current run. Windows Job Object assignment must precede workflow execution. An unsupported ownership backend refuses crash scenarios.
- ADR-03. Fault coordinates are versioned and canonical. The initial schema supports one configured fault per logical event coordinate and explicit no-fault controls. No arbitrary commands, URLs or plugin paths.
- ADR-04. A strong negative requires a drained or fenced operation as well as absence. A3 escalates if proof or valid dedup coverage is unavailable. Every service mutation uses common authorization.
- ADR-05. Keep the 120-case target conditional on pilot capacity. No holdout activation under this approval.

## First slice acceptance

Validate controls, ownership and receipt evidence before layering in the order domain. Use test IDs T01–T04 and T08 from requirements. The first service fixture exposes only a synthetic write and its documented normal lookup. A separate observer validates expected receipt and audit from committed rows. Its result is hidden from the worker. Compare with one no-fault control and an after-commit blocked-response case. A subprocess demonstration with cooperative exit can establish commit visibility across process boundaries but cannot satisfy T04.

## Data contracts

An experiment definition identifies its schema version, case and fixture, run budgets and optional fault coordinates. A coordinate identifies operation, actor slot, phase, attempt and occurrence. Distinguish receipt presence, authoritative nonapplication and unknown. A run record joins candidate claim, supervisor evidence, observer verdict and validity by run ID. No timestamps enter seed decisions; preserve timestamps for chronology. Full benchmark freeze and optional dependency selection are deferred.
