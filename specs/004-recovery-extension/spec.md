# Feature 004 — Transaction recovery engineering extension

Approved after the independent technical review. The project remains a local research prototype for deterministic tool execution. Final publication benchmarking requires a separate approval bound to the proposed snapshot and protocol.

## Requirements

- **FR-401** Preserve historical source bytes and evidence independently of local Git object retention; verify every archived byte against recorded provenance before implementation changes.
- **FR-402** Require typed, scoped and payload-bound recovery receipts. Confirm only authoritative committed evidence. Permit ordinary redispatch in A3 only for a fenced nonapplication or under a qualified durable idempotency contract.
- **FR-403** Retain structured service and candidate evidence sufficient to rescore the approved order outcome. Reject tampered historical ledgers and summaries.
- **FR-404** Compare no downstream deduplication with durable logical-operation keys while holding fixture and variant conditions fixed. A1 and A2 must reuse the same key when retrying.
- **FR-405** Use actual owned worker termination across A0–A3 before shipment dispatch and after confirmed commit before response. Preserve failed restarts and verify service survival and cleanup.
- **FR-406** Exercise one optional LangGraph runtime with a deterministic model stub. Proposals cannot authorize mutations, bypass recovery, revise unresolved scope, or assert completion independently.
- **FR-407** Report resource and elapsed-time evidence separately for application and process trials, preserve unknown outcomes, and freeze a public comparison proposal without executing it.

Acceptance requires verified archives, targeted malformed and delayed-request evidence tests, all four arms under both downstream profiles in public verification, two actual crash windows, a deterministic agent demonstration, and a hash-bound proposed final schedule and source snapshot.
