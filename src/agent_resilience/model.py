"""Strict configuration and repeatable fault decisions."""

import hashlib
import hmac
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

type Phase = Literal["before_commit", "after_commit_before_response"]
type Claim = Literal["complete", "failed", "unknown"]


class Fault(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    phase: Phase
    probability_bps: Annotated[int, Field(ge=0, le=10_000)] = 10_000


class Experiment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal[1]
    seed: Annotated[int, Field(ge=0, lt=2**64)]
    policy: Literal["baseline", "reconcile"] = "reconcile"
    lookup: Literal["authoritative", "opaque"] = "authoritative"
    execution: Literal["in_process", "worker_crash"] = "in_process"
    fault: Fault | None = None

    @model_validator(mode="after")
    def validate_crash(self) -> "Experiment":
        if self.execution == "worker_crash" and (
            self.fault is None or self.fault.phase != "after_commit_before_response"
            or self.fault.probability_bps != 10_000
        ):
            raise ValueError("worker_crash requires a forced post-commit fault")
        return self


def selected(seed: int, phase: Phase, probability_bps: int) -> bool:
    coordinate = f"v1|receipt|candidate|1|1|{phase}".encode()
    digest = hmac.digest(seed.to_bytes(8, "big"), coordinate, hashlib.sha256)
    return int.from_bytes(digest, "big") * 10_000 < probability_bps * 2**256
