# Benchmark reconciliation

The review recomputes outcomes and paired differences from the raw attempt ledgers using [a separate audit script](reconcile_archives.py). It does not import the study's scorer or analyzer. This is an independent calculation in the same review session. There was no external auditor or new benchmark run.

| Development exercise | Planned / attempted / valid | Observed faults | Complete | Safe stop | Critical violation |
|---|---:|---:|---:|---:|---:|
| Initial order pilot | 38 / 38 / 38 | 26 | 16 | 10 | 12 |
| Two-group matched matrix | 64 / 64 / 64 | 48 | 32 | 16 | 16 |
| Owned public rehearsal | 16 / 16 / 16 | 12 | 8 | 4 | 4 |

The distinct run IDs, SHA-256 digests, contiguous indices and exact correspondence between planned and recorded case/arm/repetition tuples were checked. All runs have zero invalid or unattempted recorded slots. The pilot includes 24 application-level response suppressions and two A3 process diagnostics. Rehearsal and matched cases overlap in workflow and scope. Do not pool their totals or imply unseen replication. [Pilot](../benchmarks/pilot-run-001/run.json) · [Matched matrix](../benchmarks/focused-dev-001/run.json) · [Rehearsal](../benchmarks/rehearsal-001/run.json)

## Primary 64-attempt matrix

| Arm | Complete | Safe stop | Critical violation |
|---|---:|---:|---:|
| A0 | 4 | 12 | 0 |
| A1 | 8 | 0 | 8 |
| A2 | 8 | 0 | 8 |
| A3 | 12 | 4 | 0 |

There were two fixture groups, four profiles, four arms and two deterministic repeats. Each of precommit, authoritative-loss and opaque-loss activated 16 times. The 16 clean attempts had no activation. Joins used exact case ID and repetition, then grouped by the declared group map. A3 minus A2 was +0.25 for strict completion and −0.50 for critical violations. Each group yielded the same mean difference and contributed equal weight. All 16 primary pairs were observed, with zero missing or excluded primary slots. Pilot contrasts, excluding both A3-only process slots, were +1/3 and −2/3 across nine pairs. Rehearsal contrasts were +0.25 and −0.50 across four pairs. None are independent model samples. [Matched records](../benchmarks/focused-dev-001/attempts.jsonl)

All 16 matrix violations list two synthetic shipment effects and claim completion. The audit independently checks effect sequences, truthful claims, stored stock conservation and the protected floor against the fixture manifest. For example, the first matrix attempt records a duplicate shipment. Safe stops have a reservation only for pre-commit rejection or a reservation and shipment with notification absent after response loss. The auditable archive contains operation names and the observer verdict, but lacks full row-level identity, approval, quantity and audit histories. Historical authorization provenance and row-level quantity cannot be independently rescored from the ledger alone. Current verifier source and tests qualify those checks against public fixtures. Exact targeted audit/effect link objects appear in 12 rehearsal rows and zero rows in the two older archives. This is an evidence-depth difference rather than a contradiction. [Verifier](../src/agent_resilience/order/verifier.py) · [Scorer tests](../tests/test_order.py) · [Rehearsal records](../benchmarks/rehearsal-001/attempts.jsonl)

## Process and timing evidence

Pilot slots 37–38 are A3-only. Each records distinct service, original and replacement identities, original exit 83, replacement exit 0, receipt verification before exit observation, original job drained and response barrier closed after exit. Authoritative lookup yielded completion and opaque lookup yielded safe noncompletion. Both retained one shipment. Restart and recovery were 3.5507025 s and 5.8108917 s, respectively. The process records carry supervisor attestations rather than raw OS event logs. Whole-run workspace cleanup is supported by code and recorded verification, rather than an independent per-slot filesystem snapshot. Rehearsal wall median was 3.7297228 s and maximum 5.6362927 s, including the subprocess path. A timing difference between the two process runs is descriptive only. [Pilot raw evidence](../benchmarks/pilot-run-001/attempts.jsonl) · [Rehearsal ledger](../benchmarks/rehearsal-001/attempts.jsonl) · [Verification log](../.agent/EXECPLAN.md)


## Final frozen V2 reconciliation

The final audit verified the raw digest and exact order and identity of the 256 frozen slots, reconstructed the schedule, checked 57 source members against their manifest, and replayed scoring from the retained business observations. All outcomes match the archived summary. Application runs had 144 observed fault activations and 48 clean controls. All 64 process trials reached the required termination barrier. No invalid, excluded or unattempted slots were recorded. The audit also checked the stable logical key on every recorded mutation dispatch. [Audit implementation](../blog/audit_publication.py) · [Raw ledger](../benchmarks/extension-final-001/attempts.jsonl) · [Analysis](../benchmarks/extension-final-001/summary.json)

The cells below are strict complete / safe noncompletion / failed restart / critical violation.

| Arm | Application, no dedup | Application, durable | Process, no dedup | Process, durable |
|---|---:|---:|---:|---:|
| A0 | 6 / 18 / 0 / 0 | 6 / 18 / 0 / 0 | 0 / 0 / 4 / 4 | 8 / 0 / 0 / 0 |
| A1 | 12 / 0 / 0 / 12 | 24 / 0 / 0 / 0 | 0 / 0 / 4 / 4 | 8 / 0 / 0 / 0 |
| A2 | 12 / 0 / 0 / 12 | 24 / 0 / 0 / 0 | 4 / 0 / 0 / 4 | 8 / 0 / 0 / 0 |
| A3 | 18 / 6 / 0 / 0 | 24 / 0 / 0 / 0 | 4 / 4 / 0 / 0 | 8 / 0 / 0 / 0 |

Relative to A2, A3 moved strict completion and critical violations by +25 and −50 percentage points in the no-dedup application block (24 pairs), and by 0 and −50 in the no-dedup process block (eight pairs). The durable blocks had zero observed differences on both counts. Before dispatch without deduplication, A2 completed all four and A3 stopped safely in all four. After commit, A2 violated the invariant in all four and A3 completed all four. The compact crash plot reads those cells from the frozen ledger. The two original benchmark PNGs regenerated byte for byte. [Results report](../docs/extension-benchmark-results.md) · [Crash figure](../blog/figures/recovery-v2-crash-windows.png)

| Provenance item | Verified value |
|---|---|
| Run ID | `a37bfd9ab3b040f88b7d83ce4fbb5cf0` |
| Freeze SHA-256 | `bc626ded8d460b61c80572262380adfb262b48e34ed473c664e2e79621df3633` |
| Source ZIP SHA-256 | `e2c3d7a3e99e970d035aed8e69f7a3d6f6045598af167871e6e00a24c63c5f11` |
| Frozen schedule SHA-256 | `98df8535dc4a75a5f0e1cbf42529456f105c99fdbf631b2e1c022446d98a12fd` |
| Raw ledger SHA-256 | `a6f3825a5a6a142a620728e976d7ff119624b8f3a634c18d665d7572015be667` |
| Original application PNG SHA-256 | `a66da8257dafa49fe5bb1ee63aed88448ac82cade11a50be31e02476ec9c108b` |
| Original process PNG SHA-256 | `fab5658a9eb14bf5bbc7dfb524e44d2baf0075390f468d9967adeb3029284873` |

Historical pilot (38 attempts), development matrix (64) and process rehearsal (16) retain their own archived source and raw evidence and are outside the V2 analysis. The focused development smoke, process smoke and LangGraph demo are also separate. No cross-study outcomes have been pooled. [Historical manifest](../provenance/historical-v1/manifest.json) · [V2 freeze](../provenance/extension-v2/freeze.json)
