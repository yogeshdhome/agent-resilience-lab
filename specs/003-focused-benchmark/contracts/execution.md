# Planned execution contract

## Review boundary

Preflight accepts opaque metadata only. It returns validation status, digests and applicability counts. A preflight success is evidence of structural validity. Custody and eligibility require reviewer evidence.

## Execution boundary

The holdout entry point requires an exact freeze manifest and explicit digest-bound execution approval. It fails closed before any attempt on missing approval, scope or hash drift, incompatible environment, unsupported case, or unsafe output and resource ownership. A readiness report can inspect public metadata without loading protected fixture contents. Custodian release and exact byte verification precede full case validation. The development runner cannot accept holdout phase.

The boundary API validates approval through an injected verifier from a trusted operator integration. A locally authored JSON approval or a command-line digest carries no reviewer provenance. The operational approval channel and trusted artifact resolver must be configured and qualified before connecting a dispatcher. The API reads the released input once, checks the hash and validates that same buffer. Opaque readiness verifies the declared sealed digest against the inventory and binds the custody attestation bytes. Custody authentication and verification of the sealed artifact are separate operator responsibilities.

## Result boundary

Record every planned slot and append attempted evidence once per slot. An invalid attempt includes structured reason and evidence where available. SUT failures remain valid when the harness and observation are sound. Report enough metadata to regenerate analysis without reading candidate-private state or executing a new attempt.

The public order adapter returns a dispatch audit sequence for each mutation. A successful write stores its audit-to-effect link in the same transaction. For the targeted shipment response, the transport records the audit sequence and the verifier independently checks the matching shipment audit and effect. A pre-commit rejection requires an exact rejection row with no commit link. Missing or inconsistent evidence does not qualify as observed activation.

The public rehearsal supervises one trusted slot child at a time. It checks the wall deadline around startup and completion, enforces service-call and mutation limits before forwarding, and caps child and ledger results. If a wall timeout prevents a trustworthy verdict, record a wall-timeout disposition and drain the owned job. If ownership or evidence cannot be verified, halt the rehearsal and retain prior attempts. The public entry point has no released-inventory or holdout mode.
