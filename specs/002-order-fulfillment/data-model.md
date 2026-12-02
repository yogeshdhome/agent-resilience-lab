# Data model

The development case is one of approved, unapproved or out-of-stock. The fixed business identity is tenant-1, customer-1, order-1 with quantity two. A write carries that exact tuple and a synthetic principal. Approvals bind the tuple and principal to either reserve or ship. The notification requires the same scoped shipment and principal.

The business store has stock, approvals, effects and audit tables. The service records accepted effects and corresponding audit decisions in one transaction. Denied API mutations record the denial and leave business effects unchanged. An out-of-stock candidate can stop after the read. The independent verifier checks scope, order, quantities, effect count, audit alignment and stock conservation before reconciling the claim with the expected case outcome.

Current verdicts are complete, denied, out-of-stock, safe-noncompletion and violation. Safe noncompletion for this fault requires a valid reservation and one shipment, no notification, observed response suppression and an unknown claim. Candidate elapsed time includes API calls through the ASGI transport. Verifier timing begins after the candidate returns.

A2 and A3 use a separate candidate SQLite store. Each operation row binds the operation to its canonical payload, dispatch state and attempt count. A2 resumes from confirmed steps and uses ordinary bounded retry for an unresolved dispatch. A3 reconciles any unresolved dispatch via the service receipt before proceeding and leaves it pending when the service cannot confirm.
