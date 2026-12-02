import io
from pathlib import Path
import sys

import pytest

from agent_resilience.order.budget import BudgetExceeded, CallBudget
from agent_resilience.windows_job import OwnedProcess
from benchmarks.focused_analysis import group_interval
from benchmarks.holdout_ledger import AttemptLedger
from benchmarks.holdout_schedule import Slot
from benchmarks.holdout_slot import wait_owned


@pytest.mark.parametrize(("maximums", "calls", "rejected"), [
    ((1, 2, 2), [None], None),
    ((4, 1, 2), ["ship"], "notify"),
    ((4, 4, 1), ["ship"], "ship"),
])
def test_budget_blocks_next_dispatch(maximums, calls, rejected) -> None:
    usage = CallBudget(*maximums)
    for call in calls:
        usage.charge(call)
    before = usage.report()
    with pytest.raises(BudgetExceeded):
        usage.charge(rejected)
    assert usage.report() == before


def slot(index: int, *, excluded: bool = False) -> Slot:
    return Slot(
        index=index, group_id="test", case_id="clean", profile="clean", arm="A0",
        repetition=1, applicability="inapplicable" if excluded else "applicable",
        exclusion_reason="test" if excluded else None,
    )


def test_ledger_keeps_partial_run_and_refuses_duplicate(tmp_path: Path) -> None:
    raw = tmp_path / "attempts.jsonl"
    first, excluded, last = slot(1), slot(2, excluded=True), slot(3)
    with raw.open("x", encoding="utf-8", newline="\n") as stream:
        ledger = AttemptLedger(stream, [first, excluded, last], "public", 1024,
                               freeze_sha256="a" * 64)
        ledger.append(first, {"status": "valid", "verdict": "violation"})
        with pytest.raises(ValueError):
            ledger.append(first, {"status": "valid"})
        with pytest.raises(ValueError):
            ledger.append(excluded, {"status": "valid"})
        with pytest.raises(ValueError):
            ledger.append(last, {"status": "harness_error", "oversize": "x" * 1024})
    rows = raw.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 1
    assert '"freeze_sha256":"' + "a" * 64 + '"' in rows[0]
    assert '"verdict":"violation"' in rows[0]


def test_ledger_reports_sink_failure() -> None:
    stream = io.StringIO()
    stream.close()
    candidate = slot(1)
    ledger = AttemptLedger(stream, [candidate], "public", 1024)
    with pytest.raises(ValueError):
        ledger.append(candidate, {"status": "valid"})
    assert not ledger.attempted


def test_group_bootstrap_is_seeded() -> None:
    values = [0.0] * 6 + [1.0] * 6
    result = group_interval(values, 20261130)
    assert result == group_interval(values, 20261130)
    assert result[0] < 0.5 < result[1]


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows Job Objects")
def test_timeout_drains_owned_worker() -> None:
    child = [sys.executable, "-I", "-S", "-c",
             "import sys,time; sys.stdin.readline(); time.sleep(10)"]
    with OwnedProcess(child) as owner:
        owner.release()
        with pytest.raises(TimeoutError):
            wait_owned(owner, 0.05)
        assert owner.active() == 0
