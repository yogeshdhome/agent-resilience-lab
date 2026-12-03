# AgentResilience Lab

A local research prototype for testing whether a tool-using agent's **business transaction** survives failure, not merely whether its process restarts. It drives a synthetic order-fulfillment workflow (reserve inventory, create shipment, notify) through injected response loss, definitive rejection and real owned-worker termination, then checks the outcome with a read-only verifier that reads the service's database rather than trusting the agent's claim.

**Scope.** This is a focused transaction-recovery conformance study, not a general chaos-engineering framework. It contains one synthetic workflow, four deterministic recovery policies (A0 standard, A1 bounded retry, A2 durable checkpoints, A3 transaction-aware reconciliation), two downstream service contracts (no deduplication, durable idempotency), and an optional deterministic LangGraph adapter. It makes no LLM or provider calls. Model faults, tool schema faults, checkpoint-write faults, concurrent workers, compensation, OpenTelemetry export, a Linux process backend and CI are **not implemented**. The project name is provisional.

## Results

[Recovery v2 results](docs/extension-benchmark-results.md) report 192 deterministic application attempts and 64 actual owned-worker termination trials, all valid. Under the fixture's durable idempotency contract, bounded retry and the two durable recovery policies each completed 24 of 24 application attempts and eight of eight process trials with zero observed critical violations. Without deduplication, the same tests exposed different safety outcomes even when completion counts matched. Each cell repeats a small number of distinct deterministic conditions; results are descriptive, from known synthetic fixtures on one Windows host. [Article on DEV](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-recovered-but-did-your-business-transaction-31g3) ([repository copy](blog/canonical-publication.md)) · [Release package](docs/release-package.md) · [Development report](docs/development-report.md)

The frozen benchmark executed the source archived in [provenance/extension-v2/source.zip](provenance/extension-v2/freeze.json), which is byte-identical to commit `6ec8ca37028ab830ebea50456fe49d491466fd4d`. Later commits fix defects found in review (see [Post-freeze changes](reviews/reproducibility_audit.md#post-freeze-changes-2026-12-02)), so `python -m benchmarks.extension_freeze` verifies the working tree only on that commit. The publication audit below checks the archived bytes and is valid on any later commit.

That commit is tagged `benchmark-v2-freeze`. It predates `.gitattributes`, so on Windows clone it with line-ending conversion disabled before running the freeze check (the command also requires the recorded host environment):

```powershell
git -c core.autocrlf=false clone --branch benchmark-v2-freeze https://github.com/yogeshdhome/agent-resilience-lab.git agent-resilience-lab-freeze
```

## Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/).
- Windows for the real process-termination trials (they use Windows Job Objects) and permission to bind an ephemeral loopback port. Application-level trials, the verifier and all audits run anywhere.
- Evidence files are hash-bound. The repository's `.gitattributes` disables line-ending conversion; do not override it, or digest checks will fail.

## Run locally

From the repository root in PowerShell:

```powershell
uv sync --locked --extra agent
uv run --locked --no-sync python -m agent_resilience.order.cli approved
uv run --locked --no-sync python -m agent_resilience.order.cli approved --variant A3 --drop-shipment-response --opaque-lookup --idempotency durable
uv run --locked --no-sync python -m agent_resilience.order.crash_trial --variant A3 --window before_dispatch --idempotency durable
uv run --locked --no-sync --extra agent python -m examples.adapters.langgraph_order
```

The order CLI also accepts `unapproved` and `out-of-stock`, `--variant A0..A3`, `--drop-shipment-response` or `--fail-before-shipment`, `--opaque-lookup` and `--idempotency none|durable`. The crash trial accepts `--window before_dispatch|after_commit_before_response`. A process trial takes roughly 10–25 seconds; a `{"status": "harness_error"}` result means the harness could not verify its fault window and recorded nothing as an outcome.

The earlier single-write receipt fixture remains available:

```powershell
uv run --locked --no-sync python -m agent_resilience.cli examples/receipt/control.json
uv run --locked --no-sync python -m agent_resilience.cli examples/receipt/lost-response.json
uv run --locked --no-sync python -m agent_resilience.cli examples/receipt/worker-crash.json
```

Run from a writable working directory; each run creates and removes a private `.order-run-*` or `.receipt-run-*` directory there.

## Verify

```powershell
uv run --locked --no-sync --extra agent python -m pytest
uv run --locked --no-sync ruff check .
uv run --locked --no-sync python -m blog.audit_publication
```

Set `RESILIENCE_TEST_LOOPBACK=1` to include the real process and loopback tests in pytest (about four minutes). `blog.audit_publication` re-scores all 256 retained attempts against the frozen schedule, archived source and published counts without running new trials. Type checking uses `uv run --locked --no-sync python -m mypy src`; on hosts where Windows Application Control blocks mypy's compiled modules, see the [reproducibility audit](reviews/reproducibility_audit.md#post-freeze-changes-2026-12-02) for the substitute check that was run.

## Repository layout

| Path | Contents |
|---|---|
| `src/agent_resilience/order/` | Fixture service, reference workflow variants, read-only verifier, crash harness |
| `src/agent_resilience/` | Earlier receipt fixture and the Windows Job Object supervisor |
| `benchmarks/` | Protocols, frozen manifests, runners, analyzers and raw JSONL ledgers |
| `provenance/` | Frozen source archives, schedules and digests |
| `docs/`, `reviews/` | Results, architecture, threat model, audits and review records |
| `specs/`, `.specify/` | Spec Kit features 001–004 and the project constitution |
| `blog/` | Canonical article, platform drafts, figures and their generators |

Project principles are in [.specify/memory/constitution.md](.specify/memory/constitution.md). The most recent feature is [004 recovery extension](specs/004-recovery-extension/spec.md). `AGENTS.md`, `KICKOFF.md` and `RESEARCH_PLAN.md` are the original instructions given to the coding agent that built the project; they describe a broader target than what was delivered.

## License

Released under the [MIT License](LICENSE). Third-party dependencies keep their own licenses; versions are pinned in `uv.lock`.
