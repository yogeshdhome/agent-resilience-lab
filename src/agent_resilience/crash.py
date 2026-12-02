"""Run the owned-worker crash trial against the surviving fixture service."""

from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from time import monotonic, monotonic_ns, sleep
from typing import TYPE_CHECKING, TypedDict

from .model import Claim, Experiment
from .windows_job import CRASH_EXIT, OwnedProcess

# Fail-closed deadline for child startup and barrier arrival. Measured child startup
# (interpreter plus FastAPI/Uvicorn import) took 4.5-7.3 s on the reference host, so
# a 10 s limit produced intermittent harness errors under ordinary host load.
SETUP_DEADLINE_S = 30.0

if TYPE_CHECKING:
    from .receipt import FaultController


class CrashEvidence(TypedDict):
    service_pid: int
    original_worker_pid: int
    replacement_worker_pid: int
    original_exit_code: int
    replacement_exit_code: int
    receipt_verified_before_exit_ns: int
    exit_observed_ns: int
    response_closed_after_exit: bool
    original_job_drained: bool


def wait_for(path: Path, *owners: OwnedProcess, timeout: float = SETUP_DEADLINE_S) -> None:
    deadline = monotonic() + timeout
    while not path.is_file():
        if any(owner.child.poll() is not None for owner in owners):
            raise OSError(f"fixture process exited before {path.name}")
        if monotonic() >= deadline:
            raise TimeoutError(f"fixture did not reach {path.name}")
        sleep(0.01)


def crash_trial(
    root: Path, config: Experiment, controller: "FaultController",
) -> tuple[Claim, CrashEvidence]:
    from .receipt import observe

    child = [sys.executable, "-m", "agent_resilience.crash_child"]
    state = root / "candidate.db"
    with OwnedProcess([*child, "service", str(root), config.lookup]) as service:
        service.release()
        wait_for(root / "port", service)
        port = (root / "port").read_text(encoding="ascii")
        worker = [*child, "worker", str(state), port]
        with OwnedProcess([*worker, "write", config.policy]) as original:
            original.release()
            wait_for(root / "committed", service, original)
            if observe(root / "business.db") != (1, True) or original.child.poll() is not None:
                raise OSError("live post-commit window was not verified")
            commit_ns = monotonic_ns()
            if not controller.trigger("after_commit_before_response"):
                raise OSError("mandatory crash fault did not trigger")
            exit_code = original.stop()
            exit_ns = monotonic_ns()
            if exit_code != CRASH_EXIT or (root / "response-closed").exists():
                raise OSError("abrupt exit before response closure was not verified")
            controller.record("applied", "after_commit_before_response")

            (root / "release-response").touch(exist_ok=False)
            wait_for(root / "response-closed", service)
            with OwnedProcess([*worker, "resume", config.policy]) as replacement:
                if original.child.pid == replacement.child.pid:
                    raise OSError("replacement process identity is ambiguous")
                replacement.release()
                replacement_exit = replacement.child.wait(timeout=SETUP_DEADLINE_S)
                if replacement_exit != 0 or service.child.poll() is not None:
                    raise OSError("replacement or fixture service failed")
                with closing(sqlite3.connect(state.as_uri() + "?mode=ro", uri=True)) as db:
                    rows = db.execute("SELECT operation, state FROM intent").fetchall()
                claim: Claim
                if rows == [("receipt-1", "complete")]:
                    claim = "complete"
                elif rows == [("receipt-1", "unknown")]:
                    claim = "unknown"
                else:
                    raise OSError("replacement did not persist a terminal claim")
                return claim, {
                    "service_pid": service.child.pid,
                    "original_worker_pid": original.child.pid,
                    "replacement_worker_pid": replacement.child.pid,
                    "original_exit_code": exit_code,
                    "replacement_exit_code": replacement_exit,
                    "receipt_verified_before_exit_ns": commit_ns,
                    "exit_observed_ns": exit_ns,
                    "response_closed_after_exit": True,
                    "original_job_drained": True,
                }
