from __future__ import annotations

from pathlib import Path
import re
from typing import ClassVar

from katalint.discovery import TargetKind
from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules._markdown import (
    collect_headings,
    iter_markdown_lines_with_fence,
    strip_frontmatter_lines,
)
from katalint.rules.base import Rule

RULE_ID = "KTL102"

_SUGGESTION = (
    'Add a "Commands to run" or "Verification" section with at least one '
    "runnable test/lint/build command, such as `pytest -q`, so the task packet "
    "can be verified before it is considered done."
)

# Commands unambiguous enough to credit wherever they appear affirmatively.
_STRONG_COMMANDS: tuple[str, ...] = (
    "pytest",
    "npm test",
    "npm run",
    "pnpm test",
    "pnpm run",
    "yarn test",
    "yarn jest",
    "bun test",
    "bun run",
    "vitest",
    "npx jest",
    "playwright test",
    "cypress run",
    "deno test",
    "make test",
    "go test",
    "cargo test",
    "mvn test",
    "./gradlew",
    "dotnet test",
    "swift test",
    "flutter test",
    "mix test",
    "bazel test",
    "bundle exec rspec",
    "rspec",
    "phpunit",
    "ruff check",
    "ruff format",
    "uv run ",
    "uvx katalint",
    "katalint check",
)

# Generic single words that also occur in ordinary prose ("Build the signup
# page", "lint the copy"). Credited ONLY inside a command/code context.
_GENERIC_COMMANDS: tuple[str, ...] = (
    "build",
    "lint",
    "tsc",
    "typecheck",
    "jest",
    "mypy",
    "pyright",
    "ruff",
    "eslint",
    "biome",
    "ctest",
    "rubocop",
    "golangci-lint",
    "clippy",
)

_NON_COMMAND_FENCE_LANGS: frozenset[str] = frozenset(
    {
        "markdown",
        "md",
        "text",
        "txt",
        "json",
        "jsonc",
        "yaml",
        "yml",
        "toml",
        "html",
        "css",
        "xml",
        "csv",
        "diff",
    }
)
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_PROSE_NEGATION_RE = re.compile(
    r"(?:\b(?:do\s+not|don't|never|without|skip|avoid|no)\b"
    r"|使わない|使用しない|実行しない|走らせない|不要|禁止)",
    re.IGNORECASE,
)


class MissingVerificationRule(Rule):
    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Missing Verification Command"
    category: ClassVar[FindingCategory] = "workflow"
    default_severity: ClassVar[FindingSeverity] = "error"
    target_kinds: ClassVar[tuple[TargetKind, ...]] = ("task",)

    VERIFY_HEADINGS: ClassVar[tuple[str, ...]] = (
        "Verification",
        "Commands to run",
        "How to test",
        "Testing",
        "Test Plan",
        "Verification Steps",
        "How to Verify",
        "検証",
        "コマンド",
        "確認方法",
        "確認手順",
        "検証方法",
        "検証手順",
        "動作確認",
        "テスト",
        "テスト方法",
        "テスト手順",
    )

    STRONG_COMMANDS: ClassVar[tuple[str, ...]] = _STRONG_COMMANDS
    GENERIC_COMMANDS: ClassVar[tuple[str, ...]] = _GENERIC_COMMANDS
    COMMAND_VOCAB: ClassVar[tuple[str, ...]] = _STRONG_COMMANDS + _GENERIC_COMMANDS

    def check(self, file: Path) -> list[Finding]:
        try:
            raw = file.read_bytes()
        except OSError:
            return []

        text = raw.decode("utf-8", errors="replace")
        verify_headings = {heading.casefold() for heading in self.VERIFY_HEADINGS}

        if any(
            heading.casefold() in verify_headings
            for heading in collect_headings(text, normalize=True)
        ):
            return []

        body_lines, _ = strip_frontmatter_lines(text.splitlines())
        body_text = "\n".join(body_lines)

        command_context_parts: list[str] = []
        affirmative_prose_parts: list[str] = []

        for _, line, is_fenced, fence_lang in iter_markdown_lines_with_fence(body_text):
            if is_fenced:
                if (
                    fence_lang is not None
                    and fence_lang not in _NON_COMMAND_FENCE_LANGS
                ):
                    command_context_parts.append(line)
                continue

            for match in _INLINE_CODE_RE.finditer(line):
                command_context_parts.append(match.group(1))

            stripped = line.strip()
            if stripped.startswith("$"):
                command_context_parts.append(stripped[1:])
                continue

            prose_without_code = _INLINE_CODE_RE.sub(" ", line)
            if not _PROSE_NEGATION_RE.search(prose_without_code):
                affirmative_prose_parts.append(prose_without_code)

        command_context = "\n".join(command_context_parts).lower()
        affirmative_prose = "\n".join(affirmative_prose_parts).lower()

        strong_present = any(
            cmd in command_context or cmd in affirmative_prose
            for cmd in self.STRONG_COMMANDS
        )
        generic_present = any(cmd in command_context for cmd in self.GENERIC_COMMANDS)

        if strong_present or generic_present:
            return []

        return [
            Finding(
                rule_id=self.id,
                category=self.category,
                severity="error",
                file=file.as_posix(),
                line=1,
                message=f"{file.name} has no verification command or section.",
                suggestion=_SUGGESTION,
            )
        ]
