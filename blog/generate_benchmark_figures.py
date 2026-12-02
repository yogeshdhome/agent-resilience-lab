"""Generate publication figures from the exact approved v2 ledger."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "benchmarks" / "extension-final-001"
OUT = Path(__file__).with_name("figures")
ARMS = ("A0", "A1", "A2", "A3")
STYLE = {
    "complete": ("Strict completion", "#176B62"),
    "safe-noncompletion": ("Safe stop", "#F3C66F"),
    "failed-restart": ("Failed restart", "#526581"),
    "violation": ("Critical violation", "#A83C53"),
}


def counts() -> dict:
    raw = (RUN / "attempts.jsonl").read_bytes()
    meta = json.loads((RUN / "run.json").read_bytes())
    summary = json.loads((RUN / "summary.json").read_bytes())
    freeze = ROOT / "provenance" / "extension-v2"
    if sha256(raw).hexdigest() != summary["raw_sha256"]:
        raise ValueError("raw ledger hash mismatch")
    schedule = [json.loads(line) for line in (freeze / "schedule.jsonl").read_bytes().splitlines()]
    rows = [json.loads(line) for line in raw.splitlines()]
    if meta["planned"] != schedule or len(schedule) != len(rows) or len(rows) != 256:
        raise ValueError("run does not match the frozen schedule")
    result = defaultdict(Counter)
    for index, row in enumerate(rows, 1):
        if (row["index"] != index or row["slot"] != schedule[index - 1]
                or row["status"] != "valid" or row["freeze_sha256"] != meta["freeze_sha256"]
                or row["run_id"] != meta["run_id"]):
            raise ValueError("invalid planned attempt")
        slot = row["slot"]
        outcome = (row["result"]["verdict"]["outcome"] if slot["stratum"] == "application"
                   else row["result"]["process_outcome"])
        if outcome not in STYLE:
            raise ValueError("unexpected outcome")
        result[slot["stratum"], slot["idempotency"], slot["variant"]][outcome] += 1
    return result


def plot(data: dict, stratum: str, title: str, subtitle: str, total: int, ticks: list[int]) -> None:
    categories = [key for key in STYLE if stratum == "process" or key != "failed-restart"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    fig.patch.set_facecolor("#FCFCFA")
    fig.subplots_adjust(left=.10, right=.96, top=.70, bottom=.25, wspace=.28)
    fig.text(.10, .91, title, fontsize=21, weight="bold", color="#17243A")
    fig.text(.10, .84, subtitle, fontsize=11, color="#43516A")
    for ax, contract, label in zip(axes, ("none", "durable"),
                                   ("No downstream deduplication", "Durable idempotency")):
        ax.set_facecolor("#FCFCFA")
        ax.set_title(label, loc="left", fontsize=12, weight="bold", pad=12)
        for index, arm in enumerate(ARMS):
            observed = data[stratum, contract, arm]
            if sum(observed.values()) != total:
                raise ValueError("unexpected arm denominator")
            offset = 0
            for outcome in categories:
                value = observed[outcome]
                if not value:
                    continue
                ax.barh(index, value, left=offset, height=.58, color=STYLE[outcome][1], zorder=2)
                ax.text(offset + value / 2, index, str(value), ha="center", va="center",
                        weight="bold", color="#17243A" if outcome == "safe-noncompletion"
                        else "#FFFFFF", fontsize=11, zorder=3)
                offset += value
        ax.set_yticks(range(len(ARMS)), ARMS)
        ax.set_xlim(0, total)
        ax.set_xticks(ticks)
        ax.tick_params(length=0, pad=8, colors="#43516A")
        ax.grid(axis="x", color="#DCE3EC", linewidth=.8, zorder=1)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].invert_yaxis()
    fig.legend(handles=[Patch(facecolor=STYLE[key][1], label=STYLE[key][0]) for key in categories],
               frameon=False, loc="lower left", bbox_to_anchor=(.085, .11), ncol=len(categories))
    fig.text(.10, .065, f"Counts per arm and service contract · n = {total} per bar",
             fontsize=9, color="#43516A")
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"recovery-v2-{stratum}.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    observed = counts()
    plot(observed, "application", "Application-level recovery outcomes",
         "192 synthetic attempts across three fixture groups", 24, [0, 6, 12, 18, 24])
    plot(observed, "process", "Outcomes after actual worker termination",
         "64 synthetic attempts across two fixture groups and two crash windows", 8,
         [0, 2, 4, 6, 8])
