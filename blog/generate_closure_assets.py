"""Render mobile publication assets from the frozen run and article diagrams."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from textwrap import fill

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

BLOG = Path(__file__).resolve().parent
OUT = BLOG / "figures"
RUN = BLOG.parent / "benchmarks" / "extension-final-001"
INK, SOFT, BG = "#17243A", "#465873", "#F7F8FA"


def canvas(title, subtitle, *, height=7):
    fig = plt.figure(figsize=(6.4, height), facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.set_axis_off()
    ax.text(.07, .955, title, fontsize=17, weight="bold", color=INK, va="top")
    ax.text(.07, .89, subtitle, fontsize=9.5, color=SOFT, va="top")
    return fig, ax


def box(ax, x, y, width, height, *, color="#FFFFFF", edge="#D6DFEA"):
    ax.add_patch(FancyBboxPatch((x, y), width, height,
                                boxstyle="round,pad=.009,rounding_size=.015",
                                facecolor=color, edgecolor=edge, linewidth=1, zorder=2))


def save(fig, name):
    fig.savefig(OUT / name, dpi=175, facecolor=fig.get_facecolor())
    plt.close(fig)


def responsibilities():
    fig, ax = canvas("Three responsibilities in recovery", "An uncertain business write crosses two stores", height=5.4)
    rows = [
        ("01", "Execution recovery", "Where can the workflow resume?", "Evidence: candidate journal and attempt count"),
        ("02", "Transaction recovery", "What did the service apply?", "Evidence: scoped receipt or a qualified replay contract"),
        ("03", "Evidence verification", "Do business effects support the claim?", "Evidence: independent read of effects and authorization"),
    ]
    for index, (num, title, question, evidence) in enumerate(rows):
        y = .63 - index * .21
        box(ax, .07, y, .86, .16)
        ax.text(.1, y + .105, num, color="#176B62", fontsize=11, weight="bold")
        ax.text(.18, y + .105, title, color=INK, fontsize=13, weight="bold")
        ax.text(.18, y + .063, question, color=INK, fontsize=10)
        ax.text(.18, y + .025, evidence, color=SOFT, fontsize=8.5)
    save(fig, "recovery-responsibilities.png")


def architecture(block):
    fig, ax = canvas("Transaction recovery architecture", "Rendered from the canonical Mermaid flow", height=7.2)
    nodes = dict(re.findall(r'(\b[A-Z])\["([^"]+)"\]', block))
    edges = re.findall(r"\b([A-Z])(?:\[.*?\])?\s*-->(?:\|([^|]+)\|)?\s*([A-Z])\b", block)
    positions = {"P": (.28, .775), "R": (.72, .775), "G": (.50, .645),
                 "J": (.28, .525), "T": (.72, .525), "S": (.72, .415),
                 "D": (.72, .305), "V": (.50, .185), "L": (.50, .065)}
    if set(nodes) != set(positions) or len(edges) != 9:
        raise ValueError("diagram topology changed; review the mobile layout")
    for source, label, target in edges:
        x0, y0 = positions[source]
        x1, y1 = positions[target]
        if label:
            ax.plot([x0 - .19, .065, .065, x1 - .20], [y0, y0, y1, y1],
                    color="#526885", linewidth=1.1)
            x0, y0 = .065, y1
            ax.text(.095, .32, label, color=SOFT, fontsize=8, rotation=90)
            start, end = (x0, y0), (x1 - .20, y1)
        else:
            start, end = (x0, y0 - .035), (x1, y1 + .042)
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12,
                                     color="#526885", linewidth=1.1, zorder=1))
    for name, label in nodes.items():
        x, y = positions[name]
        box(ax, x - .19, y - .038, .38, .076,
            color="#EAF5F0" if name in {"G", "V"} else "#FFFFFF")
        ax.text(x, y, fill(label, 26), ha="center", va="center", color=INK, fontsize=9)
    save(fig, "recovery-architecture.png")


def sequence(block):
    fig, ax = canvas("The post-commit crash window", "Service commit precedes worker exit and replacement", height=8.4)
    participants = dict(re.findall(r"participant (\w+) as ([^\r\n]+)", block))
    steps = re.findall(r"^\s*(\w+)-+>>(?:(\w+)):\s*([^\r\n]+)", block, re.MULTILINE)
    if len(steps) != 10:
        raise ValueError("sequence changed; review the mobile layout")
    for index, (sender, receiver, action) in enumerate(steps):
        y = .79 - index * .074
        ax.text(.08, y, f"{index + 1:02}", color="#176B62", fontsize=10, weight="bold")
        ax.text(.17, y + .015, action, color=INK, fontsize=9.5, weight="bold")
        route = participants[sender]
        if sender != receiver:
            route += " → " + participants[receiver]
        ax.text(.17, y - .013, route, color=SOFT, fontsize=8.4)
        ax.hlines(y - .031, .075, .925, color="#D6DFEA", linewidth=.75)
    save(fig, "recovery-crash-sequence.png")


def crash_windows():
    raw = (RUN / "attempts.jsonl").read_bytes()
    summary = json.loads((RUN / "summary.json").read_bytes())
    plan = json.loads((RUN / "run.json").read_bytes())
    frozen_schedule = BLOG.parent / "provenance" / "extension-v2" / "schedule.jsonl"
    schedule = [json.loads(line) for line in frozen_schedule.read_bytes().splitlines()]
    rows = [json.loads(line) for line in raw.splitlines()]
    if sha256(raw).hexdigest() != summary["raw_sha256"] or len(rows) != 256:
        raise ValueError("archived result hash or row count mismatch")
    if plan["planned"] != schedule or len(schedule) != len(rows):
        raise ValueError("archived plan differs from the freeze")
    data = Counter()
    for index, row in enumerate(rows, 1):
        if row["index"] != index or row["slot"] != schedule[index - 1] or row["status"] != "valid":
            raise ValueError("slot differs from the freeze")
        slot = row["slot"]
        if slot["stratum"] == "process" and slot["idempotency"] == "none":
            data[slot["profile"], slot["variant"], row["result"]["process_outcome"]] += 1
    windows = [("before_dispatch", "Before dispatch"),
               ("after_commit_before_response", "After commit, before response")]
    labels = {"complete": ("complete", "#D9EFE5"), "safe-noncompletion": ("safe stops", "#F8E8BE"),
              "violation": ("critical violations", "#F5D7DE")}
    fig, ax = canvas("Same completion. Different failures.", "Actual worker termination · no downstream deduplication", height=5.4)
    for x, arm in ((.33, "A2 · Checkpoint retry"), (.74, "A3 · Reconciliation")):
        ax.text(x, .79, arm, ha="center", color=INK, weight="bold", fontsize=10)
    for index, (window, title) in enumerate(windows):
        y = .54 - index * .25
        ax.text(.075, y + .154, title, fontsize=11, color=INK, weight="bold")
        for x, arm in ((.33, "A2"), (.74, "A3")):
            items = [(outcome, n) for (profile, variant, outcome), n in data.items()
                     if profile == window and variant == arm]
            if len(items) != 1 or items[0][1] != 4:
                raise ValueError("unexpected scoped cell shape")
            outcome, n = items[0]
            label, color = labels[outcome]
            box(ax, x - .18, y, .36, .121, color=color)
            ax.text(x, y + .061, f"{n} {label}", ha="center", va="center",
                    weight="bold", fontsize=10, color=INK, zorder=3)
    completed = {arm: sum(data[window, arm, "complete"] for window, _ in windows)
                 for arm in ("A2", "A3")}
    ax.text(.075, .19, f"A2: {completed['A2']}/8 complete   ·   A3: {completed['A3']}/8 complete",
            fontsize=12, weight="bold", color=INK)
    ax.text(.075, .12, "Four valid attempts per cell · two fixture groups with two repeats",
            fontsize=8.5, color=SOFT)
    save(fig, "recovery-v2-crash-windows.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    blocks = re.findall(r"```mermaid\s*\n(.*?)```",
                        (BLOG / "canonical-publication.md").read_text(encoding="utf-8"), re.DOTALL)
    architecture(blocks[0])
    sequence(blocks[1])
    responsibilities()
    crash_windows()
