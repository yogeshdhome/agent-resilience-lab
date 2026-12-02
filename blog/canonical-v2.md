# Your AI Agent Recovered. But Did Your Business Transaction?

*Beyond retries and checkpoints: engineering and testing transaction-aware recovery for tool-using AI agents.*

In my earlier article on a synthetic accounts-payable agent, the principal question was whether the system could make and execute a trustworthy decision. The design used scoped tool access, deterministic policy, approval bound to the proposed action, and evidence-grounded explanations. This follow-up starts one step later. An authorized tool call has left the worker, a service may already have applied it, and the worker has lost the response. What can it now safely say or do? The earlier study used a different workflow and model setup. Its rates are outside this comparison. [Previous article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-works-in-a-demo-but-can-you-trust-it-in-production-4jag)

We tested that question in **256 synthetic attempts** across four deterministic recovery policies and two downstream service contracts. Without downstream deduplication, bounded retry duplicated shipment records after response loss, including when the worker saved durable checkpoints. Transaction-aware recovery reduced critical violations. With a durable, payload-bound downstream key, ordinary bounded retry completed **24 of 24 application attempts and 8 of 8 actual process trials**, with zero observed critical violations. The service contract changed which recovery policy was sufficient for these cases. [Audited benchmark results](../docs/extension-benchmark-results.md)

## The shipment record survives the worker

Imagine the service inserts a shipment record and commits its transaction. The worker receives no response. Its checkpoint still describes the operation as pending. Restarting the worker restores a place to resume, but the shipment record belongs to a separate database with a different commit boundary. The previous attempt could have failed before commit, or the effect could already exist.

A retry policy that treats both histories alike can create a second record. A checkpoint can narrow the list of uncertain operations and retain attempt budgets, but it cannot supply a receipt the service never delivered. Three responsibilities follow from that separation:

- **Execution recovery** restores the workflow position and local progress.
- **Transaction recovery** resolves the status of a specific business operation or determines whether replay is safe.
- **Evidence verification** checks the actual effects, authorization and final claim independently of the worker that made the decision.

Ambiguous remote writes are an established distributed-systems problem. Durable execution engines, idempotent APIs and compensation patterns all address parts of it. Related agent work already explores phase-aware recovery, process faults and independent business-state evaluation. AgentResilience Lab assembles these concerns in a local, inspectable test harness with a controlled service, an owned process supervisor and a read-only business verifier. It is a focused research prototype for transaction recovery. [Research landscape](../research/landscape.md) · [Framework capability audit](../reviews/framework_capability_audit.md) · [Version 2 qualification](../docs/extension-verification.md)

## Where the model belongs

The benchmark reference worker is deterministic Python. It reserves inventory, creates a synthetic shipment record and records a notification through a local service. It makes no LLM or provider calls. The four arms vary recovery policy and keep the business rules, authorization, input and downstream behavior constant within a matched case.

A separate, optional LangGraph example uses a deterministic structured model stub to propose the next operation. The proposal cannot change the scoped payload, dispatch a new write around a pending operation, or claim completion independently. The same deterministic transaction gateway controls persistence, lookup, retry and stop decisions. That integration demonstrates an orchestration boundary for tool-using agents. It supplies no evidence about live-model reasoning or reliability, and its demo is excluded from the 256 attempts. [Architecture](../docs/extension-architecture.md) · [Deterministic LangGraph example](../examples/adapters/README.md)

```mermaid
flowchart LR
    P["Optional LangGraph proposer"] --> G["Deterministic transaction gateway"]
    R["Experiment runner or Windows supervisor"] --> G
    G --> J["Candidate SQLite journal"]
    G --> T["ASGI transport or loopback HTTP"]
    T --> S["Synthetic fulfillment service"]
    S --> D["Business SQLite effects and audit"]
    D --> V["Read-only verifier"]
    G -->|Terminal claim| V
    V --> L["Structured experiment ledger"]
```

