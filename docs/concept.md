# katalint: the concept

**A linter for the instructions you give to AI coding agents.**

## Problem

Coding agents act on text files: `AGENTS.md`, `CLAUDE.md`, subagents, skills, task packets and handoff notes. These files tend to grow long, vague and out of date, and nobody reviews them the way they review code. A task with no "done" condition, or a handoff with no next step, leaves the agent to guess.

## Idea

Treat instructions like code: check them automatically on every change, before an agent reads them.

## What it checks

| Family | Question | Examples |
| --- | --- | --- |
| Configuration | Are the standing instructions healthy? | Too long, repeats linter rules, vague references, generated once and never maintained, broken skill metadata |
| Workflow | Can this task be finished and passed on? | No acceptance criteria, no verification command, missing handoff fields, scope too wide |

## Principles

- **Deterministic:** the same files and history give the same findings.
- **Offline:** no model calls and no network access.
- **Read-only toward your instructions:** it reports problems and does not rewrite them.
- **Conservative:** rules that would need semantic judgment are reserved, not guessed.
- **One command:** `katalint check`, locally, in pre-commit or in CI.

## What it is not

It is not an agent runtime, a prompt manager, a model router or an orchestrator. It does not run agents or judge whether their work is correct.

## Who it is for

People and teams who keep agent instructions in a repository and want changes to them to be reviewable.

## Try it

```bash
uvx katalint check
```

```bash
katalint explain KTL001
```

## Limits

A clean result means the files avoid the known smells. It does not prove the agent will do better. The rules match words and structure, so they can miss problems or flag acceptable text; a suppression with a written reason covers the latter.
