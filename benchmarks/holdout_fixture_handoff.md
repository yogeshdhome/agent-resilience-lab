# Holdout fixture handoff

The custodian receives the published service and scoring contracts, plus the public development examples. The custodian creates and seals the unseen inventory outside the implementation chat and records who had access. Implementation may use this field contract and public examples. Withhold case payloads, expected outcomes and any observed candidate results until the freeze and authorized execution.

For each proposed group, record an opaque group ID, the business constraint or transaction history that distinguishes it, and case IDs for clean, definitive pre-commit nonapplication, post-commit response loss with authoritative lookup, and post-commit response loss with opaque lookup. Bind each case to exact synthetic inputs, starting balances, approval scope, target operation, required activation and expected authoritative effects. Record acceptable strict, safe-partial and violation conditions, applicability for each arm and the rationale for exclusions. No credentials, host paths, external endpoints, commands or runtime plugins belong in fixtures.

For pre-freeze inventory review, share group count, opaque case IDs, group mapping, case family, arm applicability and SHA-256 of the sealed bytes. Keep inputs and expected states separate from the runner's candidate-visible request. A manifest hash alone does not establish independent authorship. Record authoring and access provenance, and verify exact bytes before execution.

## Opaque JSON preflight

Provide a JSON object with schema_version 1, phase set to holdout-inventory, custody_record_id, sealed_payload_sha256, repetitions 5, and 12 groups. Each group has an id and four cases. Each case has an id, a profile, an applicable array of arms, and an exclusions object mapping every omitted arm to a brief rationale. Use clean, precommit, authoritative-loss and opaque-loss once per group. A2 and A3 are required in every case. Keep the group IDs unique and the case IDs globally unique. IDs are lowercase, start with a letter and contain at most 48 letters, digits or hyphens. Use a 64-character lowercase hexadecimal digest.

Run from the repository root:

    uv run --locked python -m benchmarks.holdout_preflight path/to/opaque-inventory.json

The command reads only the supplied opaque JSON, rejects unknown fields, and reports the inventory hash, the declared sealed payload hash, applicability counts and the number of primary pairs. A successful preflight does not validate the sealed bytes or custody record and does not authorize execution. Share the custody record separately with the reviewer.

The public development adapter supports bounded synthetic order identities, quantity, stock on hand, and a protected stock floor. The fixture contract rejects external destinations, file paths, and unknown fields. It supports one local order per episode. The Windows process diagnostic still uses the original fixed order.

Before receiving sealed payloads, agree whether the proposed groups fit this contract and whether they cover distinct business constraints or histories. The development runner accepts only the development phase. Freeze a separately gated execution runner and compatible scorer before authorizing holdout access.