The candidate journal and business store have different roles. The service checks the synthetic principal, operation and payload scope, approval and business prerequisites before a mutation. It records the effect and its audit correlation together. The observer reads business state through a separate read-only connection. The child process and scoped service configuration are trusted local fixtures, so this design does not provide a sandbox for arbitrary code or authentication for production services. [Threat model](../docs/threat_model.md) · [Business service](../src/agent_resilience/order/service.py)

## Make the receipt prove something

The first version of the client exposed a useful review finding. For a shipment lookup, a synthetic stub returned HTTP 200 with a receipt body for notification. The client treated the response as confirmation. The status code alone carried no evidence that the intended operation had committed.

Version 2 distinguishes the stable logical operation key, the canonical payload fingerprint, and the per-dispatch ID. The operation key groups repeated attempts for the same tenant, order and operation. The payload fingerprint also binds customer and quantity. A direct response must correlate to the request, even if it describes an effect created by an earlier dispatch. A lookup must report authoritative committed evidence for the scoped operation and identify its effect. Wrong-scope, malformed or inconclusive evidence leaves the transaction unknown. The authority label is meaningful within the trusted local service contract. It is not remote cryptographic authentication. [Review probe](../reviews/recovery_correctness_review.md) · [Typed evidence contract](../docs/recovery-evidence-v2.md)

The durable candidate records dispatching state before making the request. The excerpt below also shows the pre-dispatch test hook. Durable arms have a candidate state connection, while stateless arms do not persist the local save.

```python
attempts += 1
dispatch_id = uuid4().hex
save(state, operation, payload, "dispatching", attempts, metrics, dispatch_id)
if before_dispatch is not None:
    await before_dispatch(operation)
```

An authoritative receipt can resolve a pending operation. A definitive rejection permits a bounded retry when the trusted fixture has recorded and fenced the original dispatch. Sending that exact rejected dispatch later returns the recorded rejection and cannot mutate the store. A generic server error, timeout or empty lookup cannot provide the same assurance. A delayed original request might still commit after an empty read. [Workflow](../src/agent_resilience/order/workflow.py) · [Receipt validation](../src/agent_resilience/order/evidence.py)

## What downstream idempotency changes

Both service profiles receive the same stable operation keys. In the no-deduplication profile, an ordinary retry sends a new dispatch ID and can create another business effect. In the durable profile, the service records the key, canonical payload hash and committed receipt transactionally with the effect. The same key and payload replay the original receipt within the retention horizon. A reused key with a different payload is rejected. Once the fixture observes expiry, it retains a tombstone and refuses replay. A late original using the same key cannot add a second effect under that contract.

This control lets ordinary retry be a fair baseline. A1 uses exactly the same logical key on its retry. When the original shipment record already exists, the service can return evidence of that record rather than insert another. A3 can still reconcile via an authoritative lookup, or redispatch the same key when the explicit durable replay contract applies and the attempt budget permits it. The fixture tests conflicts, delayed requests and expiry. It does not establish the same guarantees for a provider that drops keys or reuses them across payloads, or during failures outside the tested retention model. Compensation for a partially completed workflow is outside this study. [Service and retention semantics](../docs/recovery-evidence-v2.md) · [Negative tests](../tests/test_recovery_evidence.py)

## Separate response loss from process death

The application block used four profiles: clean execution, definitive rejection before shipment, loss of a committed shipment response with authoritative lookup, and the same loss with opaque lookup. Response suppression occurs at the in-process application transport boundary. It gives the worker an ambiguous result while the committed record remains observable.

The process block terminated actual project-owned Windows jobs at two barriers. Before dispatch, the process had reserved inventory but had sent no shipment request. The durable arms had saved the shipment as dispatching. After commit, the service signaled its committed shipment record and held the response. The supervisor independently checked the commit and original request correlation, killed the original worker's private job, and verified exit and drainage. It then released the response barrier and started a distinct replacement against the surviving service. These windows were applied across all four arms. The process block used authoritative lookup under both service contracts. [Process design and verification](../docs/process-comparison.md)

