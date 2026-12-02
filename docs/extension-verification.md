# Transaction recovery v2 development verification

**Scope:** approved local implementation and verification before the final V2 comparison. The qualification statements below describe that earlier stage. The subsequent [frozen V2 comparison](extension-benchmark-results.md) ran in full. The independent unseen holdout stays deferred.

## Implementation and evidence

- Historical pilot, matched matrix and rehearsal source/evidence were preserved before runtime edits. Three local ZIP archives bind the source bytes to original tree and raw evidence digests. No historical execution commit was invented. [Historical manifest](../provenance/historical-v1/manifest.json)
- Typed receipt verification replaces status-only confirmation. The candidate checks exact operation, scope, canonical payload, dispatch correlation where applicable, authority/consistency and outcome. The synthetic service fences rejected dispatch IDs. [Receipt contract](recovery-evidence-v2.md)
- The durable service stores idempotency keys and committed receipts transactionally, returns the same effect on replay, rejects conflicts, and retains expiry tombstones. A1/A2 reuse the same scope key. [Service](../src/agent_resilience/order/service.py)
- Both crash windows were qualified on owned Windows processes. Before-dispatch observation requires no shipment request or audit. Post-commit observation joins the original HTTP dispatch and service commit. Failed restarts remain distinct from violations. [Process comparison](process-comparison.md)
- The optional LangGraph graph proposes structured actions from a deterministic stub. A3 owns decisions and state. The example ran without provider calls. [Adapter](../examples/adapters/README.md)

## Recorded development checks

The full Windows loopback-enabled test run with the optional agent extra returned **165 passed**, including idempotency, malformed receipt, audit tampering, owned process and proposal gateway tests. The separate schedule/gate tests added after that run are recorded in the execution plan. The public application smoke retained ten valid attempts. The process smoke retained three valid attempts with distinct owned worker identities. These are qualification results, not final benchmark estimates.

| Qualifying observation | Scope |
|---|---|
| Ordinary retry under no deduplication produced two shipment records after opaque loss. Durable replay under the same fixture preserved one record. | Public application smoke, retained JSONL |
| A2 duplicated after actual post-commit termination without deduplication. Durable A1 completed with an opaque service lookup and one record. | Two individual process smoke slots |
| No-dedup A3 stopped safely after pre-dispatch termination and retained the reservation only. | One process smoke slot |
| Optional LangGraph workflow completed the synthetic post-commit application fault with one mutation per operation. | Deterministic model stub and ASGI integration only |

[Application smoke](../benchmarks/extension-smoke-001/attempts.jsonl) · [Process smoke](../benchmarks/extension-process-smoke-001/attempts.jsonl) · [Exact commands](../.agent/EXECPLAN.md)

## Current capabilities and limits

| Capability | Recovery v2 status |
|---|---|
| Model-independent workflow and CLI | Verified for the bounded synthetic order. No general fault or provider platform. |
| Scoped recovery receipt | Verified with mismatched, stale-labeled, malformed and nondefinitive inputs under trusted local service semantics. |
| Durable downstream replay | Verified for key reuse, payload conflict, retention and delayed same-key/original requests within the fixture. |
| Actual process recovery | Verified across all four arms and two windows for the no-dedup fixture, with selected durable checks. No full final cross-product executed. |
| Agent orchestration | One optional deterministic LangGraph runtime. No live-model reliability evidence. |
| Prospective independent reanalysis | Captures full scoped business rows, linked audit/effect, dispatch observations, candidate transitions and process attestations. Older ledgers remain versioned. |
| Network, concurrency and compound fault frameworks | Planned beyond this scope. Loopback and a delayed request regression do not establish broader fault support. |
| Static verification | Windows Application Control restriction remains. Use an approved host for complete mypy evidence. |

**Historical publication position:** The development qualification supported a proposal for the final comparison. The later [closure assessment](../reviews/publication_readiness.md) governs the manuscript and release package. Treat smoke success and failure as scoped observations. [Proposed protocol](../benchmarks/extension_protocol.md) · [Snapshot](../provenance/extension-v2/freeze.json)
