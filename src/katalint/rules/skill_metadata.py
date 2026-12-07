from __future__ import annotations

from pathlib import Path
import re
from typing import ClassVar

from katalint.discovery import TargetKind
from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules._skill_frontmatter import parse_frontmatter
from katalint.rules.base import Rule

RULE_ID = "KTL007"

# Agent Skills specification (agentskills.io/specification): 1-64 chars,
# lowercase alphanumerics and single hyphens, no leading/trailing hyphen.
_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_MAX_NAME_CHARS = 64


class SkillMetadataRule(Rule):
    """KTL007 -- flag SKILL.md frontmatter that agents cannot route on."""

    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Skill Metadata"
    category: ClassVar[FindingCategory] = "config"
    default_severity: ClassVar[FindingSeverity] = "warning"
    target_kinds: ClassVar[tuple[TargetKind, ...]] = ("skill",)

    max_description_chars: ClassVar[int] = 1024
    configurable_options: ClassVar[dict[str, type]] = {
        "max_description_chars": int,
    }

    def check(self, file: Path) -> list[Finding]:
        try:
            text = file.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return []

        frontmatter = parse_frontmatter(text)
        if frontmatter is None:
            return [
                self._finding(
                    file,
                    1,
                    "SKILL.md has no YAML frontmatter, so the agent has no "
                    "description to decide when to load this skill.",
                    "Start the file with a '---' block containing at least a "
                    "'description:' that says what the skill does and when to use it.",
                )
            ]

        findings: list[Finding] = []
        description = frontmatter.fields.get("description", "")
        if not description:
            line = frontmatter.lines.get("description", 1)
            findings.append(
                self._finding(
                    file,
                    line,
                    "SKILL.md frontmatter has no non-empty 'description'.",
                    "Add a 'description:' stating what the skill does and when "
                    "to use it, with the keywords a request would contain.",
                )
            )
        elif len(description) > self.max_description_chars:
            findings.append(
                self._finding(
                    file,
                    frontmatter.lines["description"],
                    f"Skill description is {len(description)} characters. "
                    f"The Agent Skills limit is {self.max_description_chars}.",
                    "Lead with the key use case and move detail into the "
                    "SKILL.md body, which is only loaded when the skill runs.",
                )
            )

        if "name" in frontmatter.fields:
            name = frontmatter.fields["name"]
            line = frontmatter.lines["name"]
            directory = file.resolve().parent.name
            if len(name) > _MAX_NAME_CHARS or not _NAME_RE.match(name):
                findings.append(
                    self._finding(
                        file,
                        line,
                        f"Skill name '{name}' is not 1-{_MAX_NAME_CHARS} lowercase "
                        "letters, digits, and single hyphens.",
                        "Rename the skill, e.g. 'review-pr', so it is portable "
                        "across agents that follow the Agent Skills specification.",
                    )
                )
            elif name != directory:
                findings.append(
                    self._finding(
                        file,
                        line,
                        f"Skill name '{name}' does not match its directory "
                        f"'{directory}'.",
                        "Make the 'name' field and the skill directory name "
                        "identical, or drop 'name' to inherit the directory name.",
                    )
                )

        return findings

    def _finding(self, file: Path, line: int, message: str, suggestion: str) -> Finding:
        return Finding(
            rule_id=self.id,
            category=self.category,
            severity=self.default_severity,
            file=file.as_posix(),
            line=line,
            message=message,
            suggestion=suggestion,
        )
