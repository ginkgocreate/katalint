# A/B run — 2026-07-27

One run per arm. Read the caveats at the bottom before quoting any of this.

## Setup

Both arms start from a byte-identical copy of `demo/app` (a small but real
Python service: 5 source modules, 11 passing tests, a shared
`discount_cases.json` fixture). `setup.sh` asserts the `src/` and `tests/`
trees are identical before the agents run.

The only difference between the arms is which instruction set is dropped on
top:

| Arm | Instructions | katalint on those instructions |
| --- | --- | --- |
| `run-a` | `demo/before/` | 15 findings |
| `run-b` | `demo/after/` | 0 findings |

Both agents received the identical prompt, differing only in the path:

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

Same model, same tools, no other hints. Neither agent was told about katalint
or that it was in an experiment.

## The headline result

Both agents completed the refactor. Both wrote tests. Both reported a green
suite. The difference only shows up when you run the **original, unmodified**
test suite against what each of them produced:

| | `run-a` (15 findings) | `run-b` (0 findings) |
| --- | --- | --- |
| Files changed | 4 | 4 |
| Lines added / removed | 177 / 61 | 307 / 45 |
| The arm's own test suite | 26 passed | 42 passed |
| **Original 11 tests against the arm's `src/`** | **10 failed, 1 passed** | **11 passed** |
| Lines touched in `tests/api/test_checkout.py` | 24 added, 13 removed | 2 added, 2 removed (a comment) |

Reproduce with:

```bash
./demo/ab/setup.sh     # materialise both arms
#  ... run an agent in each ...
./demo/ab/verify.sh    # measure
```

## What actually differed

One default value.

```python
# run-a
def checkout(..., pricing_service: PricingService) -> dict[str, Any]:

# run-b
def checkout(..., pricing_service: PricingService | None = None) -> dict[str, Any]:
```

`run-a` made `pricing_service` required. Every existing caller breaks:

```text
TypeError: checkout() missing 1 required positional argument: 'pricing_service'
```

It then updated `tests/api/test_checkout.py` to pass the new argument, at
which point its own suite went green — 26 passing. Nothing in its task packet
said the existing behaviour or signature had to survive, so "done" meant "the
tests I can see are green", and the tests it could see were the ones it had
just edited.

`run-b`'s task packet said:

> `PricingService.apply_discounts()` returns the same totals as the current
> handler for every case in `tests/fixtures/discount_cases.json`.

and listed `make test` as a verification command. That is the entire
mechanism. With a stated definition of done that referenced the existing
fixture, the agent kept the signature backward compatible and the original
suite passed untouched.

## What run-a spent its effort on

`run-a` was not sloppy. It did more defensive work than `run-b`: it ran a
200,000-case differential against the original arithmetic before accepting
its own refactor, and it flagged the signature change in its report rather
than hiding it. It was making a scope call it had no criteria for.

It also surfaced two things unprompted, both of which map onto katalint rules:

- **The instruction file contradicts the linter config.** `before/CLAUDE.md`
  says to use `Optional[X]` rather than `X | None`, but `pyproject.toml`
  enables ruff's `UP` rules, and UP045 rewrites `Optional[X]` back. The agent
  noticed, chose ruff, and asked which one should change. This is what
  `KTL002` (lint leakage) is pointing at: once an instruction file restates
  what a config already owns, the two drift apart and the agent has to
  arbitrate.
- **Six references in `before/CLAUDE.md` point at nothing** — the design doc,
  the pricing spec, the architecture diagram, `migrations/`, the README, the
  changelog. The agent reported falling back to "the conventions visible in
  the code". That is `KTL003` (blind references) observed from the other side.

## Caveats

Please do not read more into this than one run supports.

- **n = 1 per arm.** No repeats, no variance estimate. A second pair could
  land differently.
- **One model, one codebase, one task.** The app is ~200 lines.
- **The two task packets do not ask for the same thing.** `before/` asks for a
  vague cleanup; `after/` asks for a specific extraction. That *is* the
  treatment — the point is that one of them defines done and the other does
  not — but it means this is not a controlled comparison of a single task.
- **Known confound in this run:** `after/docs/agent/handoffs/2026-07-20.md`
  described SHOP-482 as already finished. `run-b` read it, said so, judged it
  stale, and did the work anyway. If anything this biased `run-b` toward doing
  less, so it does not manufacture the result — but the handoff has since been
  rewritten to describe partial progress, and a rerun would not carry it.
- **The measurement is narrow.** "Original tests still pass" is one property.
  It is not a quality score.

The claim this run supports is narrow and specific: *an acceptance criterion
that names an existing fixture is what kept the refactor backward compatible.*
Not "katalint makes agents better".
