# Proposed design

## Components

Use Python 3.12+, uv, strict versioned Pydantic schemas and Typer. Run an ephemeral loopback FastAPI fixture service and candidate as distinct processes with separate SQLite stores. Pin environment and versions after approval. Explicitly configure and verify journal durability. The service commits effects and audit rows atomically. The observer reads a consistent read-only snapshot after quiescence. Process-crash results do not test power loss.

| Boundary | Minimum contract |
|---|---|
| LogicalOperationEvents | Run, fixture operation, actor slot, attempt, phase, occurrence and timestamps |
| FaultController | Validate target and caps, decide and apply registered fault, return evidence reference |
| SystemRunner | Seed fixtures, own worker handle, coordinate barriers, bound runtime and verify teardown |
| StateObserver | Deliver independently read audit/effects, policy decisions and fixture fingerprint |
| Verifier | Compare snapshot and output claim against case expectations |
| Recovery adapter | Expose declared guarantees and normal business APIs; no fault schedule or oracle privileges |

Seed decisions with versioned HMAC-SHA256 over length-delimited case, rule, logical operation, actor/attempt, phase and named occurrence. Exclude wall time and scheduling order. Reject ambiguous overlapping rules in deterministic mode. Log scheduled, eligible, triggered, applied and observed separately, plus missed/failed/harness reason. Use a supervisor monotonic deadline and a separate deterministic policy clock. JSONL is authoritative for evidence joins. OTel is diagnostic and must use pinned conventions after attribute review.

## Recovery and write boundary

Validate customer/order/stock, obtain approval, reserve, ship, notify and verify. Bind approval to principal, tenant, business operation, order and payload fingerprint, policy version and expiry. Service verifies scope and quantity atomically with new mutations. Existing receipt visibility has a separate authorization rule.

A3 persists stable intent and canonical payload fingerprint before the call. Dispatching after a restart is unknown, including the window where the call may never have left. Dispatching transitions to confirmed, definitive failure or unknown. Unknown moves to reconciling. A trustworthy receipt confirms. Definitive absence requires authoritative lookup and proof an in-flight write cannot still commit. Retry only on such proof or durable deduplication covering the uncertainty window. Recheck retention and authorization at the write boundary. Conflicting key reuse is rejected; expired retention, stale absence or missing guarantees otherwise lead to escalation. Persist confirmation and progress atomically where possible; if split, resume from durable confirmation without reissuing the write. Reservation release has its own authorization, intent, fingerprint and terminal states. It requires proof no shipment can commit. Shipment has no reverse primitive.

Test durable dedup plus strong lookup, strong lookup alone, eventual lookup with expired/no dedup and neither. A0 single attempt; A1 bounded ordinary retry; A2 A1 plus synchronous result checkpoints; A3 A2 plus reconciled recovery. Relaunch A0/A1 with empty progress and original input under the shared restart allowance. All arms share planner, policy, payload, fixture and ceilings. A3 is a bundle. Apply service capabilities consistently within paired cases and document which keys each arm propagates.

## Fault evidence and decisions

Hold response behind a service-side barrier after transaction commit. Independently observe the durable receipt, order activation and OS exit evidence, then release/close the response and resume. Label simulated model/tool faults, application response suppression and real process termination independently. A pre-commit fault requires positive rollback/absence evidence and a drained service. Windows Job Object supervision is a feasibility gate. Core excludes provider SDKs, LangGraph, containers and TCP proxies. The optional engine and network integration layers preserve the same verifier contracts. These decisions are provisional pending design approval.
