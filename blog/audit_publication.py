"""Reconcile the publication claims against the approved immutable ledger."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile

from agent_resilience.order.evidence import operation_key
from benchmarks.extension_analysis import load_rows, summarize
from benchmarks.extension_matrix import MANIFEST, Manifest, compile_matrix

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "benchmarks" / "extension-final-001"
FREEZE = ROOT / "provenance" / "extension-v2"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main() -> None:
    manifest = Manifest.model_validate_json(MANIFEST.read_bytes())
    schedule = compile_matrix(manifest)
    fixtures = {group.id: group.fixture for group in manifest.groups}
    metadata = json.loads((RUN / "run.json").read_bytes())
    recorded = json.loads((RUN / "summary.json").read_bytes())
    rows = load_rows(RUN / "attempts.jsonl", recorded["raw_sha256"])
    freeze_bytes = (FREEZE / "freeze.json").read_bytes()
    freeze = json.loads(freeze_bytes)
    freeze_sha = sha256(freeze_bytes).hexdigest()
    require(freeze_sha == metadata["freeze_sha256"] == recorded["freeze_sha256"],
            "inconsistent freeze reference")
    require(len(rows) == len(schedule) == 256, "incorrect planned or observed count")
    frozen_slots = (FREEZE / "schedule.jsonl").read_bytes()
    require(sha256(frozen_slots).hexdigest() == freeze["schedule_sha256"], "schedule digest mismatch")
    require(frozen_slots == b"\n".join(slot.coordinate() for slot in schedule) + b"\n",
            "compiled plan differs from recorded schedule")
    require(metadata["planned"] == [json.loads(slot.coordinate()) for slot in schedule],
            "run plan differs from the freeze")
    with ZipFile(FREEZE / "source.zip") as bundle:
        require(sha256((FREEZE / "source.zip").read_bytes()).hexdigest()
                == freeze["source_archive_sha256"], "source ZIP digest mismatch")
        require(sorted(bundle.namelist()) == sorted(freeze["members"]), "source ZIP inventory differs")
        for name, expected in freeze["members"].items():
            require(sha256(bundle.read(name)).hexdigest() == expected, f"archived file changed: {name}")
        article = (ROOT / "blog" / "canonical-publication.md").read_text(encoding="utf-8")
        excerpts = [
            ("src/agent_resilience/order/evidence.py", 'if ('),
            ("src/agent_resilience/order/workflow.py", 'attempts += 1'),
            ("src/agent_resilience/order/workflow.py", 'if variant == "A3"'),
            ("src/agent_resilience/order/service.py", 'if evidence is None and code == 200:'),
        ]
        code = re.findall(r"```python\n(.*?)\n```", article, re.DOTALL)
        require(len(code) == len(excerpts), "unexpected article excerpt count")
        for snippet, (name, start) in zip(code, excerpts, strict=True):
            source = bundle.read(name).decode()
            normalized = "\n".join(line.strip() for line in source.splitlines())
            candidate = "\n".join(line.strip() for line in snippet.splitlines())
            require(candidate.startswith(start) and candidate in normalized, f"excerpt differs from {name}")
    recalculated = summarize(schedule, rows, fixtures)
    require(recalculated == {k: v for k, v in recorded.items()
                             if k not in {"raw_sha256", "freeze_sha256"}}, "summary drift")

    activity = defaultdict(Counter)
    windows = Counter()
    fault_counts = Counter()
    candidate_times = defaultdict(list)
    for row, slot in zip(rows, schedule, strict=True):
        require(row["status"] == "valid" and row["run_id"] == metadata["run_id"]
                and row["freeze_sha256"] == freeze_sha, "invalid run envelope")
        result = row["result"]
        fixture = fixtures[slot.group]
        if slot.stratum == "process":
            events = [event for event in result["original_http"] + result["replacement_http"]
                      if event["stage"] == "request"]
            fault_counts["process"] += 1
            if slot.variant in {"A2", "A3"} and slot.idempotency == "none":
                windows[slot.profile, slot.variant, result["process_outcome"]] += 1
        else:
            events = result["evidence"]["dispatch_observations"]
            if slot.profile != "clean":
                fault_counts["application"] += 1
            if slot.profile == "opaque-loss" and slot.idempotency == "durable":
                activity[slot.variant].update({
                    key: result["timings"][key]
                    for key in ("mutation_dispatches", "reconciliation_calls")
                })
                candidate_times[slot.variant].append(result["candidate_ns"])
        for event in events:
            op = event["path"].removeprefix("/")
            if event["method"] == "POST" and op in {"reserve", "ship", "notify"}:
                key = event["idempotency_key"] if slot.stratum == "process" else event["logical_key"]
                require(key == operation_key(op, fixture.order), "inconsistent operation identity")
    print(json.dumps({
        "run_id": metadata["run_id"], "freeze_sha256": freeze_sha,
        "raw_sha256": recorded["raw_sha256"], "valid": recorded["statuses"]["valid"],
        "fault_activations": fault_counts, "verified_source_files": len(freeze["members"]),
        "code_excerpts": len(excerpts), "paired_contrasts": recorded["contrasts"],
        "no_dedup_a2_a3_windows": {"/".join(key): value for key, value in windows.items()},
        "durable_opaque_application": {
            arm: {"n": len(times), "median_candidate_ns": median(times), **activity[arm]}
            for arm, times in candidate_times.items()
        },
    }, indent=2))


if __name__ == "__main__":
    main()
