# AgentResilience Lab

**Project case study · Local synthetic transaction recovery**

AgentResilience Lab tests what happens when a tool-using workflow loses knowledge of a business write. The prototype separates candidate progress from committed service effects, injects controlled faults, and verifies the final business state independently.

**Implemented:** typed recovery receipts, durable downstream idempotency controls, bounded deterministic workflow policies, Windows Job Object supervision, raw evidence and a separate optional deterministic LangGraph example. [Architecture](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-architecture.md)

**Evidence:** 192 application attempts and 64 actual process trials. Without deduplication, reconciliation reduced observed critical violations relative to checkpoint retry. With qualified durable idempotency, ordinary bounded retry completed 24/24 application attempts and 8/8 process trials, matching the more complex variants on the measured outcomes. The known synthetic fixtures and one-host design bound the result. [Results](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/docs/extension-benchmark-results.md)

**My design question:** can the replacement establish what committed before it sends another authorized write? The project demonstrates why the answer depends on scope, authoritative evidence and downstream replay behavior. [Case study article](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3) · [Reproduction](https://github.com/yogeshdhome/agent-resilience-lab/blob/main/reviews/reproducibility_audit.md)

**Code and data:** [github.com/yogeshdhome/agent-resilience-lab](https://github.com/yogeshdhome/agent-resilience-lab), MIT License, release [v0.1.0](https://github.com/yogeshdhome/agent-resilience-lab/tree/v0.1.0). The benchmark's executed source is tagged [benchmark-v2-freeze](https://github.com/yogeshdhome/agent-resilience-lab/tree/benchmark-v2-freeze).
