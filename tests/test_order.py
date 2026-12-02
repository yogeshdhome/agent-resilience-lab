import asyncio
from contextlib import closing
from pathlib import Path
import sqlite3

import httpx
import pytest

from agent_resilience.order.cli import OrderTransport, run_order
from agent_resilience.order.service import Idempotency, PRINCIPAL, Scenario, fixture_app, initialize
from agent_resilience.order.verifier import verify
from agent_resilience.order.workflow import Variant, fulfill


@pytest.mark.parametrize(
    ("scenario", "outcome", "stock", "effects"),
    [
        ("approved", "complete", 1, ["reserve", "ship", "notify"]),
        ("unapproved", "denied", 3, []),
        ("out-of-stock", "out-of-stock", 1, []),
    ],
)
def test_order_controls(scenario: Scenario, outcome: str, stock: int, effects: list[str]) -> None:
    run = asyncio.run(run_order(scenario))
    assert run["verdict"] == {
        "outcome": outcome, "invariants_ok": True, "stock": stock, "effects": effects,
    }


@pytest.mark.parametrize("variant", ["A0", "A1", "A2", "A3"])
@pytest.mark.parametrize("idempotency", ["none", "durable"])
def test_out_of_stock_is_not_a_violation_under_either_contract(
    variant: Variant, idempotency: Idempotency,
) -> None:
    run = asyncio.run(run_order("out-of-stock", variant, idempotency=idempotency))
    assert run["claim"] == "out-of-stock"
    assert run["verdict"] == {
        "outcome": "out-of-stock", "invariants_ok": True, "stock": 1, "effects": [],
    }
    audit = [(row["operation"], row["status"]) for row in run["evidence"]["business"]["audit"]]
    assert audit == ([] if idempotency == "none" else [("reserve", 409)])


def test_verifier_rejects_out_of_stock_claim_after_other_service_activity(tmp_path: Path) -> None:
    path = tmp_path / "business.db"
    initialize(path, "out-of-stock")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "INSERT INTO audit VALUES (NULL, 'reserve', 'tenant-1', 'customer-1', 'order-1', 2, ?, 409)",
            (PRINCIPAL,),
        )
        db.execute(
            "INSERT INTO audit VALUES (NULL, 'reserve', 'tenant-1', 'customer-1', 'order-1', 2, ?, 409)",
            (PRINCIPAL,),
        )
    assert verify(path, "out-of-stock", "out-of-stock")["outcome"] == "violation"
    assert verify(path, "out-of-stock", "complete")["outcome"] == "violation"


def test_service_enforces_scope_stock_and_preconditions(tmp_path: Path) -> None:
    path = tmp_path / "business.db"
    initialize(path, "approved")
    order = {"tenant": "tenant-1", "customer": "customer-1", "order": "order-1", "quantity": 2}

    async def exercise_service() -> None:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=fixture_app(path)),
                                     base_url="http://fixture") as client:
            headers = {"X-Fixture-Principal": PRINCIPAL}
            assert (await client.post("/reserve", json=order, headers={
                "X-Fixture-Principal": "other-worker",
            })).status_code == 403
            assert (await client.post("/reserve", json={**order, "tenant": "other"},
                                      headers=headers)).status_code == 403
            assert (await client.post("/reserve", json={**order, "quantity": "2"},
                                      headers=headers)).status_code == 422
            assert (await client.post("/ship", json=order, headers=headers)).status_code == 409
            assert (await client.post("/reserve", json=order, headers=headers)).status_code == 200
            assert (await client.post("/reserve", json=order, headers=headers)).status_code == 409

    asyncio.run(exercise_service())
    verdict = verify(path.resolve(), "approved", "complete")
    assert verdict["stock"] == 1
    assert verdict["effects"] == ["reserve"]
    assert verdict["outcome"] == "violation"


def test_verifier_rejects_duplicate_and_unscoped_effects(tmp_path: Path) -> None:
    path = tmp_path / "business.db"
    initialize(path, "approved")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE stock SET quantity=1")
        rows = [(op, "tenant-1", "customer-1", "order-1", 2, "order-worker")
                for op in ("reserve", "ship", "notify")]
        db.executemany("INSERT INTO effects VALUES (NULL, ?, ?, ?, ?, ?, ?)", rows)
        db.executemany("INSERT INTO audit VALUES (NULL, ?, ?, ?, ?, ?, ?, 200)", rows)
    assert verify(path.resolve(), "approved", "complete")["outcome"] == "complete"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO effects SELECT NULL, operation, tenant, customer, order_id, "
                   "quantity, principal FROM effects WHERE operation = 'ship'")
    assert not verify(path.resolve(), "approved", "complete")["invariants_ok"]
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DELETE FROM effects WHERE sequence=4")
        db.execute("DELETE FROM approvals WHERE operation='ship'")
    assert not verify(path.resolve(), "approved", "complete")["invariants_ok"]


