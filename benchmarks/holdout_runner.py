"""Holdout boundary validation. This module cannot dispatch experiments."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from benchmarks.holdout_contracts import ReleasedCases, qualify_release
from benchmarks.holdout_freeze import (
    Artifact, Environment, Freeze, FrozenModel, digest, validate_readiness,
)
from benchmarks.holdout_preflight import Digest, OpaqueID
from benchmarks.holdout_schedule import Slot

MAX_RELEASED_BYTES = 1_048_576


class Approval(FrozenModel):
    schema_version: Literal[1]
    scope: Literal["holdout-execution"]
    decision: Literal["approved", "denied"]
    freeze_sha256: Digest
    reviewer_id: OpaqueID


@dataclass(frozen=True)
class AuthorizedRelease:
    freeze_sha256: str
    freeze: Freeze
    slots: tuple[Slot, ...]
    cases: ReleasedCases


def authorize_release(
    freeze_bytes: bytes, inventory_bytes: bytes, custody_attestation: bytes,
    environment: Environment, read_public_artifact: Callable[[Artifact], bytes],
    approval: Approval | None, verify_reviewer: Callable[[Approval], bool],
    read_released: Callable[[int], bytes],
) -> AuthorizedRelease:
    """Load committed case bytes only after the trusted reviewer check passes.

    The host operator must supply verify_reviewer from an authenticated approval
    source. No file, command-line flag, or caller-supplied name establishes trust.
    read_released receives a maximum read size and must return bytes from one read.
    """
    freeze_hash = digest(freeze_bytes)
    if (
        approval is None or approval.decision != "approved"
        or approval.scope != "holdout-execution"
        or approval.freeze_sha256 != freeze_hash or not verify_reviewer(approval)
    ):
        raise PermissionError("verified approval for this exact freeze is required")
    freeze, inventory, slots = validate_readiness(
        freeze_bytes, inventory_bytes, custody_attestation, environment, read_public_artifact,
    )
    payload = read_released(MAX_RELEASED_BYTES + 1)
    if len(payload) > MAX_RELEASED_BYTES or digest(payload) != freeze.released_payload_sha256:
        raise ValueError("released payload does not match the freeze")
    try:
        cases = ReleasedCases.model_validate_json(payload)
        qualify_release(inventory, cases)
    except (ValidationError, ValueError):
        raise ValueError("released cases failed qualification") from None
    return AuthorizedRelease(freeze_hash, freeze, slots, cases)
