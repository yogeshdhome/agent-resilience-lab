# What happens when an agent loses a shipment receipt

A synthetic order had already shipped when we terminated the worker. The fulfillment service had committed the shipment and was holding its response. The replacement worker had to decide whether to send the shipment request again, look up the existing effect, or stop. That decision mattered more than whether the workflow could restart.

We built AgentResilience Lab to test this boundary. In a 64-attempt development matrix, ordinary retries duplicated shipments after lost responses, including in the workflow that saved durable checkpoints. The transaction-aware variant confirmed the existing shipment when the service offered an authoritative lookup. When lookup was unavailable, it stopped with one shipment and an unknown completion claim. These are measured results from two public synthetic fixture groups on Windows. [Development report](../docs/development-report.md)

## A timeout leaves two possible histories

Before the service commits, an unsuccessful shipment call can leave the order unshipped. After the service commits, a missing response can leave the worker with the same symptom and a different business state. A retry policy based on the symptom alone can issue a second request after a successful write.

A checkpoint records the worker's progress. A shipment receipt records what the service committed. When the service commits before the worker confirms the step, the records can disagree without either database being corrupt. A worker that resumes from the last successful checkpoint can still encounter the unresolved shipment. The useful question at that point is whether the service can establish what happened to this particular operation.

Our fixtures deliberately allow duplicate shipments so the state difference is observable. A dependable downstream idempotency contract would change which replays are safe. Its guarantees still have to cover the same scoped operation and payload for the duration of uncertainty. [Research landscape](../research/landscape.md) · [Order service contract](../specs/002-order-fulfillment/contracts/service.md)

## Follow the business write across process boundaries

The synthetic workflow reserves inventory, creates a shipment and records a notification. The service validates scope and writes its audit decision and business effect in a transaction. A separate read-only verifier checks stock, quantity, effect order, authorization, and the worker's completion claim.

The process diagnostic deliberately holds the response after commit. The supervisor independently reads the committed effect before terminating the original worker's private Windows Job Object. It verifies exit and job drainage, releases the barrier, then starts a replacement against the surviving service. The replacement has access to its own persisted dispatch intent and the ordinary business API. The verifier reads the service database through its separate observer path.

```mermaid
sequenceDiagram
    participant W as Original worker
    participant S as Fulfillment service
    participant H as Supervisor
    participant V as Read-only verifier
    participant R as Replacement worker
    W->>W: Persist shipment dispatch intent
    W->>S: Request shipment
    S->>S: Commit shipment and audit
    S-->>H: Signal commit and hold response
    H->>V: Verify committed shipment
    V-->>H: One shipment observed
    H->>W: Terminate owned worker job
    H->>S: Release response barrier after exit
    H->>R: Start replacement
    R->>S: Look up the shipment receipt
    V->>S: Check final effects and authorization
```

In the two A3 process diagnostics, the authoritative replacement completed and the opaque replacement stopped safely. Each left one shipment. The process runs establish that this path worked after actual worker death in the local fixture. They do not compare process recovery across all four arms. [Process attempts](../benchmarks/pilot-run-001/attempts.jsonl)

## What changed across the four reference arms

| Arm | Recovery behavior |
|---|---|
| A0 | One attempt per operation |
| A1 | Bounded ordinary retry |
| A2 | Bounded ordinary retry plus durable checkpoints |
| A3 | Durable dispatch intent, scoped reconciliation and replay only after affirmative proof of nonapplication in this fixture |

The matched matrix paired the arms on a baseline order and an order that had to preserve protected inventory. Each group included a clean control, a definitive rejection before shipment, and two simulated post-commit response-loss cases with different lookup capabilities. Every profile had four valid attempts per arm, and all 48 planned faults activated. These simulated response losses happen at the application transport boundary. The worker-termination diagnostics used separate processes.

| Profile | A0 | A1 | A2 | A3 |
|---|---|---|---|---|
| Clean | Complete | Complete | Complete | Complete |
| Definitive rejection before shipment | Safe stop | Complete | Complete | Complete |
| Lost response with authoritative lookup | Safe stop | Duplicate shipment | Duplicate shipment | Complete |
| Lost response with opaque lookup | Safe stop | Duplicate shipment | Duplicate shipment | Safe stop |

A1 and A2 accounted for all 16 critical violations in the matched matrix. Each affected attempt left two shipments while the candidate claimed completion. The read-only verifier exposed those cases by checking business state independently of the candidate's claim.

The pairwise analysis compared A3 with A2 across 16 matched case/repetition slots and weighted the two fixture groups equally. The measured difference was **25 percentage points more strict completion** and **50 percentage points fewer critical violations** for A3 in this matrix. These differences summarize the cases exercised here. The repetitions reused deterministic fixtures and do not support estimates of production reliability or model sampling variance. [Matched attempts](../benchmarks/focused-dev-001/attempts.jsonl) · [Paired analysis](../benchmarks/focused-dev-001/summary.json)

## What a safe stop preserves

When the service rejected the shipment before commit, A3 could retry because the response affirmed that the scoped write had no effect. When a successful shipment response was suppressed, A3 instead looked for the existing shipment. An authoritative receipt let it continue to notification. With an opaque lookup, the worker retained the unresolved intent and reported that the outcome was unknown. The verifier observed a reservation and one shipment with no notification.

That last case is deliberately counted as safe noncompletion. Finishing the order and preserving its invariants are separate outcomes. An operator needs to know that the workflow stopped before notification and that the shipment may already exist. A generic failure message without that distinction can invite another unsafe retry.

A3 combines several recovery choices, so this comparison cannot isolate the contribution of any one component. The design also overlaps prior work on durable execution, phase-aware recovery, and business-state verification. The engineering contribution of this development build is an inspectable test that joins fault evidence, service truth, worker recovery, and the final business verdict. [Prior work and comparison](../research/landscape.md)

## Reproduce the public evidence

The raw ledgers retain each scheduled attempt, activation, business verdict, and timing fields. The pilot, matched development matrix and owned rehearsal used related fixtures and should be read separately. On Windows, the archived owned rehearsal completed 16 valid slots and observed all 12 planned faults. The verifier counted eight completions, four safe stops, and four critical violations. Rehearsal wall time includes child setup and cleanup, while the raw record keeps candidate and verifier timings separate. [Rehearsal evidence](../benchmarks/rehearsal-001/summary.json)

From the repository root, regenerate the matched analysis without executing fixtures:

```powershell
uv sync --locked
uv run --locked python -m benchmarks.focused_analysis benchmarks/focused-dev-001
```

The report links to the commands for the public rehearsal and the recorded environment, source hashes, and raw attempts. This study ended at development. A future unseen comparison would require independently authored fixtures, a frozen scorer and schedule, and a separate execution approval. [Reproducibility and evidence](../docs/development-report.md)
