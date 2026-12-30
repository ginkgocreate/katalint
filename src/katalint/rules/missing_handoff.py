from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from katalint.discovery import TargetKind
from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules._markdown import collect_headings
from katalint.rules.base import Rule

RULE_ID = "KTL103"


class MissingHandoffFieldsRule(Rule):
    """KTL103 -- flag handoff documents missing one or more required fields."""

    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Missing Handoff Fields"
    category: ClassVar[FindingCategory] = "workflow"
    default_severity: ClassVar[FindingSeverity] = "error"
    target_kinds: ClassVar[tuple[TargetKind, ...]] = ("handoff",)

    # (field_label, accepted_heading_aliases) in the required order.
    required_fields: ClassVar[tuple[tuple[str, frozenset[str]], ...]] = (
        (
            "Changed Files",
            frozenset(
                {
                    "Changed Files",
                    "Files Changed",
                    "Modified Files",
                    "変更ファイル",
                    "変更したファイル",
                    "対象ファイル",
                }
            ),
        ),
        (
            "Commands Run",
            frozenset(
                {
                    "Commands Run",
                    "Commands Executed",
                    "Verification Commands",
                    "実行コマンド",
                    "実行したコマンド",
                    "検証コマンド",
                }
            ),
        ),
        (
            "Test Results",
            frozenset(
                {
                    "Test Results",
                    "Verification Results",
                    "Tests",
                    "テスト結果",
                    "検証結果",
                }
            ),
        ),
        (
            "Remaining Risks",
            frozenset(
                {
                    "Remaining Risks",
                    "Residual Risks",
                    "Open Risks",
                    "Known Risks",
                    "Risks",
                    "残リスク",
                    "残存リスク",
                    "リスク",
                    "懸念点",
                }
            ),
        ),
        (
            "Next Action",
            frozenset(
                {
                    "Next Action",
                    "Next Actions",
                    "Next Steps",
                    "Next Step",
                    "Follow-up",
                    "次のアクション",
                    "次アクション",
                    "次のステップ",
                    "今後の対応",
                }
            ),
        ),
    )

    def check(self, file: Path) -> list[Finding]:
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return []

        present_headings = {
            heading.casefold() for heading in collect_headings(text, normalize=True)
        }

        findings: list[Finding] = []
        for label, aliases in self.required_fields:
            is_present = any(
                alias.casefold() in present_headings for alias in aliases
            )
            if is_present:
                continue

            alternates = sorted(alias for alias in aliases if alias != label)
            alt_form = alternates[0] if alternates else label
            findings.append(
                Finding(
                    rule_id=RULE_ID,
                    category="workflow",
                    severity="error",
                    file=file.as_posix(),
                    line=1,
                    message=(
                        f"Handoff document is missing the required "
                        f"'{label}' section."
                    ),
                    suggestion=(
                        f"Add a '## {label}' (or '{alt_form}') section "
                        f"documenting the missing {label} handoff details."
                    ),
                )
            )

        return findings
