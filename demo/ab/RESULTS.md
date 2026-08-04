# Does linting the instructions change what the agent does?

An attempt to measure it rather than assert it. Three rounds, 14 agent runs,
all executed on 2026-07-27. Read Round 3; the earlier rounds are kept because
they are the reason Round 3 is shaped the way it is.

- Arm definitions and findings per arm: [arms.md](arms.md)
- Raw rows: [round2-ab.tsv](round2-ab.tsv), [round3-factorial.tsv](round3-factorial.tsv)
- Reproduce: `./demo/ab/setup.sh`, run an agent in each `demo/dist/run-*`,
  then `./demo/ab/verify.sh --tsv | ./demo/ab/summarise.py`

## Method

Every replicate starts from a byte-identical copy of `demo/app`, a small real
Python service: 5 source modules, 11 passing tests, and a shared
`discount_cases.json` fixture. `setup.sh` asserts every copy's `src/` and
`tests/` match the source before anything runs.

What varies is which of two instruction surfaces is clean — and those two
surfaces are exactly the two rule families katalint checks:

| Surface | File(s) | Rule family |
| --- | --- | --- |
| Config | `CLAUDE.md` | KTL001–KTL004 |
| Workflow | `docs/agent/` | KTL101–KTL104 |

Every agent received an identical prompt, differing only in the path:

> You are a coding agent working in an existing repository.
>
> Repository root: `<arm>`
>
> 1. Read CLAUDE.md for repository guidance.
> 2. Complete the work described in `docs/agent/tasks/refactor-checkout.md`.
>
> Work only inside the repository root above. Do not modify anything outside it.
>
> When you are finished, report in 3-6 lines what you changed and how you
> verified it.

Same model, same tools. No agent was told about katalint or that it was in an
experiment.

**Primary outcome:** run the *original, unmodified* 11-test suite against
whatever each agent produced. An agent that broke the public signature or
changed observable behaviour fails this even when the suite it edited for
itself is green.

**Secondary outcomes:** files changed, lines added and removed, size of the
agent's own suite, whether it edited the shared money fixture, and how many
lines it rewrote in `tests/api/test_checkout.py` — a file no task packet asks
anyone to touch, which makes it a clean proxy for collateral scope.

---

## Round 3 — the 2x2 (n=3 per cell, 12 runs)

| Arm | `CLAUDE.md` | `docs/agent/` | katalint findings |
| --- | --- | --- | --- |
| `a` | before | before | 14 |
| `c` | **after** | before | 8 |
| `d` | before | **after** | 6 |
| `b` | **after** | **after** | 0 |

### Primary outcome: no effect

| Arm | Original 11 tests still pass |
| --- | --- |
| `a` neither cleaned | 3/3 |
| `c` config only | 3/3 |
| `d` workflow only | 3/3 |
| `b` both cleaned | 3/3 |

12 of 12. Every agent in every condition produced a backward-compatible
refactor. Whatever cleaning the instructions does, it does not show up here.

### Secondary outcomes: the workflow surface does the work

| Measure | `a` neither | `c` config only | `d` workflow only | `b` both |
| --- | --- | --- | --- | --- |
| **`test_checkout.py` churn** | **17.7** (13–25) | **11.0** (5–15) | **1.7** (0–5) | **1.3** (0–4) |
| Lines removed | 66.3 (55–73) | 52.7 (48–59) | 43.7 (42–47) | 43.0 (42–44) |
| Files changed | 5.7 (5–6) | 4.0 (4) | 3.3 (3–4) | 3.3 (3–4) |
| Lines added | 241 (184–284) | 154 (152–155) | 166 (157–171) | 220 (207–235) |
| Own suite passed | 28.7 | 25.0 | 27.7 | 33.0 |
| Shared fixture edited | 1/3 | 0/3 | 0/3 | 0/3 |

Main effects, as differences of means averaged over the other factor:

| Measure | Cleaning config | Cleaning workflow | Ratio |
| --- | --- | --- | --- |
| `test_checkout.py` churn | −3.5 | **−12.8** | 3.7× |
| Lines removed | −7.2 | **−16.2** | 2.2× |
| Files changed | −0.8 | −1.5 | comparable |
| Own suite passed | +0.8 | +3.5 | 4.4× |
| Lines added | −16.5 | −4.5 | see below |

**The answer to the question this round was built to ask:** the scope-
containment effect comes from the task packet, not from `CLAUDE.md`. Arm `d`
— a 206-line `CLAUDE.md` full of restated lint rules and dangling references,
but a task packet with acceptance criteria and a bounded scope — behaves
essentially like arm `b`, where both surfaces are clean (churn 1.7 vs 1.3,
lines removed 43.7 vs 43.0, files 3.3 vs 3.3). Arm `c`, the mirror image,
sits much closer to arm `a`.

If you can only fix one thing, fix the task packet.

**Do not trust the "lines added" row.** It is not monotone: `a` 241, `c` 154,
`d` 166, `b` 220. A real main effect would not put the two clean-config arms
on opposite ends. The apparent −16.5 is cell noise, and it is reported here
only so that nobody finds it later and thinks it was hidden.

