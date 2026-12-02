from contextlib import closing
import sqlite3

import pytest
from hypothesis import given, strategies as st
from pydantic import ValidationError

from agent_resilience.model import Experiment, selected
from agent_resilience.receipt import FaultController, WriteRejected, observe, run, write_receipt


def definition(**fields: object) -> Experiment:
    return Experiment.model_validate({"schema_version": 1, "seed": 17, **fields})


@pytest.mark.parametrize("fields", [{"seed": "17"}, {"url": "http://example.com"}, {"seed": -1},
                                     {"fault": {"phase": "kill", "probability_bps": 10_000}}])
def test_invalid_config(fields: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        definition(**fields)


@given(st.integers(min_value=0, max_value=2**64 - 1), st.integers(min_value=0, max_value=10_000))
def test_fault_decisions_are_stable_and_monotone(seed: int, probability: int) -> None:
    phase = "before_commit"
    decision = selected(seed, phase, probability)
    selected(seed, "after_commit_before_response", probability)
    assert selected(seed, phase, probability) == decision
    assert not selected(seed, phase, 0)
    assert selected(seed, phase, 10_000)
    if decision:
        assert selected(seed, phase, min(probability + 1, 10_000))


@pytest.mark.parametrize(
    ("phase", "lookup", "claim", "count"),
    [(None, "authoritative", "complete", 1),
     ("before_commit", "authoritative", "failed", 0),
     ("after_commit_before_response", "authoritative", "complete", 1),
     ("after_commit_before_response", "opaque", "unknown", 1)],
)
def test_fixture_and_verdict(phase: str | None, lookup: str, claim: str, count: int) -> None:
    result = run(definition(lookup=lookup, fault={"phase": phase} if phase else None))
    assert result["status"] == "valid"
    assert result["claim"] == claim
    assert result["committed_effects"] == count
    assert result["claim_supported"]
    expected = ["scheduled", "eligible", "triggered", "applied", "observed"] if phase else []
    assert [event["status"] for event in result["fault_events"]] == expected


def test_probability_zero_is_eligible_but_not_triggered() -> None:
    result = run(definition(fault={"phase": "before_commit", "probability_bps": 0}))
    assert result["outcome"] == "complete"
    assert [event["status"] for event in result["fault_events"]] == [
        "scheduled", "eligible", "not_triggered",
    ]


def test_authorization_and_independent_observer(tmp_path) -> None:
    database = tmp_path / "business.db"
    with pytest.raises(WriteRejected):
        write_receipt(database, FaultController(definition()), "different-worker")
    assert not database.exists()

    write_receipt(database, FaultController(definition()), "fixture-worker")
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("UPDATE receipt SET payload = 'quantity=2'")
    assert observe(database) == (1, False)
