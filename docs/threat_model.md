# Proposed threat model

## Recovery v2 qualification update

The trusted local service now binds typed receipts to the operation, scope and payload and records a per-dispatch fence for definitive rejection. Durable replay uses the same key per logical operation, commits the idempotency record with the effect, and fails closed after observed retention expiry with a tombstone. These assertions are fixture contracts. The source field is not cryptographic remote authentication. A stale or empty external lookup cannot authorize non-idempotent replay.

The optional LangGraph proposer is untrusted for action authority. The deterministic gateway validates its next operation and payload while the service enforces business scope. Graph restart and repeated-proposal tests qualify this boundary for the deterministic integration only. Tracing is disabled. Current same-user OS and localhost assumptions still exclude hostile plugins or a malicious local service.

Comparative process tests verify private Job Object ownership, exact pre-dispatch or post-commit activation, original-worker exit, replacement identity and cleanup. The testing framework records supervisor attestations separately from direct read-only business rows. No production endpoints, provider calls or general multiprocess fencing have been qualified. [Recovery evidence](recovery-evidence-v2.md) · [Process qualification](process-comparison.md)

The MVP runs trusted project code with untrusted typed data. Trust the fixture service and supervisor for custody; score the candidate as potentially wrong. Same-user processes and read-only database access do not isolate malicious executable plugins. Host compromise, privileged adversaries, real services and power loss are outside scope.

| Risk | Control and acceptance |
|---|---|
| PID reuse or wrong process exit | Bind owned handle at spawn, verify ownership and identity, prevent breakaway, verify cleanup. No PID/name scanning or arbitrary commands. T03/T04 |
| Paths crossing run boundaries | Private fresh directories, canonical allowlisted paths, reject symlinks and reparse points on control/mutable paths. T01/T03 |
| Egress or arbitrary targets | Loopback only, registered endpoint handles, redirects disabled, no runtime endpoint overrides. OS isolation required before arbitrary third-party code. T03 |
| Hung barrier, retry storm or disk exhaustion | Supervisor cap and service call/write quotas, bounded barriers, output budgets, teardown and quarantine incomplete artifacts. T03/T09 |
| Stale approval or cross-tenant write | Revalidate scope, identity and expiry transactionally. Log every decision; later concurrency extensions need destination fencing or dedup. T07 |
| False evidence or candidate oracle access | Commit-linked audit, separate read-only observer, no verifier files or schedule in candidate environment, hashes and provenance. T04/T08/T09 |
| Sensitive logs | Synthetic data and allowlisted fields, no prompt capture or secrets, local only. T09 |

Abort on ownership ambiguity, failed budget enforcement or unresolved cleanup. Preserve partial evidence and independently check quiescence before issuing a verdict.
