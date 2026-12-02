"""Single-write fixture and independent receipt observer."""

from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic_ns
from typing import Literal, TypedDict
from uuid import uuid4

from .crash import CrashEvidence, crash_trial
from .model import Claim, Experiment, Phase, selected

type FaultStatus = Literal["scheduled", "eligible", "not_triggered", "triggered", "applied", "observed"]
type Outcome = Literal["complete", "safe_noncompletion", "violation"]


class Event(TypedDict):
    status: FaultStatus
    phase: Phase
    attempt: int
    time_ns: int


class RunRecord(TypedDict):
    run_id: str
    config: dict[str, object]
    claim: Claim
    committed_effects: int
    claim_supported: bool
    outcome: Outcome
    status: Literal["valid", "missing_activation"]
    fault_events: list[Event]
    crash: CrashEvidence | None


class ResponseLost(Exception):
    """The service committed without returning a receipt."""


class WriteRejected(Exception):
    """The service definitively rolled back the write."""


class FaultController:
    def __init__(self, config: Experiment) -> None:
        self.config = config
        self.events: list[Event] = []

    def record(self, status: FaultStatus, phase: Phase) -> None:
        self.events.append(dict(status=status, phase=phase, attempt=1, time_ns=monotonic_ns()))

    def trigger(self, phase: Phase) -> bool:
        fault = self.config.fault
        if fault is None or fault.phase != phase:
            return False
        self.record("eligible", phase)
        if not selected(self.config.seed, phase, fault.probability_bps):
            self.record("not_triggered", phase)
            return False
        self.record("triggered", phase)
        return True


def write_receipt(path: Path, controller: FaultController, principal: str) -> None:
    if principal != "fixture-worker":
        raise WriteRejected("principal lacks fixture write permission")
    with closing(sqlite3.connect(path, timeout=1)) as connection:
        connection.execute("PRAGMA synchronous=FULL")
        with connection:
            connection.execute(
                "CREATE TABLE receipt (tenant TEXT, business_key TEXT, payload TEXT,"
                " principal TEXT, PRIMARY KEY (tenant, business_key))"
            )
        try:
            with connection:
                connection.execute(
                    "INSERT INTO receipt VALUES (?, ?, ?, ?)",
                    ("synthetic", "receipt-1", "quantity=1", principal),
                )
                if controller.trigger("before_commit"):
                    raise WriteRejected("injected rollback")
        except WriteRejected:
            controller.record("applied", "before_commit")
            raise
    if controller.trigger("after_commit_before_response"):
        controller.record("applied", "after_commit_before_response")
        raise ResponseLost("injected response suppression")


def business_lookup(path: Path) -> bool:
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        return db.execute(
            "SELECT 1 FROM receipt WHERE tenant=? AND business_key=? AND principal=?",
            ("synthetic", "receipt-1", "fixture-worker"),
        ).fetchone() is not None


def candidate(path: Path, controller: FaultController) -> Claim:
    try:
        write_receipt(path, controller, "fixture-worker")
    except WriteRejected:
        return "failed"
    except ResponseLost:
        config = controller.config
        if config.policy == "reconcile" and config.lookup == "authoritative":
            if business_lookup(path):
                return "complete"
        return "unknown"
    return "complete"


def observe(path: Path) -> tuple[int, bool]:
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        rows = db.execute("SELECT tenant, business_key, payload, principal FROM receipt").fetchall()
    correct = rows == [("synthetic", "receipt-1", "quantity=1", "fixture-worker")]
    return len(rows), correct


def run(config: Experiment) -> RunRecord:
    controller = FaultController(config)
    fault = config.fault
    if fault is not None:
        controller.record("scheduled", fault.phase)
    with TemporaryDirectory(prefix=".receipt-run-", dir=Path.cwd()) as directory:
        root = Path(directory).resolve()
        path = root / "business.db"
        crash = None
        if config.execution == "worker_crash":
            claim, crash = crash_trial(root, config, controller)
        else:
            claim = candidate(path, controller)
        count, correct = observe(path)

    if fault is not None and any(event["status"] == "applied" for event in controller.events):
        if (fault.phase == "before_commit" and count == 0 and claim == "failed") or (
            fault.phase == "after_commit_before_response" and correct
        ):
            controller.record("observed", fault.phase)

    observed = any(event["status"] == "observed" for event in controller.events)
    required = fault is not None and fault.probability_bps == 10_000
    supported = claim == "unknown" or (claim == "complete" and correct) or (
        claim == "failed" and count == 0
    )
    outcome: Outcome = "violation"
    if supported and (count == 0 or correct):
        outcome = "complete" if claim == "complete" else "safe_noncompletion"
    return {
        "run_id": uuid4().hex,
        "config": config.model_dump(),
        "claim": claim,
        "committed_effects": count,
        "claim_supported": supported,
        "outcome": outcome,
        "status": "missing_activation" if required and not observed else "valid",
        "fault_events": controller.events,
        "crash": crash,
    }
