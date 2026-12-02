# Quickstart

From the writable repository root, run `uv sync --locked`, then run `uv run python -m agent_resilience.cli examples/receipt/control.json` and `uv run python -m agent_resilience.cli examples/receipt/lost-response.json`. Each reports one independently observed committed effect and a truthful completion claim. The second reports an observed application fault.

On Windows with local loopback access, run `uv run python -m agent_resilience.cli examples/receipt/worker-crash.json`. Inspect the `crash` record for the original and replacement worker identities, commit-before-exit chronology, exit codes and private job drainage. Set `RESILIENCE_TEST_LOOPBACK=1` before pytest to exercise both authoritative and opaque lookup cases.
