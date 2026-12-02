# Transaction recovery correctness review

## Implemented contract

The candidate stores one row per operation name in a private, per-order SQLite database. The row binds to canonical JSON for tenant, customer, order and quantity, with status and dispatch count. A reopened workflow rejects a different payload and skips confirmed steps. The operation-name key is adequate for the three distinct operations in one private order store. A shared multi-order database would need a tenant/order/operation key and an explicit principal or policy scope. No candidate key is propagated as a downstream idempotency key. [Workflow](../src/agent_resilience/order/workflow.py)

A2 and A3 commit the dispatching row and incremented attempt count before POST. SQLite synchronous FULL is set in the candidate connection. The service uses its own SQLite transaction and commits the business effect and audit together. In current code it also writes the audit-to-effect link in that same transaction. Candidate and service cannot atomically commit together. The diagnostic deliberately exercises the gap between service commit and candidate confirmation. [Service](../src/agent_resilience/order/service.py) · [Crash trial](../src/agent_resilience/order/crash_trial.py)

## Decision review

| Condition | Current A3 behavior | Boundary |
|---|---|---|
| Confirmed progress | Skip operation | Requires trusted private candidate state. Subsequent writes are authorized again at the service. |
| Trusted fixture returns the typed definitive 503 rejection | Retry in the same invocation within two attempts | This endpoint's transaction/audit establishes a rejected dispatch. The client recognizes status and exact JSON, without a cryptographic or request-bound proof object. |
| POST loses its response or returns an inconclusive server result | Query the scoped business receipt | A fresh receipt requires exactly one matching effect in the fixture. The workflow presently treats HTTP 200 as confirmation and relies on the trusted service contract. |
| Pending intent on process restart | Look up outcome before proceeding | If the recorded dispatch never left the worker, the same conservative lookup path applies. |
| Opaque lookup, absent record, duplicates or transport error | Report unknown and preserve the pending dispatch | No blind replay on an empty/stale read. No operator queue or automated resolution lifecycle is implemented. |
| New mutation | Require service-side fixed principal, exact fixture scope, scoped approval for reserve/ship, and prerequisite/stock checks | Static seeded approval rows have no expiry or revocation protocol. |
| Durable restart attempts | A2/A3 retain the per-operation attempt count | Rehearsal call budget is in-memory per owned slot. No comparable A0/A1 restart semantics or cross-worker global budget. |

## Negative examples and residual risks

- **Receipt mismatch.** A local review probe invoked `reconcile` with a synthetic stub that returned HTTP 200 and a notification receipt for a shipment lookup. The helper returned 200. The probe used no service or socket. The real fixture's lookup validates the expected scope and exact count. A general adapter should verify a receipt identity, payload/operation binding and trustworthy source, with malformed or conflicting evidence falling back to unknown.
- **False definitive failure.** A trusted fixture owns the 503 contract. A generic middleware echoing that response shape would not prove nonapplication. A production-like contract needs evidence bound to the exact request and proof that an in-flight original cannot still commit before using absence as a retry basis. Extend public tests for stale reads and delayed commits.
- **Crash before request or after rejection.** A3 may conservatively leave an operation pending if it crashes before dispatch or before persisting a definitive rejection. The selected process diagnostic covers durable external commit before reply, not every crash window. The attempt slot is charged before dispatch, which can consume a budget even when no request was sent.
- **Concurrent recovery.** Two invocations can read the same next operation before either updates local progress. The upsert is not a lease, CAS or fence. The current runner admits one trusted worker per slot. Shared workers would require service-enforced idempotency or fenced write authorization.
- **Compensation and retention.** No compensation state machine, expiration test or deduplication store exists. A pending shipment or a missed notification does not automatically roll back a reservation. Future compensation should be its own audited operation.
- **Truthful completion.** A1/A2 claimed completion with duplicate shipment records. Current observer flags that divergence independently. A zero count for A0 or A3 in this matrix supports only an observed fixture result. It proves neither exactly-once effects nor a universal recovery policy.

For the article, state that reconciliation and safe escalation worked for this service contract. Defer generalized receipt-authority and parallel-worker claims until those controls have verification. [Order tests](../tests/test_order.py) · [Business verifier](../src/agent_resilience/order/verifier.py)
