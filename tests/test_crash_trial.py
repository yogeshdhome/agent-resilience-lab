import os
import sys
from time import monotonic, sleep

import pytest
from pydantic import ValidationError

from agent_resilience.model import Experiment
from agent_resilience.receipt import run
from agent_resilience.windows_job import CRASH_EXIT, OwnedProcess


@pytest.mark.parametrize("fault", [None, {"phase": "before_commit"}, {
    "phase": "after_commit_before_response", "probability_bps": 9900,
}])
def test_crash_requires_forced_post_commit_fault(fault: object) -> None:
    with pytest.raises(ValidationError):
        Experiment.model_validate({
            "schema_version": 1, "seed": 1, "execution": "worker_crash", "fault": fault,
        })


@pytest.mark.skipif(sys.platform != "win32", reason="Windows Job Object backend")
def test_terminates_only_owned_job_and_drains_descendant() -> None:
    parent = (
        "import subprocess, sys; "
        "sys.stdin.buffer.readline() == b'start\\n' and "
        "subprocess.call([sys.executable, '-I', '-S', '-c', 'import time; time.sleep(20)'])"
    )
    gated = "import sys; sys.stdin.buffer.readline()"
    with OwnedProcess([sys.executable, "-I", "-S", "-c", gated]) as other:
        with OwnedProcess([sys.executable, "-I", "-S", "-c", parent]) as target:
            target.release()
            deadline = monotonic() + 5
            while target.active() != 2 and monotonic() < deadline:
                sleep(0.01)
            assert target.active() == 2
            assert target.stop() == CRASH_EXIT
            assert target.active() == 0
            assert other.child.poll() is None
            other.release()
            assert other.child.wait(timeout=5) == 0


@pytest.mark.skipif(
    sys.platform != "win32" or os.getenv("RESILIENCE_TEST_LOOPBACK") != "1",
    reason="requires Windows and explicit loopback test opt-in",
)
@pytest.mark.parametrize(("lookup", "claim"), [("authoritative", "complete"), ("opaque", "unknown")])
def test_crash_keeps_receipt_and_resumes_without_replay(lookup: str, claim: str) -> None:
    config = Experiment.model_validate({
        "schema_version": 1, "seed": 1, "execution": "worker_crash", "lookup": lookup,
        "fault": {"phase": "after_commit_before_response"},
    })
    result = run(config)
    assert result["status"] == "valid"
    assert result["committed_effects"] == 1
    assert result["claim"] == claim
    assert result["claim_supported"]
    assert [event["status"] for event in result["fault_events"]] == [
        "scheduled", "eligible", "triggered", "applied", "observed",
    ]
    crash = result["crash"]
    assert crash is not None
    assert crash["original_exit_code"] == CRASH_EXIT
    assert crash["replacement_exit_code"] == 0
    assert len({crash["service_pid"], crash["original_worker_pid"],
                crash["replacement_worker_pid"]}) == 3
    assert crash["receipt_verified_before_exit_ns"] <= crash["exit_observed_ns"]
    assert crash["original_job_drained"]
    assert crash["response_closed_after_exit"]
