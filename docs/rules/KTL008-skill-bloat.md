# KTL008: Skill Bloat

## Summary

Once a skill is invoked, its whole `SKILL.md` body enters the context and
stays there. KTL008 reports `SKILL.md` files longer than 500 lines, the limit
both the Agent Skills specification and the Claude Code documentation
recommend.

## Category

config

## Default severity

warning

## Applies to

Claude Code skills: `.claude/skills/<skill-name>/SKILL.md`.

## Detection

Line count strictly greater than `max_lines` (default 500).

## Options

```yaml
rules:
  KTL008:
    max_lines: 500
```

## Rationale

Skills are built for progressive disclosure: metadata first, the body on
invocation, reference files only when needed. A long body defeats that and
costs tokens on every turn after the skill loads.

## Suggested remediation

- Keep `SKILL.md` to the steps the agent always needs.
- Move reference tables, long examples, and edge cases into sibling files
  (for example `reference.md`) and link them from the body.
- Move deterministic work into scripts the skill runs instead of describing it.

## Known limitations

Only lines are counted. Sibling reference files are not checked.
