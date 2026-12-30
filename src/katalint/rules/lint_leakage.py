from __future__ import annotations

from pathlib import Path
import re
import tomllib
from typing import ClassVar

from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules._markdown import strip_fenced_code_blocks
from katalint.rules.base import Rule

RULE_ID = "KTL002"

_PYPROJECT_LINT_TOOLS: frozenset[str] = frozenset(
    {
        "ruff",
        "black",
        "isort",
        "flake8",
        "autopep8",
        "yapf",
        "blue",
        "pylint",
        "docformatter",
        "mdformat",
    }
)


class LintLeakageRule(Rule):
    """Flag agent guidance files that duplicate prescriptive lint/format rules."""

    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Lint Leakage"
    category: ClassVar[FindingCategory] = "config"
    default_severity: ClassVar[FindingSeverity] = "warning"

    STYLE_DIRECTIVES: ClassVar[tuple[tuple[str, str], ...]] = (
        (
            "indentation width",
            r"\b(?:use|indent(?:ation|ed)?(?:\s+with|\s+by|\s+using)?)\s+[1-8][\s-]?spaces?\b",
        ),
        (
            "indentation width",
            r"\b[1-8][\s-]?spaces?(?:\s+for)?\s+indent(?:ation)?\b",
        ),
        ("indentation width", r"\b(?:use\s+)?tabs?\s+for\s+indent"),
        (
            "indentation width",
            r"インデント[^。\n]{0,15}(?:スペース\s*[1-8]|[1-8]\s*スペース|タブ)",
        ),
        (
            "indentation width",
            r"(?:スペース\s*[1-8]|[1-8]\s*スペース)[^。\n]{0,10}インデント",
        ),
        ("line length", r"\bline[\s-]?(?:length|width)\b[^.\n]{0,15}\d+"),
        (
            "line length",
            r"(?:line|row|width|行|桁|列幅)[^.\n]{0,20}\b\d+\s*(?:characters?|chars?|columns?|cols?)\b",
        ),
        (
            "line length",
            r"\b\d+\s*(?:characters?|chars?|columns?|cols?)\b[^.\n]{0,20}(?:line|row|width|行|桁|列幅)",
        ),
        (
            "line length",
            r"(?:1行|一行|行長|最大行長|列幅)[^。\n]{0,15}\d+\s*(?:文字|桁|カラム)",
        ),
        (
            "trailing whitespace",
            r"\b(?:no|never|remove|strip|trim|avoid)\b[^.\n]{0,30}trailing\s+whitespace\b",
        ),
        (
            "semicolons",
            r"\b(?:always|never|no|add|omit|require)\b[^.\n]{0,20}semicolons?\b",
        ),
        (
            "semicolons",
            r"セミコロンを(?:必ず|常に|付けない|つけない|省略|必須|禁止)",
        ),
        (
            "quote style",
            r"\b(?:use|prefer|always|never|avoid|enforce|require)\b[^.\n]{0,25}\b(?:single|double)\s+quotes?\b",
        ),
        (
            "quote style",
            r"\b(?:single|double)\s+quotes?\s+for\s+(?:strings?|imports?|code|js|ts)\b",
        ),
        (
            "quote style",
            r"(?:シングル|ダブル)クォー(?:ト|テーション)を(?:使|使用|統一|推奨)",
        ),
    )

    CONFIG_FILENAMES: ClassVar[tuple[str, ...]] = (
        ".prettierrc",
        ".prettierrc.json",
        ".prettierrc.yml",
        ".prettierrc.yaml",
        ".prettierrc.js",
        ".prettierrc.cjs",
        ".prettierrc.mjs",
        "prettier.config.js",
        "prettier.config.cjs",
        "prettier.config.mjs",
        ".eslintrc",
        ".eslintrc.js",
        ".eslintrc.json",
        "eslint.config.js",
        "eslint.config.mjs",
        "eslint.config.cjs",
        "eslint.config.ts",
        "biome.json",
        "biome.jsonc",
        ".oxlintrc.json",
        "oxlintrc.json",
        ".editorconfig",
        ".flake8",
        "ruff.toml",
        ".ruff.toml",
        "pyproject.toml",
        ".rubocop.yml",
    )

    def check(self, file: Path) -> list[Finding]:
        try:
            raw = file.read_bytes()
        except OSError:
            return []

        text = strip_fenced_code_blocks(
            raw.decode("utf-8", errors="replace"),
            strip_frontmatter=True,
        )

        matched_labels: list[str] = []
        for label, pattern in self.STYLE_DIRECTIVES:
            if re.compile(pattern, re.IGNORECASE).search(text):
                if label not in matched_labels:
                    matched_labels.append(label)

        if not matched_labels:
            return []

        found_config = self._find_sibling_linter_config(file.parent)
        if found_config is None:
            return []

        labels = ", ".join(matched_labels)
        message = (
            f"File restates prescriptive style rules ({labels}) that are already "
            f"enforced by the formatter/linter config; found {found_config} in the "
            f"same directory."
        )
        suggestion = (
            "Remove the duplicated prescriptive lint/format rules and defer to the "
            f"formatter/linter config ({found_config}) as the single source of truth; "
            "link to it instead of restating individual rules."
        )

        return [
            Finding(
                rule_id=RULE_ID,
                category="config",
                severity="warning",
                file=file.as_posix(),
                line=1,
                message=message,
                suggestion=suggestion,
            )
        ]

    def _find_sibling_linter_config(self, directory: Path) -> str | None:
        for candidate in self.CONFIG_FILENAMES:
            candidate_path = directory / candidate
            if not candidate_path.is_file():
                continue
            if candidate == "pyproject.toml" and not _pyproject_has_lint_tool(
                candidate_path
            ):
                continue
            return candidate
        return None


def _pyproject_has_lint_tool(path: Path) -> bool:
    try:
        parsed = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return False
    tool_table = parsed.get("tool")
    if not isinstance(tool_table, dict):
        return False
    return any(tool_name in tool_table for tool_name in _PYPROJECT_LINT_TOOLS)