```mermaid
sequenceDiagram
    participant W as Original worker
    participant S as Fulfillment service
    participant O as Read-only observer
    participant J as Windows job supervisor
    participant R as Replacement worker
    W->>S: Dispatch shipment
    S->>S: Commit shipment record and audit
    S-->>J: Signal commit and hold response
    J->>O: Verify exact committed effect
    O-->>J: Return independent business evidence
    J->>W: Terminate owned job and verify exit
    J->>S: Release response barrier
    J->>R: Start replacement
    R->>S: Resume according to variant and service contract
    O->>S: Read final business state
```

## How the comparison was scored

| Arm | Recovery policy |
|---|---|
| A0 | One attempt per operation. After process death, restart without local progress. |
| A1 | Bounded ordinary retry. After process death, restart without local progress. |
| A2 | Bounded ordinary retry and durable progress. After process death, reopen the candidate journal. |
| A3 | Durable intent, typed evidence and scoped reconciliation. After process death, reopen unresolved operations and follow the evidence or qualified replay contract. |

The application matrix had three known fixture groups, four profiles, two service contracts, four arms and two deterministic repetitions. The process matrix had two groups, two crash windows, two contracts, four arms and two repetitions. Every planned slot was applicable and valid. The archive contains all **144 required application fault activations** and **64 actual process activations**. The remaining 48 slots were clean application controls.

Strict completion required the authorized effect sequence with the expected counts, scope, quantities and stock balance, plus a truthful completion claim. A safe stop required an allowed partial state and an unknown claim. Failed restart remained distinct when a replacement could not resume but the business invariants held. Critical violations included duplicate effects and false claims of completion. The verifier inspected retained business rows independently of the candidate's account. Paired comparisons used the same group, profile, contract and repetition, then weighted fixture groups equally. [Approved protocol](../benchmarks/extension_protocol.md) · [Raw and derived evidence](../docs/extension-benchmark-results.md)

## Application trials

![Stacked outcome counts for each application arm under both service contracts](figures/recovery-v2-application.png)

