# The service contract decides how an agent can recover

When a fulfillment worker disappeared, its checkpoint could tell the replacement where to resume. The fulfillment database answered a different question. Had the shipment record already been created?

This distinction follows my earlier synthetic accounts-payable study, which examined whether an agent could make and execute an authorized, evidence-grounded decision. Here the decision has already crossed a tool boundary. The problem is preserving the business outcome when the worker loses its response. [Earlier article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-works-in-a-demo-but-can-you-trust-it-in-production-4jag)

## Draw the trust boundary at the write

The architecture has three responsibilities. The candidate journal stores where execution can resume. The downstream service records business effects and returns evidence about them. An independent observer reads the outcome and compares it with the worker's claim.

![Execution recovery uses the journal, transaction recovery uses scoped receipts or replay guarantees, and an independent observer verifies effects and the final claim.](https://raw.githubusercontent.com/yogeshdhome/agent-resilience-lab/6ec8ca37028ab830ebea50456fe49d491466fd4d/blog/figures/recovery-responsibilities.png)

Those responsibilities matter because worker restart and service commit are separate events. A persisted intent can identify the unresolved operation. It cannot establish that a remote mutation happened, or that a delayed original request can no longer commit.

In our synthetic order fixture, the service validates scope and atomically records its effect and audit decision. The recovery client validates the operation, order scope, payload fingerprint and request binding of a receipt. An earlier review exposed why that last check matters. A notification-shaped body with HTTP 200 was accepted for a shipment lookup. The corrected implementation requires evidence for the intended shipment.

## Choose the simplest policy the service can support

Start by asking whether the service durably binds a stable logical key to the authorized payload. Within its qualified retention window, a retry of that key can return the original receipt. When the service cannot deduplicate, an authoritative lookup can still establish that the intended effect exists. An empty lookup does not prove nonapplication while a request is outstanding. If neither safe replay nor authoritative lookup is available, the workflow should preserve the unresolved intent and stop dependent effects.

An order-level operation key works in this fixture because each order has one reservation, shipment and notification. Split shipments need an identity for each authorized instruction. A retry keeps that instruction's identity. A legitimate second shipment receives its own.

## What the comparison showed

The frozen study contained 192 application attempts and 64 actual worker-termination trials. It used four deterministic recovery policies and two service contracts. With durable idempotency, ordinary bounded retry completed 24/24 application attempts and 8/8 worker-termination trials, matching the checkpoint and reconciliation arms on observed outcomes. Each recorded zero critical violations in that contract. When the service advertises that replay contract, the reference worker also defers its stock pre-check to the service, which is what lets a restarted worker finish the scarce-stock order.

Without downstream deduplication, the process story changed. Checkpoint retry and transaction-aware reconciliation each completed four of eight trials. Checkpoint retry completed all four pre-dispatch trials and duplicated shipment records in the four post-commit trials. Reconciliation completed the four post-commit trials and stopped safely before dispatch when its pending intent could not prove nonapplication. The completion counts were identical. The exposure to duplicate effects was different. [Full results](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-benchmark-results.md)

![No-deduplication process matrix: checkpoint retry completes before dispatch and duplicates after commit; reconciliation safely stops before dispatch and completes after commit.](https://raw.githubusercontent.com/yogeshdhome/agent-resilience-lab/6ec8ca37028ab830ebea50456fe49d491466fd4d/blog/figures/recovery-v2-crash-windows.png)

The reference worker is deterministic, and the optional LangGraph demonstration uses a scripted model stub. The study covers known synthetic fixtures on one Windows host. It evaluates execution infrastructure under controlled failure and leaves live-model reasoning and production performance open. [Architecture and evidence](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-architecture.md) · [Full technical article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3)
