A worker restarted after a fulfillment service committed a synthetic shipment. The workflow could resume. The replacement still needed to know whether sending the shipment request again would create a second record.

In a frozen comparison of 192 application attempts and 64 actual worker-termination trials, the deciding factor was the downstream recovery contract.

With durable, payload-bound idempotency, ordinary bounded retry completed 24/24 application attempts and 8/8 process trials, matching the checkpoint and transaction-aware variants on observed outcomes. Each recorded zero critical violations under that contract. (Under that contract the worker also defers its stock pre-check to the service.)

Without deduplication, the checkpoint and reconciliation variants both completed four of eight process trials. The checkpoint variant duplicated the shipment after commit. The reconciliation variant preserved the unresolved intent and stopped safely before dispatch, then completed the post-commit cases using authoritative lookup.

The implication for a design review is practical. Before choosing a recovery mechanism, ask what the called service can prove and what it safely replays. Then verify the resulting business state independently.

This was a deterministic synthetic study on one Windows host. The optional LangGraph example used a scripted model stub.

Technical article: https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3
Audited results: https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-benchmark-results.md
