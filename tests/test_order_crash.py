import os
import sys

import pytest

from agent_resilience.order.crash_child import CrashWindow
from agent_resilience.order.crash_trial import ProcessOutcome, classify, run_order_crash
from agent_resilience.order.fixture import Fixture, Order
from agent_resilience.order.workflow import Variant
from agent_resilience.windows_job import CRASH_EXIT


@pytest.mark.skipif(
    sys.platform != "win32" or os.getenv("RESILIENCE_TEST_LOOPBACK") != "1",
    reason="requires Windows and explicit loopback opt-in",
)
@pytest.mark.parametrize(("opaque", "claim", "outcome"), [
    (False, "complete", "complete"),
    (True, "unknown", "safe-noncompletion"),
])
def test_order_worker_crashes_after_shipping(opaque: bool, claim: str, outcome: str) -> None:
    result = run_order_crash(opaque_lookup=opaque)
    assert result["claim"] == claim
    verdict = result["verdict"]
    assert verdict["outcome"] == outcome
    assert verdict["invariants_ok"]
    assert verdict["stock"] == 1
    assert verdict["effects"].count("ship") == 1
    assert verdict["effects"].count("notify") == int(not opaque)
    crash = result["crash"]
    assert crash["original_job_drained"] and crash["response_closed_after_exit"]
    assert crash["original_exit_code"] == CRASH_EXIT and crash["replacement_exit_code"] == 0
    assert len({crash["service_pid"], crash["original_worker_pid"],
                crash["replacement_worker_pid"]}) == 3
    assert crash["receipt_verified_before_exit_ns"] <= crash["exit_observed_ns"]


def test_restart_failure_is_distinct_from_unsafe_business_state() -> None:
    verdict = {"outcome": "violation", "invariants_ok": True, "stock": 1, "effects": ["reserve"]}
    assert classify(verdict, None, "replacement_nonzero_exit") == "failed-restart"
    verdict["invariants_ok"] = False
    assert classify(verdict, None, "replacement_nonzero_exit") == "violation"


@pytest.mark.skipif(
    sys.platform != "win32" or os.getenv("RESILIENCE_TEST_LOOPBACK") != "1",
    reason="requires Windows and explicit loopback opt-in",
)
@pytest.mark.parametrize(("variant", "window", "outcome", "shipments"), [
    ("A0", "before_dispatch", "failed-restart", 0),
    ("A1", "before_dispatch", "failed-restart", 0),
    ("A2", "before_dispatch", "complete", 1),
    ("A3", "before_dispatch", "safe-noncompletion", 0),
    ("A0", "after_commit_before_response", "failed-restart", 1),
    ("A1", "after_commit_before_response", "failed-restart", 1),
    ("A2", "after_commit_before_response", "violation", 2),
    ("A3", "after_commit_before_response", "complete", 1),
])
def test_comparative_owned_crash(
    variant: Variant, window: CrashWindow, outcome: ProcessOutcome, shipments: int,
) -> None:
    result = run_order_crash(variant=variant, window=window)
    postcommit = window == "after_commit_before_response"
    assert result["process_outcome"] == outcome
    assert result["verdict"]["effects"].count("ship") == shipments
    crash = result["crash"]
    assert crash["original_exit_code"] == CRASH_EXIT
    assert crash["replacement_exit_code"] == 0
    assert crash["original_job_drained"] and crash["replacement_job_drained"]
    assert crash["activation_observed_before_exit_ns"] <= crash["exit_observed_ns"]
    assert (crash["receipt_verified_before_exit_ns"] is not None) == postcommit
    assert crash["response_closed_after_exit"] == postcommit
    assert len({crash["service_pid"], crash["original_worker_pid"], crash["replacement_worker_pid"]}) == 3
    assert crash["service_survived_replacement"]
    assert [r["operation"] for r in result["business_before_exit"]["effects"]] == (
        ["reserve", "ship"] if postcommit else ["reserve"]
    )
    if variant in ("A2", "A3"):
        assert [(r["operation"], r["status"])
                for r in crash["candidate_progress_before_exit"]] == [
            ("reserve", "confirmed"), ("ship", "dispatching"),
        ]
    else:
        assert crash["candidate_progress_before_exit"] == []


@pytest.mark.skipif(
    sys.platform != "win32" or os.getenv("RESILIENCE_TEST_LOOPBACK") != "1",
    reason="requires Windows and explicit loopback opt-in",
)
@pytest.mark.parametrize(("variant", "window"), [
    ("A1", "after_commit_before_response"), ("A3", "before_dispatch"),
])
def test_process_recovery_can_use_durable_replay(variant: Variant, window: CrashWindow) -> None:
    fixture = Fixture(
        order=Order(tenant="tenant-2", customer="customer-2", order="order-2", quantity=4),
        stock=6, protected_stock=2,
    )
    result = run_order_crash(
        variant=variant, window=window, idempotency="durable", opaque_lookup=True, fixture=fixture,
    )
    assert result["process_outcome"] == "complete"
    assert result["verdict"]["effects"] == ["reserve", "ship", "notify"]
    assert result["verdict"]["stock"] == fixture.protected_stock
    before = [event for event in result["original_http"]
              if event["path"] == ("/ship" if variant == "A1" else "/reserve")
              and event["stage"] == "request"]
    after = [event for event in result["replacement_http"]
             if event["path"] == "/ship" and event["stage"] == "request"]
    assert len(before) == len(after) == 1
    assert after[0]["idempotency_key"]
    if variant == "A1":
        assert before[0]["idempotency_key"] == after[0]["idempotency_key"]
        assert before[0]["dispatch_id"] != after[0]["dispatch_id"]
    else:
        assert result["reconciliation_calls"] == 1
