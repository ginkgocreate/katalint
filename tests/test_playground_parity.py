"""Ensure demo/playground/index.html stays in sync with Python workflow rules."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from katalint.cli import _read_suppressed_rules
from katalint.rules.missing_acceptance import MissingAcceptanceCriteriaRule
from katalint.rules.missing_verification import MissingVerificationRule
from katalint.rules.scope_too_wide import ScopeTooWideRule


ROOT = Path(__file__).resolve().parents[1]
PLAYGROUND_DIR = ROOT / "demo" / "playground"


def test_playground_html_exists_and_has_ogp_without_platform_leftovers() -> None:
    html = (PLAYGROUND_DIR / "index.html").read_text(encoding="utf-8")
    assert 'property="og:title"' in html
    assert 'name="twitter:card"' in html
    assert 'name="claude:search"' not in html
    assert "window.claude" not in html


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_playground_js_rules_match_python_rules_and_suppressions(tmp_path: Path) -> None:
    cases = [
        "# Empty vague brief\nMake it nicer.\n- `src/**`\n",
        "---\ntype: task\n---\n# Clean task\n## 1. 達成条件:\n- ok\n## 2. 確認方法:\n- `vitest`\n",
        "# Everyday zentai\n## 完了条件\n- ok\n## 動作確認\n- ok\n画面全体のレイアウトを整える。\n",
        "# Repo zentai\n## 完了条件\n- ok\n## 動作確認\n- ok\nリポジトリ全体を見直す。\n",
        "# Negated pytest\n## 完了条件\n- ok\n今回はpytestは使わないでください。\n",
        "# Slash prose\n## Done When\n- ok\n## Test Plan\n- ok\nCI/CD and/or I/O before/after read/write on 2026/12/25.\n",
        "# JS frameworks\n## Done When\n- ok\n## Verification\n- ok\nCompare Node.js, Next.js, Vue.js, Nuxt.js, Three.js, Chart.js.\n",
        "# Six real files\n## Done When\n- ok\n## Verification\n- ok\n`a.py` `b.ts` `c.go` `d.rs` `e.rb` `f.java`\n",
        "# JSDoc & nested 4-backtick fence\n````markdown\n```bash\npytest\n```\n## 完了条件\n## 検証\nsrc/**\n````\nAdd `/** JSDoc */` to `a.ts`.\n",
        "# Japanese glob particle\n## 完了条件\n- ok\n## 検証\n- ok\n*.pyをすべて書き換える\n",
        "<!-- katalint-disable KTL101, KTL104: intentional -->\n# Suppressed\nsrc/**\nRun `bun test`.\n",
        "<!-- katalint-disable ALL: legacy -->\n# All suppressed\nsrc/**\n",
        "<!-- katalint-disable KTL101:   -->\n# Reason missing\nRun `pytest`.\n",
        "# Setext\n成功条件\n========\n- ok\nテスト方法\n----------\n- ok\n",
    ]

    in_json = tmp_path / "in.json"
    out_json = tmp_path / "out.json"
    in_json.write_text(json.dumps(cases), encoding="utf-8")

    subprocess.run(
        ["node", str(PLAYGROUND_DIR / "parity.mjs"), str(in_json), str(out_json)],
        check=True,
    )
    js_results = json.loads(out_json.read_text(encoding="utf-8"))

    r101 = MissingAcceptanceCriteriaRule()
    r102 = MissingVerificationRule()
    r104 = ScopeTooWideRule()

    probe = tmp_path / "probe.md"
    for text, js_res in zip(cases, js_results):
        probe.write_bytes(text.encode("utf-8"))
        supp = _read_suppressed_rules(probe)
        py_res = [
            False if ("ALL" in supp or "KTL101" in supp) else bool(r101.check(probe)),
            False if ("ALL" in supp or "KTL102" in supp) else bool(r102.check(probe)),
            False if ("ALL" in supp or "KTL104" in supp) else bool(r104.check(probe)),
        ]
        assert js_res == py_res, f"Parity mismatch for {text!r}: JS={js_res} PY={py_res}"
