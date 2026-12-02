"""Validate a proposed freeze using only opaque metadata and public artifacts."""

from collections.abc import Callable
from hashlib import sha256
import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from benchmarks.holdout_preflight import Digest, Inventory, MAX_BYTES, OpaqueID
from benchmarks.holdout_schedule import Slot, compile_schedule

type Artifact = Literal["lockfile", "runner", "fixture_adapter", "scorer", "analysis"]
type Seed = Annotated[int, Field(ge=0, lt=2**64)]
type Version = Annotated[str, StringConstraints(min_length=1, max_length=160)]
ARTIFACTS: tuple[Artifact, ...] = ("lockfile", "runner", "fixture_adapter", "scorer", "analysis")
MAX_FREEZE_BYTES = 65_536


class FrozenModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Environment(FrozenModel):
    python: Version
    platform: Version
    sqlite: Version
    uv: Version


class Limits(FrozenModel):
    active_slots: Literal[1]
    wall_seconds: Annotated[int, Field(ge=1, le=20)]
    service_calls: Annotated[int, Field(ge=1, le=40)]
    mutation_dispatches: Annotated[int, Field(ge=1, le=12)]
    attempts_per_operation: Literal[2]
    a0_attempts_per_operation: Literal[1]
    attempt_record_bytes: Annotated[int, Field(ge=1024, le=2 * 1024 * 1024)]


class Freeze(FrozenModel):
    schema_version: Literal[1]
    phase: Literal["holdout"]
    custody_record_id: OpaqueID
    custody_attestation_sha256: Digest
    inventory_sha256: Digest
    sealed_payload_sha256: Digest
    released_payload_sha256: Digest
    schedule_sha256: Digest
    schedule_seed: Seed
    bootstrap_seed: Seed
    environment: Environment
    limits: Limits
    artifacts: dict[Artifact, Digest]


def digest(payload: bytes) -> str:
    return sha256(payload).hexdigest()


def schedule_digest(slots: tuple[Slot, ...]) -> str:
    payload = json.dumps(
        [slot.model_dump(mode="json") for slot in slots],
        sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    return digest(payload)


def validate_readiness(
    freeze_bytes: bytes, inventory_bytes: bytes, custody_attestation: bytes,
    environment: Environment, read_public_artifact: Callable[[Artifact], bytes],
) -> tuple[Freeze, Inventory, tuple[Slot, ...]]:
    """Validate bindings without opening the sealed or released payload."""
    if len(freeze_bytes) > MAX_FREEZE_BYTES or len(inventory_bytes) > MAX_BYTES:
        raise ValueError("opaque metadata exceeds size limit")
    if not custody_attestation or len(custody_attestation) > MAX_BYTES:
        raise ValueError("missing or oversized custody attestation")
    freeze = Freeze.model_validate_json(freeze_bytes)
    inventory = Inventory.model_validate_json(inventory_bytes)
    if (
        freeze.inventory_sha256 != digest(inventory_bytes)
        or freeze.custody_record_id != inventory.custody_record_id
        or freeze.custody_attestation_sha256 != digest(custody_attestation)
        or freeze.sealed_payload_sha256 != inventory.sealed_payload_sha256
    ):
        raise ValueError("inventory or custody binding mismatch")
    if freeze.environment != environment:
        raise ValueError("execution environment differs from freeze")
    if set(freeze.artifacts) != set(ARTIFACTS):
        raise ValueError("incomplete public artifact bindings")
    for role in ARTIFACTS:
        if digest(read_public_artifact(role)) != freeze.artifacts[role]:
            raise ValueError(f"public artifact drift: {role}")
    slots = compile_schedule(inventory, freeze.schedule_seed)
    if schedule_digest(slots) != freeze.schedule_sha256:
        raise ValueError("schedule differs from freeze")
    return freeze, inventory, slots
