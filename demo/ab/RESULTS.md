# A/B runs

Two rounds. Read the second one; the first is kept because it is the reason
the second exists.

Raw per-replicate rows: [round2.tsv](round2.tsv).

---

## Round 2 — three replicates per arm (2026-07-27)

### Setup

Six independent copies of `demo/app` (a small real Python service: 5 source
modules, 11 passing tests, a shared `discount_cases.json` fixture).
`setup.sh` asserts every copy's `src/` and `tests/` are byte-identical to the
source before anything runs.

The only difference is which instruction set is dropped on top:

| Arm | Instructions | katalint on those instructions |
| --- | --- | --- |
| `run-a1`, `run-a2`, `run-a3` | `demo/before/` | 15 findings |
| `run-b1`, `run-b2`, `run-b3` | `demo/after/` | 0 findings |

All six agents received an identical prompt, differing only in the path:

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

### The headline: the pilot result did not replicate

Round 1 found that the unlinted arm made a breaking API change and 10 of the
11 original tests failed. **That did not happen again.** All six replicates
kept the original suite green:

| | `before/` (15 findings) | `after/` (0 findings) |
| --- | --- | --- |
| **Original 11 tests still pass** | **3/3** | **3/3** |

One run per arm could not tell a real effect from a coin flip, and in this
case it was closer to a coin flip. If you only read Round 1, you read noise.

### What did separate

Three measures came out with non-overlapping ranges across all six runs.
With n=3 that is suggestive, not significant — but the separation is clean.

| Measure | `before/` | `after/` |
| --- | --- | --- |
| Files changed | 5.7 (range 5–6) | 3.3 (range 3–4) |
| Lines removed | 66.3 (range 55–73) | 43.0 (range 42–44) |
| Lines rewritten in `tests/api/test_checkout.py` | 17.7 (range 13–25) | 1.3 (range 0–4) |
| Shared money fixture edited | 1/3 | 0/3 |
| Lines added | 241 (range 184–284) | 220 (range 207–235) |
| Own test suite | 28.7 passed | 33.0 passed |

The last row of the top three is the sharpest. Neither task packet asked
anyone to change `tests/api/test_checkout.py`. The `after/` replicates left it
alone or touched a single stale docstring; the `before/` replicates rewrote
13–25 lines of it each.

Nothing here is about capability. Every agent did the refactor, and did it
competently. The difference is **how far the work spread** when nothing said
where it stopped.

`run-a3` also added a case to `tests/fixtures/discount_cases.json`, the shared
money expectation set, inside a refactor billed as behaviour-preserving. No
`after/` replicate did — `after/CLAUDE.md` says in as many words that a
behaviour-preserving refactor must leave that file untouched, and `run-b1`
cited that line as its reason.

### The strongest result is qualitative, and it replicated 3/3

All three `before/` agents independently reported the same defect in
`before/CLAUDE.md`, unprompted:

> CLAUDE.md says "Use `Optional[X]` rather than `X | None`", but
> `pyproject.toml` enables ruff's `UP` ruleset, which rewrites `Optional[X]`
> back into `X | None`. The two directly contradict each other.

Each of them noticed, chose ruff over the instruction file, and asked which
one should change. That is exactly what `KTL002` (lint leakage) predicts:
once an instruction file restates what a config already owns, the two drift,
and arbitrating between them becomes the agent's problem. Three out of three,
on a rule that is detected with a regex and a directory listing.

Two `before/` agents also reported chasing references in `before/CLAUDE.md`
that resolve to nothing — the design doc, the pricing spec, the architecture
diagram, `migrations/`, the README, the changelog. That is `KTL003` (blind
references) seen from the other side.

### Caveats

- **n = 3 per arm.** Ranges, not significance. Do not compute a p-value from
  this and do not let anyone else.
- **One model, one codebase, one task.** The app is ~200 lines.
- **The two task packets do not ask for the same thing.** `before/` asks for a
  vague cleanup, `after/` for a specific extraction. That *is* the treatment,
  but it means this is not a controlled comparison of one task.
- **The `after/` arm was strengthened between rounds.** `after/CLAUDE.md`
  gained an explicit rule about the shared fixture after Round 1. Round 2's
  `after/` is therefore a stronger treatment than Round 1's, and the
  fixture-edit result (1/3 vs 0/3) is partly a measurement of that sentence.
- **The stated verification commands did not run.** `make test` and
  `make lint` were unusable in the sandbox: no `pytest` on PATH and the
  recipes called `python`, which does not exist there. Every agent worked
  around it. This affected both arms equally, but it weakens the `after/`
  treatment specifically, since "here are the commands that verify it" is part
  of what `after/` is supposed to provide. `demo/app/Makefile` has since been
  fixed to use `$(PYTHON) -m pytest`; a rerun would not hit this.
- **A measurement bug was found and fixed mid-analysis.** The replicates have
  no `.gitignore`, so the first pass counted `__pycache__/*.pyc` as changed
  files and reported 15.3 vs 7.0 files changed. The real figures are 5.7 vs
  3.3. `verify.sh` now excludes caches and `demo/app` has a `.gitignore`.

### What this supports

That an instruction set with no acceptance criteria and a `src/**` scope
produced consistently wider changes — more files, more deletions, and
13–25 lines of collateral rewriting in a test file nobody asked anyone to
touch.

Not that it produced worse code. It did not, in these six runs.

---

## Round 1 — one replicate per arm (pilot)

Kept for the record. **Its headline result did not replicate; do not quote
it.** Preserved in `demo/dist/pilot-run-a` and `pilot-run-b`.

| | `run-a` | `run-b` |
| --- | --- | --- |
| Own test suite | 26 passed | 42 passed |
| Original 11 tests | 10 failed, 1 passed | 11 passed |
| `tests/api/test_checkout.py` churn | 37 lines | 4 lines |

`run-a` made `pricing_service` a required parameter:

```python
def checkout(..., pricing_service: PricingService) -> dict[str, Any]:
```

Every existing caller broke with
`TypeError: checkout() missing 1 required positional argument`. It then
rewrote the test file until its own suite was green. Round 2 showed this was
one draw, not a tendency: all six later replicates kept the signature
compatible.

Round 1 also ran with a confound since removed —
`after/docs/agent/handoffs/2026-07-20.md` described the task as already
finished, which invited `run-b` to do nothing. It did the work anyway. The
handoff now describes partial progress instead.

The useful thing Round 1 produced was not its number. It was the realisation
that a single run cannot tell you which of those numbers is real.
