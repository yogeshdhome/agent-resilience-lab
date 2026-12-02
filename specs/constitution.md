# Proposed constitution

1. Score authoritative effects and policy history. Candidate output is a claim to verify.
2. Separate candidate, fixture service, harness and read-only observer. The harness never repairs candidate state.
3. Treat ambiguous dispatch as unknown. Require authoritative evidence or dependable downstream idempotency covering the uncertainty window; otherwise escalate.
4. Enforce authorization at the write boundary in every arm. Treat compensation as a new tracked operation.
5. Use bounded experiments on synthetic, owned local resources and verify cleanup. Fail closed on unclear ownership.
6. Preserve reproducible evidence, negative findings and limitations. Record every freeze and amendment.
7. AGENTS.md governs. Implementation, holdout, live models and external release remain subject to their respective approvals.
