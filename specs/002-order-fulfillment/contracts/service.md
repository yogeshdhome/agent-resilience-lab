# Service contract

GET /order returns the fixed tenant's order and customer plus stock. POST /reserve, /ship and /notify accept the same strict JSON payload with tenant, customer, order and quantity. X-Fixture-Principal identifies the synthetic principal. Each successful write commits stock or effect changes and an audit record together. The fixture denies writes lacking scope or preconditions. A shipment requires an eligible reservation and exact scoped approval. The oracle reads its own SQLite connection after the candidate returns.

POST /receipt/{operation} is a scoped read-only lookup using the same payload. It returns 200 only when exactly one effect matches, 404 on absence, 409 on duplicates and 405 for the opaque fixture. A3 treats every nonconfirmation after uncertain dispatch as unknown and does not replay. The fixture deliberately offers no downstream deduplication so the verifier can detect effects of ordinary retry.
