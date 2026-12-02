# AgentResilience Lab

[Recovery v2 results](docs/extension-benchmark-results.md) report 192 deterministic application attempts and 64 actual owned-worker termination trials. Under the fixture's durable idempotency contract, bounded retry and the two durable recovery policies each completed 24 of 24 application attempts and eight of eight process trials with zero observed critical violations. The same tests without deduplication exposed different safety outcomes even when completion counts matched. The study used known synthetic fixtures on one Windows host. [Canonical article](blog/canonical-publication.md) · [Release package](docs/release-package.md)

## Reproduce the V2 examples

From the repository root in PowerShell, install the locked optional agent dependencies and run the deterministic example, one application trial, and one owned-process trial:

```powershell
uv sync --locked --extra agent
uv run --locked --no-sync --extra agent python -m examples.adapters.langgraph_order
uv run --locked --no-sync python -m agent_resilience.order.cli approved --variant A3 --drop-shipment-response --opaque-lookup --idempotency durable
uv run --locked --no-sync python -m agent_resilience.order.crash_trial --variant A3 --window before_dispatch --idempotency durable
```

The process trial requires Windows Job Objects and ephemeral loopback access. The deterministic graph uses a local model stub. Re-score the retained benchmark without running new trials with `uv run --locked --no-sync python -m blog.audit_publication`. [Verified commands and figure regeneration](reviews/reproducibility_audit.md)

The [development report](docs/development-report.md) summarizes the measured synthetic transaction-recovery results and links to the raw evidence. The unseen holdout is deferred.

Local conformance experiments for consequential agent tool writes. The first feature checks a synthetic receipt against independently read SQLite state and distinguishes an acknowledged commit, a rolled-back write and a commit with a suppressed response.

## Run locally

Requires Python 3.12+ and uv.

```powershell
uv sync --locked
uv run python -m agent_resilience.cli examples/receipt/control.json
uv run python -m agent_resilience.cli examples/receipt/lost-response.json
uv run python -m agent_resilience.cli examples/receipt/worker-crash.json
uv run python -m pytest
uv run ruff check .
uv run python -m mypy src
```

Run from a writable working directory so each fixture can create and clean up its private SQLite directory. The lost-response example suppresses a response in-process. The worker-crash example requires Windows Job Objects and permission to connect to an ephemeral localhost port. It verifies a committed receipt while the first worker is alive, terminates its private job, and starts a replacement that reconciles through the surviving service. Set `RESILIENCE_TEST_LOOPBACK=1` to include both loopback cases in pytest. The project name and distribution license remain provisional.

The [order feature](specs/002-order-fulfillment/quickstart.md) runs the A0 order controls against a FastAPI fixture through an in-process ASGI transport. It reports candidate and verifier timing separately.

```powershell
uv run python -m agent_resilience.order.cli approved
uv run python -m agent_resilience.order.cli unapproved
uv run python -m agent_resilience.order.cli out-of-stock
```

## Spec Kit structure

Project principles are in [.specify/memory/constitution.md](.specify/memory/constitution.md). Feature 001 covers [receipt conformance](specs/001-receipt-conformance/spec.md). The active feature covers [order fulfillment](specs/002-order-fulfillment/spec.md). Existing Phase 0 evidence remains in research/ and benchmarks/. This repository uses the Spec Kit layout directly. Agent integration scaffolding is optional. [Spec Kit quickstart](https://github.github.com/spec-kit/quickstart)
