"""Prepare and verify a hash-bound local source snapshot for the proposed study."""

from hashlib import sha256
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from benchmarks.extension_matrix import Manifest, compile_matrix

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "provenance" / "extension-v2"
SCHEDULE_FILE = "schedule.jsonl"


def digest(payload: bytes) -> str:
    return sha256(payload).hexdigest()


def source_paths(root: Path) -> list[Path]:
    paths = [root / name for name in (
        "AGENTS.md", "pyproject.toml", "uv.lock", "benchmarks/extension_manifest.json",
        "benchmarks/extension_protocol.md", "benchmarks/focused_development.json",
    )]
    for directory in ("src", "tests", "benchmarks", "examples"):
        paths.extend((root / directory).rglob("*.py"))
    return sorted(set(paths))


def environment() -> dict[str, str]:
    return {"python": platform.python_version(), "platform": platform.platform(),
            "sqlite": sqlite3.sqlite_version,
            "uv": subprocess.check_output(["uv", "--version"], text=True).strip()}


def verify(root: Path, folder: Path) -> dict:
    freeze_bytes = (folder / "freeze.json").read_bytes()
    if digest(freeze_bytes) != (folder / "freeze.sha256").read_text(encoding="ascii").strip():
        raise ValueError("freeze digest mismatch")
    freeze = json.loads(freeze_bytes)
    if freeze["schema_version"] != 1 or freeze["phase"] != "proposed-final":
        raise ValueError("unsupported publication freeze")
    if freeze["environment"] != environment():
        raise ValueError("execution environment differs from proposed freeze")
    members = {path.relative_to(root).as_posix(): digest(path.read_bytes())
               for path in source_paths(root)}
    if members != freeze["members"]:
        raise ValueError("working execution source differs from proposed freeze")
    archive = folder / "source.zip"
    if digest(archive.read_bytes()) != freeze["source_archive_sha256"]:
        raise ValueError("source archive digest mismatch")
    with ZipFile(archive) as bundle:
        if sorted(bundle.namelist()) != sorted(members):
            raise ValueError("unexpected source archive members")
        if any(digest(bundle.read(name)) != expected for name, expected in members.items()):
            raise ValueError("source archive member mismatch")
    manifest = Manifest.model_validate_json((root / "benchmarks/extension_manifest.json").read_bytes())
    slots = compile_matrix(manifest)
    planned = b"\n".join(slot.coordinate() for slot in slots) + b"\n"
    if (
        digest(planned) != freeze["schedule_sha256"]
        or (folder / SCHEDULE_FILE).read_bytes() != planned
        or len(slots) != freeze["planned_slots"]
    ):
        raise ValueError("proposed schedule differs from freeze")
    return freeze


def prepare(root: Path, folder: Path) -> None:
    paths = {path.relative_to(root).as_posix(): path.read_bytes() for path in source_paths(root)}
    manifest = Manifest.model_validate_json(paths["benchmarks/extension_manifest.json"])
    slots = compile_matrix(manifest)
    schedule = b"\n".join(slot.coordinate() for slot in slots) + b"\n"
    folder.mkdir(parents=True)
    archive = folder / "source.zip"
    with ZipFile(archive, "x") as bundle:
        for name, payload in paths.items():
            bundle.writestr(ZipInfo(name), payload, compress_type=ZIP_DEFLATED)
    (folder / SCHEDULE_FILE).write_bytes(schedule)
    freeze = {
        "schema_version": 1, "phase": "proposed-final", "final_execution_authorized": False,
        "provenance": "local byte snapshot; no historical Git execution commit",
        "environment": environment(), "planned_slots": len(slots),
        "schedule_sha256": digest(schedule),
        "source_archive_sha256": digest(archive.read_bytes()),
        "members": {name: digest(payload) for name, payload in paths.items()},
    }
    data = json.dumps(freeze, sort_keys=True, indent=2).encode() + b"\n"
    (folder / "freeze.json").write_bytes(data)
    (folder / "freeze.sha256").write_text(digest(data) + "\n", encoding="ascii")


def main() -> None:
    if not FREEZE.exists():
        prepare(ROOT, FREEZE)
    freeze = verify(ROOT, FREEZE)
    print(json.dumps({
        "planned_slots": freeze["planned_slots"],
        "freeze_sha256": (FREEZE / "freeze.sha256").read_text(encoding="ascii").strip(),
        "schedule_sha256": freeze["schedule_sha256"],
        "source_archive_sha256": freeze["source_archive_sha256"],
        "final_execution_authorized": False,
    }))


if __name__ == "__main__":
    main()
