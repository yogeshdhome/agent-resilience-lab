"""Record three public process-development diagnostics, never a final run."""

from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
from uuid import uuid4

from agent_resilience.order.crash_child import CrashWindow, IdempotencyMode
from agent_resilience.order.crash_trial import OrderCrashRun, ProcessOutcome, run_order_crash
from agent_resilience.order.workflow import Variant

CASES: tuple[tuple[str, Variant, CrashWindow, IdempotencyMode, bool, ProcessOutcome], ...] = (
    ("a2-duplicate", "A2", "after_commit_before_response", "none", False, "violation"),
    ("a1-durable-opaque", "A1", "after_commit_before_response", "durable", True, "complete"),
    ("a3-before-dispatch", "A3", "before_dispatch", "none", False, "safe-noncompletion"),
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if sys.platform != "win32":
        raise OSError("the process smoke requires Windows Job Objects")
    root = Path.cwd()
    output = root / "benchmarks" / "extension-process-smoke-001"
    sources = [
        Path(__file__).resolve().relative_to(root.resolve()), Path("pyproject.toml"), Path("uv.lock"),
        *sorted(Path("src/agent_resilience/order").glob("*.py")),
        *(Path("src/agent_resilience") / name for name in ("crash.py", "model.py", "windows_job.py")),
    ]
    source_hashes = {path.as_posix(): digest(path) for path in sources}
    output.mkdir(exist_ok=False)
    run_id = uuid4().hex
    (output / "run.json").write_text(json.dumps({
        "schema_version": 1, "phase": "public-development-process-smoke",
        "run_id": run_id, "started_utc": datetime.now(UTC).isoformat(),
        "python": platform.python_version(), "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version, "source_hashes": source_hashes,
        "planned_cases": [
            {"case": case, "variant": arm, "window": window, "idempotency": profile,
             "opaque_lookup": opaque, "expected_outcome": expected}
            for case, arm, window, profile, opaque, expected in CASES
        ],
    }, indent=2) + "\n", encoding="utf-8")
    attempts = output / "attempts.jsonl"
    counts: Counter[str] = Counter()
    mismatches = 0
    with attempts.open("x", encoding="utf-8", newline="\n") as stream:
        for index, (case, arm, window, profile, opaque, expected) in enumerate(CASES, start=1):
            row: dict[str, object] = {"index": index, "case": case, "run_id": run_id}
            try:
                result: OrderCrashRun = run_order_crash(
                    variant=arm, window=window, idempotency=profile, opaque_lookup=opaque,
                )
                row.update(status="valid", result=result)
                outcome = result["process_outcome"]
                mismatches += int(outcome != expected)
            except OSError as exc:
                outcome = "harness_error"
                row.update(status=outcome, error=type(exc).__name__)
            counts[outcome] += 1
            stream.write(json.dumps(row, separators=(",", ":")) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    drift = [path.as_posix() for path in sources if digest(path) != source_hashes[path.as_posix()]]
    summary = {
        "schema_version": 1, "run_id": run_id, "planned": len(CASES),
        "attempted": sum(counts.values()), "outcomes": dict(counts),
        "unexpected_outcomes": mismatches, "source_drift_during_run": drift,
        "raw_sha256": digest(attempts),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary))
    return int(bool(drift or mismatches or counts["harness_error"]))


if __name__ == "__main__":
    raise SystemExit(main())
