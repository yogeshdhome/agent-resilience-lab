# Holdout approval gate

**Current decision:** On 2026-11-30 the user approved a development-only report. The holdout is deferred, and no execution approval was granted. The [development report](../docs/development-report.md) is the deliverable for the approved scope. The steps below apply if the study is reopened.

The development pilot covers one synthetic business workflow, with a matched in-process matrix and two A3-only process diagnostics. These cases were used during implementation. They belong to development and are ineligible as unseen holdout cases.

The original 120-case target remains unfrozen. Model faults, checkpoint failure, concurrency, network faults, and compound cases are outside the current pilot. The pilot cannot estimate broad agent reliability, attribute A3 effects to individual mechanisms, or compare crash recovery across arms.

## Original focused study scope

The user approved a focused transaction-recovery study on 2026-11-27. The [focused protocol](focused_protocol.md) proposes independently authored, unseen business fixture groups and compares A3 with A2 on strict completion and critical violations. A0 and A1 remain descriptive baselines. Process diagnostics remain separate. The original 120-case target is an expansion.

The holdout is not ready to freeze. Assign a separate fixture custodian and collect an opaque [inventory and sealed payload hash](holdout_fixture_handoff.md). A multi-fixture adapter runs the public development matrix. The opaque preflight validates the planned matrix without opening payloads. Qualify the distinct sealed groups against the contract and freeze a separately gated execution runner before requesting execution approval.

## Freeze requirements shared by both options

- Freeze executable cases, groups, applicability and acceptable outcomes before revealing the holdout. Use a separate custodian or sealed fixtures with hashes and record the boundary of prior access.
- Establish mutation checks for silent success, unauthorized effects, duplicates and stock conservation. Freeze scorer, schemas, run limits, failure classifications and analysis before execution.
- Record scenario-group counts, uncertainty reporting, environment and locked source revisions. Keep process diagnostics out of pooled ASGI latency.
- Obtain separate approval to execute the frozen holdout.

## Decisions required before connecting the holdout dispatcher

- **Custody.** Name an independent custodian and receive their opaque inventory, sealed digest, and provenance. If no independent custodian is available, request an explicit scope change to a development-only report. Treat the existing public cases as development evidence.
- **Approval source.** Establish a trusted operator integration that verifies the reviewer's decision for one exact freeze digest. Qualify that integration and its public artifact resolver before using protected bytes. A locally created approval record does not establish reviewer provenance.

The public rehearsal can qualify scheduling, ownership, budgets, evidence and analysis while these dependencies are open. It has no holdout input path.
