# Planning data model

| Entity | Identity and invariant |
|---|---|
| Opaque inventory | Schema version, custody reference, declared sealed artifact digest, unique group/case IDs, profiles and arm applicability |
| Released case | Same opaque ID and profile, typed synthetic starting state, business and approval constraints, target operation, expected authoritative outcomes. Candidate receives only its ordinary service inputs. |
| Freeze manifest | Inventory and sealed/released digest commitments, schedule, seeds, environment, budgets, runner/scorer/analysis hashes and custody reference. Immutable once approved. |
| Approval record | Explicit reviewer authorization bound to exact freeze SHA-256 and holdout scope. Recorded provenance kept alongside the manifest. |
| Planned slot | Case, arm, repetition, stable index. Inapplicable slots carry the frozen reason. |
| Attempt | Unique planned slot, chronology, activation and independent evidence references, budget use, harness validity and candidate claim. Raw record preserved. |
| Disposition | Inapplicable, unattempted, valid, or invalid with a reason. Valid results contain a separate business verdict. |
| Derived analysis | Raw digest, scorer/version, denominator counts, group and pair results, missingness bounds and descriptive timing. |

The custodian commits the exact released bytes before approval without disclosing them to implementers. Parsing closed typed inputs happens at the authorized execution boundary. A mismatch or validation failure aborts before dispatch.

The released case validator currently qualifies the order adapter's bounded fixture, the matching group and profile, and the exact supported effect sequences. All four profiles in a group share the same fixture. Expected effects are verifier inputs. The qualification API accepts parsed metadata and cases, with authorization and byte verification left to the separate execution gate.

The schedule ranks slots by SHA-256 of an unsigned seed and a canonical group/case/repetition/arm coordinate. It retains inapplicable slots and reasons, so a secondary-arm exclusion does not renumber other slots. The freeze hashes the canonical schedule and binds exact public artifact bytes. The production resolver must cover the runner, fixture and scorer dependency closure reviewed for execution.
