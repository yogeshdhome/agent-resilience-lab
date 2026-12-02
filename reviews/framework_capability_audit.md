# Framework capability assessment

Classification applies to the development implementation. “Verified” means scoped implementation evidence and archived or recorded tests, rather than a new run or a general production guarantee.

| Capability | Classification | Implementation and evidence |
|---|---|---|
| Core fault injection engine | Partially implemented | Exact fixed receipt phases and seeded selection, plus fixture-specific order transport. No general adapter registry or duration mechanism. [Receipt engine](../src/agent_resilience/receipt.py) · [Receipt tests](../tests/test_receipt.py) |
| Declarative experiment configuration | Implemented and verified | Strict receipt schema and bounded development manifest. [Receipt schema](../src/agent_resilience/model.py) · [Manifest tests](../tests/test_focused_development.py) |
| Python SDK and CLI | Partially implemented | Runnable CLI and Python entry points. No stable extension SDK contract. [CLI](../src/agent_resilience/cli.py) · [Receipt quickstart](../specs/001-receipt-conformance/quickstart.md) |
| Framework-independent interfaces | Partially implemented | The core has no provider imports. Proposed general observer, injector and runner protocols are absent. [Target design](../specs/design.md) · [Current implementation](../src/agent_resilience/receipt.py) |
| Agent orchestration adapters | Planned | Current workflow is fixed HTTP control flow. [Workflow](../src/agent_resilience/order/workflow.py) |
| Model failure injection | Planned | No LLM or model dispatch exists in the reference candidate. [Scope](../specs/design.md) |
| Tool failure injection | Partially implemented | Definitive rejection and committed response suppression for the fixture; broad tool error and schema drift coverage absent. [Service](../src/agent_resilience/order/service.py) · [Tests](../tests/test_order.py) |
| Response-loss injection | Implemented and verified | ASGI shipment response suppression and exact dispatch/effect link in current rehearsal. [Transport](../src/agent_resilience/order/cli.py) · [Rehearsal records](../benchmarks/rehearsal-001/attempts.jsonl) |
| Actual worker termination | Implemented and verified | Windows owned-job crash for receipt plus A3 order diagnostics. [Supervisor](../src/agent_resilience/windows_job.py) · [Process tests](../tests/test_order_crash.py) · [Pilot](../benchmarks/pilot-run-001/attempts.jsonl) |
| Checkpoint storage faults | Planned | No checkpoint corruption/write-fault injector. [Requirements](../specs/requirements.md) |
| Durable execution | Partially implemented | Local single-worker SQLite progress and a verified A3 restart; no general workflow runtime or cross-arm process comparison. [Workflow](../src/agent_resilience/order/workflow.py) · [Process tests](../tests/test_order_crash.py) |
| Dispatch intent persistence | Implemented and verified | Transactional local row before POST, checked on reopen. [Workflow](../src/agent_resilience/order/workflow.py) · [Reopen test](../tests/test_order.py) |
| Transaction reconciliation | Implemented and verified | Exact fixture-effect lookup and conservative unknown outcome. [Service](../src/agent_resilience/order/service.py) · [Loss tests](../tests/test_order.py) |
| Idempotency support | Planned | Candidate progress avoids some repeat dispatches. Service deliberately allows repeated shipment effects and has no downstream idempotency store. [Service](../src/agent_resilience/order/service.py) |
| Independent invariant verification | Implemented and verified | Separate read-only business check plus adversarial mutations. [Verifier](../src/agent_resilience/order/verifier.py) · [Tests](../tests/test_order.py) |
| Network fault injection | Planned | Loopback is used for real processes. ASGI suppression is application-level. [Process service](../src/agent_resilience/order/crash_child.py) |
| Concurrency faults | Planned | No concurrent recovery qualification. [Design](../specs/design.md) |
| Compound failures | Planned | No composition engine or validated compound matrix. [Original plan](../benchmarks/scenario_manifest_draft.yaml) |
| Experiment isolation | Implemented and verified | Trusted synthetic fixture, private workspaces, Job Object ownership, bounded public slots and cleanup. Arbitrary hostile plugins remain out of scope. [Supervisor](../src/agent_resilience/windows_job.py) · [Ownership test](../tests/test_crash_trial.py) · [Runner tests](../tests/test_holdout_runner.py) |
| Reporting and reproducibility | Partially implemented | Archived raw/plan/summary hashes and repeatable analysis; historical snapshot and environment recovery differ. [Audit](reproducibility_audit.md) |
| Holdout execution | Explicitly out of scope | Deferred by user approval. Gate helpers have public tests and no execution integration. [Gate](../benchmarks/holdout_gate.md) |

**Positioning:** A research prototype for focused, local transaction-recovery testing of tool-using workflows. Its reproducible development evidence is stronger than its general integration and fault coverage. Describe the broader chaos-engineering framework as the project vision.
