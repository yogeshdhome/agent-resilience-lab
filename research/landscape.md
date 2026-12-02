# Research landscape

Review date 2026-11-26. This is a targeted primary-source review, with no dependency installations or replication. Source IDs link through [references](references.md). “Undemonstrated” means the reviewed artifact did not establish the capability.

| Work | Verified scope from source | Implication |
|---|---|---|
| R1 AgentChaos | HTTP interception of model responses, field-level fault taxonomy and explicit trigger checking | Model injection and activation accounting are established. Its evaluated crash faults are API faults. |
| R2 ReliabilityBench | Model/architecture stress tests across domains, tool faults and end-state equivalence | Tool failures plus state-based scoring already coexist. |
| R3 AgentChaosBench | Paired control traces, tool/model/guardrail/delegation faults, detection and localization | Reuse ideas for evidence provenance. Trace diagnosis and business recovery answer different questions. |
| R4 UndoBench | Before/during/post-mutation boundaries, verification and retry baselines, zero-privilege journal and final-state oracle across several stores | Closest empirical comparator. Its appendix says server dedup is cached per episode and server-restart persistence is unevaluated. Test explicit retention, authorization during resume and service/worker persistence boundaries. |
| R5 DCP-2.0 | Real OS termination of synthetic child workers, modeled persistence archetypes, duplicate step re-execution | Direct process-level overlap. Distinguish re-executed steps from independently observed duplicate external effects; use owned handles. |
| R6 VerifiedWork Recovery | Proposed benchmark includes externally applied effects with lost ack, crash before receipt, partial batches, permission revocation and truthful claims | Closest design comparator. Scope overlap is substantial. Compare concrete runnable coverage before claiming differentiation. |
| R7 tau-bench and AgentDojo | Database target state and policy checks in tau-bench; agent security task environments in AgentDojo | Reuse objective fixtures and case pairing concepts. Separate authorization at write time from eventual end state. |
| R8 AgentProbe | Tool wrappers, deterministic injection, fail-on-missed activation, pytest and telemetry according to repository | Potential model/tool adapter. Activation alone leaves commit evidence to the fixture. |
| R9 DeepAgentLabs | Callable/workflow injection, provider patching, streaming, test contracts, safety rails and fidelity checks in reviewed 0.6.0 | Evaluate an adapter for model/tool faults. Match lifecycle and budget semantics first. |
| R10 Microsoft AGT | Runtime policy/identity plus Agent SRE chaos capability described by project | Compare scoped policy, assertions and orchestration. No verified equivalent to the proposed commit receipts and scorer contract. |
| R11 SagaLLM, Cordon, Agentic Transaction | Compensation and validation; staged semantic transaction proposals; transactional data-agent design, respectively | Transaction-aware agents and independent validation have precedent. Our experiment should measure recovery under explicit downstream guarantees. |
| R12 LangGraph, Temporal | Graph checkpointing and replay; durable workflow history and retriable activities requiring idempotency | Strong integration candidates. Saving progress and establishing external outcome are separate boundaries. |
| R13 DBOS, Restate | Database-backed Python workflows; durable execution with journaled operations | Evaluate DBOS first as a low-overhead comparator. Restate server license needs review before adoption. |
| R14 Toxiproxy, AWS FIS | TCP fault simulation; experiment stop conditions | A proxy cannot certify commit from socket behavior. Pair transport evidence with server-side commit if later adopted. |
| R15 Elle, FoundationDB, AWS retry guidance | History-based checking, seeded simulation, and retry/idempotency contracts | Use durable histories and payload-bound dedup; simulation repeatability has scope limits. |
| R16 Recent adjacent work | Public report survey, plus project-level agent recovery benchmark | Public incident counts have selection bias. Treat repository capabilities as claims until reproduced. |

No reviewed source establishes that the proposed combination is unique. Code-level depth varied from paper algorithms to documentation and repository metadata. Unresolved tags, licenses and artifact execution are tracked in the source ledger. AgentResilience Lab remains provisional. Similar names already exist for chaos and reliability tooling; package, domain and trademark screening precede release.
