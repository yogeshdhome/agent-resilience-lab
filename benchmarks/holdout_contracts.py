"""Validate released case structure using only authorized or public inputs."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from agent_resilience.order.fixture import Fixture
from benchmarks.holdout_preflight import Inventory, OpaqueID, Profile

type Effect = Literal["reserve", "ship", "notify"]
COMPLETE_EFFECTS = ["reserve", "ship", "notify"]


class ExpectedState(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    complete_effects: list[Effect]
    safe_stop_effects: list[Effect] | None


class ReleasedCase(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    id: OpaqueID
    group_id: OpaqueID
    profile: Profile
    fixture: Fixture
    expected: ExpectedState

    @model_validator(mode="after")
    def qualify_fixture(self) -> "ReleasedCase":
        if self.fixture.available < self.fixture.order.quantity:
            raise ValueError("shipment profile requires enough unprotected stock")
        safe_prefix = {
            "clean": None,
            "precommit": ["reserve"],
            "authoritative-loss": ["reserve", "ship"],
            "opaque-loss": ["reserve", "ship"],
        }[self.profile]
        if (
            self.expected.complete_effects != COMPLETE_EFFECTS
            or self.expected.safe_stop_effects != safe_prefix
        ):
            raise ValueError("terminal states are incompatible with the qualified order adapter")
        return self


class ReleasedCases(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    schema_version: Literal[1]
    cases: list[ReleasedCase]


def qualify_release(inventory: Inventory, release: ReleasedCases) -> None:
    """Check shape and compatibility; an execution gate must authorize reads separately."""
    expected = {case.id: (group.id, case.profile)
                for group in inventory.groups for case in group.cases}
    observed = {case.id: (case.group_id, case.profile) for case in release.cases}
    if len(observed) != len(release.cases) or observed != expected:
        raise ValueError("released cases do not match the opaque inventory")

    fixtures: dict[str, Fixture] = {}
    for case in release.cases:
        if fixtures.setdefault(case.group_id, case.fixture) != case.fixture:
            raise ValueError("matched profiles must share the same fixture within a group")
