# Quickstart

Run `uv sync --locked`, then run `uv run python -m agent_resilience.order.cli approved`, `uv run python -m agent_resilience.order.cli unapproved` and `uv run python -m agent_resilience.order.cli out-of-stock` from the repository root. The JSON verdict distinguishes fulfillment from safe denial.

The controls make no network requests. On Windows, asyncio itself needs permission to create an internal loopback socket pair. Run in a writable working directory.

Run the matched simulated response-loss case with `uv run python -m agent_resilience.order.cli approved --variant A3 --drop-shipment-response`. Add `--opaque-lookup` to confirm safe noncompletion. Use `--variant A1` or `--variant A2` to see a duplicate shipment flagged as a violation and exit code 1. A requested fault that does not activate exits 2.

On Windows with localhost access, run `uv run python -m agent_resilience.order.crash_trial` or add `--opaque-lookup`. Both use actual abrupt worker termination after independently verifying the shipment commit. The authoritative case completes. The opaque case reports safe noncompletion. The matched ASGI pilot and A3-only process diagnostics are described in the [development protocol](../../benchmarks/order_pilot_protocol.md).
