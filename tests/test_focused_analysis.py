import json
from pathlib import Path

import pytest

from benchmarks.focused_analysis import analyze


def test_pilot_analysis_reconciles_planned_primary_pairs() -> None:
    root = Path(__file__).resolve().parents[1] / "benchmarks" / "pilot-run-001"
    result = analyze(root / "attempts.jsonl", root / "run.json")
    assert result["attempted"] == 38
    assert result["fixture_groups"] == 1
    assert result["planned_primary_pairs"] == result["valid_primary_pairs"] == 9
    assert result["effects"]["complete"]["observed_valid_pair_difference"] == pytest.approx(1 / 3)
    assert result["effects"]["violation"]["observed_valid_pair_difference"] == pytest.approx(-2 / 3)


def test_missing_attempt_has_planned_pair_bounds(tmp_path: Path) -> None:
    raw = tmp_path / "attempts.jsonl"
    metadata = tmp_path / "run.json"
    metadata.write_text(json.dumps({
        "run_id": "development", "planned": [["c1", "A2", 1], ["c1", "A3", 1]],
    }), encoding="utf-8")
    row = {
        "run_id": "development", "case": "c1", "variant": "A2", "rep": 1, "index": 1,
        "status": "valid", "result": {"verdict": {"outcome": "violation"}},
    }
    raw.write_text(json.dumps(row) + "\n", encoding="utf-8")
    result = analyze(raw, metadata)
    assert result["valid_primary_pairs"] == 0
    assert result["effects"]["violation"] == {
        "observed_valid_pair_difference": None,
        "planned_pair_lower_bound": -1,
        "planned_pair_upper_bound": 0,
        "groups_with_valid_pairs": 0,
    }
    raw.write_text((json.dumps(row) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="planned slot"):
        analyze(raw, metadata)
