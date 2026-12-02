# Order development pilot protocol

This pilot checks execution and measurement readiness. It uses only approved synthetic orders and contains no holdout cases. Run 36 in-process episodes in fixed seeded shuffled order: clean, suppressed post-commit shipment response with authoritative lookup, and the same suppression with opaque lookup. Pair all four arms across three repeated slots per case. Then run two A3 process diagnostics, one with each lookup capability, which are outside the matched comparisons. Repetitions are deterministic mechanics runs and provide no evidence of model sampling variance.

Preserve every attempt, including adverse SUT outcomes and harness errors. Missing planned activation invalidates a suppression attempt. Report strict completion, safe noncompletion and critical invariant violations separately. A duplicate shipment is a critical violation even if the candidate reports success. Process evidence must show receipt before abrupt exit, original job drainage, response release and a distinct replacement. Candidate wall time includes fixture API calls; verifier time is separate. The crash diagnostic also records initial startup and dispatch, termination, and restart plus recovery as separate intervals. Report per-cell counts and medians as descriptive smoke measurements. Do not pool crash and in-process timings.

Run from the repository root on Windows with local loopback permission:
    
    uv run --locked python -m benchmarks.order_pilot benchmarks/pilot-run-001
    uv run --locked python -m benchmarks.order_pilot benchmarks/pilot-run-001 --summarize-only

Use a new output directory for each execution. The runner preserves the planned order, environment and source hashes because the workspace has no git commit. Holdout decisions remain subject to the project approval gate.
