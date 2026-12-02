# Order recovery evidence version 2

## Trust and correlation

The installed synthetic fixture returns a typed version 1 recovery evidence object. It includes the configured source, operation, exact tenant/customer/order/quantity, SHA-256 of canonical payload, stable operation key, original dispatch ID, correlation ID of a direct request, audit sequence, committed effect sequence where applicable, outcome and consistency label. Plain HTTP 200, empty lookup and generic server errors convey no proof. The model layer never validates recovery evidence or authorizes writes.

A committed receipt requires authoritative consistency and an effect ID. A direct reply must identify its current request separately from the original effect's dispatch. Lookup returns no current write dispatch ID, and uses a SQLite read of exactly one matching effect. A lookup receipt is authoritative within this local service's direct SQLite contract. It does not measure replica lag, authenticate an arbitrary server or guarantee a future action. Malformed, wrongly scoped, stale-labeled or conflicting evidence cannot confirm a write.

A definitive nonapplication result is a typed 503 from the fixture with the exact original request correlation and a durable rejection record. The same rejected dispatch remains fenced: delivering it later returns the rejection and cannot mutate. Empty lookup, malformed 503, or an unknown delayed request do not prove absence. A3 preserves pending intent in these cases unless it can safely replay the same key under the explicit durable contract.

## Downstream idempotency

All arms send SHA-256 over tenant, order and operation as the same logical key for repeat requests. The canonical payload hash additionally binds customer and quantity. Dispatch IDs distinguish transport-level attempts. The service serializes write decisions with SQLite BEGIN IMMEDIATE and commits the effect, audit, dispatch evidence and key bindings together. A same-key, same-payload request can receive the original effect and dispatch receipt with its new request ID. A conflicting payload is rejected. The synthetic profile defaults to a 3,600-second retention horizon measured from the original committed write. At observed expiry it returns 410 and persists a tombstone for the fixture lifetime, including across local service recreation. A late original request using the same key cannot create a second effect. Arrival ordering for an unseen key is serialized; the first valid arrival may commit.

This is a controlled local contract. It does not cover arbitrary clocks, garbage-collected tombstones, shared storage failures, unsupported providers, long-horizon recovery or exactly-once execution.

## Archived evidence and re-scoring

New application records carry the policy and profile, initial bounded fixture, direct read-only stock/approval/effect/audit/dispatch snapshots, exact commit links, candidate journal transitions, transport dispatch/status observations, candidate claim, and end verdict. Process schema v2 additionally captures before-exit and final business snapshots, process identities, exit and drainage attestations, barrier evidence and per-worker HTTP traces. The harness retains case/arm/repetition and manifest identity per attempt. Supervisory facts such as private job ownership remain attestations. Independent analyses derive outcome and pairing from retained evidence without repairing candidate state.

For application runs, monotonic timing separates setup, candidate, verifier, cleanup, service transaction, checkpoint and reconciliation. For process runs, keep boot/activation, termination, restart plus recovery and verifier intervals separate. Counts include reads and mutations where captured. Original-worker telemetry may stop at process death. Observational timings from smoke exercise mechanics, not production latency. Earlier archived records keep their original schemas and cannot retrospectively gain row-level fields.

[Typed receipt](../src/agent_resilience/order/evidence.py) · [Service](../src/agent_resilience/order/service.py) · [Observer](../src/agent_resilience/order/observation.py) · [Comparative process recovery](process-comparison.md)
