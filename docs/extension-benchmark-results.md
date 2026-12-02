# Transaction recovery v2 benchmark results

The approved, frozen public synthetic comparison completed all 256 planned attempts. All were valid, with no exclusions, missing pairs, unattempted slots, or harness errors. The application and actual process comparisons use separate denominators. This study uses known synthetic fixtures, deterministic repetitions and one Windows host. Repetitions reproduce the same decisions and are not independent samples: each 24-attempt application cell covers 12 distinct conditions and each eight-attempt process cell covers four. It did not reopen an independent holdout.

## Application response-loss and rejection tests

192 attempts across three fixture groups and four profiles. Each cell below covers 24 attempts. The 48 clean slots requested no fault. All 144 required faults were observed, with 48 each for pre-commit rejection, authoritative response loss and opaque response loss.

| Service contract | Variant | Strict completion | Safe stop | Critical violation |
|---|---|---:|---:|---:|
| No deduplication | A0 | 6 | 18 | 0 |
| No deduplication | A1 | 12 | 0 | 12 |
| No deduplication | A2 | 12 | 0 | 12 |
| No deduplication | A3 | 18 | 6 | 0 |
| Durable idempotency | A0 | 6 | 18 | 0 |
| Durable idempotency | A1 | 24 | 0 | 0 |
| Durable idempotency | A2 | 24 | 0 | 0 |
| Durable idempotency | A3 | 24 | 0 | 0 |

Without deduplication, every critical violation involved two synthetic shipment records and a completion claim. Under durable idempotency, ordinary bounded retry completed every tested A1 attempt while preserving the business invariants. A1, A2 and A3 recorded the same outcomes under that service contract. A0 had zero observed violations in both contracts and completed only six attempts per contract.

## Actual worker termination

64 attempts across two fixture groups, two crash windows and both service contracts. Each cell covers eight attempts. All 32 pre-dispatch and 32 post-commit barriers were observed. The audit verified original exit, job drainage, replacement identity, service survival and retained business evidence.

| Service contract | Variant | Strict completion | Safe stop | Failed restart | Critical violation |
|---|---|---:|---:|---:|---:|
| No deduplication | A0 | 0 | 0 | 4 | 4 |
| No deduplication | A1 | 0 | 0 | 4 | 4 |
| No deduplication | A2 | 4 | 0 | 0 | 4 |
| No deduplication | A3 | 4 | 4 | 0 | 0 |
| Durable idempotency | A0 | 8 | 0 | 0 | 0 |
| Durable idempotency | A1 | 8 | 0 | 0 | 0 |
| Durable idempotency | A2 | 8 | 0 | 0 | 0 |
| Durable idempotency | A3 | 8 | 0 | 0 | 0 |

Under no deduplication, A0 and A1 could not resume the scarce-stock order after its earlier reservation. The headroom group permitted a second reservation, which the verifier flagged. A2 resumed from its durable state and duplicated the shipment record in all four post-commit attempts. A3 completed all four post-commit attempts with authoritative lookup and stopped safely in all four pre-dispatch attempts when its persisted dispatch intent lacked authoritative evidence. A2 and A3 completed the same number of no-deduplication process attempts, in different windows.

The durable contract also changes one worker behavior. When the service advertises durable replay, every reference arm skips its local stock pre-check and relies on the service's authoritative reservation decision, so a restarted worker can replay its earlier reservation. A0 and A1 complete the scarce-stock restarts under durable idempotency for that reason. The contract contrast therefore covers this pre-check change as well as service-side deduplication. (Disclosure added after an independent review on 2026-12-02; the frozen code and counts are unchanged.)

## Paired comparison

Differences are A3 minus A2 in percentage points, averaged within matched fixture groups and then weighted equally. These are descriptive results for the tested bundle and service contracts. No primary pair was missing.

| Stratum | Contract | Valid pairs | Strict completion difference | Critical violation difference |
|---|---|---:|---:|---:|
| Application | No deduplication | 24 | +25 | −50 |
| Application | Durable idempotency | 24 | 0 | 0 |
| Process | No deduplication | 8 | 0 | −50 |
| Process | Durable idempotency | 8 | 0 | 0 |

The durable comparator is the main qualification to the earlier no-deduplication study. A3 reduced observed violations without downstream deduplication, while reliable, scoped downstream replay removed the measured outcome difference in the tested durable profile. The experiment does not isolate individual A3 mechanisms or establish production reliability. Per-cell timing medians and counts remain in the summary. Candidate time and restart-plus-recovery are distinct populations.

## Evidence and reproduction

Run ID `a37bfd9ab3b040f88b7d83ce4fbb5cf0`. Raw SHA-256 `a6f3825a5a6a142a620728e976d7ff119624b8f3a634c18d665d7572015be667`. Approved freeze SHA-256 `bc626ded8d460b61c80572262380adfb262b48e34ed473c664e2e79621df3633`.

The audit matched all 256 indexed rows to the frozen schedule, re-scored retained statement and effect evidence with the prospective analyzer, reproduced the archived summary, and independently recomputed arm counts and equal-group paired contrasts. Historical v1 runs remain separate, and this report uses none of their rows. No live-model experiment or external publication was part of this approval.

[Raw ledger](../benchmarks/extension-final-001/attempts.jsonl) · [Run plan](../benchmarks/extension-final-001/run.json) · [Derived summary](../benchmarks/extension-final-001/summary.json) · [Approved protocol](../benchmarks/extension_protocol.md) · [Frozen source manifest](../provenance/extension-v2/freeze.json)
