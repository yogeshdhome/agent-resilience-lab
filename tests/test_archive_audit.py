import json
from pathlib import Path
from shutil import copytree

import pytest

from reviews import verify_source_trees
from reviews.reconcile_archives import AuditError, ROOT, RUNS, verify_run

FOCUSED = "focused-dev-001"


@pytest.fixture
def archived(tmp_path: Path) -> Path:
    destination = tmp_path / "benchmarks" / FOCUSED
    copytree(ROOT / "benchmarks" / FOCUSED, destination)
    return tmp_path


def path(root: Path, filename: str) -> Path:
    return root / "benchmarks" / FOCUSED / filename


def read(root: Path, filename: str):
    return json.loads(path(root, filename).read_text(encoding="utf-8"))


def write(root: Path, filename: str, data) -> None:
    path(root, filename).write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize(("run", "slots", "pairs"), zip(RUNS, (38, 64, 16), (9, 16, 4)))
def test_frozen_version_one_archives(run: str, slots: int, pairs: int) -> None:
    result = verify_run(run)
    assert result["valid"] == slots
    assert result["valid_pairs"] == pairs


@pytest.mark.parametrize(("mutation", "reason"), [
    ("missing", "attempt rows"),
    ("duplicate", "planned slot"),
    ("missing_pair", "primary pairs"),
    ("inconsistent_claim", "verdict"),
    ("stock", "stock conservation"),
    ("schema", "schema version"),
])
def test_tampered_ledgers_are_rejected(archived: Path, mutation: str, reason: str) -> None:
    raw = path(archived, "attempts.jsonl")
    rows = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines()]
    if mutation == "missing":
        rows.pop()
    elif mutation == "duplicate":
        rows[-1] = rows[0]
    elif mutation == "missing_pair":
        removed = next(row for row in rows if row["variant"] == "A2")
        rows.remove(removed)
        plan = read(archived, "run.json")
        plan["planned"].remove([removed["case"], removed["variant"], removed["rep"]])
        write(archived, "run.json", plan)
    elif mutation == "inconsistent_claim":
        rows[0]["result"]["claim"] = "unknown"
        rows[0]["result"]["verdict"]["outcome"] = "complete"
    elif mutation == "stock":
        rows[0]["result"]["verdict"]["stock"] = 9000
    else:
        rows[0]["result"]["schema_version"] = 2
    raw.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    with pytest.raises(AuditError, match=reason):
        verify_run(FOCUSED, archived)


@pytest.mark.parametrize(("field", "reason"), [
    ("case_groups", "case-to-group"),
    ("manifest_sha256", "fixture digest"),
    ("schema_version", "schema version"),
])
def test_invalid_metadata_is_rejected(archived: Path, field: str, reason: str) -> None:
    plan = read(archived, "run.json")
    plan[field] = {} if field == "case_groups" else 2 if field == "schema_version" else "bad"
    write(archived, "run.json", plan)
    with pytest.raises(AuditError, match=reason):
        verify_run(FOCUSED, archived)


def test_incorrect_published_summary_is_rejected(archived: Path) -> None:
    summary = read(archived, "summary.json")
    summary["effects"]["complete"]["observed_valid_pair_difference"] += 1
    write(archived, "summary.json", summary)
    with pytest.raises(AuditError, match="published summary"):
        verify_run(FOCUSED, archived)


def test_source_manifest_cannot_supply_a_relative_escape(archived: Path, monkeypatch) -> None:
    plan = read(archived, "run.json")
    plan["source_hashes"]["../outside.py"] = "a" * 64
    write(archived, "run.json", plan)
    monkeypatch.setattr(verify_source_trees, "git", lambda *_: pytest.fail("unexpected Git call"))
    with pytest.raises(AuditError, match="unsafe source path"):
        verify_source_trees.verify_tree(FOCUSED, archived)


def test_source_digest_mismatch_is_explicit(archived: Path, monkeypatch) -> None:
    def changed(root: Path, *args: str) -> bytes:
        return b"tree\n" if args[1] == "-t" else b"unexpected payload"

    monkeypatch.setattr(verify_source_trees, "git", changed)
    with pytest.raises(AuditError, match="source digest mismatch"):
        verify_source_trees.verify_tree(FOCUSED, archived)
