from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from katalint.discovery import TargetKind
from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules.base import Rule

RULE_ID = "KTL008"


class SkillBloatRule(Rule):
    """KTL008 -- flag SKILL.md files longer than the recommended 500 lines."""

    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Skill Bloat"
    category: ClassVar[FindingCategory] = "config"
    default_severity: ClassVar[FindingSeverity] = "warning"
    target_kinds: ClassVar[tuple[TargetKind, ...]] = ("skill",)

    max_lines: ClassVar[int] = 500
    configurable_options: ClassVar[dict[str, type]] = {"max_lines": int}

    def check(self, file: Path) -> list[Finding]:
        try:
            text = file.read_bytes().decode("utf-8", errors="replace")
        except OSError:
            return []

        line_count = len(text.splitlines())
        if line_count <= self.max_lines:
            return []

        return [
            Finding(
                rule_id=self.id,
                category=self.category,
                severity=self.default_severity,
                file=file.as_posix(),
                line=1,
                message=(
                    f"SKILL.md has {line_count} lines. Recommended default is "
                    f"{self.max_lines} lines or fewer."
                ),
                suggestion=(
                    "Keep SKILL.md to the steps the agent always needs and move "
                    "reference material into sibling files it can read on demand."
                ),
            )
        ]
