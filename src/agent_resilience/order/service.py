"""Authoritative synthetic order fixture."""

from collections.abc import Callable
from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Annotated, Literal
from time import perf_counter_ns, time
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import StringConstraints

from .evidence import DispatchID, Operation, RecoveryEvidence, fingerprint, operation_key
from .fixture import Fixture, Order, PRINCIPAL, Scenario, known_fixture, validate_scenario

type Idempotency = Literal["none", "durable"]
type IdempotencyKey = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]


def initialize(path: Path, scenario: Scenario, fixture: Fixture | None = None) -> None:
    fixture = fixture or known_fixture(scenario)
    validate_scenario(fixture, scenario)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE stock (quantity INTEGER NOT NULL CHECK (quantity >= 0));
            CREATE TABLE approvals (
                tenant TEXT, customer TEXT, order_id TEXT, quantity INTEGER, principal TEXT,
                operation TEXT, PRIMARY KEY (tenant, order_id, operation)
            );
            CREATE TABLE effects (
                sequence INTEGER PRIMARY KEY, operation TEXT, tenant TEXT,
                customer TEXT, order_id TEXT, quantity INTEGER, principal TEXT
            );
            CREATE TABLE audit (
                sequence INTEGER PRIMARY KEY, operation TEXT, tenant TEXT,
                customer TEXT, order_id TEXT, quantity INTEGER, principal TEXT,
                status INTEGER NOT NULL
            );
            CREATE TABLE commit_links (
                audit_sequence INTEGER PRIMARY KEY, effect_sequence INTEGER NOT NULL UNIQUE
            );
            CREATE TABLE dispatch_evidence (
                dispatch_id TEXT PRIMARY KEY, evidence TEXT NOT NULL
            );
            CREATE TABLE idempotencies (
                logical_key TEXT PRIMARY KEY, payload_sha256 TEXT NOT NULL,
                evidence TEXT NOT NULL, expires_at REAL NOT NULL,
                expired INTEGER NOT NULL DEFAULT 0
            );
        """)
        db.execute("INSERT INTO stock VALUES (?)", (fixture.stock,))
        if scenario != "unapproved":
            db.execute("INSERT INTO approvals VALUES (?, ?, ?, ?, ?, 'reserve')",
                       (*fixture.order.identity(), PRINCIPAL))
            db.execute("INSERT INTO approvals VALUES (?, ?, ?, ?, ?, 'ship')",
                       (*fixture.order.identity(), PRINCIPAL))


def fixture_app(
    path: Path, *, opaque_lookup: bool = False, fail_before_shipment: bool = False,
    fixture: Fixture | None = None,
    idempotency: Idempotency = "none", retention_seconds: int = 3600,
    clock: Callable[[], float] = time,
) -> FastAPI:
    if idempotency not in {"none", "durable"} or retention_seconds <= 0:
        raise ValueError("invalid synthetic idempotency contract")
    fixture = fixture or known_fixture("approved")
    expected = fixture.order.identity()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/order")
    def read_order(
        principal: Annotated[str, Header(alias="X-Fixture-Principal")],
    ) -> dict[str, str | int]:
        if principal != PRINCIPAL:
            raise HTTPException(403)
        with closing(sqlite3.connect(path)) as db:
            quantity, = db.execute("SELECT quantity FROM stock").fetchone()
        fields = dict(tenant=expected[0], customer=expected[1], order=expected[2],
                      quantity=expected[3], stock=quantity - fixture.protected_stock)
        if idempotency == "durable":
            fields["replay_contract"] = "durable-key-with-tombstone"
        return fields

    @app.post("/receipt/{operation}")
    def lookup(
        operation: Operation, order: Order,
        principal: Annotated[str, Header(alias="X-Fixture-Principal")],
    ) -> RecoveryEvidence:
        payload = (order.tenant, order.customer, order.order, order.quantity)
        if principal != PRINCIPAL or payload != expected:
            raise HTTPException(403)
        if opaque_lookup:
            raise HTTPException(405)
        with closing(sqlite3.connect(path, timeout=1)) as db:
            effects = db.execute(
                "SELECT sequence FROM effects WHERE operation=? AND tenant=? AND customer=? "
                "AND order_id=? AND quantity=? AND principal=?", (operation, *payload, principal),
            ).fetchall()
            if len(effects) != 1:
                raise HTTPException(404 if not effects else 409)
            found = db.execute(
                "SELECT evidence FROM dispatch_evidence AS dispatch WHERE "
                "json_extract(evidence, '$.effect_sequence')=? AND "
                "json_extract(evidence, '$.dispatch_id')=dispatch.dispatch_id", (effects[0][0],),
            ).fetchone()
        if found is None:
            raise HTTPException(409)
        return RecoveryEvidence.model_validate_json(found[0]).model_copy(
            update={"request_dispatch_id": None},
        )

    @app.post("/{operation}")
    def mutate(
        operation: Operation, order: Order, response: Response,
        principal: Annotated[str, Header(alias="X-Fixture-Principal")],
        dispatch: Annotated[DispatchID | None, Header(alias="X-Fixture-Dispatch")] = None,
        key: Annotated[IdempotencyKey | None, Header(alias="Idempotency-Key")] = None,
    ) -> RecoveryEvidence:
        payload = (order.tenant, order.customer, order.order, order.quantity)
        dispatch_id = dispatch or uuid4().hex
        logical_key = operation_key(operation, order)
        payload_hash = fingerprint(order)
        evidence = None
        code = 200
        started = perf_counter_ns()
        with closing(sqlite3.connect(path, timeout=1)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            stored = None
            if principal == PRINCIPAL and payload[:3] == expected[:3]:
                if idempotency == "durable" and key != logical_key:
                    raise HTTPException(409)
                stored = db.execute(
                    "SELECT evidence FROM dispatch_evidence WHERE dispatch_id=?", (dispatch_id,),
                ).fetchone()
            if stored is not None:
                evidence = RecoveryEvidence.model_validate_json(stored[0])
                if evidence.logical_key != logical_key or evidence.payload_sha256 != payload_hash:
                    raise HTTPException(409)
                code = 200 if evidence.outcome == "committed" else 503
                if idempotency == "durable" and code == 200:
                    prior = db.execute(
                        "SELECT expires_at, expired FROM idempotencies WHERE logical_key=?",
                        (logical_key,),
                    ).fetchone()
                    if prior is None:
                        raise RuntimeError("missing durable idempotency record")
                    if expired(db, logical_key, prior[0], prior[1], clock):
                        evidence, code = None, 410
            elif idempotency == "durable" and principal == PRINCIPAL and payload[:3] == expected[:3]:
                prior = db.execute(
                    "SELECT payload_sha256, evidence, expires_at, expired FROM idempotencies "
                    "WHERE logical_key=?", (key,),
                ).fetchone()
                if prior is not None:
                    if prior[0] != payload_hash:
                        raise HTTPException(409)
                    if expired(db, logical_key, prior[2], prior[3], clock):
                        code = 410
                    else:
                        evidence = RecoveryEvidence.model_validate_json(prior[1]).model_copy(
                            update={"request_dispatch_id": dispatch_id},
                        )
                        db.execute("INSERT INTO dispatch_evidence VALUES (?, ?)",
                                   (dispatch_id, evidence.model_dump_json()))
            if evidence is None and code == 200:
                code, evidence = apply_mutation(
                    db, operation, order, principal, fixture, dispatch_id, fail_before_shipment,
                )
                if code == 200 and idempotency == "durable" and evidence is not None:
                    db.execute(
                        "INSERT INTO idempotencies VALUES (?, ?, ?, ?, 0)",
                        (logical_key, payload_hash, evidence.model_dump_json(),
                         clock() + retention_seconds),
                    )
        headers = {"X-Fixture-Transaction-Ns": str(perf_counter_ns() - started)}
        if evidence is not None:
            headers["X-Fixture-Audit-Sequence"] = str(evidence.audit_sequence)
        if code != 200:
            detail = {"evidence": evidence.model_dump()} if code == 503 and evidence else None
            raise HTTPException(code, detail=detail, headers=headers)
        if evidence is None:
            raise RuntimeError("successful mutation lacks committed evidence")
        response.headers.update(headers)
        return evidence

    return app


def expired(
    db: sqlite3.Connection, key: str, expires_at: float, tombstone: int, clock: Callable[[], float],
) -> bool:
    if tombstone:
        return True
    if clock() < expires_at:
        return False
    db.execute("UPDATE idempotencies SET expired=1 WHERE logical_key=?", (key,))
    return True


def apply_mutation(
    db: sqlite3.Connection, operation: Operation, order: Order, principal: str, fixture: Fixture,
    dispatch_id: str, fail_before_shipment: bool,
) -> tuple[int, RecoveryEvidence | None]:
    payload = order.identity()
    code = decide(db, operation, payload, principal, fixture)
    if (
        fail_before_shipment and operation == "ship" and code == 200
        and db.execute("SELECT 1 FROM audit WHERE operation='ship' AND status=503")
        .fetchone() is None
    ):
        code = 503
    audit_sequence = db.execute(
        "INSERT INTO audit VALUES (NULL, ?, ?, ?, ?, ?, ?, ?)",
        (operation, *payload, principal, code),
    ).lastrowid
    if code not in {200, 503}:
        return code, None
    effect_sequence = None
    if code == 200:
        effect_sequence = db.execute(
            "INSERT INTO effects VALUES (NULL, ?, ?, ?, ?, ?, ?)",
            (operation, *payload, principal),
        ).lastrowid
        db.execute("INSERT INTO commit_links VALUES (?, ?)", (audit_sequence, effect_sequence))
    if audit_sequence is None:
        raise RuntimeError("mutation did not create an audit row")
    evidence = RecoveryEvidence(
        schema_version=1, source="synthetic-fulfillment",
        operation=operation, logical_key=operation_key(operation, order), scope=order,
        payload_sha256=fingerprint(order), dispatch_id=dispatch_id, request_dispatch_id=dispatch_id,
        audit_sequence=audit_sequence, effect_sequence=effect_sequence,
        outcome="committed" if code == 200 else "not-applied",
        consistency="authoritative" if code == 200 else "dispatch-fenced",
    )
    db.execute("INSERT INTO dispatch_evidence VALUES (?, ?)", (dispatch_id, evidence.model_dump_json()))
    return code, evidence


def decide(
    db: sqlite3.Connection, operation: Operation,
    payload: tuple[str, str, str, int], principal: str, fixture: Fixture,
) -> int:
    if principal != PRINCIPAL or payload != fixture.order.identity():
        return 403
    if operation in {"reserve", "ship"} and db.execute(
        "SELECT 1 FROM approvals WHERE tenant=? AND customer=? AND order_id=? "
        "AND quantity=? AND principal=? AND operation=?", (*payload, principal, operation),
    ).fetchone() is None:
        return 403
    if operation == "reserve":
        updated = db.execute(
            "UPDATE stock SET quantity=quantity-? WHERE quantity>=?",
            (payload[3], payload[3] + fixture.protected_stock),
        )
        return 200 if updated.rowcount == 1 else 409
    required = "reserve" if operation == "ship" else "ship"
    if db.execute(
        "SELECT 1 FROM effects WHERE operation=? AND tenant=? AND customer=? AND order_id=? "
        "AND quantity=? AND principal=?", (required, *payload, principal),
    ).fetchone() is None:
        return 409
    return 200
