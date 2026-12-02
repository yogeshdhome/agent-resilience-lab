"""Read-only reconciliation of the three archived version-one exercises."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
RUNS = ("pilot-run-001", "focused-dev-001", "rehearsal-001")
PILOT, FOCUSED, REHEARSAL = RUNS
ARMS = ("A0", "A1", "A2", "A3")
PROFILES = ("clean", "precommit", "authoritative-loss", "opaque-loss")
PILOT_PROFILES = ("clean", "lost-response", "opaque-response")
CRASH = ("worker-crash", "opaque-worker-crash")
EFFECTS = ["reserve", "ship", "notify"]
METRICS = ("complete", "violation")
TIMINGS = ("candidate_ns", "verification_ns", "initial_worker_ns", "termination_ns",
           "restart_and_recovery_ns")
# Named legacy mappings only. The pilot did not emit a manifest. The rehearsal
# selected the first fixture in its hashed focused_development.json source.
LEGACY = {
    PILOT: {"development-order": (3, 2, 0)},
    REHEARSAL: {"standard-stock": (3, 2, 0)},
}


class AuditError(ValueError):
    """An archive is missing evidence or contains inconsistent evidence."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def unique_object(fields: list[tuple[str, object]]) -> dict[str, object]:
    values = {}
    for key, value in fields:
        require(key not in values, f"duplicate JSON key: {key}")
        values[key] = value
    return values


def load(payload: bytes) -> dict:
    value = json.loads(payload, object_pairs_hook=unique_object)
    require(isinstance(value, dict), "expected JSON object")
    return value


def number(value: object, label: str, low: int = 0) -> int:
    if type(value) is not int or value < low:
        raise AuditError(f"invalid {label}")
    return value


def version_one(value: dict, label: str) -> None:
    require(number(value["schema_version"], f"{label} schema") == 1,
            f"unsupported {label} schema version")


def source_hashes(plan: dict) -> dict[str, str]:
    entries = plan["source_hashes"]
    require(isinstance(entries, dict) and bool(entries), "missing source hashes")
    for path, digest in entries.items():
        require(all(part not in {"", ".", ".."} for part in path.split("/"))
                and not any(char in path for char in ("\\", ":", "\x00")),
                "unsafe source path")
        require(isinstance(digest, str) and len(digest) == 64
                and all(c in "0123456789abcdef" for c in digest), "invalid source digest")
    return entries


def fixture_values(fixture: dict) -> tuple[int, int, int]:
    stock = number(fixture["stock"], "initial stock")
    order = fixture["order"]
    require(all(isinstance(order[key], str) and bool(order[key])
                for key in ("tenant", "customer", "order")), "invalid fixture identity")
    quantity = number(order["quantity"], "quantity", 1)
    # The published Fixture schema made protected_stock optional with default zero.
    protected = number(fixture.get("protected_stock", 0), "protected stock")
    require(stock - protected >= quantity, "fixture ineligible for shipment")
    return stock, quantity, protected


def design(name: str, folder: Path, plan: dict) -> tuple[dict, dict, set]:
    if name == PILOT:
        require("case_groups" not in plan, "unexpected legacy pilot group mapping")
        cases = dict.fromkeys(PILOT_PROFILES + CRASH, "development-order")
        slots = {(case, arm, rep) for case in PILOT_PROFILES for arm in ARMS for rep in range(1, 4)}
        return LEGACY[name], cases, slots | {(case, "A3", 1) for case in CRASH}
    repetitions = 1
    if name == FOCUSED:
        payload = (folder / "manifest.json").read_bytes()
        require(sha256(payload).hexdigest() == plan["manifest_sha256"], "fixture digest mismatch")
        manifest = load(payload)
        version_one(manifest, "fixture")
        repetitions = number(manifest["repetitions"], "repetitions", 1)
        require(manifest["phase"] == "development" and repetitions == 2
                and number(manifest["seed"], "fixture seed") == number(plan["seed"], "run seed"),
                "fixture study design mismatch")
        fixtures = {}
        for group in manifest["groups"]:
            group_id = group["id"]
            require(isinstance(group_id, str) and bool(group_id) and "/" not in group_id
                    and group_id not in fixtures, "invalid or duplicate fixture group")
            fixtures[group_id] = fixture_values(group["fixture"])
        require(len(fixtures) == 2, "expected two fixture groups")
    else:
        fixtures = LEGACY[name]
    cases = {f"{group}/{profile}": group for group in fixtures for profile in PROFILES}
    require(plan["case_groups"] == cases, "case-to-group membership mismatch")
    return fixtures, cases, {(case, arm, rep) for case in cases for arm in ARMS
                             for rep in range(1, repetitions + 1)}


