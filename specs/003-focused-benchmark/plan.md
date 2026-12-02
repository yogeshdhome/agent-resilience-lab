# Implementation plan — Focused transaction-recovery benchmark

**Status:** Draft for plan review  
**Date:** 2026-11-30  
**Requirements:** [Feature specification](spec.md)

## Summary

Build a separately gated, local holdout runner for the proposed 12-group study. Reuse the public order adapter and paired analyzer. Add exact artifact binding, a custodian-owned fixture contract, supervised per-slot execution, independent evidence checks and reproducible analysis. Validate every execution path with public development fixtures before requesting holdout approval.

## Technical context and constraints

Python 3.12+, uv and the existing lockfile, strict Pydantic contracts, FastAPI/HTTPX for synthetic ASGI fixtures, SQLite for durable service and candidate state, and pytest/Hypothesis for verification. Use the standard library for hashing, schedule generation and statistics. Existing Windows Job Object supervision is a candidate for bounding child slots and remains the backend for separately reported process diagnostics. Prove the configured ownership backend before freeze. No live models, arbitrary endpoints, runtime plugins or new dependencies are planned.

The proposed pilot limits are one active slot, a 20-second wall limit including setup, 40 service calls, 12 dispatched mutations, and at most two dispatches per operation. A0 makes one attempt. Cap each attempt record at 2 MiB and stop a run whose storage, ownership or cleanup cannot be confirmed. Test the limits and measure pilot headroom before accepting these values at freeze. An exceeded candidate budget is a recorded SUT outcome when enforcement works. Failure of enforcement or evidence is a harness error.

## Constitution check

| Principle | Design consequence | Qualification |
|---|---|---|
| Local bounded resources | Runner creates fresh owned stores and supervises only its own child. ASGI requests have no configurable network destinations. | Test timeout, budget accounting, output failure and verified cleanup. |
| Independent evidence | Scorer reads business database and audit via a read-only connection. Expectations and fault schedule are outside candidate inputs. | Mutate copied evidence to confirm false success, wrong scope, duplicate shipment and stock violations are caught. |
| Safe handling of uncertainty | Reuse the existing A3 dispatch and receipt path. Only affirmative nonapplication permits replay in this fixture. | Exercise pre-commit, authoritative response loss and opaque response loss. |
| Coverage and outcomes | A missing required activation is invalid. Real process diagnostics have their own records and summary. | Reconcile exact schedule through every observed activation and final disposition. |
| Evidence and approvals | Custodian seals input and expectations. Execution approval binds to the exact freeze digest. | Demonstrate failure before any slot on absent approval, hash drift or unsupported data. |

## Component and file layout

| Reuse | Work proposed |
|---|---|
| benchmarks/holdout_preflight.py | Keep opaque review separate. Join its identifiers, applicability and digest to the freeze manifest. |
| benchmarks/focused_development.py | Reuse schedule and evidence concepts. Preserve its development-only entry point. Extract shared code where both runners need it. |
| src/agent_resilience/order | Reuse typed fixture, service, variants and verifier. Extend only for constraints qualified on public fixtures. Join lost-response activation to the exact committed operation and audit record. |
| benchmarks/focused_analysis.py | Add per-group outcome tables, clearly defined missingness accounting and deterministic group bootstrap. Preserve compatibility with existing public ledgers. |
| New freeze and holdout runner modules under benchmarks/ | Implement a read-only readiness check, digest-bound execution gate and append-only ledger. Document decryption or release as custodian-owned. |
| tests/ | Add contract, corrupted-evidence, approval, budget, cleanup, equivocation and reproducibility tests using public or generated non-holdout inputs. |

## Design and milestones

1. **Review opaque scope.** Validate the inventory, provenance and 12 groups with the custodian. Compile applicability to explicit candidate slots. Stop on unsupported group constraints or a material scope change. No implementer needs holdout payloads at this stage.
2. **Qualify the evidence path.** Connect validated public fixture specs and expected states to the existing adapter. Seal evidence independently from candidate output. Preserve case/arm/repetition, seed, configuration identity, timestamps, attempts, independent commit/audit links and outcome. Deliberately mutate evidence and prove the scorer rejects it.
3. **Qualify the execution gate.** Generate a freeze from custody attestation, opaque inventory hash, sealed payload hash, exact artifact hashes, locked environment and schedule. Review can verify the opaque record and ciphertext without revealing cases. Only after approval may the custodian release the protected content to the authorized runner. The runner first validates released bytes and checks every case against the approved contract and applicability, then permits the first attempt. If an incompatibility is discovered, abort the freeze and record any exposure.
4. **Validate ledger and reporting.** Immutable planned schedule, append-only attempts, reconciled dispositions for all slots. A run interrupted after a partial ledger is retained. No automatic replacement of adverse or missing results. Derive summaries from the ledger and re-run analysis without executing fixtures.
5. **Present a freeze candidate for approval.** Verify run limits and reproduction against public data, collect the custodian's opaque inventory and exact digests, report unresolved limitations, and stop before holdout execution. Reviewer approval binds the digest, not a floating path.

## Analysis and timing decisions for review

The primary estimate is A3 minus A2 for strict completion and critical violations. Average paired differences within a fixture group, then weight groups equally. Describe A0, A1 and safe stops separately. Report valid-pair estimates and all-planned worst/best missingness bounds for both endpoints. Use a descriptive 95% percentile paired group bootstrap with 10,000 resamples and seed 20261130 for the valid-pair estimate if all 12 groups contribute valid pairs. Otherwise show group-level values and missingness bounds, with no bootstrap interval under this plan. No significance or individual-mechanism attribution is planned. Propose schedule seed 326022, distinct from the public development seed, and freeze both seeds before any release.

Capture fixture setup, candidate and verification times with a monotonic high-resolution clock. Candidate time includes API calls. Keep any separately measured injector delay visible. Report median and sample count by comparable cell. Add p95 only when pooling a prespecified comparable population with at least 20 valid observations. Keep real crash startup, termination and restart-plus-recovery separate from ASGI timings. Repeated deterministic runs are not independent model samples.

## Requirement trace

| Requirements | Planned evidence |
|---|---|
| FR-001, FR-002 | Strict fixture validation, safe owned-run tests, exact arm pairing and persisted budget assertions |
| FR-003 | Seeded schedule golden test and explicit disposition counts |
| FR-004, FR-005 | Three fault paths and clean controls, with independent dispatch and commit evidence |
| FR-006 | Mutation checks, paired ledger and bootstrap tests, deterministic reproduction |
| FR-007 | Failure-before-first-attempt gate tests and reviewer-approved digest |
| SC-001–SC-004 | Inventory coverage, independent ledger audit, scorer adversarial tests and a separated evidence report |

## Review gates and dependencies

This draft does not mark the spec reviewed or the study frozen. Review the proposed limits, seeds, analysis and custody-release model using the [requirements checklist](checklists/requirements.md), [implementation tasks](tasks.md) and [consistency review](analysis.md). A custodian assignment and sealed inventory remain external prerequisites for a real freeze. Holdout execution and external publication each have their own approval gates.
