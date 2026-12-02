"""Execute only public development fixtures for the focused benchmark."""

from argparse import ArgumentParser
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import sqlite3
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from agent_resilience.order.cli import run_order
from agent_resilience.order.fixture import Fixture, SyntheticID
from agent_resilience.order.workflow import Variant
from benchmarks.focused_analysis import analyze

ARMS: tuple[Variant, ...] = ("A0", "A1", "A2", "A3")
PROFILES = ("clean", "precommit", "authoritative-loss", "opaque-loss")


class Group(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    id: SyntheticID
    fixture: Fixture


class Manifest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    schema_version: Literal[1]
    phase: Literal["development"]
    seed: Annotated[int, Field(ge=0, lt=2**64)]
    repetitions: Annotated[int, Field(ge=1, le=5)]
    groups: Annotated[list[Group], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def validate_groups(self) -> "Manifest":
        if len({group.id for group in self.groups}) != len(self.groups):
            raise ValueError("duplicate fixture group")
        for group in self.groups:
            if group.fixture.available < group.fixture.order.quantity:
                raise ValueError("each group must be eligible for the shipment fault")
        return self


async def execute(manifest: Manifest, output: Path, payload: bytes) -> int:
    cases = {
        f"{group.id}/{profile}": (group, profile)
        for group in manifest.groups for profile in PROFILES
    }
    schedule = [(case, arm, rep) for case in cases for rep in range(1, manifest.repetitions + 1)
                for arm in ARMS]
    Random(manifest.seed).shuffle(schedule)
    run_id = uuid4().hex
    sources = [Path("uv.lock"), Path("pyproject.toml"), *sorted(Path("src").rglob("*.py")),
               Path("benchmarks/focused_analysis.py"), Path("benchmarks/focused_development.py")]
    with (output / "run.json").open("x", encoding="utf-8") as stream:
        json.dump({
            "run_id": run_id, "phase": "development", "schema_version": 1,
            "seed": manifest.seed, "planned": schedule,
            "case_groups": {case: group.id for case, (group, _) in cases.items()},
            "manifest_sha256": sha256(payload).hexdigest(),
            "python": platform.python_version(), "platform": platform.platform(),
            "sqlite": sqlite3.sqlite_version,
            "source_hashes": {path.as_posix(): sha256(path.read_bytes()).hexdigest()
                              for path in sources},
        }, stream, indent=2)
    (output / "manifest.json").write_bytes(payload)
    raw = output / "attempts.jsonl"
    with raw.open("x", encoding="utf-8") as stream:
        for index, (case, arm, rep) in enumerate(schedule, 1):
            group, profile = cases[case]
            row: dict[str, object] = {
                "run_id": run_id, "index": index, "case": case, "variant": arm, "rep": rep,
                "status": "valid",
            }
            precommit = profile == "precommit"
            lost = profile.endswith("-loss")
            try:
                result = await run_order(
                    "approved", arm, fixture=group.fixture, fail_before_shipment=precommit,
                    drop_shipment=lost, opaque_lookup=profile == "opaque-loss",
                )
                if (
                    result["precommit_failure_observed"] != precommit
                    or result["shipment_response_lost"] != lost
                ):
                    row["status"] = "activation_mismatch"
                row["result"] = result
            except (OSError, RuntimeError, sqlite3.Error) as exc:
                row.update(status="harness_error", error=type(exc).__name__)
            stream.write(json.dumps(row) + "\n")
            stream.flush()
    summary = analyze(raw, output / "run.json")
    summary["raw_sha256"] = sha256(raw.read_bytes()).hexdigest()
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return int(summary["valid"] != len(schedule))


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = (Path.cwd() / "benchmarks").resolve()
    output = args.output.resolve()
    if output.parent != root or not args.manifest.is_file():
        parser.error("use a regular manifest file and a new direct child of benchmarks/")
    with args.manifest.open("rb") as stream:
        payload = stream.read(65_537)
    if len(payload) > 65_536:
        parser.error("manifest exceeds 65536 bytes")
    manifest = Manifest.model_validate_json(payload)
    output.mkdir()
    raise SystemExit(asyncio.run(execute(manifest, output, payload)))


if __name__ == "__main__":
    main()
