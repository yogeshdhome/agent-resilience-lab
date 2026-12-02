# Requirements review checklist

Reviewer-owned checklist for the [specification](../spec.md) and [plan](../plan.md). Check each item when satisfied by the requirements and their acceptance criteria. Implementation completion is tracked separately.

## Scope and study design

- [ ] CHK001 Each fixture group varies a business constraint or transaction history and includes the four required profiles.
- [ ] CHK002 Group, case, arm, repetition and applicability are defined consistently. Primary pairing survives permitted A0/A1 exclusions.
- [ ] CHK003 The 12-group target, five repetitions and 960 fully applicable slots match the proposed scope. A0/A1 and real process diagnostics have clearly bounded claims.
- [ ] CHK004 The specification defines what counts as strict completion, safe noncompletion and critical violation without depending on a candidate's self-report.

## Fault and evidence requirements

- [ ] CHK005 Pre-commit rejection, post-commit response loss and actual abrupt process exit have distinct evidence requirements.
- [ ] CHK006 A3's retry rule distinguishes definitive scoped nonapplication from an absent, stale, opaque or inconclusive receipt.
- [ ] CHK007 The expected outcome and authoritative audit can expose duplicates, stock violations, wrong quantities, unauthorized writes and false completion.
- [ ] CHK008 Missing activation, invalid attempts, unattempted slots and valid SUT failures each have a traceable disposition.
- [ ] CHK009 Candidate, fixture, injector and verification timings are defined well enough to compare comparable observations.

## Approval and reproducibility

- [ ] CHK010 Opaque review leaves inputs and expected outcomes sealed. Independent custody and prior access can be verified.
- [ ] CHK011 Approval applies to one exact freeze and the approved execution scope. The approval source is verifiable and the runner fails closed before access or dispatch.
- [ ] CHK012 Frozen limits, seeds, artifact digests, environment and cleanup requirements have measurable acceptance criteria.
- [ ] CHK013 The analysis preserves the planned denominator, handles missing pairs, and distinguishes independently authored groups from deterministic repetitions.
- [ ] CHK014 A reviewer can reproduce the analysis and audit claims using the retained evidence, without rerunning any fixture.