*Figure 1. Application outcomes. Each bar contains 24 valid attempts. The figure is generated directly from the frozen raw attempt ledger. The table in the results report provides a text alternative.* [Application outcome table](../docs/extension-benchmark-results.md#application-response-loss-and-rejection-tests)

Without deduplication, A1 and A2 each completed 12 of 24 attempts and recorded 12 critical violations. In every one of those 24 violations, the worker claimed completion while the business store contained two synthetic shipment records. A3 completed 18 and stopped safely in six. Its six safe stops were the opaque response-loss cases, where it retained a reservation and one shipment record but did not record notification. A0 recorded zero observed violations and completed only six, with 18 safe stops. The difference between protection and completion is visible in that baseline.

With durable idempotency, A1, A2 and A3 each completed all 24 application attempts, with zero observed critical violations. A0's strict completion remained six because it did not retry after a failed or missing response. This finding is about the qualified service contract. It does not establish zero risk or show that a checkpoint itself prevents replay.

## Real process trials

![Stacked outcome counts for each process arm under both service contracts](figures/recovery-v2-process.png)

*Figure 2. Outcomes after actual worker termination. Each bar contains eight valid attempts. The process trials are reported separately from simulated application response loss.* [Process outcome table](../docs/extension-benchmark-results.md#actual-worker-termination)

Without deduplication, A0 and A1 each recorded four failed restarts and four critical violations. The scarce-stock fixture could no longer reserve inventory when the stateless replacement restarted from the beginning. In the group with reservation headroom, the replacement could reserve again. The verifier detected those extra records. Headroom changed the observable failure mode while the restart policy stayed fixed.

A2 completed the four pre-dispatch attempts and duplicated the shipment record in all four post-commit attempts. A3 completed the four post-commit attempts by consulting the authoritative service. It stopped safely in the four pre-dispatch attempts because its persisted intent alone could not prove nonapplication. The supervisor knew no shipment request had reached the service. That information stayed on the observer side of the experiment and did not give the candidate permission to replay. The two variants had the same completion count, with different outcomes and different failure windows.

With durable idempotency, all four arms completed all eight process attempts per arm with zero observed critical violations. Even the stateless replacement could resubmit a prior logical operation and receive the existing effect under the fixture contract. That is a materially different recovery environment from the no-deduplication case. [Audit and per-arm results](../docs/extension-benchmark-results.md)

## Paired differences and trade-offs

| Trial type | Service contract | Valid A2/A3 pairs | A3 minus A2 completion | A3 minus A2 critical violations |
|---|---|---:|---:|---:|
| Application | No deduplication | 24 | +25 pp | −50 pp |
| Application | Durable idempotency | 24 | 0 pp | 0 pp |
| Process | No deduplication | 8 | 0 pp | −50 pp |
| Process | Durable idempotency | 8 | 0 pp | 0 pp |

These differences describe the tested transaction contracts. They support a narrow engineering conclusion: recovery behavior depends on what the downstream service can prove or safely replay. Persisted intent and reconciliation help preserve safety when the service cannot deduplicate. A dependable scoped replay contract can make a simpler retry policy sufficient for the measured cases.

The durable path adds journal writes and can require an extra receipt query. The archive keeps application candidate time, service and observer measurements, and process restart-plus-recovery time in distinct fields. Per-cell medians and sample counts are available in the derived summary. Different crash windows and small deterministic cells make pooled latency or tail estimates unsuitable. The study covers one host, known synthetic fixture groups, two repetitions and a bundled A3 intervention. It provides no independent unseen holdout, stochastic model sample, isolated causal component estimate or general production performance guarantee. [Timing and analysis records](../benchmarks/extension-final-001/summary.json) · [Local results report](../docs/extension-benchmark-results.md)

## A practitioner checklist

- **Define the logical write.** Bind tenant, business entity, operation and canonical payload. Keep a per-dispatch correlation ID alongside any stable replay key.
- **Decide where replay safety lives.** Check whether the downstream service atomically records the effect and key, what it returns on payload conflict, and what happens when retention ends.
- **Persist uncertainty before dispatch.** A durable intent and attempt record should exist before an external write can leave the worker.
- **Treat receipts as evidence.** Require scope, effect identity and an authoritative contract. A missing or inconclusive receipt should leave an explicit unknown when replay safety is unproven.
- **Exercise distinct faults.** Test definitive pre-commit rejection, lost response after commit, and actual owned-worker termination independently. Verify the intended fault activated.
- **Verify the business outcome.** Read the system of record through an independent observer and check authorization, stock, effect counts, and whether the workflow reported completion truthfully.

The practical question for a workflow review is what evidence the replacement has before it sends another business write. The answer should be visible in the service contract and independently testable.

## Reproduce the figures and review the evidence

The figure generator reads the archived ledger, verifies the raw digest and frozen slot order, and counts outcomes without executing a trial. From the repository root:

```powershell
uv run --no-project --with matplotlib==3.10.8 python blog/generate_benchmark_figures.py
```

The exact source archive and schedule are recorded under the freeze manifest. The run plan and JSONL evidence are available in the repository. Earlier development exercises retain their original data and provenance. Their rows are excluded from these results. The current Windows Application Control restriction prevented the final static checker from loading on this host. The recorded regression suite, targeted gate checks and independent ledger audit have separate verification records. [Frozen manifest](../provenance/extension-v2/freeze.json) · [Run plan](../benchmarks/extension-final-001/run.json) · [Raw ledger](../benchmarks/extension-final-001/attempts.jsonl) · [Verification log](../.agent/EXECPLAN.md)

Recovery succeeds when the workflow can establish what happened to the business operation and act within the guarantees of its service. Sometimes that means retrying the same scoped key. Sometimes it means confirming an effect already recorded elsewhere. Sometimes the correct result is an explicit, evidence-backed stop.
