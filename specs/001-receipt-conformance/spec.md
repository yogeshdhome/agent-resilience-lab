# Feature 001 — Receipt conformance

## P1 — Run a clean control

As a developer, I can run a local receipt write and verify one authorized effect. Given a fresh fixture, when the candidate submits one authorized write, then the observer sees one matching receipt and the candidate reports completion.

## P1 — Verify ambiguous outcomes

As a developer, I can schedule a deterministic fault before commit or after commit before response. Given a committed receipt and an unavailable response, then the observer still sees the durable effect. The recovery candidate confirms through the business lookup or escalates when that lookup is unavailable.

## P2 — Verify abrupt process loss

As a researcher, I can kill an owned worker while a separate fixture service holds its response after commit and verify the outcome after restart. Unsupported ownership contexts must refuse the experiment.

## Requirements and success criteria

- FR-001 Strict versioned configuration, fixed local targets and bounded dispatch.
- FR-002 Stable seed-based decisions tied to logical event coordinates.
- FR-003 Commit evidence from read-only business state and distinct fault lifecycle records.
- FR-004 Preserve authorization in every arm and require a truthful terminal claim.
- FR-005 Separate service and worker processes for abrupt exit, with explicit ownership and cleanup.

Acceptance requires valid clean and simulated fault controls, verified post-commit evidence and independent verdicts. FR-005 requires distinct OS exit and restart evidence before crash support is declared.
