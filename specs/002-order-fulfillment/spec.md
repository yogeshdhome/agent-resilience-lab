# Feature 002 — Synthetic order fulfillment

## P1 — Clean and denied orders

A developer runs a single synthetic order and receives a verdict grounded in authoritative SQLite state. A clean order reserves two units, ships once and records one notification. Missing approval and insufficient inventory are distinct denials with no effects. Approvals and effects are scoped to a fixed tenant, customer, order and quantity.

## P2 — Ambiguous shipment

Compare A0 baseline, A1 bounded retry, A2 durable checkpoints and A3 persisted intent plus reconciliation. All share authorization, operation semantics and ceilings. Inject loss after a shipment commit. When authoritative receipt lookup is available, A3 confirms it. When lookup is opaque, A3 escalates without replay. Score duplicate effects and truthful claims independently.

## P3 — Owned crash and development pilot

Apply the Feature 001 process boundary to order shipment and prove commit-before-exit and safe recovery after replacement. Run paired development controls and fault cases with separated timing. Holdout remains gated.