def verify_result(name: str, row: dict, fixture: tuple[int, int, int]) -> tuple[str, bool, bool]:
    result = row["result"]
    version_one(result, "attempt result")
    require(result["variant"] == row["variant"], "result arm mismatch")
    verdict = result["verdict"]
    profile = row["case"].split("/")[-1]
    effects, claim = verdict["effects"], result["claim"]
    require(isinstance(effects, list) and all(effect in EFFECTS for effect in effects),
            "invalid effect sequence")
    require(claim in {"complete", "unknown"}, "invalid claim")
    stock, quantity, protected = fixture
    observed_stock = number(verdict["stock"], "final stock")
    require(observed_stock == stock - effects.count("reserve") * quantity
            and observed_stock >= protected, "stock conservation mismatch")

    if profile in CRASH:
        crash = result["crash"]
        pids = {number(crash[key], key, 1) for key in
                ("service_pid", "original_worker_pid", "replacement_worker_pid")}
        require(len(pids) == 3, "process identity collision")
        before = number(crash["receipt_verified_before_exit_ns"], "commit observation")
        after = number(crash["exit_observed_ns"], "exit observation", before)
        require(after - before == result["termination_ns"], "termination timing mismatch")
        require(crash["original_exit_code"] == 83 and crash["replacement_exit_code"] == 0
                and crash["original_job_drained"] is True
                and crash["response_closed_after_exit"] is True, "inconsistent process evidence")
        require(result["lookup"] == ("opaque" if profile == CRASH[1] else "authoritative"),
                "unexpected process lookup profile")
        for timing in TIMINGS[2:]:
            number(result[timing], timing)
    else:
        require("crash" not in result and result["scenario"] == "approved", "unexpected scenario")
        require(result["shipment_response_lost"] is
                (profile.endswith("-loss") or profile in PILOT_PROFILES[1:]),
                "response loss evidence mismatch")
        if name != PILOT:
            require(result["precommit_failure_observed"] is (profile == "precommit"),
                    "precommit activation evidence mismatch")
        number(result["candidate_ns"], "candidate elapsed time")
    number(result["verification_ns"], "verification elapsed time")

    activated = profile != "clean"
    fault = result.get("fault_evidence")
    if name == REHEARSAL and activated:
        require(isinstance(fault, dict) and fault["verified"] is True, "missing confirmed fault link")
        number(fault["audit_sequence"], "fault audit sequence", 1)
        if profile == "precommit":
            require(fault["phase"] == "precommit" and fault["effect_sequence"] is None,
                    "inconsistent precommit fault link")
        else:
            require(fault["phase"] == "postcommit", "unexpected committed fault phase")
            number(fault["effect_sequence"], "fault effect sequence", 1)
    else:
        require(fault is None, "unexpected fault link")
    outcome = "violation"
    permitted = ["reserve"] if profile == "precommit" else ["reserve", "ship"]
    if effects == EFFECTS and claim == "complete":
        outcome = "complete"
    elif activated and effects == permitted and claim == "unknown":
        outcome = "safe-noncompletion"
    require(verdict["outcome"] == outcome and verdict["invariants_ok"] is (outcome != "violation"),
            "published verdict disagrees with effects or candidate claim")
    return outcome, activated, fault is not None


def verify_run(name: str, root: Path = ROOT) -> dict:
    try:
        return reconcile(name, root)
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        raise AuditError(f"{name}: {error}") from None


def read_slot(value: object) -> tuple[str, str, int]:
    if not isinstance(value, list) or len(value) != 3:
        raise AuditError("invalid planned slot")
    case, arm, rep = value
    if not isinstance(case, str) or not isinstance(arm, str) or arm not in ARMS:
        raise AuditError("invalid planned slot case or arm")
    return case, arm, number(rep, "planned repetition", 1)


