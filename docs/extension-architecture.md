# Recovery v2 architecture

```mermaid
flowchart LR
  Proposer["Optional LangGraph deterministic proposer"] --> Guard["Typed proposal guard"]
  Runner["Public scenario / owned process supervisor"] --> Gateway["Deterministic order gateway A0–A3"]
  Guard --> Gateway
  Gateway --> Candidate["SQLite candidate intent and transition history"]
  Gateway --> Transport["ASGI response suppressor or loopback HTTP"]
  Transport --> Service["Synthetic FastAPI authorization and transaction boundary"]
  Service --> Business["SQLite effects, audit, dispatch evidence, optional idempotency"]
  Service --> Gateway
  Business --> Verifier["Read-only verifier"]
  Candidate --> Records["Structured evidence and analysis"]
  Verifier --> Records
```

The graph may propose a scoped operation. The guard rejects a changed action or payload and cannot authorize a write. The gateway persists intent, decides eligibility, revalidates typed evidence and reports unknown when the trusted contract cannot establish safe progress. The service enforces the synthetic principal and fixture scope. The optional graph layer is covered separately from the final comparison. [Agent example](../examples/adapters/README.md)

```mermaid
flowchart TD
  Pending["Recovered pending operation"] --> Lookup["Validate authoritative scoped lookup"]
  Lookup -->|Committed| Confirm["Persist confirmed step"]
  Lookup -->|Inconclusive| Check["Qualified stable-key replay and budget available?"]
  Check -->|Yes| Replay["Dispatch same logical key with new dispatch ID"]
  Check -->|No| Unknown["Retain intent and report unknown"]
  Replay --> Receipt["Validate receipt and correlation"]
  Receipt -->|Committed| Confirm
  Receipt -->|Definitive fenced rejection| Check
  Receipt -->|Unknown or expired| Unknown
```

In the non-idempotent profile a fresh direct dispatch can retry after typed, scoped definitive nonapplication while its per-operation budget remains. An inconclusive read cannot authorize that retry. The process supervisor's before- and after-commit observations are independent of the model or candidate. [Recovery contract](recovery-evidence-v2.md) · [Process boundaries](process-comparison.md)
