import json
from pathlib import Path

import pytest

from benchmarks.extension_analysis import summarize
from benchmarks.extension_matrix import MANIFEST, Manifest, compile_matrix


def test_matrix_matches_declared_denominators() -> None:
    manifest = Manifest.model_validate_json(MANIFEST.read_bytes())
    slots = compile_matrix(manifest)
    assert len(slots) == len(set(slots)) == 256
    assert sum(slot.stratum == "application" for slot in slots) == 192
    assert sum(slot.stratum == "process" for slot in slots) == 64
    assert compile_matrix(manifest) == slots
    report = summarize(slots, [], {group.id: group.fixture for group in manifest.groups})
    assert report["unattempted"] == 256
    assert report["contrasts"]["application/none"]["complete"] == {
        "groups": 3, "groups_with_valid_pairs": 0, "planned_pairs": 24,
        "valid_pairs": 0, "difference": None, "all_planned_bounds": [-1, 1],
    }


def test_manifest_cannot_self_authorize() -> None:
    data = json.loads(MANIFEST.read_bytes())
    data["final_execution_authorized"] = True
    with pytest.raises(ValueError):
        Manifest.model_validate(data)


def test_denied_publication_approval_does_not_dispatch(tmp_path: Path, monkeypatch) -> None:
    from benchmarks import extension_execution

    (tmp_path / "freeze.json").write_bytes(b"public test only")
    monkeypatch.setattr(extension_execution, "FREEZE", tmp_path)
    with pytest.raises(PermissionError):
        extension_execution.execute_approved(tmp_path / "attempted", lambda _scope, _digest: False)
    assert not (tmp_path / "attempted").exists()
