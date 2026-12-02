"""Run an owned public rehearsal without any holdout input or approval path."""

import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import sqlite3
from statistics import median
from time import perf_counter_ns
from uuid import uuid4

from benchmarks.focused_analysis import analyze
from benchmarks.focused_development import Manifest
from benchmarks.holdout_freeze import Limits, digest
from benchmarks.holdout_ledger import AttemptLedger
from benchmarks.holdout_preflight import Profile
from benchmarks.holdout_schedule import ARM_ORDER, Slot
from benchmarks.holdout_slot import SlotRequest, run_public_slot

PROFILES: tuple[Profile, ...] = ("clean", "precommit", "authoritative-loss", "opaque-loss")


def rehearse(output: Path) -> int:
    public_file = Path("benchmarks/focused_development.json")
    manifest = Manifest.model_validate_json(public_file.read_bytes())
    group = manifest.groups[0]
    limits = Limits(
        active_slots=1, wall_seconds=20, service_calls=40, mutation_dispatches=12,
        attempts_per_operation=2, a0_attempts_per_operation=1, attempt_record_bytes=2**21,
    )
    rows = [(profile, arm) for profile in PROFILES for arm in ARM_ORDER]
    slots = [
        Slot(index=index, group_id=group.id, case_id=f"{group.id}/{profile}", profile=profile,
             arm=arm, repetition=1, applicability="applicable", exclusion_reason=None)
        for index, (profile, arm) in enumerate(rows, 1)
    ]
    run_id = uuid4().hex
    public = [*Path("src").rglob("*.py"), *Path("benchmarks").glob("*.py"),
              Path("uv.lock"), Path("pyproject.toml"), public_file]
    (output / "run.json").write_text(json.dumps({
        "run_id": run_id, "phase": "development", "schema_version": 1,
        "planned": [(slot.case_id, slot.arm, slot.repetition) for slot in slots],
        "case_groups": {slot.case_id: group.id for slot in slots},
        "limits": limits.model_dump(), "platform": platform.platform(),
        "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
        "source_hashes": {path.as_posix(): digest(path.read_bytes()) for path in sorted(public)},
    }, indent=2), encoding="utf-8")
    raw = output / "attempts.jsonl"
    timing = []
    verdicts: Counter[str] = Counter()
    with raw.open("x", encoding="utf-8", newline="\n") as stream:
        ledger = AttemptLedger(stream, slots, run_id, limits.attempt_record_bytes)
        for slot in slots:
            request = SlotRequest(phase="public-rehearsal", arm=slot.arm, fixture=group.fixture,
                                  profile=slot.profile, limits=limits)
            started = perf_counter_ns()
            try:
                result = run_public_slot(request)
                activated = (
                    result["precommit_failure_observed"] == (slot.profile == "precommit")
                    and result["shipment_response_lost"] == slot.profile.endswith("-loss")
                )
                status = "valid" if activated else "activation_mismatch"
                evidence: dict[str, object] = {"status": status, "result": result}
                if activated:
                    verdict = result["verdict"]
                    if not isinstance(verdict, dict):
                        raise ValueError("slot verdict is malformed")
                    verdicts[str(verdict["outcome"])] += 1
            except TimeoutError:
                evidence = {"status": "wall_timeout"}
            except (OSError, ValueError, KeyError) as exc:
                evidence = {"status": "harness_error", "error": type(exc).__name__}
                ledger.append(slot, evidence)
                break  # Ownership, output or evidence failure requires investigation.
            elapsed = perf_counter_ns() - started
            timing.append(elapsed)
            evidence["slot_wall_ns"] = elapsed
            ledger.append(slot, evidence)
    summary = analyze(raw, output / "run.json")
    summary["raw_sha256"] = digest(raw.read_bytes())
    summary["business_outcomes"] = dict(verdicts)
    summary["slot_wall_median_ns"] = median(timing) if timing else None
    summary["slot_wall_max_ns"] = max(timing, default=None)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return int(summary["valid"] != len(slots))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    path = args.output.resolve()
    if path.parent != (Path.cwd() / "benchmarks").resolve():
        parser.error("output must be a new direct child of benchmarks/")
    path.mkdir()
    raise SystemExit(rehearse(path))


if __name__ == "__main__":
    main()
