"""Preserve exact historical source trees and run evidence in local archives."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
TREES = {
    "pilot-run-001": "6277d474ee03173f78b4ea7decb30c1282511c18",
    "focused-dev-001": "03edc4e51edc249270e3752157e1bb9efeea2019",
    "rehearsal-001": "ba894b9f999f776bf55053cc81a54f2f20627978",
}
OUT = ROOT / "provenance" / "historical-v1"


def sha(payload: bytes) -> str:
    return sha256(payload).hexdigest()


def members(run: str, tree: str) -> dict[str, bytes]:
    folder = ROOT / "benchmarks" / run
    evidence = {f"evidence/{path.name}": path.read_bytes() for path in sorted(folder.iterdir())
                if path.is_file()}
    plan = json.loads(evidence["evidence/run.json"])
    summary = json.loads(evidence["evidence/summary.json"])
    if summary["raw_sha256"] != sha(evidence["evidence/attempts.jsonl"]):
        raise ValueError(f"{run}: raw evidence hash mismatch")
    for path, expected in plan["source_hashes"].items():
        payload = subprocess.check_output(["git", "cat-file", "blob", f"{tree}:{path}"], cwd=ROOT)
        if sha(payload) != expected:
            raise ValueError(f"{run}: source hash mismatch for {path}")
        evidence[f"source/{path}"] = payload
    return evidence


def verify() -> None:
    manifest_bytes = (OUT / "manifest.json").read_bytes()
    if (OUT / "manifest.sha256").read_text(encoding="ascii").strip() != sha(manifest_bytes):
        raise ValueError("manifest digest mismatch")
    manifest = json.loads(manifest_bytes)
    if manifest["schema_version"] != 1 or set(manifest["runs"]) != set(TREES):
        raise ValueError("invalid provenance manifest")
    for run, record in manifest["runs"].items():
        path = OUT / f"{run}.zip"
        if record["source_tree"] != TREES[run] or sha(path.read_bytes()) != record["archive_sha256"]:
            raise ValueError(f"{run}: archive digest mismatch")
        with ZipFile(path) as archive:
            if sorted(archive.namelist()) != sorted(record["members"]):
                raise ValueError(f"{run}: unexpected archive members")
            for name, digest in record["members"].items():
                if sha(archive.read(name)) != digest:
                    raise ValueError(f"{run}: member digest mismatch for {name}")
            plan = json.loads(archive.read("evidence/run.json"))
            expected = {f"source/{name}": value for name, value in plan["source_hashes"].items()}
            if any(record["members"].get(name) != value for name, value in expected.items()):
                raise ValueError(f"{run}: source differs from original run manifest")
            for name in record["members"]:
                if name.startswith("evidence/"):
                    original = ROOT / "benchmarks" / run / name.removeprefix("evidence/")
                    if sha(original.read_bytes()) != record["members"][name]:
                        raise ValueError(f"{run}: original evidence changed")
    print(f"Verified {len(manifest['runs'])} archives; manifest SHA-256 {sha(manifest_bytes)}")


def main() -> None:
    if not OUT.exists():
        prepared = {run: members(run, tree) for run, tree in TREES.items()}
        OUT.mkdir(parents=True)
        records = {}
        for run, entries in prepared.items():
            path = OUT / f"{run}.zip"
            with ZipFile(path, "x") as archive:
                for name, payload in sorted(entries.items()):
                    archive.writestr(ZipInfo(name), payload, compress_type=ZIP_DEFLATED)
            records[run] = {
                "source_tree": TREES[run], "archive_sha256": sha(path.read_bytes()),
                "members": {name: sha(payload) for name, payload in sorted(entries.items())},
            }
        manifest = json.dumps({
            "schema_version": 1, "provenance": "historical Git tree bytes, no execution commit",
            "runs": records,
        }, indent=2).encode() + b"\n"
        (OUT / "manifest.json").write_bytes(manifest)
        (OUT / "manifest.sha256").write_text(sha(manifest) + "\n", encoding="ascii")
    verify()


if __name__ == "__main__":
    main()
