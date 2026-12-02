"""Owned one-slot execution for public rehearsal of the focused benchmark."""

import asyncio
import json
import os
from pathlib import Path
from subprocess import TimeoutExpired
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from typing import Literal

from pydantic import BaseModel, ConfigDict

from agent_resilience.order.budget import CallBudget
from agent_resilience.order.cli import run_order
from agent_resilience.order.fixture import Fixture
from agent_resilience.order.service import Idempotency
from agent_resilience.order.workflow import Variant
from agent_resilience.windows_job import OwnedProcess
from benchmarks.holdout_freeze import Limits
from benchmarks.holdout_preflight import Profile

OUTPUT_TOO_LARGE = 4


class SlotRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    phase: Literal["public-rehearsal"]
    arm: Variant
    fixture: Fixture
    profile: Profile
    limits: Limits
    idempotency: Idempotency = "none"


def wait_owned(owner: OwnedProcess, remaining: float) -> int:
    try:
        return owner.child.wait(timeout=max(remaining, 0))
    except TimeoutExpired:
        owner.stop()
        raise TimeoutError("owned slot exceeded wall limit") from None


def run_public_slot(request: SlotRequest) -> dict[str, object]:
    if request.phase != "public-rehearsal" or request.limits.active_slots != 1:
        raise ValueError("only a single public rehearsal slot is supported")
    deadline = monotonic() + request.limits.wall_seconds
    with TemporaryDirectory(prefix=".order-run-slot-", dir=Path.cwd()) as workspace:
        root = Path(workspace).resolve()
        (root / "request.json").write_text(request.model_dump_json(), encoding="utf-8")
        with OwnedProcess([
            sys.executable, "-m", "benchmarks.holdout_slot", str(root),
        ]) as owner:
            if monotonic() >= deadline:
                raise TimeoutError("owned slot setup exceeded wall limit")
            owner.release()
            code = wait_owned(owner, deadline - monotonic())
            if monotonic() > deadline:
                raise TimeoutError("owned slot exceeded wall limit")
            if code == OUTPUT_TOO_LARGE:
                raise ValueError("slot result exceeds frozen record limit")
            if code != 0 or owner.active():
                raise OSError("slot failed or left live descendants")
        with (root / "result.json").open("rb") as stream:
            payload = stream.read(request.limits.attempt_record_bytes + 1)
        if len(payload) > request.limits.attempt_record_bytes:
            raise ValueError("slot result exceeds frozen record limit")
        result = json.loads(payload)
        if not isinstance(result, dict):
            raise ValueError("slot did not return a result object")
        return result


def child(root: Path) -> int:
    if sys.stdin.buffer.readline(8) != b"start\n":
        return 2
    request = SlotRequest.model_validate_json((root / "request.json").read_bytes())
    os.chdir(root)
    limits = request.limits
    budget = CallBudget(
        limits.service_calls, limits.mutation_dispatches,
        limits.a0_attempts_per_operation if request.arm == "A0" else limits.attempts_per_operation,
    )
    profile = request.profile
    result = asyncio.run(run_order(
        "approved", request.arm, fixture=request.fixture, budget=budget,
        idempotency=request.idempotency,
        drop_shipment=profile in {"authoritative-loss", "opaque-loss"},
        fail_before_shipment=profile == "precommit", opaque_lookup=profile == "opaque-loss",
    ))
    payload = json.dumps(result, separators=(",", ":")).encode()
    if len(payload) > limits.attempt_record_bytes:
        return OUTPUT_TOO_LARGE
    with (root / "result.json").open("xb") as stream:
        stream.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(child(Path(sys.argv[1])))
