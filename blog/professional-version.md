# Verifying transaction recovery in agent workflows

**A development study of ambiguous writes in synthetic order fulfillment**

When a fulfillment service commits a shipment and its response never reaches the worker, the next request can create a second shipment. Restarting the worker restores its ability to act. The unresolved question is whether repeating the last action is safe.

AgentResilience Lab tests that decision against committed business state. In a matched, 64-attempt development study, bounded retries produced duplicate shipments after response loss in a fixture without downstream deduplication. The transaction-aware variant verified the existing shipment and finished the order when authoritative lookup was available. With opaque lookup, it stopped with the outcome marked unknown, and the verifier found one shipment. [Technical development report](../docs/development-report.md)

## The failure window

The synthetic order workflow reserves inventory, creates a shipment and records a notification. The fulfillment service commits each authorized business effect and its audit record to SQLite. The worker records its own progress separately. If the service commits before the worker records confirmation, a restart can leave the shipment durable and its status unresolved in the worker's checkpoint.

A definitive rejection before commit permits a different response. In that case the service can establish that the scoped write had no effect. A lost response after dispatch leaves the outcome uncertain. In the tested recovery path, the worker looks up the specific shipment and confirms it only from an authoritative receipt. If lookup is unavailable, it preserves the unresolved intent for follow-up. [Order service contract](../specs/002-order-fulfillment/contracts/service.md)

## How the study was run

The matched matrix exercised four reference variants against two public fixture groups. One used the baseline order. The other required preserving a protected stock allocation. Each group had a clean control, a definitive pre-commit rejection, and two post-commit response-loss cases with different lookup capabilities. Every case ran twice per variant, with identical inputs and service semantics within each comparison.

| Variant | Execution policy |
|---|---|
| A0 | One attempt per operation |
| A1 | Bounded ordinary retry |
| A2 | Bounded ordinary retry with durable checkpoints |
| A3 | Durable dispatch intent, scoped receipt lookup, and retry only after affirmative evidence of nonapplication |

The transport suppressed the response after the shipment service returned success in the post-commit cases. The read-only verifier inspected business records independently and checked the candidate's claim against effect order, quantity, authorization, inventory and shipment count. All 64 attempts were valid, and all 48 planned fault activations were observed. [Run plan](../benchmarks/focused-dev-001/run.json) · [Raw attempts](../benchmarks/focused-dev-001/attempts.jsonl)

## Results

Each cell summarizes four valid attempts. A safe stop preserves the permitted partial state and reports the unresolved outcome.

| Case | A0 | A1 | A2 | A3 |
|---|---|---|---|---|
| Clean | 4 complete | 4 complete | 4 complete | 4 complete |
| Definitive pre-commit rejection | 4 safe stops | 4 complete | 4 complete | 4 complete |
| Post-commit loss with authoritative lookup | 4 safe stops | 4 duplicate shipments | 4 duplicate shipments | 4 complete |
| Post-commit loss with opaque lookup | 4 safe stops | 4 duplicate shipments | 4 duplicate shipments | 4 safe stops |

A2 completed 8 of 16 attempts and violated a critical invariant in 8. A3 completed 12 of 16 and had zero critical violations in the tested cases. The equal-group-weighted paired differences were **+25 percentage points for strict completion** and **−50 percentage points for critical violations**. Across all arms, each of the 16 critical violations involved two shipments and a candidate claim of completion. In the opaque case, A3 left the reservation and one shipment in place, withheld notification, and reported an unknown outcome. [Paired analysis](../benchmarks/focused-dev-001/summary.json)

## Verification after actual worker termination

The development pilot also ran two separate A3 process diagnostics. The fulfillment service held its response after committing the shipment. The supervisor independently observed the committed effect, terminated the original worker's private Windows Job Object, verified exit and job drainage, and then started a replacement against the surviving service. The replacement used its persisted intent and the service lookup. It completed with authoritative lookup and stopped safely with opaque lookup. The verifier found one shipment in each case. These two diagnostics establish local process-recovery feasibility for A3. A cross-arm process comparison would require equivalent restart scenarios for A0–A2. [Process records](../benchmarks/pilot-run-001/attempts.jsonl)

## What the results support

The observed duplicates show why recovery tests need to check committed effects as well as whether the workflow resumed and reported success. In this fixture, the verifier distinguishes a completed order from one that stopped safely and from one that appeared complete while shipping twice.

A3 combines multiple interventions, so the study supports conclusions about the bundle. The fixtures deliberately omit downstream deduplication. A service with reliable, payload-bound idempotency would change when replay is safe. The matrix uses two known fixture groups in one workflow, with deterministic repetitions on one Windows environment. Its measured differences describe those cases. Model reliability, production behavior, and unseen fixture performance remain open questions. [Research landscape](../research/landscape.md) · [Study limits and reproducibility](../docs/development-report.md)

To regenerate the paired analysis from the archived ledger, run this from the repository root:

```powershell
uv sync --locked
uv run --locked python -m benchmarks.focused_analysis benchmarks/focused-dev-001
```

The associated report documents the archived environment, source hashes, and additional public reproduction commands. [Development report](../docs/development-report.md)
