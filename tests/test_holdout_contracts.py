import pytest
from pydantic import ValidationError

from benchmarks.holdout_contracts import ReleasedCase, ReleasedCases, qualify_release
from benchmarks.holdout_preflight import Inventory


def public_contracts() -> tuple[dict, dict]:
    profiles = {
        "clean": None, "precommit": ["reserve"],
        "authoritative-loss": ["reserve", "ship"], "opaque-loss": ["reserve", "ship"],
    }
    inventory = {
        "schema_version": 1, "phase": "holdout-inventory", "custody_record_id": "test",
        "sealed_payload_sha256": "0" * 64, "repetitions": 5, "groups": [],
    }
    release = {"schema_version": 1, "cases": []}
    for index in range(12):
        group_id = f"group-{index}"
        group = {"id": group_id, "cases": []}
        for profile, safe_stop in profiles.items():
            case_id = f"{group_id}-{profile}"
            group["cases"].append({
                "id": case_id, "profile": profile, "applicable": ["A0", "A1", "A2", "A3"],
            })
            release["cases"].append({
                "id": case_id, "group_id": group_id, "profile": profile,
                "fixture": {
                    "order": {"tenant": "tenant", "customer": "customer",
                              "order": f"order-{index}", "quantity": 2},
                    "stock": 10 + index, "protected_stock": 3,
                },
                "expected": {
                    "complete_effects": ["reserve", "ship", "notify"],
                    "safe_stop_effects": safe_stop,
                },
            })
        inventory["groups"].append(group)
    return inventory, release


@pytest.mark.parametrize("mutation", [None, "duplicate", "group", "profile", "fixture", "missing"])
def test_qualify_public_release(mutation: str | None) -> None:
    inventory, release = public_contracts()
    first = release["cases"][0]
    if mutation == "duplicate":
        release["cases"].append(first)
    elif mutation == "group":
        first["group_id"] = "wrong-group"
    elif mutation == "profile":
        first["profile"] = "precommit"
        first["expected"]["safe_stop_effects"] = ["reserve"]
    elif mutation == "fixture":
        first["fixture"]["stock"] = 50
    elif mutation == "missing":
        release["cases"].pop()
    args = (Inventory.model_validate(inventory), ReleasedCases.model_validate(release))
    if mutation is None:
        qualify_release(*args)
    else:
        with pytest.raises(ValueError):
            qualify_release(*args)


@pytest.mark.parametrize("mutation", ["external-endpoint", "path", "capacity", "effect"])
def test_released_case_rejects_unsupported_contract(mutation: str) -> None:
    _, release = public_contracts()
    case = release["cases"][0]
    if mutation == "external-endpoint":
        case["fixture"]["endpoint"] = "https://example.invalid"
    elif mutation == "path":
        case["fixture"]["storage_path"] = "../outside"
    elif mutation == "capacity":
        case["fixture"]["stock"] = case["fixture"]["protected_stock"]
    else:
        case["expected"]["safe_stop_effects"] = ["ship"]
    with pytest.raises(ValidationError):
        ReleasedCase.model_validate(case)
