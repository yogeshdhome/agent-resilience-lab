"""Publication comparison runner with an external exact-digest approval boundary."""

from collections.abc import Callable
from dataclasses import asdict
import json
import os
from pathlib import Path
import sqlite3
from typing import cast
from uuid import uuid4

from agent_resilience.order.crash_child import CrashWindow
from agent_resilience.order.crash_trial import run_order_crash
from benchmarks.extension_analysis import outcome, summarize
from benchmarks.extension_freeze import FREEZE, ROOT, digest, verify
from benchmarks.extension_matrix import Manifest, compile_matrix
from benchmarks.holdout_freeze import Limits
from benchmarks.holdout_preflight import Profile
from benchmarks.holdout_slot import SlotRequest, run_public_slot

SCOPE = "agent-resilience-v2-publication-benchmark"


def execute_approved(
    output: Path, verify_reviewer: Callable[[str, str], bool],
) -> dict[str, object]:
    """The operator must supply authenticated review, outside this repository."""
    proposed = (FREEZE / "freeze.json").read_bytes()
    freeze_digest = digest(proposed)
    if not verify_reviewer(SCOPE, freeze_digest):
        raise PermissionError("explicit trusted approval for the exact publication freeze is required")
    verify(ROOT, FREEZE)
    if (FREEZE / "freeze.json").read_bytes() != proposed:
        raise ValueError("freeze changed during approval validation")
    output = output.resolve()
    if output.parent != ROOT / "benchmarks" or Path.cwd().resolve() != ROOT:
        raise ValueError("run from the frozen root and use a new direct child of benchmarks/")
    manifest = Manifest.model_validate_json((ROOT / "benchmarks/extension_manifest.json").read_bytes())
    planned = compile_matrix(manifest)
    fixtures = {group.id: group.fixture for group in manifest.groups}
    run_id = uuid4().hex
    output.mkdir()
    (output / "run.json").write_text(json.dumps({
        "schema_version": 1, "phase": "approved-publication-comparison", "run_id": run_id,
        "freeze_sha256": freeze_digest, "planned": [asdict(slot) for slot in planned],
    }, indent=2) + "\n", encoding="utf-8")
    limits = Limits(
        active_slots=1, wall_seconds=manifest.limits.application_wall_seconds,
        service_calls=manifest.limits.service_calls_per_worker,
        mutation_dispatches=manifest.limits.application_mutation_dispatches,
        attempts_per_operation=2, a0_attempts_per_operation=1,
        attempt_record_bytes=manifest.limits.attempt_record_bytes,
    )
    rows = []
    raw = output / "attempts.jsonl"
    with raw.open("x", encoding="utf-8", newline="\n") as stream:
        for index, slot in enumerate(planned, 1):
            fixture = fixtures[slot.group]
            entry: dict = {"schema_version": 1, "run_id": run_id, "index": index,
                           "freeze_sha256": freeze_digest, "slot": asdict(slot)}
            try:
                result: dict
                if slot.stratum == "application":
                    result = run_public_slot(SlotRequest(
                        phase="public-rehearsal", arm=slot.variant, fixture=fixture,
                        profile=cast(Profile, slot.profile), limits=limits,
                        idempotency=slot.idempotency,
                    ))
                    activated = (result["shipment_response_lost"] == slot.profile.endswith("-loss")
                                 and result["precommit_failure_observed"]
                                 == (slot.profile == "precommit"))
                else:
                    result = dict(run_order_crash(
                        variant=slot.variant, fixture=fixture, idempotency=slot.idempotency,
                        window=cast(CrashWindow, slot.profile),
                    ))
                    activated = True  # Process runner rejects invalid activation before return.
                if activated:
                    observed = outcome(slot, result, fixture)
                    recorded = (result["verdict"]["outcome"] if slot.stratum == "application"
                                else result["process_outcome"])
                    if observed != recorded:
                        raise ValueError("scorer disagrees with retained evidence")
                entry.update(status="valid" if activated else "activation_mismatch", result=result)
            except TimeoutError:
                entry.update(status="wall_timeout")
            except (OSError, RuntimeError, ValueError, KeyError, sqlite3.Error) as exc:
                entry.update(status="harness_error", error=type(exc).__name__)
            line = json.dumps(entry, separators=(",", ":"), allow_nan=False) + "\n"
            if len(line.encode()) > limits.attempt_record_bytes:
                entry = {key: value for key, value in entry.items() if key != "result"}
                entry.update(status="harness_error", error="record_limit")
                line = json.dumps(entry, separators=(",", ":"), allow_nan=False) + "\n"
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
            rows.append(entry)
            if entry["status"] == "harness_error":
                break  # Fail closed on possible cleanup, ownership, or evidence drift.
    report = summarize(planned, rows, fixtures)
    report["raw_sha256"] = digest(raw.read_bytes())
    report["freeze_sha256"] = freeze_digest
    verify(ROOT, FREEZE)
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
