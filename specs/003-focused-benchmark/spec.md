# Feature 003 — Focused transaction-recovery benchmark

**Status:** Development-only reporting approved. Holdout requirements retained for future review.  
**Created:** 2026-11-27  
**Scope:** The user approved delivery of the [development report](../../docs/development-report.md) on 2026-11-30. The proposed unseen study is deferred. Holdout execution requires separate approval after freeze.

## User scenarios

### P1 — Review a blinded study inventory

As a benchmark reviewer, I can inspect the planned cases, pairing, and custody metadata while fixture inputs and expected outcomes stay sealed.

**Acceptance:** A conforming opaque inventory identifies 12 independently authored fixture groups. Each group contains exactly one clean, definitive pre-commit nonapplication, post-commit response-loss with authoritative lookup, and post-commit response-loss with opaque lookup case. Duplicate IDs, missing A2/A3 pairs, and exclusions without a reason fail preflight. The review reports the inventory hash and the custodian's declared payload hash.

### P1 — Freeze and execute an approved study

As an experiment operator, I can review the exact artifacts and limits before authorizing execution, then run the approved plan within fresh, isolated local fixtures.

**Acceptance:** Before any holdout attempt, verify custody provenance, exact sealed bytes, executable case applicability, expected states, scorer, analysis, seeds, environment, budgets and source hashes against the approved freeze record. An absent approval, hash mismatch or unsupported fixture prevents execution. Every planned slot has a ledger disposition; invalid runs and missing activation remain visible.

### P1 — Compare recovery outcomes against business evidence

As a researcher, I can compare A3 with A2 on strict completion and critical business invariant violations, with A0 and A1 as descriptive baselines.

**Acceptance:** The scorer uses authoritative effects and audit evidence. It detects duplicate effects, unauthorized writes, wrong quantities, stock violations and false completion claims. A safe stop requires an allowed partial state and truthful report. Paired results identify missing observations with bounds and count fixture groups separately from repetitions.

### P2 — Reproduce evidence and interpret it within scope

As a reviewer, I can regenerate reported outcomes and check that process diagnostics and development evidence are scoped correctly.

**Acceptance:** The study retains raw per-slot records, activation and effect evidence, artifact hashes, versioned inputs, environment and derived analysis. Candidate and observer timings remain separate. Real worker-crash diagnostics are reported separately from paired in-process estimates. Public development groups cannot qualify as unseen holdout groups.

## Functional requirements

- **FR-001** Accept only bounded synthetic fixtures and registered local resources. Independently authored groups must vary a business constraint or transaction history.
- **FR-002** Match A0–A3 by eligible case and repeated slot with the same input, business rules, downstream guarantees and ceiling of two mutation attempts per operation. A0's single attempt is a variant intervention.
- **FR-003** Schedule five repeated slots per applicable case/arm with a frozen, reproducible run order. The proposed fully applicable design has 48 cases, 960 arm slots and 240 A2/A3 pairs.
- **FR-004** Require affirmative scoped proof of nonapplication for the A3 pre-commit retry. For uncertain dispatch, treat opaque or inconclusive lookup as unknown and prohibit replay in the tested fixture.
- **FR-005** Require audit-backed nonapplication evidence for the pre-commit fault and independent commit plus response-suppression evidence for post-commit loss. Separate invalidity and missing activation from valid adverse outcomes.
- **FR-006** Score strict completion, critical violations and safe noncompletion separately. Weight fixture groups equally for the primary paired comparison and preserve the planned denominators.
- **FR-007** Preserve sealed custody, enforce the separate execution approval, and reject runs that diverge from the approved freeze.

## Success criteria

- **SC-001** All admitted groups have four required profiles and supported primary pairs before freeze.
- **SC-002** A second reviewer can reconcile planned, applicable, attempted, activated, valid, invalid, and unattempted counts from the retained artifacts.
- **SC-003** Development verification demonstrates rejection of corrupt ledger rows and scorer detection of duplicate effects, wrong scope, and false claims before holdout approval is requested.
- **SC-004** The report separates development, holdout and process diagnostics and discloses exclusions, missing evidence, and the limits of deterministic repetition.

## Scope and open review inputs

The original 120-case design remains an expansion. This feature covers local synthetic transactions. Live model calls, external publication, broad production reliability claims and a cross-arm process-crash comparison are outside this feature.

The independent custody record and opaque inventory are still outstanding. Review whether the proposed group count, four case profiles, and primary endpoints are suitable before moving to planning. The plan will settle provider-neutral fixture compatibility, analysis settings, latency reporting and the executable freeze/approval mechanism.

Related artifacts: [focused protocol](../../benchmarks/focused_protocol.md), [custodian handoff](../../benchmarks/holdout_fixture_handoff.md), and [holdout approval gate](../../benchmarks/holdout_gate.md).
