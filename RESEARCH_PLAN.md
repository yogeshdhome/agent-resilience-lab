# Research and development plan

## Research gate
Investigate AgentChaos (https://arxiv.org/abs/2608.06790), ReliabilityBench (https://arxiv.org/abs/2601.06112), AgentChaosBench (https://arxiv.org/abs/2608.14680), Microsoft agent-governance-toolkit, DeepAgentLabs/agentic-chaos, AgentProbe, AWS chaos engineering guidance, LangGraph persistence/durable execution, Temporal activity semantics, Shopify Toxiproxy and OpenTelemetry GenAI conventions. These are starting points, not claims of novelty. Verify publication status, repository commit/date, license, actual implementation and limitations; look for newer overlapping work. Compare fault boundaries, trigger evidence, real process failure, post-commit ambiguity, independent oracle, concurrency, reconciliation, reproducibility, CI and extensibility. Recommend reuse/integration where justified.

Produce research/landscape.md, research/references.md, research/gap_analysis.md, specs/constitution.md, specs/requirements.md, specs/design.md, specs/tasks.md, docs/threat_model.md, benchmarks/protocol.md, benchmarks/scenario_manifest_draft.yaml, blog/outline.md and .agent/EXECPLAN.md. Include build-vs-reuse decisions, feasibility spikes proposed (not run unless approved), costs, risks and explicit approval questions. Stop after research deliverables; no production code or benchmark runs before approval.

## Milestones after approval
M1: Typed experiment schema, validator, seeded scheduler, injection records, SDK and CLI; tests for trigger matching, budgets, scope and cleanup.
M2: Synthetic local order/inventory/shipment/notification services with separate durable business database, commit barriers, configurable idempotency and lookup guarantees; independent oracle; baseline and retry variants. Validate no-fault equivalence and true post-commit response loss.
M3: Checkpoint variant and transaction-aware variant; persisted intent, reconciliation, approvals, bounded recovery, compensation. Demonstrate real worker termination and restart against same persisted state.
M4: Integration tests for network faults, concurrent resume, checkpoint failures, expired approval, compound faults; optional Postgres/Toxiproxy; trace and evidence report. Freeze MVP if optional extras jeopardize reliability.
M5: Development benchmark, scorer validation and independent adversarial review pass. Freeze final protocol; request approval before holdout/live-model runs.
M6: Execute approved benchmark; audit denominators, produce statistical analysis, failure case studies, figures and limitations. Reproduce from raw results. Distinguish simulation from actual process and transport faults.
M7: README, installation, quickstart, CLI docs, architecture diagrams, safety guide, reproducibility guide, canonical article and platform adaptations. No publishing or remote push without approval.

## Proposed repository layout
AGENTS.md; RESEARCH_PLAN.md; .agent/EXECPLAN.md; research/; specs/; src/agent_resilience/{contracts,engine,injectors,runner,telemetry,reporting,cli}; adapters/; examples/order_fulfillment/{services,agents,recovery}; benchmarks/{configs,scenarios,oracle,analysis}; tests/{unit,integration,property,crash,security}; results/{raw,derived,figures}; docs/; blog/; .github/workflows/; pyproject.toml; uv.lock; compose.yaml (optional).

## MVP acceptance
- Same logical event sequence and seed yields same fault decisions; missing trigger evidence never counts as a confirmed experiment.
- Real external commit followed by response loss is evidenced independently; actual worker termination is demonstrated with process exit and restart records.
- A3 handles supported ambiguous writes without duplicate effects, or safely escalates when outcome cannot be established. Explicitly test non-idempotent/non-queryable service.
- All architectures run with the same business constraints and independent oracle; no-fault behavior is checked before fault comparisons.
- Fault injection cannot target resources outside registered sandbox; budgets/cleanup tested.
- Raw run manifests reconcile with derived metrics; failed hypotheses and limitations retained.

## Scientific plan
120 planned case definitions, four architecture arms, five repetitions (2400 attempts if all applicable); grouped 75/25 development/holdout. Freeze applicability, seeds, outcome contracts, fault windows and analysis before holdout. Report scenario-level paired results, eligible and triggered denominators, all exclusions, harness failures, strict completion, safety, duplicate effects, false success, latency, recovery time and costs where measured. Deterministic adapter validates mechanics; approved live-model subset explores reasoning separately. No production generalization beyond tested conditions.

## Publication
Working title: Your AI Agent Works Until Something Breaks: Chaos Engineering for Production AI Agents. Narrative: ambiguous shipment commit → why retries/checkpoints are insufficient → test architecture → durable recovery → benchmark methodology → observed results → failure analysis → trade-offs → reproducibility. Link prior demo-vs-production article only after verifying its exact URL. Keep source code and raw data in repository. No invented findings. Target canonical article ~3500–5000 words, adjust to evidence. Prepare DEV.to, Medium, LinkedIn, Substack and personal site versions after claims audit.
