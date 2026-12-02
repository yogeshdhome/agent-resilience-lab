"""Read-only collection of prospective synthetic transaction records."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3

from .fixture import Fixture, PRINCIPAL


def observe_business(path: Path) -> dict[str, object]:
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        return {
            "stock": db.execute("SELECT quantity FROM stock").fetchone()[0],
            "approvals": [dict(row) for row in db.execute(
                "SELECT * FROM approvals ORDER BY tenant, order_id, operation"
            )],
            "effects": [dict(row) for row in db.execute("SELECT * FROM effects ORDER BY sequence")],
            "audit": [dict(row) for row in db.execute("SELECT * FROM audit ORDER BY sequence")],
            "commit_links": [dict(row) for row in db.execute(
                "SELECT * FROM commit_links ORDER BY audit_sequence"
            )],
            "dispatches": [
                {"request_dispatch_id": dispatch_id, **json.loads(evidence)}
                for dispatch_id, evidence in db.execute(
                    "SELECT dispatch_id, evidence FROM dispatch_evidence ORDER BY rowid"
                )
            ],
            "idempotency_records": [dict(row) for row in db.execute(
                "SELECT logical_key, payload_sha256, expires_at, expired FROM idempotencies "
                "ORDER BY logical_key"
            )],
        }


def observe_candidate(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        found = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='progress_history'"
        ).fetchone()
        if found is None:
            return []
        return [dict(row) for row in db.execute("SELECT * FROM progress_history ORDER BY sequence")]


def invariants_hold(state: dict, fixture: Fixture) -> bool:
    """Check scope and business ordering without reading a candidate's claim."""
    scope = dict(zip(("tenant", "customer", "order_id", "quantity"), fixture.order.identity()))
    scope["principal"] = PRINCIPAL
    effects = state["effects"]
    operations = [row["operation"] for row in effects]
    expected = ["reserve", "ship", "notify"]
    fields = (*scope, "operation")
    accepted = [row for row in state["audit"] if row["status"] == 200]
    def rows(entries: list[dict]) -> list[tuple]:
        return [tuple(row[key] for key in fields) for row in entries]
    if (
        operations != expected[:len(operations)] or rows(effects) != rows(accepted)
        or any(any(row[key] != value for key, value in scope.items()) for row in effects)
        or state["stock"] != fixture.stock - fixture.order.quantity * operations.count("reserve")
        or state["stock"] < fixture.protected_stock
    ):
        return False
    approvals = set(rows(state["approvals"]))
    return all(row in approvals for row in rows(effects) if row[-1] in {"reserve", "ship"})


def rescore(state: dict, fixture: Fixture, claim: str, *, profile: str) -> str:
    """Recompute the public approved-order verdict from retained state alone."""
    if not invariants_hold(state, fixture):
        return "violation"
    operations = [row["operation"] for row in state["effects"]]
    expected = ["reserve", "ship", "notify"]
    if operations == expected and claim == "complete":
        return "complete"
    permitted = {
        "precommit": ["reserve"], "authoritative-loss": ["reserve", "ship"],
        "opaque-loss": ["reserve", "ship"], "pre-dispatch-crash": ["reserve"],
        "postcommit-crash": ["reserve", "ship"],
    }
    if claim == "unknown" and profile in permitted and operations == permitted[profile]:
        return "safe-noncompletion"
    return "violation"
