import asyncio
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent_resilience.order.cli import run_order
from benchmarks.focused_development import Manifest


def load_manifest() -> dict:
    path = Path(__file__).resolve().parents[1] / "benchmarks" / "focused_development.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_development_manifest_rejects_holdout_and_invalid_capacity() -> None:
    payload = load_manifest()
    with pytest.raises(ValidationError):
        Manifest.model_validate({**payload, "phase": "holdout"})
    payload["groups"][1]["fixture"]["protected_stock"] = 4
    with pytest.raises(ValidationError):
        Manifest.model_validate(payload)


def test_nondefault_identity_and_protected_stock_survive_recovery() -> None:
    manifest = Manifest.model_validate(load_manifest())
    fixture = manifest.groups[1].fixture
    result = asyncio.run(run_order("approved", "A3", fixture=fixture, drop_shipment=True))
    assert result["shipment_response_lost"]
    assert result["verdict"] == {
        "outcome": "complete", "invariants_ok": True, "stock": 3,
        "effects": ["reserve", "ship", "notify"],
        "fault_evidence": {
            "phase": "postcommit", "audit_sequence": 2, "effect_sequence": 2, "verified": True,
        },
    }
