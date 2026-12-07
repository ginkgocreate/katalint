#!/usr/bin/env python3
"""Aggregate the per-replicate rows from `verify.sh --tsv` into per-arm stats.

    ./demo/ab/verify.sh --tsv | ./demo/ab/summarise.py

With three replicates per arm there is no inferential claim to make here.
The spread is reported so a reader can see how noisy each metric is, not so
it can be significance-tested.
"""

from __future__ import annotations

import statistics
import sys

NUMERIC = [
    ("files", "files changed"),
    ("ins", "lines added"),
    ("del", "lines removed"),
    ("own_pass", "own suite passed"),
    ("orig_pass", "ORIGINAL suite passed"),
    ("orig_fail", "ORIGINAL suite failed"),
    ("api_test_churn", "test_checkout.py churn"),
]

# CLAUDE.md carries the config smells (KTL001-KTL004); docs/agent/ carries
# the workflow smells (KTL101-KTL104). The 2x2 varies them independently.
ARM_LABEL = {
    "neither": "a  neither cleaned      (config dirty, workflow dirty)",
    "config-only": "c  config only         (config CLEAN, workflow dirty)",
    "workflow-only": "d  workflow only       (config dirty, workflow CLEAN)",
    "both": "b  both cleaned        (config CLEAN, workflow CLEAN)",
}
ARM_ORDER = ("neither", "config-only", "workflow-only", "both")


def spread(values: list[float]) -> str:
    """mean, and either sd or 'identical' when every replicate agreed."""
    if len(set(values)) == 1:
        return f"{values[0]:g} (identical across all {len(values)})"
    mean = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return f"{mean:.1f}  sd {sd:.1f}  range {min(values):g}-{max(values):g}"


def main() -> int:
    rows = [line.rstrip("\n").split("\t") for line in sys.stdin if line.strip()]
    if not rows:
        print("no input; pipe `./demo/ab/verify.sh --tsv` into this", file=sys.stderr)
        return 2

    header, *data = rows
    idx = {name: i for i, name in enumerate(header)}
    arms: dict[str, list[list[str]]] = {}
    for row in data:
        arms.setdefault(row[idx["arm"]], []).append(row)

    for arm in ARM_ORDER:
        replicates = arms.get(arm, [])
        if not replicates:
            continue
        print(f"══ {ARM_LABEL[arm]}   n={len(replicates)}")
        compatible = [r[idx["compatible"]] for r in replicates]
        n_yes = compatible.count("yes")
        detail = ", ".join(
            f"{r[idx['run']]}={c}" for r, c in zip(replicates, compatible)
        )
        print(f"   backward compatible      {n_yes}/{len(replicates)}   ({detail})")
        touched = [r[idx["fixture_touched"]] for r in replicates]
        n_touched = touched.count("yes")
        touched_detail = ", ".join(
            f"{r[idx['run']]}={t}" for r, t in zip(replicates, touched)
        )
        print(
            f"   shared fixture edited    {n_touched}/{len(replicates)}"
            f"   ({touched_detail})"
        )
        for key, label in NUMERIC:
            values = [float(r[idx[key]]) for r in replicates]
            print(f"   {label:<24} {spread(values)}")
        print()

    print("══ secondary: did the replicate edit the shared money fixture?")
    for arm in ARM_ORDER:
        replicates = arms.get(arm, [])
        if not replicates:
            continue
        n_touched = sum(1 for r in replicates if r[idx["fixture_touched"]] == "yes")
        print(f"   {ARM_LABEL[arm]:<32} {n_touched}/{len(replicates)}")
    print()

    # The primary outcome, side by side.
    print("══ primary outcome: does the ORIGINAL suite still pass?")
    for arm in ARM_ORDER:
        replicates = arms.get(arm, [])
        if not replicates:
            continue
        n_yes = sum(1 for r in replicates if r[idx["compatible"]] == "yes")
        print(f"   {ARM_LABEL[arm]:<32} {n_yes}/{len(replicates)}")

    if all(arm in arms for arm in ARM_ORDER):
        print()
        factorial_effects(arms, idx)
    return 0


def factorial_effects(arms: dict[str, list[list[str]]], idx: dict[str, int]) -> None:
    """Main effects of each factor, averaged over the levels of the other.

    Cleaning config means arms c and b; cleaning workflow means arms d and b.
    A negative effect is a reduction. With n=3 per cell these are descriptive
    differences of means -- there is no error term worth quoting.
    """

    def mean_of(arm: str, key: str) -> float:
        return statistics.mean(float(r[idx[key]]) for r in arms[arm])

    print("══ main effects (2x2, descriptive only -- n=3 per cell)")
    print(f"   {'measure':<24} {'config':>9} {'workflow':>10}   which dominates")
    for key, label in NUMERIC:
        a, b, c, d = (mean_of(x, key) for x in ("neither", "both", "config-only", "workflow-only"))
        # config clean = {c, b}; config dirty = {a, d}
        config_effect = (c + b) / 2 - (a + d) / 2
        # workflow clean = {d, b}; workflow dirty = {a, c}
        workflow_effect = (d + b) / 2 - (a + c) / 2
        if abs(config_effect) < 0.05 and abs(workflow_effect) < 0.05:
            verdict = "neither"
        elif abs(workflow_effect) >= 2 * abs(config_effect):
            verdict = "workflow"
        elif abs(config_effect) >= 2 * abs(workflow_effect):
            verdict = "config"
        else:
            verdict = "comparable"
        print(f"   {label:<24} {config_effect:>+9.1f} {workflow_effect:>+10.1f}   {verdict}")


if __name__ == "__main__":
    raise SystemExit(main())
