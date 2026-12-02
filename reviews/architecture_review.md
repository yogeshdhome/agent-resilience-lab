# Actual architecture and AI relevance

## Implemented paths

```mermaid
flowchart LR
  Config["Public fixture and arm"] --> Runner["Runner or owned-slot supervisor"]
  Runner --> Worker["Deterministic Python workflow"]
  Worker --> Journal["Candidate SQLite progress and dispatch intent"]
  Worker --> Transport["In-process ASGI transport or loopback HTTP"]
  Transport --> Service["FastAPI synthetic business service"]
  Service --> Business["SQLite effects and authorization audit"]
  Business --> Observer["Read-only verifier"]
  Worker --> Observer
  Observer --> Ledger["Run ledger and derived analysis"]
```

| Layer | Implementation |
|---|---|
| Model boundary | Absent. No prompt, model adapter, provider call or LLM decision. |
| Orchestration | Fixed Python sequence of reserve, ship and notify through HTTPX. No LangGraph/provider dependency. |
| Recovery | A0–A3 branches in one deterministic workflow. Durable arms use separate candidate SQLite state. |
| Fault boundary | In-process response suppression after service success; fixture returns definitive rejection in the pre-commit profile. Actual order process mode uses Uvicorn and an after-commit barrier. |
| Supervisor | Windows Job Object startup gating, ownership and drain checks. The public rehearsal uses a bounded child for each in-process slot. |
| Business state | FastAPI validates synthetic principal and scope, commits effect and audit, and exposes lookup. |
| Verification and evidence | Separate read-only verifier against business tables plus candidate claim. Ledger retains summarized result and, in the rehearsal, exact fault correlation. |
| Analysis | Paired case/repetition differences and explicit denominators. The matched run weights two known groups equally. |

[Workflow](../src/agent_resilience/order/workflow.py) · [Service](../src/agent_resilience/order/service.py) · [Transport](../src/agent_resilience/order/cli.py) · [Verifier](../src/agent_resilience/order/verifier.py) · [Analysis](../benchmarks/focused_analysis.py)

## Actual A3 process diagnostic

```mermaid
sequenceDiagram
  participant W as Original A3 worker
  participant D as Candidate SQLite
  participant S as Loopback service
  participant O as Read-only observer
  participant J as Owned-job supervisor
  participant N as Replacement A3 worker
  W->>D: Persist shipment dispatching row
  W->>S: POST shipment
  S->>S: Commit shipment record and audit
  S-->>J: Signal commit and hold response
  J->>O: Verify durable partial business state
  O-->>J: Reservation and one shipment record
  J->>W: Terminate private Windows job
  J->>S: Release response after verified exit
  J->>N: Start distinct replacement
  N->>D: Read pending dispatch
  N->>S: Query scoped receipt
  alt Authoritative match
    N->>S: Continue to notification
  else Unavailable or inconclusive
    N->>D: Retain pending dispatch
  end
  O->>S: Verify final business records
```

The loopback fixture signals its release path and returns a 503 after the worker exits. The record does not assert packet-level delivery to that worker. [Crash supervisor](../src/agent_resilience/order/crash_trial.py) · [Service barrier](../src/agent_resilience/order/crash_child.py)

## Agent-specific relevance

Ambiguous remote writes are an established distributed-systems failure mode. The relevance to tool-using models is where their proposed actions become durable and where a generated or synthesized answer can diverge from service truth. This test holds action generation and execution deterministic so the evidence isolates infrastructure behavior within the chosen variant bundle. It does not evaluate whether a model chooses to retry, respects uncertainty, or generates truthful explanations when given partial receipts.

**Proposed integration:** Add one LangGraph adapter with a deterministic structured model stub. Its value is proving the execution contract fits a real orchestration boundary while keeping identical tool, scope and verifier semantics. A provider-backed experiment would answer a different question and requires separate approval. An adapter adds credibility to a framework claim, while the current engineering case study can explicitly describe the model-free execution layer. [Prior art and engines](../research/landscape.md)
