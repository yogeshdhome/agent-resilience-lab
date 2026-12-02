"""Compare deterministic workflow arms under an owned worker crash."""

from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from subprocess import TimeoutExpired
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from typing import Literal, TypedDict, cast
from uuid import uuid4

from ..crash import SETUP_DEADLINE_S, wait_for
from ..windows_job import CRASH_EXIT, OwnedProcess
from .crash_child import CrashWindow, IdempotencyMode
from .fixture import Fixture, known_fixture
from .observation import observe_business, observe_candidate
from .service import initialize
from .verifier import Verdict, verify
from .workflow import Variant

type ProcessOutcome = Literal["complete", "safe-noncompletion", "failed-restart", "violation"]


class ComparativeCrashEvidence(TypedDict):
    service_pid: int
    original_worker_pid: int
    replacement_worker_pid: int
    original_exit_code: int
    replacement_exit_code: int
    receipt_verified_before_exit_ns: int | None
    activation_observed_before_exit_ns: int
    exit_observed_ns: int
    response_closed_after_exit: bool
    original_job_drained: bool
    replacement_job_drained: bool
    service_survived_replacement: bool
    target_audit_sequence: int | None
    target_dispatch_id: str | None
    persisted_dispatch_id_at_activation: str | None
    target_service_transaction_ns: int | None
    candidate_progress_before_exit: list[dict[str, object]]


class OrderCrashRun(TypedDict):
    schema_version: int
    attempt_id: str
    variant: str
    lookup: str
    idempotency: IdempotencyMode
    window: CrashWindow
    setup_ns: int
    initial_worker_ns: int
    termination_ns: int
    restart_and_recovery_ns: int
    replacement_candidate_ns: int | None
    replacement_metrics: dict[str, int] | None
    verification_ns: int
    cleanup_ns: int
    claim: str | None
    process_outcome: ProcessOutcome
    restart_failure: str | None
    verdict: Verdict
    crash: ComparativeCrashEvidence
    initial_fixture: dict[str, object]
    business_before_exit: dict[str, object]
    business_final: dict[str, object]
    candidate_progress_final: list[dict[str, object]]
    candidate_transitions: list[dict[str, object]]
    original_http: list[dict[str, object]]
    replacement_http: list[dict[str, object]]
    requests: int
    mutation_dispatches: int
    reconciliation_calls: int
    observed_service_transaction_ns: int


def rows(db: sqlite3.Connection, query: str) -> list[dict[str, object]]:
    return [dict(row) for row in db.execute(query)]


