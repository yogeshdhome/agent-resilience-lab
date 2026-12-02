# Focused transaction-recovery benchmark

Scope approved 2026-11-27. This is a proposed freeze baseline. The development pilot and known fixture are public to the implementers. No holdout fixture inventory has been received, created, or executed.

## Questions and planned matrix

Compare A3 with A2 on strict completion and critical invariant violation. Report A0 and A1 as descriptive baselines and safe noncompletion as a separate endpoint. A3 is a bundle. The proposed holdout has 12 independently authored fixture groups. Each group supplies matched clean, definitive pre-commit failure, post-commit loss with authoritative lookup, and post-commit loss with opaque lookup cases. Use A0–A3 and five repeated slots per case, for 960 planned slots if all cases qualify. Five repetitions measure deterministic execution, not model sampling variance. Run A3 process diagnostics outside the paired estimate. A group must vary a business constraint or transaction history, not merely rename IDs.

## Execution and scoring

Fix a seed for run order before opening the sealed inventory. Pair each repetition across arms, use fresh isolated storage for each episode, and keep variants under the same order, policy, downstream semantics and ceiling of two mutation attempts per operation. A0 has a single-attempt intervention. A3 retries only with affirmative scoped nonapplication evidence; unavailable or inconclusive reconciliation leaves a pending intent. Measure candidate and observer separately. Use no provider requests.

The pre-commit case must have a rejection audit and no effect from that dispatch. The post-commit cases must have both the independent commit record and evidence that the reply was suppressed. Treat missing activation or a scorer/harness failure as invalid. Count wrong quantities, oversell, missing authorization, duplicated business operations and a false completion claim as critical violations. A safe stop must match the fixture's declared partial effects and make a truthful report. Preserve every planned slot and attempted record. Score each endpoint separately.

## Analysis

Use A3 minus A2 within each case/repetition. Weight fixture groups equally after averaging their planned slots; valid-pair estimates and all-planned worst/best missingness bounds are produced by focused_analysis.py. Report completion and violation differences, safe stops, planned/inapplicable/attempted/activated/invalid/valid counts and per-group outcome tables. Show the group-level differences and use a pre-registered paired group bootstrap only after finalizing sufficient group count, seed and resampling settings. Never infer generalization from the single development group. Finalize repeatability of latency measurement before freeze.

## Remaining freeze inputs

A separate fixture custodian must provide independently authored, sealed cases with case/group IDs, expected terminal effects, coverage, applicability, and an inventory hash. The current development runner accepts bounded variants of one order workflow. Confirm that the sealed inventory fits the supported constraints or qualify extensions using only development fixtures. Freeze the execution runner and scorer with exact source and environment hashes. Do not tune from unseen fixture outcomes. Ask for separate approval after completing those prerequisites and before executing any holdout attempt.

To reproduce the public two-group adapter check from a writable workspace, use `uv run --locked python -m benchmarks.focused_development benchmarks/focused_development.json benchmarks/focused-dev-002` with a new output directory. The runner rejects holdout manifests and preserves input, planned schedule, attempts and analysis.
