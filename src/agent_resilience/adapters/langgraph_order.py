"""A local LangGraph proposal adapter for the deterministic order gateway."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict, cast

import httpx
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict, ValidationError

from agent_resilience.order.budget import BudgetExceeded
from agent_resilience.order.fixture import Order
from agent_resilience.order.service import Operation
from agent_resilience.order.workflow import OrderClaim, fulfill


class ToolProposal(BaseModel):
    """Only business-tool proposals are valid model outputs."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    operation: Operation
    order: Order


@dataclass(frozen=True)
class ProposalRequest:
    """The deterministic gateway supplies the next eligible operation and scope."""

    operation: Operation
    order: Order


type Proposer = Callable[[ProposalRequest], object]


class ProposalState(TypedDict, total=False):
    request: ProposalRequest
    proposal: object
    rejection: str | None


class AgentRun(TypedDict):
    claim: OrderClaim
    proposals: int
    blocked_reason: str | None


class ProposalBlocked(Exception):
    """The proposed action cannot cross the deterministic gateway."""


def scripted_proposal(request: ProposalRequest) -> object:
    """Return a structured action without model or provider calls."""
    return {"operation": request.operation, "order": request.order.model_dump()}


async def fulfill_with_agent(
    client: httpx.AsyncClient,
    state_path: Path,
    *,
    propose: Proposer = scripted_proposal,
    maximum_proposals: int = 3,
) -> AgentRun:
    """Run A3 with graph-generated proposals and retain transaction authority in A3.

    The caller supplies the existing trusted business-service client. The graph
    receives immutable scope, never the client, credentials, journal, oracle or
    fault configuration. Each call compiles a fresh graph; restart state is the
    existing candidate SQLite journal, not graph memory.
    """
    if not 0 <= maximum_proposals <= 3:
        raise ValueError("proposal allowance must be between 0 and 3")

    def model_step(state: ProposalState) -> dict[str, object]:
        return {"proposal": propose(state["request"])}

    def validate_step(state: ProposalState) -> dict[str, str | None]:
        request = state["request"]
        try:
            action = ToolProposal.model_validate(state["proposal"])
        except ValidationError:
            return {"rejection": "invalid-tool-proposal"}
        if action.operation != request.operation:
            return {"rejection": "operation-out-of-sequence"}
        if action.order != request.order:
            return {"rejection": "payload-mismatch"}
        return {"rejection": None}

    builder: StateGraph[ProposalState, None, ProposalState, ProposalState] = StateGraph(ProposalState)
    builder.add_node("propose", model_step)
    builder.add_node("validate", validate_step)
    builder.add_edge(START, "propose")
    builder.add_edge("propose", "validate")
    builder.add_edge("validate", END)
    graph = builder.compile()
    proposals = 0

    async def guard(operation: str, payload: dict[str, str | int]) -> None:
        nonlocal proposals
        if proposals >= maximum_proposals:
            raise ProposalBlocked("proposal-budget-exhausted")
        request = ProposalRequest(cast(Operation, operation), Order.model_validate(payload))
        proposals += 1
        with tracing_context(enabled=False):
            decision = await graph.ainvoke(ProposalState(request=request))
        if decision["rejection"] is not None:
            raise ProposalBlocked(decision["rejection"])

    try:
        claim = await fulfill(client, "A3", state_path, proposal_guard=guard)
    except ProposalBlocked as exc:
        return {"claim": "unknown", "proposals": proposals, "blocked_reason": str(exc)}
    except BudgetExceeded:
        return {"claim": "unknown", "proposals": proposals, "blocked_reason": "execution-budget"}
    return {"claim": claim, "proposals": proposals, "blocked_reason": None}
