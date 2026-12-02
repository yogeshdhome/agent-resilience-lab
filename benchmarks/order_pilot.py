"""Run the fixed development-only order matrix and preserve each attempt."""

import argparse
import asyncio
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import sqlite3
from statistics import median
from typing import cast, Literal
from uuid import uuid4

from agent_resilience.order.cli import run_order
from agent_resilience.order.crash_trial import run_order_crash
from agent_resilience.order.workflow import Variant


def sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def summarize(raw: Path) -> dict[str, object]:
    rows = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines()]
    cells = {}
    for case, variant in sorted({(row["case"], row["variant"]) for row in rows}):
        selected = [row for row in rows if row["case"] == case and row["variant"] == variant]
        results = [row["result"] for row in selected if row["status"] == "valid"]
        cell: dict[str, object] = {
            "attempted": len(selected),
            "valid": len(results),
            "outcomes": dict(Counter(result["verdict"]["outcome"] for result in results)),
        }
        for metric in ("candidate_ns", "verification_ns", "initial_worker_ns",
                       "termination_ns", "restart_and_recovery_ns"):
            samples = [result[metric] for result in results if metric in result]
            if samples:
                cell[f"median_{metric}"] = median(samples)
        cells[f"{case}/{variant}"] = cell
    return {"attempted": len(rows), "statuses": dict(Counter(row["status"] for row in rows)),
            "raw_sha256": sha(raw), "cells": cells}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="new directory for the development artifacts")
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()
    output: Path = args.output
    raw = output / "attempts.jsonl"
    if args.summarize_only:
        print(json.dumps(summarize(raw), indent=2))
        return
    if platform.system() != "Windows":
        parser.error("the complete pilot requires Windows Job Objects")

    root = Path.cwd().resolve()
    output = output.resolve()
    if not output.is_relative_to(root / "benchmarks") or output == root / "benchmarks":
        parser.error("output must be a new directory under benchmarks/")
    arms: tuple[Variant, ...] = ("A0", "A1", "A2", "A3")
    cases = ("clean", "lost-response", "opaque-response")
    schedule = [(case, arm, rep) for rep in range(1, 4) for case in cases for arm in arms]
    rng = random.Random(20813)
    rng.shuffle(schedule)
    schedule.extend([("worker-crash", "A3", 1), ("opaque-worker-crash", "A3", 1)])
    sources = [*sorted(Path("src").rglob("*.py")), Path("uv.lock"), Path("pyproject.toml"),
               Path(__file__).relative_to(root), Path("benchmarks/order_pilot_protocol.md")]
    run_id = uuid4().hex
    output.mkdir()
    metadata = {
        "schema_version": 1, "run_id": run_id, "phase": "development", "order_seed": 20813,
        "started_utc": datetime.now(UTC).isoformat(), "platform": platform.platform(),
        "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
        "source_hashes": {path.as_posix(): sha(path) for path in sources},
        "planned": schedule,
    }
    (output / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    with raw.open("x", encoding="utf-8") as stream:
        for index, (case, arm, rep) in enumerate(schedule, start=1):
            record: dict[str, object] = {
                "run_id": run_id, "index": index, "case": case, "variant": arm,
                "rep": rep, "status": "valid",
            }
            try:
                if case.endswith("worker-crash"):
                    result = run_order_crash(opaque_lookup=case.startswith("opaque"))
                else:
                    result = asyncio.run(run_order(
                        "approved", cast(Variant, arm), drop_shipment=case != "clean",
                        opaque_lookup=case == "opaque-response",
                    ))
                    if result["shipment_response_lost"] != (case != "clean"):
                        record["status"] = "activation_mismatch"
                record["result"] = result
            except (OSError, RuntimeError, sqlite3.Error) as exc:
                record.update(status="harness_error", error=type(exc).__name__)
            stream.write(json.dumps(record) + "\n")
            stream.flush()
    summary = summarize(raw)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run_id": run_id, "attempted": summary["attempted"],
                      "statuses": summary["statuses"]}))
    counts = cast(dict[Literal["valid"], int], summary["statuses"])
    raise SystemExit(int(counts.get("valid", 0) != len(schedule)))


if __name__ == "__main__":
    main()
