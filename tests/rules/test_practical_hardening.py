"""Regression tests for real-world practical edge cases across rules and CLI."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess

import pytest
from typer.testing import CliRunner

from katalint.cli import app
from katalint.discovery import discover_targets
from katalint.rules.blind_references import BlindReferencesRule
from katalint.rules.init_fossilization import InitFossilizationRule
from katalint.rules.lint_leakage import LintLeakageRule
from katalint.rules.missing_acceptance import MissingAcceptanceCriteriaRule
from katalint.rules.missing_handoff import MissingHandoffFieldsRule
from katalint.rules.missing_verification import MissingVerificationRule
from katalint.rules.scope_too_wide import ScopeTooWideRule


runner = CliRunner()


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


# --- Discovery & CLI unknown-target feedback ---


def test_workflow_dir_non_workflow_frontmatter_type_stays_unknown(tmp_path: Path) -> None:
    note = _write(
        tmp_path / "docs/agent/tasks/template.md",
        "---\ntype: template\n---\n# Task Template\n",
    )
    targets = discover_targets(paths=[note], root=tmp_path)
    assert {t.path.as_posix(): t.kind for t in targets} == {
        "docs/agent/tasks/template.md": "unknown"
    }


def test_explicit_unknown_file_emits_stderr_warning_without_polluting_json(
    tmp_path: Path, monkeypatch
) -> None:
    _write(tmp_path / "brief.md", "# Refactor checkout\nMake it nicer.\n")
    monkeypatch.chdir(tmp_path)

    result = runner.invoke(
        app, ["check", "brief.md", "--format", "json"], catch_exceptions=False
    )

    assert result.exit_code == 0
    assert json.loads(result.stdout) == []
    assert "brief.md" in result.stderr
    assert "unknown" in result.stderr.lower()


def test_explicit_directory_scan_does_not_warn_on_incidental_unknown_markdown(
    tmp_path: Path, monkeypatch
) -> None:
    _write(tmp_path / "docs/notes.md", "# Notes\n")
    monkeypatch.chdir(tmp_path)

    result = runner.invoke(
        app, ["check", "docs", "--format", "json"], catch_exceptions=False
    )

    assert result.exit_code == 0
    assert json.loads(result.stdout) == []
    assert result.stderr == ""


# --- Shared Markdown fence & heading normalization ---


def test_four_backtick_outer_fence_hides_nested_headings_in_ktl101_102_103(
    tmp_path: Path,
) -> None:
    task = _write(
        tmp_path / "task.md",
        "# Write docs\n\n"
        "````markdown\n"
        "```bash\n"
        "pytest\n"
        "```\n"
        "## 完了条件\n"
        "## 検証\n"
        "````\n",
    )
    assert len(MissingAcceptanceCriteriaRule().check(task)) == 1
    assert len(MissingVerificationRule().check(task)) == 1

    handoff = _write(
        tmp_path / "handoff.md",
        "# Handoff\n\n"
        "````markdown\n"
        "```\n"
        "sample\n"
        "```\n"
        "## Changed Files\n"
        "## Commands Run\n"
        "## Test Results\n"
        "## Remaining Risks\n"
        "## Next Action\n"
        "````\n",
    )
    assert len(MissingHandoffFieldsRule().check(handoff)) == 5


def test_numbered_and_colon_headings_and_setext_are_recognized(tmp_path: Path) -> None:
    task = _write(
        tmp_path / "task.md",
        "# Task\n\n"
        "## 1. 達成条件：\n- ok\n\n"
        "2) 確認方法:\n-----------\n- 画面を確認\n",
    )
    assert MissingAcceptanceCriteriaRule().check(task) == []
    assert MissingVerificationRule().check(task) == []

    handoff = _write(
        tmp_path / "handoff.md",
        "---\ntype: handoff\n---\n"
        "# Handoff\n"
        "## 1. Files Changed:\n- a.py\n"
        "## 2. Commands Run:\n- pytest\n"
        "## 3. Test Results:\n- pass\n"
        "## 4. Risks:\n- none\n"
        "## 5. Next Steps:\n- merge\n",
    )
    assert MissingHandoffFieldsRule().check(handoff) == []


# --- KTL104 (Scope Too Wide) practical false-positive / false-negative fixes ---


@pytest.mark.parametrize(
    "body",
    [
        "# UI調整\n画面全体のフォントサイズを16pxに揃え、カード全体の余白を整える。\n",
        "# Fix typo\nFix typo in `src/login.py`. Leave everything else untouched.\n",
        "# Stability\nEverything works except password reset in `src/reset.py`.\n",
        "# Metrics\nImprove CI/CD and/or I/O latency; compare before/after read/write on 2026/12/25.\n",
        "# Migration\nCompare Node.js, Next.js, Vue.js, Nuxt.js, Three.js, and Chart.js.\n",
        "# Docs\nAdd `/** JSDoc */` comments to `src/utils.ts`.\n",
        "# Config\n```json\n{\"include\": [\"src/**\"]}\n```\nUpdate `tsconfig.json`.\n",
    ],
)
def test_ktl104_does_not_false_positive_on_everyday_prose(
    tmp_path: Path, body: str
) -> None:
    task = _write(tmp_path / "task.md", body)
    assert ScopeTooWideRule().check(task) == []


@pytest.mark.parametrize(
    ("body", "expected_fragment"),
    [
        ("# Task\nリポジトリ全体を見直してください。\n", "repo-wide wording"),
        ("# Task\nコードベース全体のロガーを置換する。\n", "repo-wide wording"),
        ("# Task\n*.pyをすべて書き換えてください。\n", "broad glob '*.py'"),
        ("# Task\nすべての*.tsを対象にする。\n", "broad glob '*.ts'"),
    ],
)
def test_ktl104_catches_real_japanese_repo_wide_phrases_and_globs(
    tmp_path: Path, body: str, expected_fragment: str
) -> None:
    task = _write(tmp_path / "task.md", body)
    findings = ScopeTooWideRule().check(task)
    assert len(findings) == 1
    assert expected_fragment in findings[0].message


# --- KTL102 (Missing Verification) modern commands, headings, and negation ---


@pytest.mark.parametrize(
    "snippet",
    [
        "## 確認方法\n- ブラウザで決済画面を確認する",
        "## 動作確認\n- ログインできること",
        "## テスト\n- 単体テスト追加",
        "Run `vitest run`.",
        "Run `npx jest`.",
        "Run `bun test`.",
        "Run `npx playwright test`.",
        "Run `uv run ruff check`.",
        "Run `uv run mypy src`.",
        "Run `bundle exec rspec`.",
        "Run `dotnet test`.",
        "Run `swift test`.",
        "Run `flutter test`.",
        "Run `deno test`.",
    ],
)
def test_ktl102_recognizes_practical_headings_and_modern_commands(
    tmp_path: Path, snippet: str
) -> None:
    task = _write(tmp_path / "task.md", f"# Task\n\n{snippet}\n")
    assert MissingVerificationRule().check(task) == []


@pytest.mark.parametrize(
    "negated",
    [
        "# Task\n今回はpytestは使わないでください。\n",
        "# Task\nDo not run pytest on this environment.\n",
    ],
)
def test_ktl102_does_not_credit_negated_prose_mention(
    tmp_path: Path, negated: str
) -> None:
    task = _write(tmp_path / "task.md", negated)
    assert len(MissingVerificationRule().check(task)) == 1


# --- KTL004 (Init Fossilization) brand-new file in mature repo ---


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


def test_ktl004_does_not_flag_brand_new_agents_md_added_to_mature_repo(
    tmp_path: Path,
) -> None:
    _git(tmp_path, "init", "-b", "main")
    for idx in range(12):
        _write(tmp_path / f"f{idx}.py", f"X = {idx}\n")
        _git(tmp_path, "add", ".")
        _git(
            tmp_path,
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@e.invalid",
            "commit",
            "-m",
            f"c{idx}",
        )

    agents = _write(tmp_path / "AGENTS.md", "# Fresh guidance\n")
    _git(tmp_path, "add", ".")
    _git(
        tmp_path,
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@e.invalid",
        "commit",
        "-m",
        "add AGENTS.md",
    )

    # Just added: 0 commits after AGENTS.md -> must NOT be flagged as fossilized.
    assert InitFossilizationRule().check(agents) == []

    # After 7 more commits without touching AGENTS.md -> now genuinely fossilized.
    for idx in range(12, 19):
        _write(tmp_path / f"f{idx}.py", f"X = {idx}\n")
        _git(tmp_path, "add", ".")
        _git(
            tmp_path,
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@e.invalid",
            "commit",
            "-m",
            f"c{idx}",
        )

    assert len(InitFossilizationRule().check(agents)) == 1


# --- KTL002 (Lint Leakage) & KTL003 (Blind References) ---


def test_ktl002_ignores_csv_quotes_zero_spaces_and_bare_pyproject(
    tmp_path: Path,
) -> None:
    agents = _write(
        tmp_path / "AGENTS.md",
        "# Guide\nEscape double quotes in CSV exports. Slugs must contain 0 spaces.\n",
    )
    _write(tmp_path / ".prettierrc", "{}\n")
    assert LintLeakageRule().check(agents) == []

    # Prescriptive style text next to a pyproject.toml WITHOUT any linter/formatter tool
    style_agents = _write(
        tmp_path / "sub/AGENTS.md",
        "# Guide\nUse 4 spaces for indentation.\n",
    )
    _write(tmp_path / "sub/pyproject.toml", '[project]\nname = "pkg"\n')
    assert LintLeakageRule().check(style_agents) == []


def test_ktl002_detects_japanese_directives_and_modern_linter_configs(
    tmp_path: Path,
) -> None:
    agents = _write(
        tmp_path / "AGENTS.md",
        "# ガイド\nインデントはスペース2つ、文字列はシングルクォートを使用すること。\n",
    )
    _write(tmp_path / "biome.json", "{}\n")
    findings = LintLeakageRule().check(agents)
    assert len(findings) == 1
    assert "biome.json" in findings[0].message


def test_ktl003_ignores_japanese_existing_tests_and_code_fences_but_flags_below_heading(
    tmp_path: Path,
) -> None:
    clean = _write(
        tmp_path / "AGENTS.md",
        "# ガイド\n\nリファクタリング時は既存のテストを壊さないよう注意する。\n\n"
        "```text\n既存のやり方\n```\n",
    )
    assert BlindReferencesRule().check(clean) == []

    bad = _write(
        tmp_path / "CLAUDE.md",
        "## Coding style\nFollow the existing pattern.\n\n新規画面も既存のやり方に従うこと。\n",
    )
    findings = BlindReferencesRule().check(bad)
    assert [f.line for f in findings] == [2, 4]
