"""Typed evidence for the trusted synthetic fulfillment service boundary."""

from hashlib import sha256
import json
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from .fixture import Order

type Operation = Literal["reserve", "ship", "notify"]
type Digest = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
type DispatchID = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{32}$")]

RECOVERY_VERSION = "order-recovery-v2"
def fingerprint(order: Order) -> str:
    return sha256(json.dumps(order.model_dump(), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def operation_key(operation: str, order: Order) -> str:
    scope = (order.tenant, order.order, operation)
    return sha256(json.dumps(scope, separators=(",", ":")).encode()).hexdigest()


class RecoveryEvidence(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    schema_version: Literal[1]
    source: Literal["synthetic-fulfillment"]
    operation: Operation
    logical_key: Digest
    scope: Order
    payload_sha256: Digest
    dispatch_id: DispatchID
    request_dispatch_id: DispatchID | None
    audit_sequence: Annotated[int, Field(gt=0)]
    effect_sequence: Annotated[int, Field(gt=0)] | None
    outcome: Literal["committed", "not-applied"]
    consistency: Literal["authoritative", "dispatch-fenced"]


def validate_response(
    response: httpx.Response, operation: str, expected: Order, *,
    dispatch_id: str | None = None, definitive: bool = False,
) -> RecoveryEvidence | None:
    if response.status_code != (503 if definitive else 200):
        return None
    try:
        body = response.json()
        if definitive:
            body = body["detail"]["evidence"]
        evidence = RecoveryEvidence.model_validate(body)
    except (ValidationError, ValueError, KeyError, TypeError):
        return None
    if (
        evidence.operation != operation or evidence.scope != expected
        or evidence.logical_key != operation_key(operation, expected)
        or evidence.payload_sha256 != fingerprint(expected)
        or evidence.request_dispatch_id != dispatch_id
    ):
        return None
    if definitive:
        return evidence if (
            dispatch_id is not None and evidence.dispatch_id == dispatch_id
            and evidence.outcome == "not-applied" and evidence.effect_sequence is None
            and evidence.consistency == "dispatch-fenced"
        ) else None
    return evidence if (
        evidence.outcome == "committed" and evidence.effect_sequence is not None
        and evidence.consistency == "authoritative"
    ) else None
