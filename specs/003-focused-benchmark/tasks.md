# Implementation tasks — Focused transaction-recovery benchmark

Use public fixtures or generated non-holdout inputs throughout implementation and testing. This task list does not authorize release or execution of sealed cases.

The user approved a development-only report on 2026-11-30. T306 operational qualification and T311 custody and freeze are deferred. The existing task descriptions preserve the conditions for resuming holdout work.

## Phase 1 — Public fixture and evidence qualification

- [x] T301 Implement strict released-case and expectation contracts in benchmarks/holdout_contracts.py, reusing src/agent_resilience/order/fixture.py. Reject unsupported constraints, external paths and endpoints, and inconsistent inventory/profile joins. Test with public fixtures in tests/test_holdout_contracts.py. FR-001, SC-001.
- [x] T302 Extend src/agent_resilience/order/cli.py and verifier.py to correlate the exact dispatch, rejection, commit and suppressed response. Assert A3 replay occurs only after scoped definitive nonapplication. Test clean, pre-commit, authoritative and opaque loss across the reference arms. FR-002, FR-004, FR-005.
- [x] T303 Add independent scorer mutation tests in tests/test_order.py for duplicate effects, wrong scope or quantity, stock violations, false completion and invalid safe stops. Keep expected outcomes outside candidate inputs. FR-006, SC-003.

## Phase 2 — Schedule, gate and supervision

- [x] T304 Implement a deterministic schedule compiler in benchmarks/holdout_schedule.py for 12 groups, four profiles, five repeats and explicit exclusions. Test the full 960-slot count, 240 primary pairs, preserved indices on secondary exclusion, and seeded golden ordering. FR-002, FR-003, SC-001.
- [x] T305 Implement read-only freeze readiness and manifest validation in benchmarks/holdout_freeze.py. Bind custody attestation, inventory, committed released bytes, schedule, seeds, locked environment, limits and runner/scorer/analysis artifacts. Check artifact drift with test fixtures. FR-007.
- [ ] T306 Implement digest-bound approval and pre-dispatch validation in benchmarks/holdout_runner.py. Verify provenance from the reviewer rather than accepting a self-issued approval record. Fail before protected input access without approval; on authorized release, reject byte or schema mismatches before the first attempt. Test denied approval, wrong digest, scope mismatch, missing provenance, swapped buffers and no-dispatch failure in tests/test_holdout_gate.py. FR-007.
- [x] T307 Qualify one-slot owned supervision and persisted accounting using src/agent_resilience/windows_job.py where supported. Test the proposed 20-second limit, 40 calls, 12 mutation dispatches, two attempts per operation, single-attempt A0, and 2 MiB record limit. Test output failure, verified cleanup and blocked unsafe ownership in tests/test_holdout_runner.py. FR-001, FR-002, FR-007.

## Phase 3 — Ledger, analysis and operational review

- [x] T308 Preserve one append-only attempt per scheduled index and bind each row to the freeze digest in benchmarks/holdout_runner.py. Test interruption, duplicate rows, corrupt records, exclusions, missing activation and preservation of adverse outcomes. FR-003, FR-005, SC-002, SC-003.
- [x] T309 Extend benchmarks/focused_analysis.py with per-group results, both primary endpoints, denominator reconciliation, missingness bounds and the proposed deterministic paired group bootstrap. Test equal weighting, missing pairs, fixed-seed reproducibility and exclusion of crash-only diagnostics. FR-006, SC-002, SC-004.
- [x] T310 Update specs/003-focused-benchmark/quickstart.md with verified public commands. Run a public end-to-end rehearsal and audit hashes, counts, timing comparability and limit headroom. Run the relevant pytest, Ruff and mypy checks and record failures as well as passes. SC-002–SC-004.
- [ ] T311 Obtain independent custodian provenance and opaque inventory. Run preflight, qualify the declared group constraints against the runner contract, then present the exact freeze digest, unresolved limitations and separate execution approval request. Keep payloads sealed until approval and authorized release. FR-007, SC-001.

## Dependency order

T301 precedes T302 and T303. T304 and T305 may proceed alongside public scorer qualification. T304 and T305 precede T306. T306 and T307 precede T308. T308 precedes T309 and T310. The custodian handoff may proceed in parallel. A real freeze under T311 requires a qualified runner, a successful public rehearsal and reviewed custody evidence. Holdout execution is a separate approved milestone.

## Development-only closeout

- [x] T312 Audit public run hashes, schedules, outcomes and paired analysis, and deliver the [development report](../../docs/development-report.md).
