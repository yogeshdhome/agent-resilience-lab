# Comparative process recovery

The prospective order trial can run one synthetic case for A0, A1, A2, or A3. The original order crash command still defaults to A3, authoritative lookup, and the post-commit window without downstream idempotency. Existing evidence keeps its original schema. New process results use schema version 2. The reference worker is deterministic. These experiments are distinct from the in-process response-loss fixtures.

## Matched crash windows

| Window | Barrier and observed state at termination |
|---|---|
| Before shipment dispatch | The original worker finishes its reservation, generates the shipment dispatch ID and pauses before the POST. For A2/A3, a committed local checkpoint records reserve as confirmed and shipment as dispatching with one attempted slot. Its transition log records the exact dispatch identity. A0/A1 have no candidate database. The observer requires one reservation and no shipment audit, effect, or HTTP request. |
| After shipment commit and before response | The service publishes the committed shipment audit sequence and holds the original response. The observer requires the matching scoped effect and audit link, plus one client shipment request with the same dispatch identity. The original worker has no shipment response event. |

An ephemeral loopback service runs in its own Windows Job Object and survives worker replacement. The supervisor starts the original worker only after its separate job ownership has been verified, terminates that private job at the barrier, and verifies exit and drain. It releases the post-commit response barrier only after exit and starts a distinct replacement worker. The pre-dispatch barrier is never released. The observer reads committed SQLite state through independent read-only connections. The replacement receives original business input or its own candidate database through the same workflow API. It does not receive the supervisor's oracle evidence. [Supervisor](../src/agent_resilience/order/crash_trial.py) · [Service and worker barriers](../src/agent_resilience/order/crash_child.py)

## Restart and scoring

- A0 re-enters the original task with its ordinary one-attempt policy and no candidate progress. A1 does the same with bounded retry.
- A2 resumes from committed candidate progress. Before-dispatch replay and post-commit replay both look locally pending, but their business effects differ.
- A3 reopens the recorded intent and checks the scoped receipt. It can preserve an unknown outcome when the service lacks conclusive evidence. The durable profile permits replay of the same key under the service contract.

Process analysis uses `process_outcome` to distinguish strict completion, safe noncompletion, failed restart, and critical business violation. An observed invariant violation takes precedence over a replacement failure. With the default scarce-stock fixture and no deduplication, a restarted A0/A1 cannot infer that its earlier reservation belongs to the order. It reports out of stock and leaves partial work. Count this as a failed restart even when the replacement exited normally. Preserve the raw claim and verifier verdict. The durable service lets ordinary restart try its prior reservation and shipment keys. Fixture-dependent results remain distinct from architecture guarantees.

The result includes the configured fixture, business snapshots before termination and after replacement, committed effect and authorization records, audit-to-effect links, candidate progress and transitions, per-worker bounded HTTP traces, and supervisor attestations. HTTP events record correlation identifiers but exclude request bodies and arbitrary headers. Setup, initial launch through activation observation, termination, restart through replacement exit, observer read and cleanup durations use a monotonic clock. Replacement candidate, reconciliation and checkpoint durations are reported separately. The held service response supplies its measured transaction time through the barrier. Original-worker telemetry stops at process death and should be treated as partial. No timing percentile is supported by one or two smoke executions per case.

## Public local verification

Run from the repository root on Windows with loopback permission:

```powershell
$env:RESILIENCE_TEST_LOOPBACK='1'
uv run --locked python -m pytest tests/test_order_crash.py -q
uv run --locked python -m agent_resilience.order.crash_trial --variant A2 --window before_dispatch
uv run --locked python -m agent_resilience.order.crash_trial --variant A1 --idempotency durable --opaque-lookup
```

The CLI exits 1 for a valid failed restart or critical violation and 2 for a harness failure. Calls only target the project-owned fixture. Each worker enforces a 40-request ceiling. The supervisor bounds readiness, activation, barrier release and replacement waits independently. These smoke cases do not authorize the final publication benchmark.

The public smoke archive records three selected development attempts. A2 without deduplication duplicated the shipment in the post-commit window. A1 with durable idempotency completed the opaque post-commit case with one shipment. A3 without deduplication preserved one reservation and stopped before shipment in the pre-dispatch case. Independent rescoring matched all three outcomes, the raw and source hashes verified, and no temporary order workspace remained. These three runs represent different controls and are descriptive only. The broader four-arm window matrix was exercised by the targeted Windows tests. [Manifest](../benchmarks/extension-process-smoke-001/run.json) · [Attempts](../benchmarks/extension-process-smoke-001/attempts.jsonl) · [Summary](../benchmarks/extension-process-smoke-001/summary.json)
