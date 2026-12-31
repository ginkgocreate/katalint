# Changelog

All notable changes to katalint are documented here.

## 0.2.1 - 2026-12-31

### Added

- Workflow directory inference: Markdown files under `.agent/tasks/`,
  `docs/agent/tasks/`, `.agent/handoffs/`, and `docs/agent/handoffs/` are now
  inferred as `task` or `handoff` when `type:` frontmatter is omitted (while
  keeping `README.md`, `AGENTS.md`, `CLAUDE.md`, unterminated frontmatter, and
  non-workflow `type:` values as `unknown`).
- Explicit unknown-target notice: `katalint check <file.md>` now prints a
  warning on `stderr` when an explicitly passed file is skipped as `unknown`.
- Interactive browser playground (`demo/playground/`) covering KTL101, KTL102,
  and KTL104 with automated JS-vs-Python parity tests.

### Fixed

- Shared Markdown fence and heading handling (`_markdown.py`) for 3+ backtick
  or tilde fences, numbered headings, trailing colons, and Setext headings.
- KTL104: strip YAML frontmatter, fenced code blocks, and inline JSDoc comments
  (`/** ... */`) upfront; replace overly broad everyday words (`全体`,
  `everything`) with concrete repo-wide phrases; stop counting slash
  conjunctions (`CI/CD`, `before/after`), numeric dates, and capitalized `.js`
  runtime/framework names (`Node.js`, `Next.js`) as file paths; use ASCII
  boundaries so root wildcards adjacent to Japanese particles (`*.pyを...`) are
  still detected.
- KTL102: add common Japanese and English verification headings (`確認方法`,
  `動作確認`, `テスト`, `Test Plan`, etc.) and modern test/lint commands
  (`vitest`, `npx jest`, `bun test`, `playwright test`, `uv run`, `ruff`,
  `mypy`, `rspec`, `dotnet/swift/flutter/deno test`), while ignoring negated
  prose mentions and non-command documentation fences.
- KTL101 and KTL103: accept common real-world English and Japanese section
  aliases (`達成条件`, `成功条件`, `Files Changed`, `Risks`, `Next Steps`,
  `次のステップ`, etc.).
- KTL004: require at least `min_repo_commits - 1` commits *after* the file's
  latest commit so newly added `AGENTS.md`/`CLAUDE.md` files in existing
  repositories are not immediately flagged; document `fetch-depth: 0` for CI.
- KTL002 and KTL003: inspect `pyproject.toml` `[tool.*]` sections via
  `tomllib`, recognize modern linter/formatter configs (`biome.json`,
  `eslint.config.mjs`, `.editorconfig`, etc.) and Japanese style directives,
  strip code fences in KTL003, and narrow Japanese `既存の` to concrete vague
  references.

## 0.2.0 - 2026-12-07

### Added

- Claude Code skills: discovery now picks up `.claude/skills/*/SKILL.md`
  (and nested `<subdir>/.claude/skills/*/SKILL.md` when passed explicitly) as a
  new `skill` target kind.
- KTL007 Skill Metadata: reports missing frontmatter, a missing, empty, or
  over-long `description`, and a `name` that breaks the Agent Skills naming
  rules or does not match its directory.
- KTL008 Skill Bloat: reports SKILL.md files longer than 500 lines.

## 0.1.1 - 2026-07-19

First release published to PyPI. (The v0.1.0 GitHub release predated the
publish workflow, so its artifacts never reached PyPI.)

### Fixed

- Reject unknown rule IDs, internal rule attributes, and invalid numeric
  thresholds as configuration usage errors instead of ignoring them or
  crashing during a check.
- Ignore file paths inside both backtick and tilde fenced code examples when
  KTL104 counts the files named by a task packet.

## 0.1.0 - 2026-07-09

Initial public release.

### Added

- CLI entry point: `katalint check`, `katalint --version`, and
  `katalint explain <RULE_ID>`.
- Target discovery for AGENTS.md, AGENTS.override.md, CLAUDE.md, Claude Code
  subagents, task packets, and handoff documents.
- Configuration smells: KTL001 Context Bloat, KTL002 Lint Leakage, KTL003
  Blind References, and KTL004 Init Fossilization.
- Workflow smells: KTL101 Missing Acceptance Criteria, KTL102 Missing
  Verification Command, KTL103 Missing Handoff Fields, and KTL104 Scope Too
  Wide.
- Text and JSON output.
- `katalint.yml` support for targets, ignore paths, rule settings, severity
  overrides, `fail_on`, and baseline paths.
- Inline suppressions with required reasons.
- Baseline write/read support for incremental adoption.
- GitHub Actions and pre-commit examples.

### Design Boundaries

- No network access.
- No model calls.
- No agent execution.
- No workflow orchestration.
- No model routing.
