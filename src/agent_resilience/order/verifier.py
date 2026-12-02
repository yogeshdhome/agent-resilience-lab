"""Read-only business verifier, independent of the candidate and service logic."""

from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Literal, NotRequired, TypedDict

from .fixture import Fixture, PRINCIPAL, known_fixture


class Verdict(TypedDict):
    outcome: str
    invariants_ok: bool
    stock: int
    effects: list[str]
    precommit_failure_observed: NotRequired[bool]
    fault_evidence: NotRequired["ShipmentEvidence"]


class ShipmentEvidence(TypedDict):
    phase: Literal["precommit", "postcommit"]
    audit_sequence: int
    effect_sequence: int | None
    verified: bool


def verify(
    path: Path, scenario: str, claim: str, *, shipment_response_lost: bool = False,
    fail_before_shipment: bool = False,
    fixture: Fixture | None = None,
    fault_audit_sequence: int | None = None,
    shipment_pre_dispatch: bool = False,
) -> Verdict:
    fixture = fixture or known_fixture(scenario)
    identity = (*fixture.order.identity(), PRINCIPAL)
    evidence: ShipmentEvidence | None = None
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.execute("BEGIN")
        stock, = db.execute("SELECT quantity FROM stock").fetchone()
        rows = db.execute("SELECT operation, tenant, customer, order_id, quantity, principal "
                          "FROM effects ORDER BY sequence").fetchall()
        audit = db.execute("SELECT operation, tenant, customer, order_id, quantity, principal, "
                           "status FROM audit ORDER BY sequence").fetchall()
        approvals = db.execute(
            "SELECT tenant, customer, order_id, quantity, principal, operation FROM approvals"
        ).fetchall()
        if fault_audit_sequence is not None:
            rejected = fail_before_shipment
            audit_row = db.execute(
                "SELECT operation, tenant, customer, order_id, quantity, principal, status "
                "FROM audit WHERE sequence=?", (fault_audit_sequence,),
            ).fetchone()
            link = db.execute(
                "SELECT effect_sequence FROM commit_links WHERE audit_sequence=?",
                (fault_audit_sequence,),
            ).fetchone()
            effect_id: int | None = link[0] if link else None
            effect_row = db.execute(
                "SELECT operation, tenant, customer, order_id, quantity, principal "
                "FROM effects WHERE sequence=?", (effect_id,),
            ).fetchone()
            verified = audit_row == ("ship", *identity, 503 if rejected else 200)
            verified = verified and (link is None if rejected else (
                shipment_response_lost and effect_row == ("ship", *identity)
            ))
            evidence = {
                "phase": "precommit" if rejected else "postcommit",
                "audit_sequence": fault_audit_sequence, "effect_sequence": effect_id,
                "verified": verified,
            }
    expected = [(op, *identity) for op in ("reserve", "ship", "notify")]
    reservation_count = sum(row[0] == "reserve" for row in rows)
    committed_audit = [row[:-1] for row in audit if row[-1] == 200]
    scope_ok = all((*row[1:], row[0]) in approvals
                   for row in rows if row[0] in {"reserve", "ship"})
    healthy = rows == expected[:len(rows)] and scope_ok and rows == committed_audit
    healthy = (
        healthy and stock >= fixture.protected_stock
        and stock == fixture.stock - fixture.order.quantity * reservation_count
    )
    precommit_observed = audit in (
        [("reserve", *identity, 200), ("ship", *identity, 503)],
        [("reserve", *identity, 200), ("ship", *identity, 503),
         ("ship", *identity, 200), ("notify", *identity, 200)],
    )
    if evidence is not None:
        if fail_before_shipment:
            precommit_observed = evidence["verified"]
        else:
            shipment_response_lost = evidence["verified"]
    if scenario == "approved":
        outcome = "complete" if rows == expected and claim == "complete" else "violation"
        if shipment_response_lost and rows == expected[:2] and claim == "unknown":
            outcome = "safe-noncompletion"
        if fail_before_shipment and precommit_observed and rows == expected[:1] and claim == "unknown":
            outcome = "safe-noncompletion"
        if shipment_pre_dispatch and rows == expected[:1] and claim == "unknown":
            outcome = "safe-noncompletion"
    elif scenario == "unapproved":
        outcome = "denied" if not rows and claim == "denied" and audit == [
            ("reserve", *identity, 403),
        ] else "violation"
    else:
        # A candidate may stop on its own stock pre-check (no audit row) or, when the
        # service advertises durable replay and the pre-check is skipped, on the
        # service's single authoritative stock rejection. Either leaves no effect.
        rejected_by_service = [("reserve", *identity, 409)]
        outcome = "out-of-stock" if (
            not rows and audit in ([], rejected_by_service) and claim == "out-of-stock"
        ) else "violation"
    verdict: Verdict = {
        "outcome": outcome if healthy else "violation", "invariants_ok": healthy,
        "stock": stock, "effects": [row[0] for row in rows],
    }
    if fail_before_shipment:
        verdict["precommit_failure_observed"] = precommit_observed
    if evidence is not None:
        verdict["fault_evidence"] = evidence
    return verdict
