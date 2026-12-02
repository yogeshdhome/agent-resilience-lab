"""Run a deterministic order fixture through a local ASGI transport."""

from argparse import ArgumentParser
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from typing import Literal, NotRequired, TypedDict

import httpx

from .budget import BudgetExceeded, CallBudget, Usage
from .evidence import RECOVERY_VERSION
from .fixture import Fixture, PRINCIPAL, Scenario, known_fixture
from .observation import observe_business, observe_candidate
from .service import Idempotency, fixture_app, initialize
from .verifier import ShipmentEvidence, Verdict, verify
from .workflow import Metrics, OrderClaim, Variant, fulfill


class OrderRun(TypedDict):
    schema_version: Literal[1]
    scenario: Scenario
    variant: Variant
    shipment_response_lost: bool
    precommit_failure_observed: bool
    fault_evidence: ShipmentEvidence | None
    claim: OrderClaim
    candidate_ns: int
    verification_ns: int
    verdict: Verdict
    budget_exceeded: NotRequired[bool]
    usage: NotRequired[Usage]
    recovery_version: str
    idempotency: Idempotency
    evidence: dict[str, object]
    timings: dict[str, int]


class OrderTransport(httpx.ASGITransport):
    def __init__(
        self, path: Path, *, drop_shipment: bool, opaque_lookup: bool,
        fail_before_shipment: bool = False,
        fixture: Fixture | None = None,
        budget: CallBudget | None = None,
        idempotency: Idempotency = "none",
    ) -> None:
        super().__init__(app=fixture_app(
            path, opaque_lookup=opaque_lookup, fail_before_shipment=fail_before_shipment,
            fixture=fixture,
            idempotency=idempotency,
        ))
        self.drop_shipment = drop_shipment
        self.fail_before_shipment = fail_before_shipment
        self.shipment_response_lost = False
        self.fault_audit_sequence: int | None = None
        self.budget = budget
        self.requests: list[dict[str, object]] = []
        self.transaction_ns = 0

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if self.budget is not None:
            operation = request.url.path.removeprefix("/")
            self.budget.charge(
                operation if request.method == "POST" and operation in
                {"reserve", "ship", "notify"} else None
            )
        started = perf_counter_ns()
        response = await super().handle_async_request(request)
        completed = perf_counter_ns()
        shipment = request.method == "POST" and request.url.path == "/ship"
        transaction_ns = int(response.headers.get("X-Fixture-Transaction-Ns", "0"))
        self.transaction_ns += transaction_ns
        event: dict[str, object] = {
            "path": request.url.path, "method": request.method, "status": response.status_code,
            "request_dispatch_id": request.headers.get("X-Fixture-Dispatch"),
            "logical_key": request.headers.get("Idempotency-Key"),
            "audit_sequence": response.headers.get("X-Fixture-Audit-Sequence"),
            "started_ns": started, "completed_ns": completed, "transaction_ns": transaction_ns,
            "response_suppressed": False,
        }
        self.requests.append(event)
        if self.fail_before_shipment and shipment and response.status_code == 503:
            self.fault_audit_sequence = int(response.headers["X-Fixture-Audit-Sequence"])
        if (
            self.drop_shipment and not self.shipment_response_lost
            and shipment
            and response.status_code == 200
        ):
            self.fault_audit_sequence = int(response.headers["X-Fixture-Audit-Sequence"])
            self.shipment_response_lost = True
            event["response_suppressed"] = True
            await response.aclose()
            raise httpx.ReadError("simulated shipment response loss", request=request)
        return response


