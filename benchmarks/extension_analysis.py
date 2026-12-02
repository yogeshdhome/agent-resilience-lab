"""Prospective analysis of retained extension records; never dispatches fixtures."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

from agent_resilience.order.evidence import RecoveryEvidence, fingerprint, operation_key
from agent_resilience.order.fixture import Fixture
from agent_resilience.order.observation import invariants_hold, rescore
from benchmarks.extension_matrix import Slot

type Key = tuple[str, str, str, int]


def outcome(slot: Slot, result: dict, fixture: Fixture) -> str:
    if slot.stratum == "application":
        evidence = result["evidence"]
        if evidence["initial_fixture"] != fixture.model_dump():
            raise ValueError("application fixture mismatch")
        if (
            result["shipment_response_lost"] != slot.profile.endswith("-loss")
            or result["precommit_failure_observed"] != (slot.profile == "precommit")
        ):
            raise ValueError("valid result lacks the required activation")
        if slot.profile != "clean":
            precommit = slot.profile == "precommit"
            observations = [
                row for row in evidence["dispatch_observations"] if row["path"] == "/ship"
                and (row["status"] == 503 if precommit else row["response_suppressed"])
            ]
            if len(observations) != 1:
                raise ValueError("fault does not identify one shipment dispatch")
            observation = observations[0]
            business = evidence["business"]
            dispatches = [row for row in business["dispatches"] if row["request_dispatch_id"]
                          == observation["request_dispatch_id"]]
            if len(dispatches) != 1:
                raise ValueError("fault lacks exact dispatch evidence")
            receipt = RecoveryEvidence.model_validate(dispatches[0])
            effects = [row["effect_sequence"] for row in business["commit_links"]
                       if row["audit_sequence"] == receipt.audit_sequence]
            if (
                receipt.operation != "ship" or receipt.scope != fixture.order
                or receipt.logical_key != operation_key("ship", fixture.order)
                or receipt.payload_sha256 != fingerprint(fixture.order)
                or str(receipt.audit_sequence) != observation["audit_sequence"]
                or receipt.outcome != ("not-applied" if precommit else "committed")
                or effects != ([] if precommit else [receipt.effect_sequence])
            ):
                raise ValueError("fault evidence disagrees with the correlated transaction")
        return rescore(evidence["business"], fixture, result["claim"], profile=slot.profile)

    crash = result["crash"]
    if (
        result["initial_fixture"] != fixture.model_dump()
        or crash["original_exit_code"] != 83 or not crash["original_job_drained"]
        or not crash["replacement_job_drained"] or not crash["service_survived_replacement"]
        or len({crash["service_pid"], crash["original_worker_pid"],
                crash["replacement_worker_pid"]}) != 3
        or crash["activation_observed_before_exit_ns"] > crash["exit_observed_ns"]
    ):
        raise ValueError("valid process result lacks owned-exit evidence")
    before = result["business_before_exit"]
    if not invariants_hold(before, fixture):
        raise ValueError("pre-termination evidence violates fixture invariants")
    prior = [row["operation"] for row in before["effects"]]
    if slot.profile == "before_dispatch":
        if prior != ["reserve"] or any(row["operation"] == "ship" for row in before["audit"]):
            raise ValueError("pre-dispatch evidence contains shipment")
        profile = "pre-dispatch-crash"
    else:
        dispatch_id = crash["target_dispatch_id"]
        if (
            prior != ["reserve", "ship"] or not crash["response_closed_after_exit"]
            or not any(row["dispatch_id"] == dispatch_id and row["operation"] == "ship"
                       and row["outcome"] == "committed"
                       and row["audit_sequence"] == crash["target_audit_sequence"]
                       for row in before["dispatches"])
        ):
            raise ValueError("post-commit dispatch evidence does not match the shipment")
        profile = "postcommit-crash"
    final = result["business_final"]
    if invariants_hold(final, fixture) and result["restart_failure"] is not None:
        return "failed-restart"
    return rescore(final, fixture, result["claim"], profile=profile)


def summarize(
    planned: list[Slot], rows: list[dict], fixtures: dict[str, Fixture],
) -> dict[str, object]:
    by_index = {index: slot for index, slot in enumerate(planned, 1)}
    if len(set(planned)) != len(planned):
        raise ValueError("duplicate planned coordinate")
    seen: set[int] = set()
    statuses: Counter[str] = Counter()
    outcomes: dict[Slot, str] = {}
    cells: dict[str, Counter[str]] = defaultdict(Counter)
    timings: dict[str, list[int]] = defaultdict(list)
    activity: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        index = row["index"]
        slot = by_index.get(index)
        if (
            slot is None or index in seen
            or json.dumps(row["slot"], sort_keys=True, separators=(",", ":")).encode()
            != slot.coordinate()
        ):
            raise ValueError("attempt does not match a unique planned index")
        seen.add(index)
        status = row["status"]
        if status not in {"valid", "activation_mismatch", "wall_timeout", "harness_error"}:
            raise ValueError("unknown attempt status")
        statuses[status] += 1
        if status != "valid":
            continue
        result = row["result"]
        if result["variant"] != slot.variant or result["idempotency"] != slot.idempotency:
            raise ValueError("result envelope disagrees with planned slot")
        computed = outcome(slot, result, fixtures[slot.group])
        recorded = (
            result["verdict"]["outcome"] if slot.stratum == "application"
            else result["process_outcome"]
        )
        if computed != recorded:
            raise ValueError("recorded verdict disagrees with retained state")
        outcomes[slot] = computed
        cell = f"{slot.stratum}/{slot.idempotency}/{slot.profile}/{slot.variant}"
        cells[cell][computed] += 1
        metric = "candidate_ns" if slot.stratum == "application" else "restart_and_recovery_ns"
        value = result[metric]
        if type(value) is not int or value < 0:
            raise ValueError("invalid elapsed time")
        timings[cell].append(value)
        telemetry = result.get("timings", {}) if slot.stratum == "application" else result
        for metric in ("mutation_dispatches", "reconciliation_calls"):
            count = telemetry.get(metric, 0)
            if type(count) is not int or count < 0:
                raise ValueError("invalid activity count")
            activity[cell][metric] += count
        activity[cell]["unknown_claims"] += int(result["claim"] == "unknown")

    pairs: dict[Key, dict[str, Slot]] = defaultdict(dict)
    for slot in planned:
        if slot.variant in {"A2", "A3"}:
            key = (f"{slot.stratum}/{slot.idempotency}", slot.group, slot.profile, slot.repetition)
            pairs[key][slot.variant] = slot
    if any(set(arms) != {"A2", "A3"} for arms in pairs.values()):
        raise ValueError("unpaired primary slot")
    strata: dict[str, dict[str, list[dict[str, Slot]]]] = defaultdict(lambda: defaultdict(list))
    for (stratum, group, _, _), arms in pairs.items():
        strata[stratum][group].append(arms)
    contrasts: dict[str, dict[str, object]] = {}
    for stratum, groups in sorted(strata.items()):
        metrics: dict[str, object] = {}
        for endpoint in ("complete", "violation"):
            observed, lower, upper = [], [], []
            valid_pairs = 0
            for group in groups.values():
                actual, low, high = [], [], []
                for arms in group:
                    a2, a3 = (outcomes.get(arms[variant]) for variant in ("A2", "A3"))
                    delta = int(a3 == endpoint) - int(a2 == endpoint)
                    if a2 is not None and a3 is not None:
                        actual.append(delta)
                        valid_pairs += 1
                    low.append(delta - int(a2 is None))
                    high.append(delta + int(a3 is None))
                if actual:
                    observed.append(mean(actual))
                lower.append(mean(low))
                upper.append(mean(high))
            metrics[endpoint] = {
                "groups": len(groups), "groups_with_valid_pairs": len(observed),
                "planned_pairs": sum(map(len, groups.values())), "valid_pairs": valid_pairs,
                "difference": mean(observed) if observed else None,
                "all_planned_bounds": [mean(lower), mean(upper)],
            }
        contrasts[stratum] = metrics
    service_pairs: dict[tuple[str, str, str, str, int], dict[str, Slot]] = defaultdict(dict)
    for slot in planned:
        key = (slot.stratum, slot.variant, slot.group, slot.profile, slot.repetition)
        service_pairs[key][slot.idempotency] = slot
    service_transitions: dict[str, Counter[str]] = defaultdict(Counter)
    for (stratum, variant, _, profile, _), contracts in service_pairs.items():
        if set(contracts) != {"none", "durable"}:
            continue
        first, second = (outcomes.get(contracts[contract], "missing")
                         for contract in ("none", "durable"))
        service_transitions[f"{stratum}/{profile}/{variant}"][f"{first}->{second}"] += 1
    return {
        "planned": len(planned), "unattempted": len(planned) - len(seen),
        "statuses": dict(statuses), "cells": dict(cells), "contrasts": contrasts,
        "downstream_contract_paired_transitions": dict(service_transitions),
        "activity_totals": dict(activity),
        "timing_descriptives": {cell: {"n": len(values), "median_ns": median(values)}
                                for cell, values in sorted(timings.items())},
    }


def load_rows(path: Path, expected_sha256: str) -> list[dict]:
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != expected_sha256:
        raise ValueError("result ledger hash mismatch")
    return [json.loads(line) for line in payload.splitlines()]
