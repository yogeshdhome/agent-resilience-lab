# AgentResilience Lab

**Project case study · Local synthetic transaction recovery**

AgentResilience Lab tests what happens when a tool-using workflow loses knowledge of a business write. The prototype separates candidate progress from committed service effects, injects controlled faults, and verifies the final business state independently.

**Implemented:** typed recovery receipts, durable downstream idempotency controls, bounded deterministic workflow policies, Windows Job Object supervision, raw evidence and a separate optional deterministic LangGraph example. [Architecture](../../docs/extension-architecture.md)

**Evidence:** 192 application attempts and 64 actual process trials. Without deduplication, reconciliation reduced observed critical violations relative to checkpoint retry. With qualified durable idempotency, ordinary bounded retry completed 24/24 application attempts and 8/8 process trials, matching the more complex variants on the measured outcomes. The known synthetic fixtures and one-host design bound the result. [Results](../../docs/extension-benchmark-results.md)

**My design question:** can the replacement establish what committed before it sends another authorized write? The project demonstrates why the answer depends on scope, authoritative evidence and downstream replay behavior. [Case study article](../canonical-publication.md) · [Reproduction](../../reviews/reproducibility_audit.md)