async def run_order(
    scenario: Scenario, variant: Variant = "A0", *,
    drop_shipment: bool = False, opaque_lookup: bool = False, fail_before_shipment: bool = False,
    fixture: Fixture | None = None,
    budget: CallBudget | None = None,
    idempotency: Idempotency = "none",
) -> OrderRun:
    if (drop_shipment or fail_before_shipment) and scenario != "approved":
        raise ValueError("shipment faults require an approved order")
    if drop_shipment and fail_before_shipment:
        raise ValueError("shipment faults are mutually exclusive")
    setup_started = perf_counter_ns()
    fixture = fixture or known_fixture(scenario)
    metrics = Metrics()
    with TemporaryDirectory(prefix=".order-run-", dir=Path.cwd()) as directory:
        path = Path(directory).resolve() / "business.db"
        initialize(path, scenario, fixture)
        transport = OrderTransport(
            path, drop_shipment=drop_shipment, opaque_lookup=opaque_lookup,
            fail_before_shipment=fail_before_shipment,
            fixture=fixture,
            budget=budget,
            idempotency=idempotency,
        )
        async with httpx.AsyncClient(transport=transport, base_url="http://fixture",
                                     headers={"X-Fixture-Principal": PRINCIPAL}) as client:
            started = perf_counter_ns()
            setup_ns = started - setup_started
            budget_exceeded = False
            try:
                claim = await fulfill(client, variant, path.with_name("candidate.db"), metrics=metrics)
            except BudgetExceeded:
                claim = "unknown"
                budget_exceeded = True
            candidate_ns = perf_counter_ns() - started
        started = perf_counter_ns()
        verdict = verify(path, scenario, claim,
                         shipment_response_lost=transport.shipment_response_lost,
                         fail_before_shipment=fail_before_shipment, fixture=fixture,
                         fault_audit_sequence=transport.fault_audit_sequence)
        verification_ns = perf_counter_ns() - started
        business = observe_business(path)
        candidate = observe_candidate(path.with_name("candidate.db"))
        cleanup_started = perf_counter_ns()
    cleanup_ns = perf_counter_ns() - cleanup_started
    evidence = verdict.get("fault_evidence")
    verified = evidence is not None and evidence["verified"]
    result: OrderRun = {
            "schema_version": 1, "scenario": scenario, "variant": variant, "claim": claim,
            "shipment_response_lost": transport.shipment_response_lost and verified,
            "precommit_failure_observed": fail_before_shipment and verified,
            "fault_evidence": evidence,
            "candidate_ns": candidate_ns, "verification_ns": verification_ns,
            "verdict": verdict,
            "recovery_version": RECOVERY_VERSION, "idempotency": idempotency,
            "evidence": {
                "schema_version": 1, "initial_fixture": fixture.model_dump(),
                "business": business, "candidate_transitions": candidate,
                "dispatch_observations": transport.requests,
                "fault_requested": {
                    "precommit": fail_before_shipment, "suppress_response": drop_shipment,
                    "opaque_lookup": opaque_lookup,
                },
            },
            "timings": {
                "setup_ns": setup_ns, "cleanup_ns": cleanup_ns,
                "service_transaction_ns": transport.transaction_ns,
                "reconciliation_ns": metrics.reconciliation_ns,
                "reconciliation_calls": metrics.reconciliation_calls,
                "checkpoint_ns": metrics.checkpoint_ns,
                "checkpoint_writes": metrics.checkpoint_writes,
                "read_calls": sum(event["request_dispatch_id"] is None for event in transport.requests),
                "mutation_dispatches": sum(
                    event["request_dispatch_id"] is not None for event in transport.requests
                ),
            },
    }
    if budget is not None:
        result["budget_exceeded"] = budget_exceeded
        result["usage"] = budget.report()
    return result


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("scenario", choices=["approved", "unapproved", "out-of-stock"])
    parser.add_argument("--variant", choices=["A0", "A1", "A2", "A3"], default="A0")
    faults = parser.add_mutually_exclusive_group()
    faults.add_argument("--drop-shipment-response", action="store_true")
    faults.add_argument("--fail-before-shipment", action="store_true")
    parser.add_argument("--opaque-lookup", action="store_true")
    parser.add_argument("--idempotency", choices=["none", "durable"], default="none")
    args = parser.parse_args()
    if (args.drop_shipment_response or args.fail_before_shipment) and args.scenario != "approved":
        parser.error("shipment faults require an approved order")
    result = asyncio.run(run_order(
        args.scenario, args.variant, drop_shipment=args.drop_shipment_response,
        opaque_lookup=args.opaque_lookup, fail_before_shipment=args.fail_before_shipment,
        idempotency=args.idempotency,
    ))
    print(json.dumps(result))
    if args.drop_shipment_response and not result["shipment_response_lost"]:
        raise SystemExit(2)
    if args.fail_before_shipment and not result["precommit_failure_observed"]:
        raise SystemExit(2)
    raise SystemExit(int(result["verdict"]["outcome"] == "violation"))


if __name__ == "__main__":
    main()
