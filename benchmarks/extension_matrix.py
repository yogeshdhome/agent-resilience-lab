"""Compile the proposed transaction-recovery comparison and run public smoke only."""

import argparse
import asyncio
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import platform
import sqlite3
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from agent_resilience.order.budget import CallBudget
from agent_resilience.order.cli import run_order
from agent_resilience.order.evidence import RECOVERY_VERSION
from agent_resilience.order.fixture import Fixture, SyntheticID
from agent_resilience.order.observation import rescore
from agent_resilience.order.service import Idempotency
from agent_resilience.order.workflow import Variant

MANIFEST = Path(__file__).with_name("extension_manifest.json")
type Application = Literal["clean", "precommit", "authoritative-loss", "opaque-loss"]
type Window = Literal["before_dispatch", "after_commit_before_response"]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Group(Record):
    id: SyntheticID
    fixture: Fixture
    process: bool


class Limits(Record):
    maximum_active_slots: Literal[1]
    application_wall_seconds: Literal[20]
    process_planning_seconds: Literal[75]
    service_calls_per_worker: Literal[40]
    application_mutation_dispatches: Literal[12]
    attempt_record_bytes: Literal[2097152]


class Manifest(Record):
    schema_version: Literal[1]
    phase: Literal["proposed-final-development-comparison"]
    recovery_version: Literal["order-recovery-v2"]
    order_seed: Annotated[int, Field(ge=0, lt=2**64)]
    repetitions: Literal[2]
    arms: list[Variant]
    contracts: list[Idempotency]
    groups: Annotated[list[Group], Field(min_length=3, max_length=3)]
    application_profiles: list[Application]
    process_windows: list[Window]
    process_lookup: Literal["authoritative"]
    limits: Limits
    final_execution_authorized: Literal[False]

    @model_validator(mode="after")
    def check_matrix(self) -> "Manifest":
        if (
            self.recovery_version != RECOVERY_VERSION
            or self.arms != ["A0", "A1", "A2", "A3"]
            or self.contracts != ["none", "durable"]
            or self.application_profiles != ["clean", "precommit", "authoritative-loss",
                                             "opaque-loss"]
            or self.process_windows != ["before_dispatch", "after_commit_before_response"]
            or len({group.id for group in self.groups}) != 3
            or sum(group.process for group in self.groups) != 2
            or any(group.fixture.available < group.fixture.order.quantity for group in self.groups)
        ):
            raise ValueError("invalid comparison matrix")
        return self


@dataclass(frozen=True)
class Slot:
    group: str
    stratum: Literal["application", "process"]
    profile: str
    variant: Variant
    idempotency: Idempotency
    repetition: int

    def coordinate(self) -> bytes:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()


def compile_matrix(manifest: Manifest) -> list[Slot]:
    slots = [Slot(group.id, "application", profile, arm, contract, repetition)
             for group, profile, arm, contract, repetition in product(
                 manifest.groups, manifest.application_profiles, manifest.arms,
                 manifest.contracts, range(1, manifest.repetitions + 1),
             )]
    slots.extend(Slot(group.id, "process", window, arm, contract, repetition)
                 for group, window, arm, contract, repetition in product(
                     [group for group in manifest.groups if group.process],
                     manifest.process_windows, manifest.arms, manifest.contracts,
                     range(1, manifest.repetitions + 1),
                 ))
    seed = manifest.order_seed.to_bytes(8, "big")
    # Run application and process in separate host blocks; pair by frozen coordinates.
    return sorted(slots, key=lambda slot: (
        slot.stratum, sha256(seed + slot.coordinate()).digest(), slot.coordinate(),
    ))


async def smoke(manifest: Manifest, output: Path) -> int:
    group = next(group for group in manifest.groups if group.id == "scarce-stock")
    selected = [
        slot for slot in compile_matrix(manifest)
        if slot.group == group.id and slot.stratum == "application" and slot.repetition == 1
        and (slot.profile == "opaque-loss" or (slot.profile == "precommit" and slot.variant == "A3"))
    ]
    run_id = uuid4().hex
    metadata = {
        "schema_version": 1, "phase": "extension-development-smoke", "run_id": run_id,
        "manifest_sha256": sha256(MANIFEST.read_bytes()).hexdigest(),
        "python": platform.python_version(), "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version, "planned": [asdict(slot) for slot in selected],
    }
    (output / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    valid = 0
    with (output / "attempts.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for index, slot in enumerate(selected, 1):
            row: dict[str, object] = {
                "schema_version": 1, "run_id": run_id, "index": index,
                "slot": asdict(slot), "status": "valid",
            }
            try:
                budget = CallBudget(
                    manifest.limits.service_calls_per_worker,
                    manifest.limits.application_mutation_dispatches, 1 if slot.variant == "A0" else 2,
                )
                async with asyncio.timeout(manifest.limits.application_wall_seconds):
                    result = await run_order(
                        "approved", slot.variant, fixture=group.fixture, idempotency=slot.idempotency,
                        drop_shipment=slot.profile == "opaque-loss",
                        opaque_lookup=slot.profile == "opaque-loss",
                        fail_before_shipment=slot.profile == "precommit", budget=budget,
                    )
                state = result["evidence"]["business"]
                if not isinstance(state, dict):
                    raise ValueError("missing retained business observation")
                verdict = rescore(state, group.fixture, result["claim"], profile=slot.profile)
                if verdict != result["verdict"]["outcome"]:
                    raise ValueError("retained evidence disagrees with verdict")
                activated = (result["shipment_response_lost"] if slot.profile == "opaque-loss"
                             else result["precommit_failure_observed"])
                row.update(status="valid" if activated else "activation_mismatch", result=result)
            except TimeoutError:
                row["status"] = "wall_timeout"
            except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
                row.update(status="harness_error", error=type(exc).__name__)
            encoded = json.dumps(row, separators=(",", ":")) + "\n"
            if len(encoded.encode()) > manifest.limits.attempt_record_bytes:
                raise ValueError("smoke record exceeded limit")
            stream.write(encoded)
            stream.flush()
            valid += int(row["status"] == "valid")
    print(json.dumps({"phase": metadata["phase"], "planned": len(selected), "valid": valid}))
    return int(valid != len(selected))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--public-smoke-output", type=Path)
    args = parser.parse_args()
    manifest = Manifest.model_validate_json(MANIFEST.read_bytes())
    if args.public_smoke_output is None:
        slots = compile_matrix(manifest)
        schedule = b"\n".join(slot.coordinate() for slot in slots) + b"\n"
        print(json.dumps({
            "application": sum(slot.stratum == "application" for slot in slots),
            "process": sum(slot.stratum == "process" for slot in slots),
            "schedule_sha256": sha256(schedule).hexdigest(),
            "final_execution_authorized": False,
        }))
        return
    output = args.public_smoke_output.resolve()
    if output.parent != Path.cwd().resolve() / "benchmarks":
        parser.error("output must be a new direct child of benchmarks/")
    output.mkdir()
    raise SystemExit(asyncio.run(smoke(manifest, output)))


if __name__ == "__main__":
    main()
