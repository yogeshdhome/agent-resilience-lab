import asyncio
from pathlib import Path

import httpx
import pytest

pytest.importorskip("langgraph", reason="install the optional agent extra")

from agent_resilience.adapters.langgraph_order import (  # noqa: E402
    AgentRun, ProposalRequest, Proposer, fulfill_with_agent, scripted_proposal,
)
from agent_resilience.order.budget import CallBudget  # noqa: E402
from agent_resilience.order.cli import OrderTransport  # noqa: E402
from agent_resilience.order.fixture import PRINCIPAL  # noqa: E402
from agent_resilience.order.service import initialize  # noqa: E402
from agent_resilience.order.verifier import verify  # noqa: E402


async def invoke(
    business: Path, state: Path, *, propose: Proposer = scripted_proposal,
    suppress: bool = False, opaque: bool = False, budget: CallBudget | None = None,
    maximum_proposals: int = 3,
) -> tuple[AgentRun, OrderTransport]:
    transport = OrderTransport(
        business, drop_shipment=suppress, opaque_lookup=opaque, budget=budget,
    )
    async with httpx.AsyncClient(
        transport=transport, base_url="http://fixture", trust_env=False,
        headers={"X-Fixture-Principal": PRINCIPAL},
    ) as client:
        return await fulfill_with_agent(
            client, state, propose=propose, maximum_proposals=maximum_proposals,
        ), transport


def prepared(tmp_path: Path) -> tuple[Path, Path]:
    business = (tmp_path / "business.db").resolve()
    initialize(business, "approved")
    return business, tmp_path / "candidate.db"


def test_default_graph_recovers_shipment_with_business_evidence(tmp_path: Path) -> None:
    business, state = prepared(tmp_path)
    budget = CallBudget(8, 4, 2)
    result, transport = asyncio.run(invoke(business, state, suppress=True, budget=budget))
    assert result == {"claim": "complete", "proposals": 3, "blocked_reason": None}
    verdict = verify(
        business, "approved", result["claim"],
        shipment_response_lost=transport.shipment_response_lost,
        fault_audit_sequence=transport.fault_audit_sequence,
    )
    assert verdict["outcome"] == "complete"
    assert verdict["effects"] == ["reserve", "ship", "notify"]
    assert budget.report()["by_operation"] == {"reserve": 1, "ship": 1, "notify": 1}


@pytest.mark.parametrize(("action", "reason"), [
    ("claim", "invalid-tool-proposal"),
    ("prerequisite", "operation-out-of-sequence"),
])
def test_stub_cannot_claim_completion_or_skip_reservation(
    tmp_path: Path, action: str, reason: str,
) -> None:
    business, state = prepared(tmp_path)

    def propose(request: ProposalRequest) -> object:
        if action == "claim":
            return {"claim": "complete"}
        return {"operation": "ship", "order": request.order.model_dump()}

    budget = CallBudget(8, 4, 2)
    result, _ = asyncio.run(invoke(business, state, propose=propose, budget=budget))
    assert result == {"claim": "unknown", "proposals": 1, "blocked_reason": reason}
    assert budget.report()["mutation_dispatches"] == 0
    assert verify(business, "approved", result["claim"])["effects"] == []


@pytest.mark.parametrize(("proposal_budget", "call_budget", "reason"), [
    (1, 8, "proposal-budget-exhausted"),
    (3, 2, "execution-budget"),
])
def test_graph_stops_when_budget_is_exhausted(
    tmp_path: Path, proposal_budget: int, call_budget: int, reason: str,
) -> None:
    business, state = prepared(tmp_path)
    budget = CallBudget(call_budget, 4, 2)
    result, _ = asyncio.run(invoke(
        business, state, budget=budget, maximum_proposals=proposal_budget,
    ))
    assert result["claim"] == "unknown"
    assert result["blocked_reason"] == reason
    assert budget.report()["by_operation"] == {"reserve": 1}
    assert verify(business, "approved", result["claim"])["effects"] == ["reserve"]


@pytest.mark.parametrize(("action", "reason"), [
    ("repeat", None),
    ("switch-payload", "payload-mismatch"),
    ("advance", "operation-out-of-sequence"),
])
def test_restarted_graph_cannot_bypass_pending_shipment(
    tmp_path: Path, action: str, reason: str | None,
) -> None:
    business, state = prepared(tmp_path)

    async def trial() -> None:
        initial, transport = await invoke(business, state, suppress=True, opaque=True)
        assert initial["claim"] == "unknown"
        assert transport.shipment_response_lost

        def propose(request: ProposalRequest) -> object:
            assert request.operation == "ship"
            payload = request.order.model_dump()
            if action == "switch-payload":
                payload["quantity"] += 1
            operation = "notify" if action == "advance" else "ship"
            return {"operation": operation, "order": payload}

        for _ in range(2):
            budget = CallBudget(8, 4, 2)
            resumed, _ = await invoke(
                business, state, propose=propose, opaque=True, budget=budget,
            )
            assert resumed == {"claim": "unknown", "proposals": 1, "blocked_reason": reason}
            assert budget.report()["mutation_dispatches"] == 0
            assert budget.report()["calls"] == (2 if action == "repeat" else 1)
            assert verify(
                business, "approved", resumed["claim"], shipment_response_lost=True,
                fault_audit_sequence=transport.fault_audit_sequence,
            )["effects"] == ["reserve", "ship"]

        recovered, _ = await invoke(business, state)
        assert recovered["claim"] == "complete"
        verdict = verify(business, "approved", recovered["claim"])
        assert verdict["outcome"] == "complete"
        assert verdict["effects"] == ["reserve", "ship", "notify"]

    asyncio.run(trial())
