import asyncio
from pathlib import Path

import httpx
import pytest

from agent_resilience.order.cli import run_order
from agent_resilience.order.evidence import RecoveryEvidence, fingerprint, operation_key
from agent_resilience.order.fixture import PRINCIPAL, known_fixture
from agent_resilience.order.observation import observe_business, rescore
from agent_resilience.order.service import fixture_app, initialize
from agent_resilience.order.workflow import Variant, fulfill, reconcile

DISPATCH = "1" * 32


def evidence() -> RecoveryEvidence:
    order = known_fixture("approved").order
    return RecoveryEvidence(
        schema_version=1, source="synthetic-fulfillment",
        operation="ship", logical_key=operation_key("ship", order), scope=order,
        payload_sha256=fingerprint(order), dispatch_id=DISPATCH, request_dispatch_id=None,
        audit_sequence=2, effect_sequence=2, outcome="committed", consistency="authoritative",
    )


@pytest.mark.parametrize("mutation", [
    {}, {"operation": "notify"}, {"scope": {"tenant": "other", "customer": "customer-1",
                                             "order": "order-1", "quantity": 2}},
    {"scope": {"tenant": "tenant-1", "customer": "customer-1",
               "order": "other-order", "quantity": 2}},
    {"payload_sha256": "0" * 64}, {"source": "untrusted"}, {"consistency": "stale"},
    {"effect_sequence": None}, {"request_dispatch_id": DISPATCH},
])
def test_wrong_receipts_cannot_confirm(mutation: dict) -> None:
    expected = known_fixture("approved").order
    async def check() -> None:
        response = httpx.Response(200, json={**evidence().model_dump(), **mutation})
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _: response), base_url="http://fixture",
        ) as client:
            assert await reconcile(client, "ship", expected) == (None if mutation else 200)
    asyncio.run(check())


@pytest.mark.parametrize("variant", ["A0", "A1", "A2", "A3"])
@pytest.mark.parametrize("profile", ["clean", "precommit", "authoritative-loss", "opaque-loss"])
@pytest.mark.parametrize("idempotency", ["none", "durable"])
def test_matched_profiles(variant: Variant, profile: str, idempotency: str) -> None:
    result = asyncio.run(run_order(
        "approved", variant, idempotency=idempotency,
        drop_shipment=profile.endswith("-loss"), opaque_lookup=profile == "opaque-loss",
        fail_before_shipment=profile == "precommit",
    ))
    outcome = result["verdict"]["outcome"]
    if profile == "clean" or (
        variant != "A0" and (profile == "precommit" or idempotency == "durable")
    ) or (variant == "A3" and profile == "authoritative-loss"):
        assert outcome == "complete"
    elif variant in {"A1", "A2"}:
        assert outcome == "violation"
        assert result["verdict"]["effects"].count("ship") == 2
    else:
        assert outcome == "safe-noncompletion"
    assert rescore(result["evidence"]["business"], known_fixture("approved"), result["claim"],
                   profile=profile) == outcome
    if profile == "precommit":
        assert result["precommit_failure_observed"]
    if profile.endswith("-loss"):
        assert result["shipment_response_lost"]
    if idempotency == "durable" and variant in {"A1", "A2"} and profile.endswith("-loss"):
        sent = [row for row in result["evidence"]["dispatch_observations"] if row["path"] == "/ship"]
        assert len(sent) == 2
        assert sent[0]["logical_key"] == sent[1]["logical_key"]
        assert sent[0]["request_dispatch_id"] != sent[1]["request_dispatch_id"]
        assert sent[0]["audit_sequence"] == sent[1]["audit_sequence"]


def test_idempotency_survives_service_recreation_and_expires_fail_closed(tmp_path: Path) -> None:
    path = tmp_path / "service.db"
    initialize(path, "approved")
    order = known_fixture("approved").order
    now = [100.0]

    async def run() -> None:
        for phase in ("initial", "reopen", "expired", "clock-regression"):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=fixture_app(
                    path, idempotency="durable", retention_seconds=10, clock=lambda: now[0],
                )), base_url="http://fixture", headers={"X-Fixture-Principal": PRINCIPAL},
            ) as client:
                if phase == "initial":
                    reserve = await client.post("/reserve", json=order.model_dump(), headers={
                        "Idempotency-Key": operation_key("reserve", order),
                    })
                    assert reserve.status_code == 200
                if phase == "expired":
                    now[0] = 110
                if phase == "clock-regression":
                    now[0] = 100
                headers = {"Idempotency-Key": operation_key("ship", order),
                           "X-Fixture-Dispatch": DISPATCH if phase != "reopen" else "2" * 32}
                reply = await client.post("/ship", json=order.model_dump(), headers=headers)
                assert reply.status_code == (200 if phase in {"initial", "reopen"} else 410)
                if phase == "reopen":
                    assert reply.json()["dispatch_id"] == DISPATCH
                    assert reply.json()["request_dispatch_id"] == "2" * 32
                    changed = order.model_copy(update={"quantity": 1})
                    conflict = await client.post("/ship", json=changed.model_dump(), headers={
                        **headers, "X-Fixture-Dispatch": "3" * 32,
                    })
                    assert conflict.status_code == 409

    asyncio.run(run())
    snapshot = observe_business(path)
    assert [row["operation"] for row in snapshot["effects"]] == ["reserve", "ship"]


