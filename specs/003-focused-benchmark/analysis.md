# Cross-artifact consistency review

## Traceability

| Spec requirement | Planned tasks | Review finding |
|---|---|---|
| FR-001 | T301, T307 | Local typed inputs and owned-operation limits have qualification tasks. |
| FR-002 | T302, T304, T307 | Same conditions and ceilings are paired. A0's single attempt is explicitly modeled. |
| FR-003 | T304, T308 | Fully applicable counts reconcile: 12 × 4 × 5 = 240 case/repetition pairs and up to 960 arm slots. Excluded slots remain visible. |
| FR-004 | T302 | Pre-commit replay and uncertain post-dispatch behavior require different evidence. |
| FR-005 | T302, T308 | Activation and independent commit or rejection evidence are joined to attempt disposition. |
| FR-006 | T303, T309 | Mutation checks, within-group pairing, equal group weights and missingness are assigned. |
| FR-007 | T305–T307, T311 | Separate approval, exact freeze checks, custody and operational enforcement are assigned. |
| SC-001–SC-004 | T301, T304, T308–T311 | Coverage, ledger counts, adversarial scoring and reproducibility each have test or review work. |

## Review items

- **Approval provenance.** A digest identifies contents. It provides no evidence that a reviewer approved them. T306 requires verifiable reviewer provenance and failure before protected inputs are read. The reviewer and operator still need to agree on the concrete authorization record before freezing.
- **Fixture qualification.** The current adapter covers stock and identity constraints in one order workflow. The custodian must attest that proposed groups vary a substantive constraint or history. If the opaque inventory indicates unsupported requirements, qualify them with public fixtures and seek approval for material scope changes. If authorized release reveals incompatibility, stop before dispatch and record exposure.
- **Limits and reporting.** The proposed wall time, call and record limits need a public rehearsal. Bootstrap settings and the timing aggregation population remain plan review items. The public rehearsal must substantiate them before final freeze.
- **Gate status.** This is a manual consistency review. It did not invoke a Spec Kit agent skill, mark the reviewer checklist complete, validate a real inventory, or approve implementation or holdout execution.

No FR or SC lacks a planned task. The checklist remains open for review. Holdout execution remains gated by the exact freeze approval described in the plan.
