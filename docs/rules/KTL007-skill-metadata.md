# KTL007: Skill Metadata

## Summary

An agent decides whether to load a skill from its frontmatter alone: until the
skill runs, only `name` and `description` are in context. KTL007 reports
`SKILL.md` frontmatter that an agent cannot route on, or that breaks the
[Agent Skills specification](https://agentskills.io/specification) and so will
not port across agents.

## Category

config

## Default severity

warning

## Applies to

Claude Code skills: `.claude/skills/<skill-name>/SKILL.md`, including nested
`<subdir>/.claude/skills/<skill-name>/SKILL.md` when that directory is passed
explicitly.

## Detection

- No YAML frontmatter block (or an unterminated one).
- `description` missing or empty.
- `description` longer than `max_description_chars` (default 1024, the Agent
  Skills limit). Block scalars (`>` / `|`) are folded before counting.
- `name` present but not 1-64 lowercase letters, digits, and single hyphens,
  or starting/ending with a hyphen.
- `name` present but different from the skill's directory name.

A missing `name` is not reported: Claude Code uses the directory name.

## Options

```yaml
rules:
  KTL007:
    max_description_chars: 1024
```

## Bad

```markdown
---
name: PR_Review
---
# Review a pull request
```

## Good

```markdown
---
name: review-pr
description: Review a pull request diff for bugs and missing tests. Use when asked to review a PR or a branch.
---
# Review a pull request
```

## Rationale

A skill without a description is never chosen automatically, and an over-long
one is truncated in the skill listing. A name that does not match its
directory, or uses characters outside the specification, behaves differently
across agents that read the same skill.

## Suggested remediation

- Write the description as "what it does" plus "when to use it", key use case
  first, using the words a request would contain.
- Move detail into the `SKILL.md` body or sibling reference files.
- Name the directory and the skill identically, in lowercase-hyphen form.

## Known limitations

The frontmatter reader handles the YAML subset skills use (top-level scalars,
quoted scalars, block scalars). Exotic YAML such as anchors or flow mappings
is approximated.