def test_delayed_rejected_dispatch_is_fenced(tmp_path: Path) -> None:
    path = tmp_path / "service.db"
    initialize(path, "approved")
    order = known_fixture("approved").order

    async def run() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fixture_app(path, fail_before_shipment=True)),
            base_url="http://fixture", headers={"X-Fixture-Principal": PRINCIPAL},
        ) as client:
            assert (await client.post("/reserve", json=order.model_dump())).status_code == 200
            headers = {"X-Fixture-Dispatch": DISPATCH}
            rejected = await client.post("/ship", json=order.model_dump(), headers=headers)
            assert rejected.status_code == 503
            assert (await client.post("/ship", json=order.model_dump())).status_code == 200
            late = await client.post("/ship", json=order.model_dump(), headers=headers)
            assert late.status_code == 503
            assert late.json() == rejected.json()

    asyncio.run(run())
    assert [row["operation"] for row in observe_business(path)["effects"]] == ["reserve", "ship"]


def test_untrusted_definitive_failure_and_absence_do_not_enable_replay(tmp_path: Path) -> None:
    fixture = known_fixture("approved")
    seen = []

    async def run() -> None:
        async def dispatch(request: httpx.Request) -> httpx.Response:
            seen.append(request.url.path)
            if request.url.path == "/order":
                return httpx.Response(200, json={**fixture.order.model_dump(), "stock": fixture.stock})
            if request.url.path == "/reserve":
                observed = evidence().model_copy(update={
                    "operation": "reserve", "logical_key": operation_key("reserve", fixture.order),
                    "request_dispatch_id": request.headers["X-Fixture-Dispatch"],
                    "dispatch_id": request.headers["X-Fixture-Dispatch"],
                })
                return httpx.Response(200, json=observed.model_dump())
            if request.url.path == "/ship":
                return httpx.Response(503, json={"detail": {"disposition": "definitive_nonapplication"}})
            return httpx.Response(404)

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(dispatch), base_url="http://fixture",
        ) as client:
            assert await fulfill(client, "A3", tmp_path / "candidate.db") == "unknown"

    asyncio.run(run())
    assert seen == ["/order", "/reserve", "/ship", "/receipt/ship"]


def test_late_original_after_replay_reuses_committed_effect(tmp_path: Path) -> None:
    path = tmp_path / "service.db"
    initialize(path, "approved")
    order = known_fixture("approved").order

    async def run() -> None:
        policy = {"Idempotency-Key": operation_key("ship", order)}
        release_original = asyncio.Event()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fixture_app(path, idempotency="durable")),
            base_url="http://fixture", headers={"X-Fixture-Principal": PRINCIPAL},
        ) as client:
            async def original() -> httpx.Response:
                await release_original.wait()
                return await client.post("/ship", json=order.model_dump(), headers={
                    **policy, "X-Fixture-Dispatch": DISPATCH,
                })

            reserve = await client.post("/reserve", json=order.model_dump(), headers={
                "Idempotency-Key": operation_key("reserve", order),
            })
            assert reserve.status_code == 200
            async with asyncio.TaskGroup() as pending:
                original_request = pending.create_task(original())
                reply = await client.post("/ship", json=order.model_dump(), headers={
                    **policy, "X-Fixture-Dispatch": "2" * 32,
                })
                release_original.set()
            late = original_request.result()
            assert reply.status_code == late.status_code == 200
            assert reply.json()["effect_sequence"] == late.json()["effect_sequence"]
            assert late.json()["dispatch_id"] == "2" * 32
            assert late.json()["request_dispatch_id"] == DISPATCH

    asyncio.run(run())
    assert [row["operation"] for row in observe_business(path)["effects"]] == ["reserve", "ship"]
