from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from katalint.discovery import TargetKind
from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules._markdown import collect_headings
from katalint.rules.base import Rule

RULE_ID = "KTL101"

_SUGGESTION = (
    "Add an acceptance-criteria section to this task packet. Use one of the "
    "accepted headings as a real Markdown heading: 'Acceptance Criteria', "
    "'Done When', 'Definition of Done', '完了条件', or '受け入れ条件', followed "
    "by a bulleted list of concrete, testable outcomes."
)


class MissingAcceptanceCriteriaRule(Rule):
    """KTL101 -- flag task packets that have no acceptance-criteria section."""

    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Missing Acceptance Criteria"
    category: ClassVar[FindingCategory] = "workflow"
    default_severity: ClassVar[FindingSeverity] = "error"
    target_kinds: ClassVar[tuple[TargetKind, ...] | None] = ("task",)

    ACCEPTED_HEADINGS: ClassVar[tuple[str, ...]] = (
        "Acceptance Criteria",
        "Done When",
        "Definition of Done",
        "Success Criteria",
        "Completion Criteria",
        "Expected Outcome",
        "Expected Outcomes",
        "完了条件",
        "受け入れ条件",
        "受入条件",
        "達成条件",
        "成功条件",
    )

    def check(self, file: Path) -> list[Finding]:
        try:
            text = file.read_bytes().decode("utf-8", errors="replace")
        except OSError:
            return []

        accepted = {heading.strip().casefold() for heading in self.ACCEPTED_HEADINGS}
        for heading in collect_headings(text, normalize=True):
            if heading.casefold() in accepted:
                return []

        return [
            Finding(
                rule_id=RULE_ID,
                category="workflow",
                severity="error",
                file=file.as_posix(),
                line=1,
                message=(
                    f"Task packet '{file.as_posix()}' has no acceptance criteria "
                    "section; add one of the accepted acceptance-criteria headings."
                ),
                suggestion=_SUGGESTION,
            )
        ]
