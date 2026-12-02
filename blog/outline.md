# Technical publication outline

Working title: What Did the Agent Commit? Testing Recovery After an Ambiguous Tool Write

The development-only [canonical draft](canonical-draft.md) and [platform drafts](platform-drafts.md) use the audited public fixtures and process diagnostics. External publication remains pending.

1. Open with a synthetic shipment where the service commits and the worker dies before recording success. Mark it illustrative until evidence exists.
2. Walk the lifecycle with separate service commit, response and checkpoint boundaries. Explain retry, persistence, intent, reconciliation and safe escalation.
3. Position against UndoBench, VerifiedWork Recovery, DCP-2.0, SagaLLM and durable engines. Explain transferable ideas and overlap.
4. Diagram fixture, owned supervisor, candidate, audit and independent observer. Show approval at mutation and the bounds on replay.
5. Describe matched arms, seed blocks, group split, scope limits, endpoints and exclusions. Link the approved freeze when available.
6. Reserve space for audited evidence: strict completion, safety/stop tradeoff, activation, paired effects and failure cases. Include a case where recovery remains impossible. No placeholder numbers.
7. Discuss absent guarantees, simulator limitations, valid generalization and reproduction from an exact commit. Include an artifact-to-claim index.
8. Derive DEV.to, Medium, LinkedIn, Substack and personal-site drafts after the canonical claims audit. Verify any reference to the earlier demo-vs-production article before linking. External publication requires approval.
