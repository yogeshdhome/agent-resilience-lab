# The shipment was committed. The worker never saw the receipt.

In the local fulfillment lab, the service had already recorded a synthetic shipment when the supervisor ended the worker's Windows job. The service was holding the reply. The replacement inherited an unresolved operation and a choice: establish what the service did, replay under a safe contract, or stop.

In my earlier accounts-payable article, I looked at what makes an agent's decision trustworthy, from scoped credentials through action-bound approvals. This incident begins after that approval boundary. A permitted change can still end in an uncertain business state when the process making the request disappears. [Earlier article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-works-in-a-demo-but-can-you-trust-it-in-production-4jag)

The no-deduplication cases favored durable reconciliation on some outcomes. The other service profile changed the result.

The lab sent the same logical keys to both services. One treated a repeated write as a fresh dispatch. The other durably saved the original effect and its idempotency record together. With the second service, ordinary bounded retry completed all 24 of its application attempts and all eight of its actual worker-termination trials. The checkpoint and reconciliation policies recorded the same outcomes in those cells. Each had zero observed critical violations under the durable contract. When the service advertises that replay contract, the reference worker also defers its stock pre-check to the service, which is what lets a restarted worker finish the scarce-stock order.

The no-deduplication process trials revealed a subtler result. Checkpoint retry and transaction-aware reconciliation each completed four orders out of eight. Checkpoint retry had the better pre-dispatch completion count, but created duplicate shipment records after commit. Reconciliation did the reverse. It verified the committed record after the response was lost, and preserved an unknown before dispatch because it could not prove the prior request would never commit. [Benchmark evidence](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-benchmark-results.md)

![Four completions apiece hide opposite outcomes across the before-dispatch and after-commit windows.](https://raw.githubusercontent.com/yogeshdhome/agent-resilience-lab/6ec8ca37028ab830ebea50456fe49d491466fd4d/blog/figures/recovery-v2-crash-windows.png)

The uncomfortable part of the safe stop is that it leaves work to do. A real operator would need the pending action, its dispatch identifiers, the receipts available and the dependent effect that was withheld. Compensating for an applied effect would itself be a new authorized action. The lab records the unknown result. It leaves that operator workflow to production design.

The study ran on one Windows host with known synthetic fixtures and deterministic repeats. It included application-level response suppression and actual worker termination, reported separately. The graph integration is a distinct deterministic demonstration. The most useful outcome was a better question for the service owner: what, exactly, does your API guarantee when the same authorized write arrives twice? [Full article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3)