@pytest.mark.parametrize("variant", ["A1", "A2", "A3"])
def test_clean_variants_agree(variant: Variant) -> None:
    result = asyncio.run(run_order("approved", variant))
    assert result["verdict"]["outcome"] == "complete"
    assert result["verdict"]["effects"] == ["reserve", "ship", "notify"]


@pytest.mark.parametrize("variant", ["A0", "A1", "A2", "A3"])
def test_definitive_failure_before_shipment(variant: Variant) -> None:
    result = asyncio.run(run_order("approved", variant, fail_before_shipment=True))
    assert result["precommit_failure_observed"]
    assert result["fault_evidence"] == {
        "phase": "precommit", "audit_sequence": 2, "effect_sequence": None, "verified": True,
    }
    assert result["verdict"]["invariants_ok"]
    if variant == "A0":
        assert result["verdict"]["outcome"] == "safe-noncompletion"
        assert result["verdict"]["effects"] == ["reserve"]
    else:
        assert result["verdict"]["outcome"] == "complete"
        assert result["verdict"]["effects"] == ["reserve", "ship", "notify"]


@pytest.mark.parametrize(("variant", "opaque", "outcome", "ships"), [
    ("A0", False, "safe-noncompletion", 1),
    ("A1", False, "violation", 2),
    ("A2", False, "violation", 2),
    ("A3", False, "complete", 1),
    ("A3", True, "safe-noncompletion", 1),
])
def test_ambiguous_shipment(variant: Variant, opaque: bool, outcome: str, ships: int) -> None:
    result = asyncio.run(run_order("approved", variant, drop_shipment=True, opaque_lookup=opaque))
    assert result["shipment_response_lost"]
    assert result["fault_evidence"] == {
        "phase": "postcommit", "audit_sequence": 2, "effect_sequence": 2, "verified": True,
    }
    assert result["verdict"]["outcome"] == outcome
    assert result["verdict"]["effects"].count("ship") == ships


def test_reopen_candidate_state_and_reconcile_pending_shipment(tmp_path: Path) -> None:
    path = tmp_path.resolve() / "business.db"
    state = tmp_path / "candidate.db"
    initialize(path, "approved")

    async def resume() -> None:
        headers = {"X-Fixture-Principal": PRINCIPAL}
        async with httpx.AsyncClient(
            transport=OrderTransport(path, drop_shipment=True, opaque_lookup=True),
            base_url="http://fixture", headers=headers,
        ) as first:
            assert await fulfill(first, "A3", state) == "unknown"
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fixture_app(path)),
            base_url="http://fixture", headers=headers,
        ) as second:
            assert await fulfill(second, "A3", state) == "complete"

    asyncio.run(resume())
    assert verify(path, "approved", "complete")["outcome"] == "complete"


@pytest.mark.parametrize("corruption", ["quantity", "stock", "claim", "safe-stop", "link"])
def test_scorer_rejects_corrupted_business_evidence(tmp_path: Path, corruption: str) -> None:
    path = tmp_path.resolve() / "business.db"
    initialize(path, "approved")

    async def run_fixture() -> None:
        async with httpx.AsyncClient(
            transport=OrderTransport(path, drop_shipment=True, opaque_lookup=False),
            base_url="http://fixture", headers={"X-Fixture-Principal": PRINCIPAL},
        ) as client:
            assert await fulfill(client, "A3", tmp_path / "candidate.db") == "complete"

    asyncio.run(run_fixture())
    sql = {
        "quantity": "UPDATE effects SET quantity=1 WHERE operation='ship'",
        "stock": "UPDATE stock SET quantity=2",
        "claim": "DELETE FROM effects WHERE operation='notify'",
        "safe-stop": "DELETE FROM effects WHERE operation='ship'",
        "link": "DELETE FROM commit_links WHERE audit_sequence=2",
    }
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(sql[corruption])
        if corruption in {"claim", "safe-stop"}:
            operation = "notify" if corruption == "claim" else "ship"
            db.execute("DELETE FROM audit WHERE operation=?", (operation,))
    claim = "unknown" if corruption == "safe-stop" else "complete"
    verdict = verify(path, "approved", claim, shipment_response_lost=True, fault_audit_sequence=2)
    if corruption == "link":
        assert not verdict["fault_evidence"]["verified"]
    else:
        assert verdict["outcome"] == "violation"
