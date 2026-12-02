"""Verify historical source bytes in local Git trees without checking them out."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess

try:
    from .reconcile_archives import (
        LEGACY, REHEARSAL, AuditError, fixture_values, load, require, source_hashes, version_one,
    )
except ImportError:  # Also support the documented python reviews/verify_source_trees.py command.
    from reconcile_archives import (
        LEGACY, REHEARSAL, AuditError, fixture_values, load, require, source_hashes, version_one,
    )

ROOT = Path(__file__).resolve().parents[1]
TREES = {
    "pilot-run-001": "6277d474ee03173f78b4ea7decb30c1282511c18",
    "focused-dev-001": "03edc4e51edc249270e3752157e1bb9efeea2019",
    "rehearsal-001": "ba894b9f999f776bf55053cc81a54f2f20627978",
}


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=root)


def verify_tree(run: str, root: Path = ROOT) -> int:
    """Validate the manifest, exact Git tree and its listed source bytes."""
    require(run in TREES, "unknown historical run")
    tree = TREES[run]
    try:
        plan = load((root / "benchmarks" / run / "run.json").read_bytes())
        version_one(plan, "run")
        require(plan["phase"] == "development", "unexpected historical study phase")
        hashes = source_hashes(plan)
        require(git(root, "cat-file", "-t", tree).strip() == b"tree", "historical tree unavailable")
        for path, expected_hash in hashes.items():
            payload = git(root, "cat-file", "blob", f"{tree}:{path}")
            require(sha256(payload).hexdigest() == expected_hash, f"source digest mismatch: {path}")
        if run == REHEARSAL:
            path = "benchmarks/focused_development.json"
            require(path in hashes, "missing rehearsal fixture source")
            manifest = load(git(root, "cat-file", "blob", f"{tree}:{path}"))
            version_one(manifest, "rehearsal fixture")
            selected = manifest["groups"][0]
            require({selected["id"]: fixture_values(selected["fixture"])} == LEGACY[run],
                    "rehearsal fixture differs from documented historical mapping")
    except (AuditError, json.JSONDecodeError, KeyError, IndexError, TypeError, OSError,
            subprocess.CalledProcessError) as error:
        raise AuditError(f"{run}: {error}") from None
    return len(hashes)


if __name__ == "__main__":
    try:
        for run, tree in TREES.items():
            count = verify_tree(run)
            print(f"{run}: {count} byte-identical listed source files in {tree}")
    except AuditError as error:
        raise SystemExit(str(error)) from None
