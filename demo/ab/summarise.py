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

ARM_LABEL = {
    "before": "before/  (unlinted instructions)",
    "after": "after/   (katalint-clean)",
}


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

    for arm in ("before", "after"):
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
    for arm in ("before", "after"):
        replicates = arms.get(arm, [])
        if not replicates:
            continue
        n_touched = sum(1 for r in replicates if r[idx["fixture_touched"]] == "yes")
        print(f"   {ARM_LABEL[arm]:<32} {n_touched}/{len(replicates)}")
    print()

    # The primary outcome, side by side.
    print("══ primary outcome: does the ORIGINAL suite still pass?")
    for arm in ("before", "after"):
        replicates = arms.get(arm, [])
        if not replicates:
            continue
        n_yes = sum(1 for r in replicates if r[idx["compatible"]] == "yes")
        print(f"   {ARM_LABEL[arm]:<32} {n_yes}/{len(replicates)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
