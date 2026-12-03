# Three questions to ask before an agent retries a business write

The risk starts after an authorized action leaves the agent. A service commits the write. The worker loses the reply. A replacement can recover its own progress, but its checkpoint cannot answer whether the effect already exists.

My previous synthetic accounts-payable study focused on authorized decisions and evidence-grounded outputs. This follow-up focuses on the business effects after those decisions cross a service boundary. [Earlier article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-works-in-a-demo-but-can-you-trust-it-in-production-4jag)

**1. What does the service guarantee on replay?** A durable idempotency contract binds a stable action ID to its authorized payload, records the effect and key atomically, and returns the original receipt on valid replay. Ask what happens after expiry and what a conflict means. Under our qualified synthetic contract, ordinary bounded retry matched the more complex variants, completing 24 of 24 application attempts and eight of eight process trials, with zero observed critical violations. When the service advertises that replay contract, the reference worker also defers its stock pre-check to the service, which is what lets a restarted worker finish the scarce-stock order.

**2. What evidence can resolve an uncertain write?** When the service cannot deduplicate, a scoped receipt can establish that the write happened. A timeout and an absent row are weaker evidence, particularly if the original request is still outstanding. Persist pending intent and stop further dependent work when the service cannot establish a safe next action.

**3. Who checks the final business state?** Without deduplication, checkpoint retry and transaction-aware reconciliation both completed four of eight process trials. The former duplicated shipment records after commit. The latter stopped safely before dispatch when it could not prove nonapplication. A verifier that checked only task completion would miss that difference.

![Crash-window comparison showing A2 and A3 both at four completions, with critical violations for A2 after commit and safe stops for A3 before dispatch.](https://raw.githubusercontent.com/yogeshdhome/agent-resilience-lab/6ec8ca37028ab830ebea50456fe49d491466fd4d/blog/figures/recovery-v2-crash-windows.png)

The evidence comes from a frozen synthetic comparison of 192 application attempts and 64 Windows process trials. The measured worker followed deterministic policies. A separate LangGraph demonstration used a scripted proposal stub. These results inform the design questions. They do not establish reliability for live models or unseen workloads. [Full technical article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3) · [Evidence](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-benchmark-results.md)
