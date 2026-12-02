import json

import pytest

from benchmarks.holdout_freeze import (
    ARTIFACTS, Artifact, Environment, digest, schedule_digest, validate_readiness,
)
from benchmarks.holdout_preflight import Inventory
from benchmarks.holdout_runner import Approval, authorize_release
from benchmarks.holdout_schedule import compile_schedule
from test_holdout_contracts import public_contracts


def artifact(role: Artifact) -> bytes:
    return f"public-test-{role}".encode()


def changed_artifact(role: Artifact) -> bytes:
    return b"changed"


@pytest.fixture
def inputs() -> tuple[bytes, bytes, bytes, bytes, Environment]:
    opaque, cases = public_contracts()
    inventory = json.dumps(opaque).encode()
    release = json.dumps(cases).encode()
    custody = b"public test attestation only"
    environment = Environment(python="test", platform="test", sqlite="test", uv="test")
    seed = 326022
    slots = compile_schedule(Inventory.model_validate(opaque), seed)
    freeze = json.dumps({
        "schema_version": 1, "phase": "holdout", "custody_record_id": "test",
        "custody_attestation_sha256": digest(custody),
        "inventory_sha256": digest(inventory),
        "sealed_payload_sha256": opaque["sealed_payload_sha256"],
        "released_payload_sha256": digest(release), "schedule_sha256": schedule_digest(slots),
        "schedule_seed": seed, "bootstrap_seed": 20261130,
        "environment": environment.model_dump(),
        "limits": {
            "active_slots": 1, "wall_seconds": 20, "service_calls": 40,
            "mutation_dispatches": 12, "attempts_per_operation": 2,
            "a0_attempts_per_operation": 1, "attempt_record_bytes": 2 * 1024 * 1024,
        },
        "artifacts": {role: digest(artifact(role)) for role in ARTIFACTS},
    }).encode()
    return freeze, inventory, release, custody, environment


def approved(freeze: bytes) -> Approval:
    return Approval(
        schema_version=1, scope="holdout-execution", decision="approved",
        freeze_sha256=digest(freeze), reviewer_id="test-reviewer",
    )


def test_schedule_keeps_indices_on_exclusion(inputs) -> None:
    _, opaque, _, _, _ = inputs
    raw = json.loads(opaque)
    inventory = Inventory.model_validate(raw)
    slots = compile_schedule(inventory, 326022)
    assert len(slots) == 960
    assert schedule_digest(slots) == (
        "444735b938b011f6d6cefffe241fda0790ee7b4aff7d11f4dc3eda14e2130ad0"
    )
    assert len({(slot.case_id, slot.repetition) for slot in slots if slot.arm == "A2"}) == 240
    raw["groups"].reverse()
    assert compile_schedule(Inventory.model_validate(raw), 326022) == slots
    case = raw["groups"][0]["cases"][0]
    case["applicable"].remove("A0")
    case["exclusions"] = {"A0": "public test"}
    changed = compile_schedule(Inventory.model_validate(raw), 326022)
    assert [(s.index, s.case_id, s.repetition, s.arm) for s in changed] == [
        (s.index, s.case_id, s.repetition, s.arm) for s in slots
    ]
    assert sum(s.applicability == "inapplicable" for s in changed) == 5


@pytest.mark.parametrize("failure", ["artifact", "custody", "inventory", "environment", "schedule"])
def test_freeze_rejects_drift(inputs, failure: str) -> None:
    freeze, opaque, _, custody, environment = inputs
    reader = artifact
    if failure == "artifact":
        reader = changed_artifact
    elif failure == "custody":
        custody += b"changed"
    elif failure == "inventory":
        opaque += b" "
    elif failure == "environment":
        environment = environment.model_copy(update={"python": "changed"})
    else:
        raw = json.loads(freeze)
        raw["schedule_seed"] += 1
        freeze = json.dumps(raw).encode()
    with pytest.raises(ValueError):
        validate_readiness(freeze, opaque, custody, environment, reader)


@pytest.mark.parametrize("failure", ["missing", "denied", "digest", "scope", "provenance"])
def test_unapproved_gate_does_not_read_release(inputs, failure: str) -> None:
    freeze, opaque, _, custody, environment = inputs
    approval = approved(freeze)
    changes = {
        "denied": {"decision": "denied"}, "digest": {"freeze_sha256": "a" * 64},
        "scope": {"scope": "development"},
    }
    record = None if failure == "missing" else approval.model_copy(update=changes.get(failure, {}))

    def unexpected_read(size: int) -> bytes:
        pytest.fail("protected inputs were read before approval")

    with pytest.raises(PermissionError):
        authorize_release(freeze, opaque, custody, environment, artifact, record,
                          lambda _: failure != "provenance", unexpected_read)


@pytest.mark.parametrize("failure", [None, "swapped", "bad-qualification"])
def test_release_is_checked_before_return(inputs, failure: str | None) -> None:
    freeze, opaque, release, custody, environment = inputs
    if failure == "bad-qualification":
        raw = json.loads(release)
        raw["cases"][0]["id"] = "unmatched"
        release = json.dumps(raw).encode()
        committed = json.loads(freeze)
        committed["released_payload_sha256"] = digest(release)
        freeze = json.dumps(committed).encode()
    seen = []

    def read(size: int) -> bytes:
        seen.append(size)
        return release + b" " if failure == "swapped" else release

    arguments = (freeze, opaque, custody, environment, artifact, approved(freeze),
                 lambda _: True, read)
    if failure:
        with pytest.raises(ValueError):
            authorize_release(*arguments)
    else:
        result = authorize_release(*arguments)
        assert len(result.slots) == 960
        assert len(result.cases.cases) == 48
    assert len(seen) == 1
