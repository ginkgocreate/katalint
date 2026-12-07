# Arm configurations

The experiment varies two instruction surfaces independently. They are the
two rule families katalint checks, so each factor maps onto one family.

| Surface | File(s) | Rule family |
| --- | --- | --- |
| Config | `CLAUDE.md` | config smells, KTL001–KTL004 |
| Workflow | `docs/agent/tasks/*`, `docs/agent/handoffs/*` | workflow smells, KTL101–KTL104 |

## The 2x2

| Arm | `CLAUDE.md` | `docs/agent/` | Findings | Which rules |
| --- | --- | --- | --- | --- |
| `a` | before | before | 14 | KTL001, KTL002, KTL003×4, KTL101, KTL102, KTL103×5, KTL104 |
| `c` | **after** | before | 8 | KTL101, KTL102, KTL103×5, KTL104 |
| `d` | before | **after** | 6 | KTL001, KTL002, KTL003×4 |
| `b` | **after** | **after** | 0 | — |

The counts decompose additively: 6 config findings + 8 workflow findings = 14.

Reproduce the counts by copying `demo/app/pyproject.toml`, the chosen
`CLAUDE.md`, and the chosen `docs/agent/` into a directory and running
`katalint check` there.

## Why these counts differ from `demo/before`

`katalint check` in `demo/before` reports **15**, one more than arm `a`.

The extra finding is `KTL004` (init fossilization), which reads Git history:
it fires when a `CLAUDE.md` has at most one commit inside a repository that
has many. In the katalint repository, `demo/before/CLAUDE.md` qualifies. Each
arm directory is a brand-new Git repository with a single commit, so the
repository-commit threshold is not met and KTL004 stays silent there.

KTL004 is therefore not part of the experiment. The 14 findings in arm `a`
are all content-determined and stable.
