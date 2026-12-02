"""Compile an opaque inventory into a stable, fully accounted schedule."""

from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, ConfigDict

from benchmarks.holdout_preflight import Arm, Inventory, Profile

ARM_ORDER: tuple[Arm, ...] = ("A0", "A1", "A2", "A3")


class Slot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    index: int
    group_id: str
    case_id: str
    profile: Profile
    arm: Arm
    repetition: int
    applicability: Literal["applicable", "inapplicable"]
    exclusion_reason: str | None


def compile_schedule(inventory: Inventory, seed: int) -> tuple[Slot, ...]:
    if not 0 <= seed < 2**64:
        raise ValueError("schedule seed must be an unsigned 64-bit integer")
    candidates = []
    for group in inventory.groups:
        for case in group.cases:
            for repetition in range(1, inventory.repetitions + 1):
                for arm in ARM_ORDER:
                    key = f"{group.id}/{case.id}/{repetition}/{arm}".encode("ascii")
                    rank = sha256(seed.to_bytes(8, "big") + key).digest()
                    candidates.append((rank, key, group.id, case, repetition, arm))
    candidates.sort(key=lambda row: (row[0], row[1]))
    return tuple(
        Slot(
            index=index, group_id=group_id, case_id=case.id, profile=case.profile,
            arm=arm, repetition=repetition,
            applicability="applicable" if arm in case.applicable else "inapplicable",
            exclusion_reason=case.exclusions.get(arm),
        )
        for index, (_, _, group_id, case, repetition, arm) in enumerate(candidates, start=1)
    )
