"""Gated FastAPI service and fixed workflow worker for synthetic crash trials."""

import asyncio
import json
import os
from pathlib import Path
import socket
import sys
from time import monotonic, perf_counter_ns
from typing import Literal, cast

from fastapi import Request, Response
from starlette.middleware.base import RequestResponseEndpoint
import httpx
import uvicorn

from .fixture import Fixture
from .service import PRINCIPAL, fixture_app
from .workflow import Metrics, Variant, fulfill

type CrashWindow = Literal["before_dispatch", "after_commit_before_response"]
type IdempotencyMode = Literal["none", "durable"]
type WorkerRole = Literal["original", "replacement"]


def serve(root: Path, opaque: bool, window: CrashWindow, idempotency: IdempotencyMode) -> None:
    fixture = Fixture.model_validate_json((root / "fixture.json").read_bytes())
    app = fixture_app(root / "business.db", opaque_lookup=opaque, idempotency=idempotency,
                      fixture=fixture)

    @app.middleware("http")
    async def hold_shipment(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        if (
            window == "after_commit_before_response" and request.method == "POST"
            and request.url.path == "/ship" and response.status_code == 200
            and not (root / "release-response").exists()
        ):
            sequence = int(response.headers["X-Fixture-Audit-Sequence"])
            (root / "committed.tmp").write_text(json.dumps({
                "audit_sequence": sequence,
                "service_transaction_ns": response.headers.get("X-Fixture-Transaction-Ns"),
            }), encoding="ascii")
            (root / "committed.tmp").rename(root / "committed")
            deadline = monotonic() + 15
            while not (root / "release-response").is_file():
                if monotonic() >= deadline:
                    (root / "barrier-expired").touch(exist_ok=False)
                    return Response(status_code=504)
                await asyncio.sleep(0.01)
            (root / "response-closed").touch(exist_ok=False)
            return Response(status_code=503)
        return response

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(8)
        (root / "port.tmp").write_text(str(listener.getsockname()[1]), encoding="ascii")
        (root / "port.tmp").rename(root / "port")
        server = uvicorn.Server(uvicorn.Config(
            app, log_level="warning", access_log=False, lifespan="off", limit_concurrency=8,
        ))
        server.run(sockets=[listener])


async def work(
    root: Path, port: int, variant: Variant, window: CrashWindow, role: WorkerRole,
) -> None:
    calls = 0
    path = root / f"{role}-http.jsonl"

    def record(event: dict[str, object]) -> None:
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"time_ns": perf_counter_ns(), **event}) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    async def on_request(request: httpx.Request) -> None:
        nonlocal calls
        calls += 1
        if calls > 40:
            raise RuntimeError("synthetic worker call budget exhausted")
        record({
            "stage": "request", "method": request.method, "path": request.url.path,
            "dispatch_id": request.headers.get("X-Fixture-Dispatch"),
            "idempotency_key": request.headers.get("Idempotency-Key"),
        })

    async def on_response(response: httpx.Response) -> None:
        record({
            "stage": "response", "method": response.request.method,
            "path": response.request.url.path, "status": response.status_code,
            "audit_sequence": response.headers.get("X-Fixture-Audit-Sequence"),
            "dispatch_id": response.request.headers.get("X-Fixture-Dispatch"),
            "service_transaction_ns": response.headers.get("X-Fixture-Transaction-Ns"),
        })

    async def stop_before_dispatch(operation: str) -> None:
        if operation != "ship" or role != "original" or window != "before_dispatch":
            return
        (root / "before-dispatch").touch(exist_ok=False)
        deadline = monotonic() + 15
        while monotonic() < deadline:
            await asyncio.sleep(0.01)
        (root / "barrier-expired").touch(exist_ok=False)
        raise TimeoutError("pre-dispatch supervisor did not terminate the original worker")

    async with httpx.AsyncClient(
        base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=20,
        headers={"X-Fixture-Principal": PRINCIPAL},
        event_hooks={"request": [on_request], "response": [on_response]},
    ) as client:
        metrics = Metrics()
        started = perf_counter_ns()
        claim = await fulfill(client, variant, root / "candidate.db",
                              before_dispatch=stop_before_dispatch, metrics=metrics)
        elapsed = perf_counter_ns() - started
    (root / "claim").write_text(json.dumps({
        "claim": claim, "candidate_ns": elapsed,
        "metrics": vars(metrics),
    }), encoding="ascii")


def main() -> None:
    if sys.stdin.buffer.readline(8) != b"start\n":
        return
    role, directory, option, *options = sys.argv[1:]
    root = Path(directory)
    if role == "service":
        window, idempotency = options
        if window not in ("before_dispatch", "after_commit_before_response"):
            raise ValueError("unknown order crash window")
        if idempotency not in ("none", "durable"):
            raise ValueError("unknown downstream capability")
        serve(root, option == "opaque", cast(CrashWindow, window),
              cast(IdempotencyMode, idempotency))
    elif role == "worker":
        variant, window, instance = options
        if variant not in ("A0", "A1", "A2", "A3"):
            raise ValueError("unknown architecture arm")
        if window not in ("before_dispatch", "after_commit_before_response"):
            raise ValueError("unknown order crash window")
        if instance not in ("original", "replacement"):
            raise ValueError("unknown worker instance")
        asyncio.run(work(
            root, int(option), cast(Variant, variant), cast(CrashWindow, window),
            cast(WorkerRole, instance),
        ))
    else:
        raise ValueError("unknown order crash child role")


if __name__ == "__main__":
    main()
