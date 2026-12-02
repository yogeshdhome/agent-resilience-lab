"""Analyze paired transaction-recovery attempts without executing a holdout."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
from statistics import mean
from typing import Literal

type Outcome = Literal["complete", "safe-noncompletion", "violation"]
type Slot = tuple[str, int]


def group_interval(values: list[float], seed: int) -> list[float]:
    rng = Random(seed)
    samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(10_000))
    return [samples[249], samples[9749]]


def analyze(raw: Path, metadata: Path) -> dict[str, object]:
    plan = json.loads(metadata.read_text(encoding="utf-8"))
    scheduled: dict[tuple[str, str, int], int] = {}
    for index, (case, arm, repetition) in enumerate(plan["planned"], 1):
        if arm not in {"A0", "A1", "A2", "A3"}:
            raise ValueError("unknown variant")
        key = (case, arm, repetition)
        if key in scheduled:
            raise ValueError("duplicate planned slot")
        scheduled[key] = index

    outcomes: dict[tuple[str, str, int], Outcome | None] = {}
    statuses: Counter[str] = Counter()
    inapplicable = set(plan.get("inapplicable_indices", []))
    if not inapplicable <= set(scheduled.values()):
        raise ValueError("invalid inapplicable slot index")
    if plan.get("phase") == "holdout" and not plan.get("freeze_sha256"):
        raise ValueError("holdout analysis requires a freeze digest")
    for line in raw.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = (row["case"], row["variant"], row["rep"])
        if (
            key not in scheduled or key in outcomes or row["index"] != scheduled[key]
            or row["run_id"] != plan["run_id"]
            or row["index"] in inapplicable
            or row.get("freeze_sha256") != plan.get("freeze_sha256")
        ):
            raise ValueError("attempt does not match its planned slot")
        value = None
        if row["status"] == "valid":
            value = row["result"]["verdict"]["outcome"]
            if value not in {"complete", "safe-noncompletion", "violation"}:
                raise ValueError("unexpected verdict")
        elif row["status"] not in {"activation_mismatch", "harness_error", "wall_timeout"}:
            raise ValueError("unexpected attempt status")
        statuses[row["status"]] += 1
        outcomes[key] = value

    # Development process diagnostics are A3-only and excluded from the paired analysis.
    diagnostic = {"worker-crash", "opaque-worker-crash"}
    pairs: dict[Slot, dict[str, Outcome | None]] = {}
    for (case, arm, repetition), index in scheduled.items():
        if case not in diagnostic and arm in {"A2", "A3"}:
            if index in inapplicable:
                raise ValueError("primary pair cannot be marked inapplicable")
            pairs.setdefault((case, repetition), {})[arm] = outcomes.get((case, arm, repetition))
    if not pairs or any(set(pair) != {"A2", "A3"} for pair in pairs.values()):
        raise ValueError("paired study requires planned A2 and A3 slots")

    groups = plan.get("case_groups")
    if plan.get("phase") == "holdout" and (
        not isinstance(groups, dict) or set(groups) != {case for case, _ in pairs}
    ):
        raise ValueError("holdout requires an exact frozen case-to-group map")
    by_group: dict[str, list[dict[str, Outcome | None]]] = {}
    for (case, _), pair in pairs.items():
        group = groups[case] if groups is not None else "development-order"
        if not isinstance(group, str) or not group:
            raise ValueError("invalid fixture group")
        by_group.setdefault(group, []).append(pair)

    effects = {}
    group_effects: dict[str, dict[str, float | None]] = {group: {} for group in by_group}
    for endpoint in ("complete", "violation"):
        observed_groups: list[float] = []
        lower: list[float] = []
        upper: list[float] = []
        for group, group_pairs in sorted(by_group.items()):
            observed = []
            low = []
            high = []
            for pair in group_pairs:
                a2, a3 = pair["A2"], pair["A3"]
                delta = int(a3 == endpoint) - int(a2 == endpoint)
                if a2 is not None and a3 is not None:
                    observed.append(delta)
                low.append(delta - int(a2 is None))
                high.append(delta + int(a3 is None))
            if observed:
                observed_groups.append(mean(observed))
            group_effects[group][endpoint] = mean(observed) if observed else None
            lower.append(mean(low))
            upper.append(mean(high))
        effects[endpoint] = {
            "observed_valid_pair_difference": mean(observed_groups) if observed_groups else None,
            "planned_pair_lower_bound": mean(lower),
            "planned_pair_upper_bound": mean(upper),
            "groups_with_valid_pairs": len(observed_groups),
        }
        if plan.get("phase") == "holdout" and len(observed_groups) == len(by_group) == 12:
            effects[endpoint]["paired_group_bootstrap_95"] = group_interval(
                observed_groups, plan["bootstrap_seed"],
            )
    return {
        "planned_slots": len(scheduled),
        "applicable_slots": len(scheduled) - len(inapplicable),
        "inapplicable_slots": len(inapplicable),
        "unattempted_applicable": len(scheduled) - len(inapplicable) - len(outcomes),
        "attempted": len(outcomes),
        "valid": sum(value is not None for value in outcomes.values()),
        "statuses": dict(statuses),
        "planned_primary_pairs": len(pairs),
        "valid_primary_pairs": sum(None not in pair.values() for pair in pairs.values()),
        "fixture_groups": len(by_group),
        "difference": "A3 minus A2; equally weighted fixture groups",
        "effects": effects,
        "group_effects": group_effects,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.run_directory / "attempts.jsonl",
                             args.run_directory / "run.json"), indent=2))


if __name__ == "__main__":
    main()
