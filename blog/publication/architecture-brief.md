# Architecture brief for transaction recovery

**Decision principle:** Choose the simplest recovery mechanism the downstream service can support for the authorized logical write.

| If the service provides | Architecture response |
|---|---|
| Durable payload-bound idempotency within the retry horizon | Retry with the same logical key. Use checkpoints where local progress needs to survive process death. |
| Authoritative evidence without safe general replay | Persist the scoped intent and reconcile before deciding whether to continue. A retry needs definitive nonapplication with the earlier request fenced. |
| Neither guarantee, or an expired replay contract | Keep the operation unresolved and stop dependent effects. Provide evidence to an authorized operator. |

In the qualified durable contract, ordinary bounded retry completed 24/24 application attempts and 8/8 actual process trials, matching the checkpoint and reconciliation variants on outcome counts. When the service advertises that replay contract, the reference worker also defers its stock pre-check to the service, which is what lets a restarted worker finish the scarce-stock order. In the no-deduplication process block, checkpoint retry and reconciliation each completed four of eight. Checkpoint retry duplicated four post-commit shipments. Reconciliation left four pre-dispatch attempts pending safely. [Evidence](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-benchmark-results.md)

A receipt must bind to an authorized action and its payload. Allocate stable action-instance identity for legitimate repeated effects such as split shipments. Use an independent business-state verifier to distinguish strict completion, safe stops, failed restarts and violations. Treat compensation as a separately authorized business action. The prototype has no compensation workflow.

The comparison covers known synthetic fixtures, one host and deterministic workflow variants. The LangGraph example uses a deterministic proposal stub and is separate from the benchmark. [Architecture and audit](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-architecture.md) · [Canonical article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3)
