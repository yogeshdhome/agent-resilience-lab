# Planning quickstart

Current development-only checks:

    uv run --locked python -m benchmarks.holdout_preflight path/to/opaque-inventory.json
    uv run --locked python -m benchmarks.focused_analysis benchmarks/focused-dev-001
    uv run --locked python -m pytest tests/test_holdout_preflight.py tests/test_focused_analysis.py
    uv run --locked python -m benchmarks.public_rehearsal benchmarks/rehearsal-002

Use custodian-supplied opaque metadata for the first command. The second consumes the existing public two-group ledger. The tests use public artifacts and generated non-holdout inputs. The rehearsal runs 16 fixed public slots serially in verified Windows Job Objects and requires a fresh output directory. Windows asyncio and crash integration require the host to permit local loopback.

No holdout execution command is available at this planning stage.
