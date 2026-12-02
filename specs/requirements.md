# Proposed requirements and acceptance tests

| ID | Requirement | Acceptance check |
|---|---|---|
| RQ-01 | Strict, versioned schemas | T01 reject unknown fields, targets, contradictory expectations and invalid budgets |
| RQ-02 | Reproducible decisions, exact fault coordinates and coverage evidence | T02 golden vectors across reorder and restart; missing required activation fails CI |
| RQ-03 | Owned process/resources and supervisor-enforced caps | T03 reject wrong identity and paths, verify cancellation, cleanup and cumulative limits across restarts |
| RQ-04 | Actual commit and worker exit evidence | T04 prove persisted receipt, gated response, exit and restart on same durable candidate store; reject rolled-back receipt |
| RQ-05 | Matched arms and control outcomes | T05 check healthy equivalence, correct denials and infeasible orders |
| RQ-06 | Persist intent, reconcile or escalate | T06 crash windows, expiration, conflicting reuse, stale/negative lookup, neither guarantee and valid dedup |
| RQ-07 | Recheck authorization and inventory at mutation | T07 expired, revoked, mismatched and cross-tenant approvals; oversell and wrong quantity |
| RQ-08 | Independent verifier and truthful output | T08 checks known-good and mutated histories including concealed duplicates and false success |
| RQ-09 | Regenerate from bounded raw evidence | T09 hashes, unique run keys, coverage and denominator reconciliation |
| RQ-10 | Real subprocess restart | T10 exit/restart before intent, before dispatch, after dispatch before commit, after commit before confirmation, and after confirmation before checkpoint |
| RQ-11 | One reservation compensation path | T11 successful, rejected and ambiguous release, with independent authorization and no shipment reversal |
| RQ-12 | Freeze and release gates | T12 immutable config/scorer, group split validation and separate CI verdicts for SUT and harness |

MVP acceptance requires all above development checks, no-fault control, deterministic tool fault and evidenced real crash after a distinct service commit. Concurrent recovery needs a separate write-boundary test and scope decision.
