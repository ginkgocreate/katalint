from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from katalint.cli import app
from katalint.discovery import discover_targets
from katalint.rules._skill_frontmatter import parse_frontmatter
from katalint.rules.skill_bloat import SkillBloatRule
from katalint.rules.skill_metadata import SkillMetadataRule


def write_skill(root: Path, directory: str, content: str) -> Path:
    path = root / ".claude" / "skills" / directory / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


GOOD = (
    "---\n"
    "name: review-pr\n"
    "description: Review a pull request diff. Use when asked to review a PR.\n"
    "---\n"
    "# Review PR\n"
)


def test_discovery_classifies_skills(tmp_path: Path) -> None:
    write_skill(tmp_path, "review-pr", GOOD)
    (tmp_path / ".claude/skills/review-pr/reference.md").write_text("x\n", encoding="utf-8")
    nested = tmp_path / "pkg/.claude/skills/deploy/SKILL.md"
    nested.parent.mkdir(parents=True)
    nested.write_text(GOOD, encoding="utf-8")

    default = {t.path.as_posix(): t.kind for t in discover_targets(root=tmp_path)}
    assert default == {".claude/skills/review-pr/SKILL.md": "skill"}

    explicit = {t.path.as_posix(): t.kind for t in discover_targets([tmp_path / "pkg"], root=tmp_path)}
    assert explicit == {"pkg/.claude/skills/deploy/SKILL.md": "skill"}


def test_good_skill_has_no_findings(tmp_path: Path) -> None:
    path = write_skill(tmp_path, "review-pr", GOOD)
    assert SkillMetadataRule().check(path) == []
    assert SkillBloatRule().check(path) == []


def test_name_is_optional(tmp_path: Path) -> None:
    path = write_skill(tmp_path, "x", "---\ndescription: Do X. Use when X.\n---\n")
    assert SkillMetadataRule().check(path) == []


def test_missing_frontmatter(tmp_path: Path) -> None:
    path = write_skill(tmp_path, "x", "# Just a body\n")
    findings = SkillMetadataRule().check(path)
    assert [f.rule_id for f in findings] == ["KTL007"]
    assert "no YAML frontmatter" in findings[0].message


def test_unterminated_frontmatter_is_missing(tmp_path: Path) -> None:
    path = write_skill(tmp_path, "x", "---\ndescription: hi\n# body\n")
    assert len(SkillMetadataRule().check(path)) == 1


def test_missing_and_empty_description(tmp_path: Path) -> None:
    missing = write_skill(tmp_path, "a", "---\nname: a\n---\n")
    empty = write_skill(tmp_path, "b", "---\nname: b\ndescription: \"\"\n---\n")
    for path in (missing, empty):
        findings = SkillMetadataRule().check(path)
        assert len(findings) == 1
        assert "description" in findings[0].message


def test_block_scalar_description_counts(tmp_path: Path) -> None:
    path = write_skill(
        tmp_path,
        "x",
        "---\ndescription: >-\n  Does X.\n  Use when X.\nallowed-tools: Read\n---\n",
    )
    assert SkillMetadataRule().check(path) == []
    fm = parse_frontmatter(path.read_text(encoding="utf-8"))
    assert fm is not None
    assert fm.fields["description"] == "Does X. Use when X."


def test_description_length_boundary(tmp_path: Path) -> None:
    ok = write_skill(tmp_path, "a", f"---\ndescription: {'a' * 1024}\n---\n")
    long = write_skill(tmp_path, "b", f"---\ndescription: {'a' * 1025}\n---\n")
    assert SkillMetadataRule().check(ok) == []
    findings = SkillMetadataRule().check(long)
    assert len(findings) == 1
    assert "1025 characters" in findings[0].message
    assert findings[0].line == 2


def test_invalid_names(tmp_path: Path) -> None:
    for name in ["Review_PR", "-x", "x-", "a--b", "a" * 65]:
        path = write_skill(tmp_path, name.lower().strip("-") or "d", f"---\nname: {name}\ndescription: d\n---\n")
        findings = SkillMetadataRule().check(path)
        assert len(findings) == 1, name
        assert "is not 1-64" in findings[0].message


def test_name_directory_mismatch(tmp_path: Path) -> None:
    path = write_skill(tmp_path, "review-pr", "---\nname: pr-review\ndescription: d\n---\n")
    findings = SkillMetadataRule().check(path)
    assert len(findings) == 1
    assert "does not match its directory" in findings[0].message
    assert findings[0].line == 2


def test_bloat_boundary(tmp_path: Path) -> None:
    at = write_skill(tmp_path, "a", "line\n" * 500)
    over = write_skill(tmp_path, "b", "line\n" * 501)
    assert SkillBloatRule().check(at) == []
    findings = SkillBloatRule().check(over)
    assert [f.rule_id for f in findings] == ["KTL008"]


def test_config_rules_do_not_run_on_skills(tmp_path: Path) -> None:
    write_skill(tmp_path, "x", "---\ndescription: d\n---\n" + "line\n" * 300)
    from katalint.rules.base import load_rules

    kinds = {rule.id: rule.applies_to("skill") for rule in load_rules()}
    assert {rule_id for rule_id, applies in kinds.items() if applies} == {"KTL007", "KTL008"}
