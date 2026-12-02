import json

import pytest
from pydantic import ValidationError

from benchmarks.holdout_preflight import inspect_inventory


def test_inventory() -> None:
    payload = inventory()
    result = inspect_inventory(json.dumps(payload).encode())
    assert result["applicable_slots"] == 960
    assert result["planned_primary_pairs"] == 240
    assert result["inapplicable_slots"] == 0
    assert result["sealed_payload_checked"] is False
    assert result["holdout_execution_authorized"] is False


def test_documented_secondary_arm_exclusion() -> None:
    payload = inventory()
    first = payload["groups"][0]["cases"][0]
    first["applicable"].remove("A0")
    first["exclusions"] = {"A0": "test-only example"}
    result = inspect_inventory(json.dumps(payload).encode())
    assert result["applicable_slots"] == 955
    assert result["planned_primary_pairs"] == 240
    assert result["inapplicable_slots"] == 5


@pytest.mark.parametrize("mutation", [
    "payload", "duplicate", "profile", "unpaired", "reason", "digest", "phase",
])
def test_rejects_invalid_inventory(mutation: str) -> None:
    payload = inventory()
    first = payload["groups"][0]["cases"][0]
    if mutation == "payload":
        first["expected_effects"] = ["ship"]
    elif mutation == "duplicate":
        first["id"] = payload["groups"][1]["cases"][0]["id"]
    elif mutation == "profile":
        first["profile"] = "precommit"
    elif mutation == "unpaired":
        first["applicable"].remove("A2")
        first["exclusions"] = {"A2": "test-only example"}
    elif mutation == "reason":
        first["applicable"].remove("A0")
    elif mutation == "digest":
        payload["sealed_payload_sha256"] = "invalid"
    else:
        payload["phase"] = "development"
    with pytest.raises(ValidationError):
        inspect_inventory(json.dumps(payload).encode())


def inventory() -> dict:
    # These generated IDs test the metadata contract only. No fixture payload exists.
    profiles = ("clean", "precommit", "authoritative-loss", "opaque-loss")
    return {
        "schema_version": 1, "phase": "holdout-inventory",
        "custody_record_id": "test-custody", "sealed_payload_sha256": "a" * 64,
        "repetitions": 5,
        "groups": [
            {"id": f"group-{index}", "cases": [
                {"id": f"case-{index}-{profile}", "profile": profile,
                 "applicable": ["A0", "A1", "A2", "A3"]}
                for profile in profiles
            ]}
            for index in range(12)
        ],
    }
