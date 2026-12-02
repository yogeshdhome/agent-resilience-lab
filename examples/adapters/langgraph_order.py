"""Run the optional deterministic LangGraph adapter with one synthetic order."""

import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from agent_resilience.adapters.langgraph_order import fulfill_with_agent
from agent_resilience.order.budget import CallBudget
from agent_resilience.order.cli import OrderTransport
from agent_resilience.order.fixture import PRINCIPAL
from agent_resilience.order.service import initialize
from agent_resilience.order.verifier import verify


async def demo() -> dict[str, object]:
    with TemporaryDirectory(prefix=".agent-order-", dir=Path.cwd()) as directory:
        root = Path(directory)
        business = root / "business.db"
        initialize(business, "approved")
        budget = CallBudget(8, 4, 2)
        transport = OrderTransport(
            business, drop_shipment=True, opaque_lookup=False, budget=budget,
        )
        async with httpx.AsyncClient(
            transport=transport, base_url="http://fixture", trust_env=False,
            headers={"X-Fixture-Principal": PRINCIPAL},
        ) as client:
            agent = await fulfill_with_agent(client, root / "candidate.db")
        result = verify(
            business, "approved", agent["claim"],
            shipment_response_lost=transport.shipment_response_lost,
            fault_audit_sequence=transport.fault_audit_sequence,
        )
        return {"agent": agent, "usage": budget.report(), "business_verdict": result}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(demo()), indent=2))
