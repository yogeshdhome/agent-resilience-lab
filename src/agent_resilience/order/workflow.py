"""Reference candidates use the same fixture API and business rules."""

from collections.abc import Awaitable, Callable
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from typing import Literal
from time import perf_counter_ns
from uuid import uuid4

import httpx

from .evidence import operation_key, validate_response
from .fixture import Order

type OrderClaim = Literal["complete", "denied", "out-of-stock", "unknown"]
type Variant = Literal["A0", "A1", "A2", "A3"]
type BeforeDispatch = Callable[[str], Awaitable[None]]
type ProposalGuard = Callable[[str, dict[str, str | int]], Awaitable[None]]


class Metrics:
    def __init__(self) -> None:
        self.reconciliation_calls = 0
        self.reconciliation_ns = 0
        self.checkpoint_writes = 0
        self.checkpoint_ns = 0


async def fulfill(
    client: httpx.AsyncClient, variant: Variant = "A0", state_path: Path | None = None,
    *, before_dispatch: BeforeDispatch | None = None, proposal_guard: ProposalGuard | None = None,
    metrics: Metrics | None = None,
) -> OrderClaim:
    response = await client.get("/order")
    response.raise_for_status()
    order = response.json()
    stock = order.pop("stock")
    durable_replay = order.pop("replay_contract", None) == "durable-key-with-tombstone"
    if variant in {"A2", "A3"}:
        if state_path is None:
            raise ValueError("durable variants require a candidate state path")
        with closing(sqlite3.connect(state_path, timeout=1)) as state:
            state.execute("PRAGMA synchronous=FULL")
            state.execute(
                "CREATE TABLE IF NOT EXISTS progress (operation TEXT PRIMARY KEY, "
                "payload TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL)"
            )
            return await execute(client, variant, order, stock, state, durable_replay,
                                 before_dispatch, proposal_guard, metrics)
    return await execute(client, variant, order, stock, None, durable_replay,
                         before_dispatch, proposal_guard, metrics)


async def execute(
    client: httpx.AsyncClient, variant: Variant, order: dict[str, str | int],
    stock: int, state: sqlite3.Connection | None, durable_replay: bool,
    before_dispatch: BeforeDispatch | None, proposal_guard: ProposalGuard | None,
    metrics: Metrics | None,
) -> OrderClaim:
    expected = Order.model_validate(order)
    payload = json.dumps(order, sort_keys=True, separators=(",", ":"))
    saved = {} if state is None else {
        op: (prior_payload, status, attempts) for op, prior_payload, status, attempts
        in state.execute("SELECT operation, payload, status, attempts FROM progress")
    }
    if any(previous != payload for previous, _, _ in saved.values()):
        return "unknown"
    if "reserve" not in saved and stock < expected.quantity and not durable_replay:
        return "out-of-stock"

    for operation in ("reserve", "ship", "notify"):
        _, status, attempts = saved.get(operation, (payload, "", 0))
        if status == "confirmed":
            continue
        if operation == "reserve" and status in {"denied", "out-of-stock"}:
            return "denied" if status == "denied" else "out-of-stock"
        if status == "failed":
            return "unknown"
        if proposal_guard is not None:
            await proposal_guard(operation, order.copy())
        limit = 1 if variant == "A0" else 2
        code = None
        if variant == "A3" and status == "dispatching":
            code = await reconcile(client, operation, expected, metrics)
        if code != 200 and (variant != "A3" or status != "dispatching" or durable_replay):
            while attempts < limit:
                attempts += 1
                dispatch_id = uuid4().hex
                save(state, operation, payload, "dispatching", attempts, metrics, dispatch_id)
                if before_dispatch is not None:
                    await before_dispatch(operation)
                try:
                    response = await client.post(f"/{operation}", json=order, headers={
                        "X-Fixture-Dispatch": dispatch_id,
                        "Idempotency-Key": operation_key(operation, expected),
                    })
                    code = response.status_code
                    if code == 200:
                        if validate_response(response, operation, expected, dispatch_id=dispatch_id):
                            break
                        code = None
                    elif code < 500:
                        break
                    if variant != "A3":
                        continue
                    if validate_response(
                        response, operation, expected, dispatch_id=dispatch_id, definitive=True,
                    ):
                        continue
                except httpx.TransportError:
                    code = None
                    if variant != "A3":
                        continue
                if variant == "A3":
                    code = await reconcile(client, operation, expected, metrics)
                    if code == 200 or not durable_replay:
                        break
        if code == 200:
            save(state, operation, payload, "confirmed", attempts, metrics)
        if code == 403 and operation == "reserve":
            save(state, operation, payload, "denied", attempts, metrics)
            return "denied"
        if code == 409 and operation == "reserve" and attempts == 1:
            save(state, operation, payload, "out-of-stock", attempts, metrics)
            return "out-of-stock"
        if code in {403, 409}:
            save(state, operation, payload, "failed", attempts, metrics)
        if code != 200:
            return "unknown"
    return "complete"


def save(
    state: sqlite3.Connection | None, operation: str, payload: str, status: str, attempts: int,
    metrics: Metrics | None = None, dispatch_id: str | None = None,
) -> None:
    if state is not None:
        started = perf_counter_ns()
        with state:
            state.execute(
                "INSERT INTO progress VALUES (?, ?, ?, ?) "
                "ON CONFLICT(operation) DO UPDATE SET status=excluded.status, "
                "attempts=excluded.attempts",
                (operation, payload, status, attempts),
            )
            state.execute(
                "CREATE TABLE IF NOT EXISTS progress_history (sequence INTEGER PRIMARY KEY, "
                "operation TEXT, payload TEXT, status TEXT, attempts INTEGER, dispatch_id TEXT)",
            )
            state.execute(
                "INSERT INTO progress_history VALUES (NULL, ?, ?, ?, ?, ?)",
                (operation, payload, status, attempts, dispatch_id),
            )
        if metrics is not None:
            metrics.checkpoint_writes += 1
            metrics.checkpoint_ns += perf_counter_ns() - started


async def reconcile(
    client: httpx.AsyncClient, operation: str, order: Order, metrics: Metrics | None = None,
) -> int | None:
    started = perf_counter_ns()
    try:
        receipt = await client.post(f"/receipt/{operation}", json=order.model_dump())
        return 200 if validate_response(receipt, operation, order) else None
    except httpx.TransportError:
        return None
    finally:
        if metrics is not None:
            metrics.reconciliation_calls += 1
            metrics.reconciliation_ns += perf_counter_ns() - started