def observe_progress(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        return rows(db, "SELECT operation, payload, status, attempts FROM progress ORDER BY operation")


def read_events(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    with path.open("rb") as stream:
        data = stream.read(32_769)
    if len(data) > 32_768:
        raise OSError("worker trace exceeds its limit")
    return [json.loads(line) for line in data.splitlines()]


def classify(
    verdict: Verdict, claim: str | None, restart_failure: str | None,
) -> ProcessOutcome:
    if not verdict["invariants_ok"]:
        return "violation"
    if restart_failure is not None or claim == "out-of-stock":
        return "failed-restart"
    if verdict["outcome"] == "complete":
        return "complete"
    if verdict["outcome"] == "safe-noncompletion":
        return "safe-noncompletion"
    return "violation"


def run_order_crash(
    *, opaque_lookup: bool = False, variant: Variant = "A3",
    window: CrashWindow = "after_commit_before_response", idempotency: IdempotencyMode = "none",
    fixture: Fixture | None = None,
) -> OrderCrashRun:
    if variant not in ("A0", "A1", "A2", "A3"):
        raise ValueError("unknown architecture arm")
    if window not in ("before_dispatch", "after_commit_before_response"):
        raise ValueError("unknown order crash window")
    if idempotency not in ("none", "durable"):
        raise ValueError("unknown downstream capability")
    lookup = "opaque" if opaque_lookup else "authoritative"
    fixture = fixture or known_fixture("approved")
    postcommit = window == "after_commit_before_response"
    setup_started = perf_counter_ns()
    with TemporaryDirectory(prefix=".order-run-", dir=Path.cwd()) as directory:
        root = Path(directory).resolve()
        database = root / "business.db"
        initialize(database, "approved", fixture)
        (root / "fixture.json").write_text(fixture.model_dump_json(), encoding="utf-8")
        child = [sys.executable, "-m", "agent_resilience.order.crash_child"]
        with OwnedProcess([*child, "service", str(root), lookup, window, idempotency]) as service:
            service.release()
            wait_for(root / "port", service)
            port = (root / "port").read_text(encoding="ascii")
            worker = [*child, "worker", str(root), port, variant, window]
            first_worker_started = perf_counter_ns()
            with OwnedProcess([*worker, "original"]) as original:
                original.release()
                marker = root / ("committed" if postcommit else "before-dispatch")
                wait_for(marker, service, original)
                activation = json.loads(marker.read_text(encoding="ascii")) if postcommit else {}
                audit_sequence = activation.get("audit_sequence")
                service_time = activation.get("service_transaction_ns")
                before = verify(
                    database, "approved", "unknown", shipment_response_lost=postcommit,
                    fault_audit_sequence=audit_sequence, shipment_pre_dispatch=not postcommit,
                    fixture=fixture,
                )
                business_before = observe_business(database)
                progress = observe_progress(root / "candidate.db")
                initial_transitions = observe_candidate(root / "candidate.db")
                persisted_dispatch = None
                if before["outcome"] != "safe-noncompletion" or original.child.poll() is not None:
                    raise OSError("could not verify live crash activation")
                audit = cast(list[dict[str, object]], business_before["audit"])
                if not postcommit and any(row["operation"] == "ship" for row in audit):
                    raise OSError("shipment reached the service before the pre-dispatch barrier")
                if variant in ("A2", "A3"):
                    phases = {row["operation"]: (row["status"], row["attempts"]) for row in progress}
                    if phases != {"reserve": ("confirmed", 1), "ship": ("dispatching", 1)}:
                        raise OSError("could not verify durable local phase at the barrier")
                    latest = initial_transitions[-1] if initial_transitions else {}
                    persisted_dispatch = latest.get("dispatch_id")
                    if (
                        latest.get("operation") != "ship" or latest.get("status") != "dispatching"
                        or not isinstance(persisted_dispatch, str)
                    ):
                        raise OSError("durable dispatch identity missing at the barrier")
                elif progress:
                    raise OSError("stateless worker unexpectedly has durable progress")
                observed_ns = perf_counter_ns()
                exit_code = original.stop()
                exit_ns = perf_counter_ns()
                if exit_code != CRASH_EXIT or any(
                    (root / name).exists() for name in ("response-closed", "claim", "barrier-expired")
                ):
                    raise OSError("worker did not exit abruptly at the requested barrier")
                original_http = read_events(root / "original-http.jsonl")
                ship_requests = [
                    event for event in original_http
                    if event["path"] == "/ship" and event["stage"] == "request"
                ]
                if len(ship_requests) != int(postcommit) or any(
                    event["path"] == "/ship" and event["stage"] == "response"
                    for event in original_http
                ):
                    raise OSError("client trace is inconsistent with the verified fault window")
                dispatch_id = None
                if postcommit:
                    raw_id = ship_requests[0]["dispatch_id"]
                    dispatches = cast(list[dict[str, object]], business_before["dispatches"])
                    committed_dispatch = [
                        row for row in dispatches
                        if row["dispatch_id"] == raw_id
                    ]
                    if (
                        not isinstance(raw_id, str) or len(committed_dispatch) != 1
                        or committed_dispatch[0]["audit_sequence"] != audit_sequence
                        or committed_dispatch[0]["outcome"] != "committed"
                        or (persisted_dispatch is not None and persisted_dispatch != raw_id)
                    ):
                        raise OSError("ship dispatch does not match independently observed commit")
                    dispatch_id = raw_id
                    (root / "release-response").touch(exist_ok=False)
                    wait_for(root / "response-closed", service)
                restart_started = perf_counter_ns()
                with OwnedProcess([*worker, "replacement"]) as replacement:
                    if replacement.child.pid == original.child.pid:
                        raise OSError("replacement worker identity is ambiguous")
                    replacement.release()
                    restart_failure = None
                    try:
                        replacement_exit = replacement.child.wait(timeout=SETUP_DEADLINE_S)
                    except TimeoutExpired:
                        replacement_exit = replacement.stop()
                        restart_failure = "replacement_timeout"
                    restart_ns = perf_counter_ns() - restart_started
                    if service.child.poll() is not None:
                        raise OSError("fixture did not survive replacement")
                    if replacement_exit != 0:
                        restart_failure = restart_failure or "replacement_nonzero_exit"
                    if replacement.active():
                        raise OSError("replacement job retained a live process")
                    claim = None
                    candidate_ns = None
                    metrics = None
                    if restart_failure is None:
                        if not (root / "claim").is_file():
                            restart_failure = "replacement_no_completion_record"
                        else:
                            terminal = json.loads((root / "claim").read_text(encoding="ascii"))
                            claim = terminal["claim"]
                            candidate_ns = terminal["candidate_ns"]
                            metrics = terminal["metrics"]
                            if claim == "out-of-stock":
                                restart_failure = "replacement_could_not_resume_reserved_order"
                    evidence: ComparativeCrashEvidence = {
                        "service_pid": service.child.pid,
                        "original_worker_pid": original.child.pid,
                        "replacement_worker_pid": replacement.child.pid,
                        "original_exit_code": exit_code,
                        "replacement_exit_code": replacement_exit,
                        "receipt_verified_before_exit_ns": observed_ns if postcommit else None,
                        "activation_observed_before_exit_ns": observed_ns,
                        "exit_observed_ns": exit_ns,
                        "response_closed_after_exit": postcommit,
                        "original_job_drained": True,
                        "replacement_job_drained": True,
                        "service_survived_replacement": True,
                        "target_audit_sequence": audit_sequence,
                        "target_dispatch_id": dispatch_id,
                        "persisted_dispatch_id_at_activation": cast(str | None, persisted_dispatch),
                        "target_service_transaction_ns": int(service_time) if service_time else None,
                        "candidate_progress_before_exit": progress,
                    }
                    replacement_http = read_events(root / "replacement-http.jsonl")
                    cleanup_started = perf_counter_ns()
        started = perf_counter_ns()
        first_cleanup_ns = started - cleanup_started
        verdict = verify(
            database, "approved", claim or "", shipment_response_lost=postcommit,
            fault_audit_sequence=audit_sequence, shipment_pre_dispatch=not postcommit,
            fixture=fixture,
        )
        business_final = observe_business(database)
        final_progress = observe_progress(root / "candidate.db")
        transitions = observe_candidate(root / "candidate.db")
        verification_ns = perf_counter_ns() - started
        cleanup_started = perf_counter_ns()
    cleanup_ns = first_cleanup_ns + perf_counter_ns() - cleanup_started
    requests = [event for event in original_http + replacement_http if event["stage"] == "request"]
    return {
        "schema_version": 2, "attempt_id": uuid4().hex,
        "variant": variant, "lookup": lookup, "idempotency": idempotency,
        "window": window, "setup_ns": first_worker_started - setup_started,
        "initial_worker_ns": observed_ns - first_worker_started,
        "termination_ns": exit_ns - observed_ns, "restart_and_recovery_ns": restart_ns,
        "replacement_candidate_ns": candidate_ns, "verification_ns": verification_ns,
        "replacement_metrics": metrics,
        "cleanup_ns": cleanup_ns, "claim": claim, "restart_failure": restart_failure,
        "process_outcome": classify(verdict, claim, restart_failure), "verdict": verdict,
        "initial_fixture": fixture.model_dump(),
        "crash": evidence, "business_before_exit": business_before, "business_final": business_final,
        "candidate_progress_final": final_progress, "candidate_transitions": transitions,
        "original_http": original_http, "replacement_http": replacement_http,
        "requests": len(requests),
        "mutation_dispatches": sum(
            event["method"] == "POST" and event["path"] in {"/reserve", "/ship", "/notify"}
            for event in requests
        ),
        "reconciliation_calls": sum(str(event["path"]).startswith("/receipt/") for event in requests),
        "observed_service_transaction_ns": (int(service_time) if service_time else 0) + sum(
            int(str(event["service_transaction_ns"])) for event in original_http + replacement_http
            if event["stage"] == "response" and event["service_transaction_ns"] is not None
        ),
    }


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--opaque-lookup", action="store_true")
    parser.add_argument("--variant", choices=("A0", "A1", "A2", "A3"), default="A3")
    parser.add_argument("--window", choices=("before_dispatch", "after_commit_before_response"),
                        default="after_commit_before_response")
    parser.add_argument("--idempotency", choices=("none", "durable"), default="none")
    args = parser.parse_args()
    try:
        result = run_order_crash(
            opaque_lookup=args.opaque_lookup, variant=cast(Variant, args.variant),
            window=cast(CrashWindow, args.window), idempotency=cast(IdempotencyMode, args.idempotency),
        )
    except (OSError, TimeoutError) as exc:
        print(json.dumps({"status": "harness_error", "error": type(exc).__name__}))
        print(f"harness_error: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(result))
    raise SystemExit(int(result["process_outcome"] in {"violation", "failed-restart"}))


if __name__ == "__main__":
    main()
