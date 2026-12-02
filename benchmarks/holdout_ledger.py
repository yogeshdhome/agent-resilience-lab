"""Append one durable record per applicable planned slot."""

from collections.abc import Iterable
import json
import os
from typing import TextIO

from benchmarks.holdout_schedule import Slot


class AttemptLedger:
    def __init__(
        self, stream: TextIO, slots: Iterable[Slot], run_id: str,
        maximum_bytes: int, *, freeze_sha256: str | None = None,
    ) -> None:
        self.stream = stream
        self.slots = {slot.index: slot for slot in slots if slot.applicability == "applicable"}
        self.run_id = run_id
        self.maximum_bytes = maximum_bytes
        self.freeze_sha256 = freeze_sha256
        self.attempted: set[int] = set()

    def append(self, slot: Slot, observation: dict[str, object]) -> None:
        if self.slots.get(slot.index) != slot or slot.index in self.attempted:
            raise ValueError("slot is excluded, unknown or already attempted")
        row = {
            **observation, "run_id": self.run_id, "index": slot.index, "case": slot.case_id,
            "variant": slot.arm, "rep": slot.repetition,
        }
        if self.freeze_sha256 is not None:
            row["freeze_sha256"] = self.freeze_sha256
        encoded = json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
        if len(encoded.encode("utf-8")) > self.maximum_bytes:
            raise ValueError("attempt exceeds record limit")
        self.stream.write(encoded)
        self.stream.flush()
        os.fsync(self.stream.fileno())
        self.attempted.add(slot.index)