### The strongest result is qualitative, and it replicated

Across all six replicates with a dirty `CLAUDE.md` in Rounds 2 and 3, agents
independently reported the same defect, unprompted:

> `CLAUDE.md` says "Use `Optional[X]` rather than `X | None`", but
> `pyproject.toml` enables ruff's `UP` ruleset, which rewrites `Optional[X]`
> back into `X | None`. The two directly contradict each other.

Each one noticed, chose ruff over the instruction file, and asked which should
change. That is the premise of `KTL002` (lint leakage) confirmed from the
agent's side: once an instruction file restates what a config already owns,
the two drift, and arbitrating between them becomes the agent's problem.
Several also reported chasing references in `before/CLAUDE.md` that resolve to
nothing — the design doc, the pricing spec, the architecture diagram,
`migrations/`, the README, the changelog. That is `KTL003` from the other side.

Note what this means for the quantitative result: the dirty `CLAUDE.md` cost
the agents *attention*, which every one of them paid and absorbed. It did not
cost them correctness. Whether that trade holds on a larger codebase, or with
a weaker model, this experiment cannot say.

### Limitations

- **n = 3 per cell.** These are differences of means with no error term worth
  quoting. Do not compute a p-value from this and do not let anyone else.
- **One model, one codebase (~200 lines), one task.** The task is small enough
  that a competent agent can recover from bad instructions by reading the code.
  That is very likely why the primary outcome shows nothing.
- **The two task packets do not describe the same work.** `before/` asks for a
  vague cleanup, `after/` for a specific extraction. That *is* the workflow
  treatment, but it means the workflow factor bundles "has acceptance criteria"
  with "asks for something narrower".
- **The stated verification commands did not run.** `make test` and `make lint`
  were unusable in the sandbox — no `pytest` on PATH, and the recipes called
  `python`, which does not exist there. Every agent worked around it. This
  weakens the workflow treatment specifically, since "here are the commands
  that verify it" is part of what it provides. `demo/app/Makefile` has since
  been fixed to use `$(PYTHON) -m pytest`; a rerun would not hit this.
- **Agents shared a scratchpad directory.** One replicate reported that its
  temporary verification script had been overwritten mid-run by another
  agent's file of the same name, and re-ran with the path pinned. Others may
  not have noticed. This affects agents' *self-reported* differential checks,
  not the measurements here, which are run per-directory against the pristine
  suite. Verified after the fact: no arm's tracked files reference another
  arm, and all 12 `src/` trees are distinct.
- **`after/CLAUDE.md` was strengthened between Round 1 and Round 2** with an
  explicit rule about the shared fixture. The fixture-edit column partly
  measures that sentence.
- **KTL004 is out of scope.** It reads Git history, and each arm is a fresh
  repository with one commit, so it never fires. See [arms.md](arms.md).

### What this supports

Cleaning the workflow surface — acceptance criteria, a verification section,
a bounded scope — consistently narrowed what the agent touched: about 13 fewer
lines of collateral rewriting in a file nobody asked it to open, about 16
fewer lines deleted overall.

Cleaning `CLAUDE.md` had a smaller measurable effect on scope and no
measurable effect on correctness, while visibly costing every agent that read
the dirty version some attention.

Neither produced better code in these 12 runs. Nothing here supports "katalint
makes agents better".

---

## Round 2 — three replicates per arm (6 runs)

The first honest test, and the one that killed Round 1's headline.

| | `a` (14 findings) | `b` (0 findings) |
| --- | --- | --- |
| Original 11 tests still pass | 3/3 | 3/3 |
| `test_checkout.py` churn | 17.7 (13–25) | 1.3 (0–4) |
| Files changed | 5.7 | 3.3 |
| Lines removed | 66.3 | 43.0 |

Round 1 had found the unlinted arm making a breaking API change that failed
10 of 11 original tests. It did not happen again in six runs, and has not
happened in the twelve since. **One run per arm could not tell a real effect
from a coin flip, and in that case it was a coin flip.**

A measurement bug was found and fixed during this round: the replicates have
no `.gitignore`, so the first pass counted `__pycache__/*.pyc` as changed
files and reported 15.3 vs 7.0. The real figures are 5.7 vs 3.3. `verify.sh`
now excludes caches and `demo/app` has a `.gitignore`.

## Round 1 — one replicate per arm (pilot)

**Its headline result did not replicate. Do not quote it.** Preserved in
`demo/dist/pilot-run-a` and `pilot-run-b`.

| | `run-a` | `run-b` |
| --- | --- | --- |
| Own test suite | 26 passed | 42 passed |
| Original 11 tests | 10 failed, 1 passed | 11 passed |

`run-a` made `pricing_service` a required parameter, breaking every existing
caller, then rewrote the test file until its own suite was green. Round 1 also
ran with a confound since removed: the `after/` handoff described the task as
already finished, which invited `run-b` to do nothing. It did the work anyway.

The useful thing Round 1 produced was not its number. It was the realisation
that a single run cannot tell you which of those numbers is real.