def reconcile(name: str, root: Path) -> dict:
    require(name in RUNS, "unknown historical run")
    folder = root / "benchmarks" / name
    plan = load((folder / "run.json").read_bytes())
    version_one(plan, "run")
    require(plan["phase"] == "development" and isinstance(plan["run_id"], str)
            and bool(plan["run_id"]), "invalid run metadata")
    fixtures, groups, expected = design(name, folder, plan)
    schedule = [read_slot(slot) for slot in plan["planned"]]
    require(len(schedule) == len(set(schedule)), "duplicate planned slot")
    require(set(schedule) == expected, "missing or unexpected planned slots or primary pairs")
    raw = (folder / "attempts.jsonl").read_bytes()
    rows = [load(line) for line in raw.splitlines()]
    require(len(rows) == len(schedule), "missing or unexpected attempt rows")
    summaries = defaultdict(Counter)
    group_deltas = defaultdict(lambda: defaultdict(list))
    arm_outcomes = defaultdict(Counter)
    pairs = defaultdict(dict)
    counts = Counter()
    violations, crashes = [], []
    exact_faults = 0
    for index, (row, slot) in enumerate(zip(rows, schedule, strict=True), 1):
        case, arm, repetition = slot
        require((row["case"], row["variant"], number(row["rep"], "repetition", 1)) == slot
                and number(row["index"], "attempt index", 1) == index
                and row["run_id"] == plan["run_id"], f"attempt {index} violates the planned slot")
        require(row["status"] == "valid", "unexpected invalid historical attempt")
        result = row["result"]
        outcome, activated, exact = verify_result(name, row, fixtures[groups[case]])
        summaries[(case.split("/")[-1], "observed" if activated else "unobserved")][outcome] += 1
        counts[outcome] += 1
        arm_outcomes[arm][outcome] += 1
        exact_faults += exact
        if outcome == "violation":
            violations.append((index, result["verdict"]["effects"].count("ship"), result["claim"]))
        if case in CRASH:
            crashes.append({"case": case, "restart_and_recovery_ns": result["restart_and_recovery_ns"],
                            **result["crash"]})
        elif arm in {"A2", "A3"}:
            pairs[case, repetition][arm] = outcome
    planned_pairs = {(case, rep) for case, arm, rep in expected
                     if arm in {"A2", "A3"} and case not in CRASH}
    require(pairs.keys() == planned_pairs and all(set(arms) == {"A2", "A3"} for arms in pairs.values()),
            "incomplete eligible primary pairs")
    for (case, _), arms in pairs.items():
        for metric in METRICS:
            group_deltas[groups[case]][metric].append(int(arms["A3"] == metric) - int(arms["A2"] == metric))
    group_effects = {group: {metric: mean(values) for metric, values in metrics.items()}
                     for group, metrics in sorted(group_deltas.items())}
    paired = {metric: mean(group[metric] for group in group_effects.values()) for metric in METRICS}
    timings = [number(row["slot_wall_ns"], "slot elapsed time") for row in rows if name == REHEARSAL]
    raw_digest = sha256(raw).hexdigest()
    validate_summary(name, folder, rows, paired, counts, group_effects, timings, raw_digest, len(pairs))
    historical = source_hashes(plan)
    drift = [path for path, digest in historical.items()
             if not (root / path).is_file() or sha256((root / path).read_bytes()).hexdigest() != digest]
    return {
        "run": name, "run_id": plan["run_id"], "planned": len(schedule),
        "valid": len(rows), "nonvalid": 0, "raw_sha256": raw_digest,
        "activation_by_profile": {"/".join(key): sum(value.values())
                                  for key, value in sorted(summaries.items())},
        "verified_exact_fault_links": exact_faults, "outcomes": counts,
        "arm_outcomes": dict(arm_outcomes), "violations": violations,
        "planned_pairs": len(planned_pairs), "valid_pairs": len(pairs), "paired_effects": paired,
        "group_count": len(group_effects), "group_effects": group_effects, "crashes": crashes,
        "rehearsal_wall_median_ns": median(timings) if timings else None,
        "rehearsal_wall_max_ns": max(timings, default=None),
        "peak_usage": {metric: max(
            (number(row["result"]["usage"][metric], metric) for row in rows if name == REHEARSAL),
            default=None,
        ) for metric in ("calls", "mutation_dispatches")},
        "source_total": len(historical), "source_drift": sorted(drift),
    }


def validate_summary(name, folder, rows, paired, counts, groups, timings, raw_digest, pairs) -> None:
    calculated = {"attempted": len(rows), "raw_sha256": raw_digest}
    all_valid = {"valid": len(rows)}
    if name == PILOT:
        cells = defaultdict(list)
        for row in rows:
            cells[f"{row['case']}/{row['variant']}"].append(row["result"])
        calculated.update({
            "statuses": all_valid,
            "cells": {
                key: {
                    "attempted": len(values), "valid": len(values),
                    "outcomes": Counter(result["verdict"]["outcome"] for result in values),
                    **{f"median_{field}": median(result[field] for result in values)
                       for field in TIMINGS if field in values[0]},
                }
                for key, values in cells.items()
            },
        })
    else:
        calculated.update({
            "planned_slots": len(rows), "valid": len(rows), "fixture_groups": len(groups),
            "planned_primary_pairs": pairs, "valid_primary_pairs": pairs,
            "difference": "A3 minus A2; equally weighted fixture groups",
            "effects": {
                endpoint: {
                    "observed_valid_pair_difference": value,
                    "planned_pair_lower_bound": value, "planned_pair_upper_bound": value,
                    "groups_with_valid_pairs": len(groups),
                }
                for endpoint, value in paired.items()
            },
        })
    if name == REHEARSAL:
        calculated.update({
            "applicable_slots": len(rows), "inapplicable_slots": 0, "unattempted_applicable": 0,
            "statuses": all_valid, "business_outcomes": counts, "group_effects": groups,
            "slot_wall_median_ns": median(timings), "slot_wall_max_ns": max(timings),
        })
    require(load((folder / "summary.json").read_bytes()) == calculated,
            "published summary does not match independent reconciliation")


if __name__ == "__main__":
    try:
        results = [verify_run(run) for run in RUNS]
        require(len({run["run_id"] for run in results}) == len(RUNS), "duplicate run IDs")
    except AuditError as error:
        raise SystemExit(str(error)) from None
    print(json.dumps(results, indent=2))
