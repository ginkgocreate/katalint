# katalint demo sandbox

A self-contained before/after comparison, used for screenshots, recordings,
and blog posts.

Both directories describe the same fictional Python service (`shopcart`) and
the same piece of work (SHOP-482, refactoring the checkout flow). The only
difference is the quality of the instructions handed to the coding agent.

| | `before/` | `after/` |
| --- | --- | --- |
| Findings | 15 | 0 |
| Exit code | 1 | 0 |
| `CLAUDE.md` | 206 lines | 71 lines |

## Run it

```bash
./demo/run-demo.sh
```

Or, without installing katalint:

```bash
KATALINT="uvx katalint" ./demo/run-demo.sh
```

Either side can also be run directly:

```bash
cd demo/before && katalint check
cd demo/after && katalint check
```

## What `before/` contains

`before/` is an instruction set of the kind that accumulates over months. It
is not a strawman — every problem in it is one a real repository grows.

- **CLAUDE.md, 206 lines.** Six months of additions, none of them removed.
  → `KTL001` context bloat
- **Formatting rules restated by hand**: 4 spaces, 88 columns, double quotes —
  all of which `pyproject.toml` already enforces via Black and Ruff, sitting in
  the same directory.
  → `KTL002` lint leakage
- **Vague pointers**: "follow the existing pattern", "do it the usual way",
  "match the style guide", with no link or path to follow.
  → `KTL003` blind references
- **Committed once, never revisited.** See the note on KTL004 below.
  → `KTL004` init fossilization
- **A task packet with no definition of done.** "Clean up the checkout flow.
  The checkout code has gotten messy. Please refactor it and make it nicer."
  → `KTL101` missing acceptance criteria
- **No verification command**, so nothing tells the agent how to prove it is
  finished.
  → `KTL102` missing verification command
- **Scope declared as `src/**`, `tests/**`, and "anything else in the
  repository that needs it".**
  → `KTL104` scope too wide
- **A handoff document with no changed files, no commands run, no test
  results, no risks, and no next action.** The next agent — or the next
  human — starts from nothing.
  → `KTL103` missing handoff fields

## What `after/` contains

The same information, restructured so that an agent can act on it.

- `CLAUDE.md` drops to 71 lines by deleting what the formatter already owns
  and linking to `pyproject.toml` instead.
- What survives is what tooling cannot enforce: the layering rule, the
  idempotency-key invariant that caused a duplicate-charge incident, and the
  tax-rounding constraint.
- Every vague pointer becomes a real path or link.
- The task packet names one outcome, a bounded set of files, testable acceptance
  criteria, and three commands that verify it.
- The handoff document carries all five required fields, including two
  honestly stated open risks.

Note that `after/` is *not* the result of deleting information. The
long-form conventions moved to `docs/architecture/`; only the duplicated and
the unactionable content is gone.

## A note on KTL004

`KTL004` (init fossilization) fires on `before/CLAUDE.md`, but for a reason
worth understanding before you rely on it: the rule reads Git history, and it
triggers when a `CLAUDE.md` has at most one commit while the surrounding
repository has many. The fixture was added in a single commit, so it qualifies.

That means this particular finding is a property of *this repository's*
history, not of the file's contents. Edit `before/CLAUDE.md` a second time and
the finding disappears. All seven other findings are content-only and stable.

## Layout

```
before/     instruction files only, as they usually grow
after/      the same instructions after acting on katalint
app/        a small but real Python service the instructions describe
ab/         harness for running an agent against each instruction set
playground/ standalone browser demo of KTL101, KTL102, and KTL104
capture/    the still image used in posts
posts/      unpublished drafts
```

`before/` and `after/` hold no source code. `app/` is the code: five modules,
eleven passing tests, and the shared `discount_cases.json` fixture. The links
in `after/CLAUDE.md` resolve against `app/`.

## The experiment

`ab/` runs real coding agents against each instruction set and measures the
difference, instead of asserting one. It is a 2x2: `CLAUDE.md` clean or not,
`docs/agent/` clean or not — which are exactly katalint's two rule families.

```bash
./demo/ab/setup.sh                    # 3 replicates x 4 arms into dist/run-a1..d3
#  ... run an agent in each ...
./demo/ab/verify.sh                   # human-readable
./demo/ab/verify.sh --tsv | ./demo/ab/summarise.py   # per-arm spread + main effects
```

`setup.sh` asserts every replicate's `src/` and `tests/` are byte-identical to
`app/` before the agents start. `verify.sh`'s load-bearing check runs the
**original, unmodified** test suite against whatever each agent produced — an
agent that broke the public signature fails it even if the suite it edited is
green.

Results across 14 runs: [ab/RESULTS.md](ab/RESULTS.md). Arm definitions and
per-arm finding counts: [ab/arms.md](ab/arms.md).

Three things worth knowing before you cite any of it:

- The dramatic n=1 pilot result **did not replicate**. Twelve later runs
  showed no difference in correctness at all.
- What did separate is scope: the workflow surface (task packet) drove it,
  about 3.7x more than `CLAUDE.md` did.
- n=3 per cell. Differences of means, not significance.

## Assets

### Still image

`assets/katalint-before-after.png` (3200x1800, 16:9) is the side-by-side card
used for posts. Regenerate it after editing `capture/card.html`:

```bash
./demo/capture/render.sh
```

It renders `capture/card.html` with headless Chrome. Set `CHROME` if Chrome is
not at the default macOS path.

The terminal text in the card is real `katalint check` output. Repeated
findings from the same rule are collapsed to `×N` and `Suggestion:` lines are
dropped, purely to fit; the card says so in its footer.

### Recording

`demo.tape` is a [VHS](https://github.com/charmbracelet/vhs) script that
renders the side-by-side run to a GIF and an MP4:

```bash
brew install vhs
vhs demo/demo.tape
```

Output lands in `demo/dist/`, which is gitignored.

### Post drafts

`posts/` holds unpublished drafts: a Zenn article and X post variants. Nothing
in there is posted automatically.
