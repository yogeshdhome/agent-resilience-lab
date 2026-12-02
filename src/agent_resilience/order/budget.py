"""Account for service calls and mutation dispatches before forwarding them."""

from collections import Counter
from dataclasses import dataclass, field
from typing import TypedDict


class BudgetExceeded(Exception):
    """The candidate attempted a call outside the fixed envelope."""


class Usage(TypedDict):
    calls: int
    mutation_dispatches: int
    by_operation: dict[str, int]


@dataclass
class CallBudget:
    maximum_calls: int
    maximum_mutations: int
    maximum_per_operation: int
    calls: int = 0
    mutations: Counter[str] = field(default_factory=Counter)

    def charge(self, operation: str | None) -> None:
        if self.calls >= self.maximum_calls:
            raise BudgetExceeded("service call limit")
        if operation is not None:
            if sum(self.mutations.values()) >= self.maximum_mutations:
                raise BudgetExceeded("mutation dispatch limit")
            if self.mutations[operation] >= self.maximum_per_operation:
                raise BudgetExceeded("operation dispatch limit")
            self.mutations[operation] += 1
        self.calls += 1

    def report(self) -> Usage:
        return {"calls": self.calls, "mutation_dispatches": sum(self.mutations.values()),
                "by_operation": dict(self.mutations)}
