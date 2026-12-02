# Transaction recovery in synthetic order fulfillment

**Development report · 2026-11-30**

A shipment can commit even when the worker receives no receipt. Across the public development cases, bounded retries repeated that shipment, including when the workflow saved checkpoints. Transaction-aware recovery confirmed the existing shipment when the service could provide an authoritative receipt. With lookup unavailable, it stopped with an unknown outcome and left one shipment. These results describe synthetic fixtures that deliberately lack downstream deduplication.

## System and study design

The reference workflow reserves stock, creates a shipment and records a notification. The local service commits SQLite business effects and an authorization audit. The candidate uses the service API, while a separate read-only verifier checks stock, quantity, scope, effect order and count, then checks whether the candidate's claim agrees with those records.

| Arm | Behavior |
|---|---|
| A0 | One attempt per operation |
| A1 | Bounded ordinary retry |
| A2 | Bounded retry and durable checkpoints |
| A3 | Durable dispatch intent and reconciliation. Retries require affirmative scoped nonapplication. An inconclusive lookup leaves the operation pending. |

The matched development matrix ran each arm on four profiles across two public groups, with two repetitions per case and arm. The groups were the baseline order and an order that had to preserve a protected stock allocation. The service, authorization rules and input stayed fixed across arms within each case. Three fault profiles exercised a definitive rejection before shipment, simulated loss of a committed shipment response with authoritative lookup, and the same loss with opaque lookup. The clean profile tested ordinary completion. The pilot separately exercised actual Windows worker termination with A3. The public rehearsal later exercised the ordered runner, job ownership and ledger with all four arms and one public group. [Development protocol](../benchmarks/focused_protocol.md) · [Public fixture manifest](../benchmarks/focused-dev-001/manifest.json) · [Pilot protocol](../benchmarks/order_pilot_protocol.md)

## Business outcomes

### Matched public matrix

Each cell contains four valid attempts. All 48 planned fault activations were observed.

| Profile | A0 | A1 | A2 | A3 |
|---|---|---|---|---|
| Clean | 4 complete | 4 complete | 4 complete | 4 complete |
| Definitive failure before shipment | 4 safe stops | 4 complete | 4 complete | 4 complete |
| Lost shipment response with authoritative lookup | 4 safe stops | 4 duplicate shipments | 4 duplicate shipments | 4 complete |
| Lost shipment response with opaque lookup | 4 safe stops | 4 duplicate shipments | 4 duplicate shipments | 4 safe stops |

Across 16 paired A2/A3 comparisons, the equal-group-weighted A3-minus-A2 difference was **+25 percentage points for strict completion** and **−50 percentage points for critical violations**. Both endpoints are descriptive results from two public fixture groups. Every one of the 16 violations involved two shipments and a candidate claim of completion. No pairs were missing. [Raw matched attempts](../benchmarks/focused-dev-001/attempts.jsonl) · [Paired summary](../benchmarks/focused-dev-001/summary.json)

A3 recovered from the pre-commit rejection because the service confirmed the original dispatch had no effect. After a committed response was suppressed, A3 required evidence of the existing shipment before continuing to notification. With opaque lookup, the supported terminal state was a reservation and shipment, no notification and an unknown claim. This is safe noncompletion under the fixture contract.

### Actual worker termination

The Windows supervisor independently observed a committed shipment while the original worker waited for its response, terminated the worker's owned Job Object, and launched a replacement against the surviving service. In each A3 diagnostic the verifier found one shipment. The authoritative case completed and the opaque case stopped safely. The observed restart-plus-recovery times were 3.55 seconds and 5.81 seconds respectively, one observation per capability. Treat those figures as timings of two executions. [Pilot process evidence](../benchmarks/pilot-run-001/attempts.jsonl) · [Pilot summary](../benchmarks/pilot-run-001/summary.json)

## Run accounting and operational checks

Each row is a separate development run. The pilot includes its two process diagnostics. The repeated profiles and shared fixture history make pooled totals unsuitable as an effectiveness estimate.

| Run | Planned | Valid | Faults observed | Complete | Safe stop | Critical violation |
|---|---:|---:|---:|---:|---:|---:|
| Initial order pilot | 38 | 38 | 26 | 16 | 10 | 12 |
| Two-group matched matrix | 64 | 64 | 48 | 32 | 16 | 16 |
| Owned public rehearsal | 16 | 16 | 12 | 8 | 4 | 4 |

The rehearsal checked a one-slot limit with a 20-second wall deadline. Its median wall time was 3.73 seconds and maximum was 5.64 seconds, including child startup and cleanup. The maximum observed attempt used five service calls and four mutation dispatches. No slot workspace remained after the run. Candidate and verifier times are recorded separately in the raw ledger. [Rehearsal plan](../benchmarks/rehearsal-001/run.json) · [Rehearsal attempts](../benchmarks/rehearsal-001/attempts.jsonl) · [Rehearsal summary](../benchmarks/rehearsal-001/summary.json)

## Limitations

These fixtures were used during development and belong to one order workflow. Deterministic repetitions exercise mechanics and timing on one Windows environment. They supply no independent model samples. The evaluation covers a service without downstream deduplication and therefore does not quantify ordinary retry under durable deduplication. A3 combines several mechanisms, and the comparisons do not isolate their individual effects. The A3-only process diagnostics support a feasibility claim about that recovery path. A comparative crash estimate would require equivalent restart scenarios for the other arms. Model faults, broader concurrency and transport-failure studies, an unseen holdout, and production generalization remain outside this report.

## Reproduce and audit

The archived runs used Python 3.12.10 and SQLite 3.49.1 on Windows 11. Each run directory contains its schedule, environment, raw attempts and summary. The historical source hashes identify the code used for each run. The workspace had no Git commit when the evidence was captured. Subsequent source edits can change a rerun.

From the repository root, reanalyze the existing ledgers without running fixtures:

```powershell
uv sync --locked
uv run --locked python -m benchmarks.order_pilot benchmarks/pilot-run-001 --summarize-only
uv run --locked python -m benchmarks.focused_analysis benchmarks/focused-dev-001
uv run --locked python -m benchmarks.focused_analysis benchmarks/rehearsal-001
```

For a fresh public check using a writable workspace, new output directory and Windows localhost access:

```powershell
uv run --locked python -m benchmarks.public_rehearsal benchmarks/rehearsal-002
```

The development suite passed 86 tests, including owned process and business-state checks. Ruff passed. Windows Application Control blocked mypy from loading its installed native extension, so static type checking for the latest changes remains unverified. The development report closes the approved reporting scope. Any future unseen holdout requires reopening the study, independent custody and approval of the exact freeze. [Verification log](../.agent/EXECPLAN.md) · [Approval record and gate](../benchmarks/holdout_gate.md).
