"""Validate opaque holdout metadata without loading fixtures or running experiments."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

type Arm = Literal["A0", "A1", "A2", "A3"]
type Profile = Literal["clean", "precommit", "authoritative-loss", "opaque-loss"]
type OpaqueID = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{0,47}$")]
type Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
type Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]

ARMS = frozenset({"A0", "A1", "A2", "A3"})
PROFILES = frozenset({"clean", "precommit", "authoritative-loss", "opaque-loss"})
REPETITIONS = 5
MAX_BYTES = 65_536


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: OpaqueID
    profile: Profile
    applicable: Annotated[list[Arm], Field(min_length=2, max_length=4)]
    exclusions: dict[Arm, Reason] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_arms(self) -> "Case":
        arms = set(self.applicable)
        if len(arms) != len(self.applicable):
            raise ValueError("duplicate applicable arm")
        if not {"A2", "A3"} <= arms:
            raise ValueError("each primary case must support paired A2 and A3")
        if set(self.exclusions) != ARMS - arms:
            raise ValueError("each inapplicable arm requires exactly one exclusion reason")
        return self


class Group(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: OpaqueID
    cases: Annotated[list[Case], Field(min_length=4, max_length=4)]

    @model_validator(mode="after")
    def check_profiles(self) -> "Group":
        if {case.profile for case in self.cases} != PROFILES:
            raise ValueError("each group must contain each required profile exactly once")
        return self


class Inventory(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: Literal[1]
    phase: Literal["holdout-inventory"]
    custody_record_id: OpaqueID
    sealed_payload_sha256: Digest
    repetitions: Literal[5]
    groups: Annotated[list[Group], Field(min_length=12, max_length=12)]

    @model_validator(mode="after")
    def check_identifiers(self) -> "Inventory":
        if len({group.id for group in self.groups}) != len(self.groups):
            raise ValueError("duplicate group ID")
        cases = [case.id for group in self.groups for case in group.cases]
        if len(set(cases)) != len(cases):
            raise ValueError("duplicate case ID")
        return self


def inspect_inventory(payload: bytes) -> dict[str, object]:
    if len(payload) > MAX_BYTES:
        raise ValueError("opaque inventory exceeds size limit")
    inventory = Inventory.model_validate_json(payload)
    cases = [case for group in inventory.groups for case in group.cases]
    slots = sum(len(case.applicable) for case in cases) * REPETITIONS
    return {
        "status": "opaque_inventory_valid",
        "inventory_sha256": sha256(payload).hexdigest(),
        "declared_sealed_payload_sha256": inventory.sealed_payload_sha256,
        "custody_record_id": inventory.custody_record_id,
        "groups": len(inventory.groups),
        "cases": len(cases),
        "applicable_slots": slots,
        "inapplicable_slots": len(cases) * len(ARMS) * REPETITIONS - slots,
        "planned_primary_pairs": len(cases) * REPETITIONS,
        "sealed_payload_checked": False,
        "holdout_execution_authorized": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("inventory", type=Path, help="opaque JSON metadata only")
    args = parser.parse_args()
    if not args.inventory.is_file():
        parser.error("use a regular opaque inventory JSON file")
    try:
        with args.inventory.open("rb") as stream:
            result = inspect_inventory(stream.read(MAX_BYTES + 1))
    except ValidationError as exc:
        # Do not echo rejected values, which may include accidentally revealed inputs.
        print(json.dumps({
            "status": "invalid_inventory",
            "errors": [{"field": list(error["loc"]), "type": error["type"]}
                       for error in exc.errors(include_input=False)],
        }))
        raise SystemExit(2) from None
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "invalid_inventory", "error": type(exc).__name__}))
        raise SystemExit(2) from None
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
