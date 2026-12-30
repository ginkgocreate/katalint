from __future__ import annotations

from pathlib import Path
import re
from typing import ClassVar

from katalint.findings import Finding, FindingCategory, FindingSeverity
from katalint.rules._markdown import strip_fenced_code_blocks
from katalint.rules.base import Rule

RULE_ID = "KTL104"

# Strip inline JSDoc comments (`/** ... */`) without touching path globs (`src/**/*.py`).
_JSDOC_COMMENT_RE = re.compile(r"/\*\*(?!/)[^*\n]*(?:\*(?!/)[^*\n]*)*\*/")
_NUMERIC_SLASH_RE = re.compile(r"^\d+(?:/\d+)+$")

_EXTENSIONLESS_FILENAMES: frozenset[str] = frozenset(
    {
        "makefile",
        "dockerfile",
        "procfile",
        "gemfile",
        "rakefile",
        "justfile",
        "vagrantfile",
        "license",
        "changelog",
        "codeowners",
    }
)

# Proper-noun .js frameworks/runtimes that frequently appear capitalized in prose.
_JS_TECH_PROPER_NOUNS: frozenset[str] = frozenset(
    {
        "node.js",
        "next.js",
        "vue.js",
        "nuxt.js",
        "react.js",
        "express.js",
        "three.js",
        "chart.js",
        "d3.js",
        "nest.js",
        "solid.js",
        "alpine.js",
        "ember.js",
        "backbone.js",
        "moment.js",
        "day.js",
        "highlight.js",
        "prism.js",
        "mermaid.js",
        "bun.js",
        "deno.js",
        "electron.js",
        "p5.js",
        "babylon.js",
        "pixi.js",
        "anime.js",
        "hls.js",
        "video.js",
        "pdf.js",
        "zone.js",
        "core.js",
        "popper.js",
        "tippy.js",
        "fuse.js",
        "turf.js",
    }
)


class ScopeTooWideRule(Rule):
    id: ClassVar[str] = RULE_ID
    name: ClassVar[str] = "Scope Too Wide"
    category: ClassVar[FindingCategory] = "workflow"
    default_severity: ClassVar[FindingSeverity] = "warning"
    target_kinds: ClassVar[tuple[str, ...]] = ("task",)

    BROAD_GLOB_PATTERNS: ClassVar[tuple[str, ...]] = (
        # Recursive wildcard in a path-glob context (adjacent to "/").
        r"/\*\*|\*\*/",
        # Root-level *.ext wildcard using ASCII boundaries so adjacent Japanese
        # characters (e.g. `*.pyをすべて`) still trigger while `src/*.py` does not.
        r"(?<![A-Za-z0-9_/.\-*])\*\.[A-Za-z0-9]+(?![A-Za-z0-9_])",
    )

    REPO_WIDE_PHRASES: ClassVar[tuple[str, ...]] = (
        "entire codebase",
        "whole codebase",
        "the whole repo",
        "whole repository",
        "entire repository",
        "entire project",
        "whole project",
        "all files",
        "repo-wide",
        "repository-wide",
        "リポジトリ全体",
        "コードベース全体",
        "プロジェクト全体",
        "すべてのファイル",
        "全ファイル",
    )

    max_files_per_task: ClassVar[int] = 5
    configurable_options: ClassVar[dict[str, type]] = {
        "max_files_per_task": int,
    }

    KNOWN_CODE_EXTENSIONS: ClassVar[tuple[str, ...]] = (
        "py",
        "ts",
        "tsx",
        "js",
        "jsx",
        "mjs",
        "cjs",
        "go",
        "rs",
        "java",
        "rb",
        "css",
        "scss",
        "html",
        "json",
        "yaml",
        "yml",
        "toml",
        "md",
        "sh",
        "c",
        "cc",
        "cpp",
        "h",
        "hpp",
        "sql",
        "kt",
        "swift",
    )

    def check(self, file: Path) -> list[Finding]:
        try:
            text = file.read_text(encoding="utf-8")
        except OSError:
            return []

        prose = _JSDOC_COMMENT_RE.sub(
            " ",
            strip_fenced_code_blocks(text, strip_frontmatter=True),
        )

        reasons: list[str] = []

        broad_glob = self._find_broad_glob(prose)
        if broad_glob is not None:
            reasons.append(f"broad glob '{broad_glob}'")

        phrase = self._find_repo_wide_phrase(prose)
        if phrase is not None:
            reasons.append(f"repo-wide wording '{phrase}'")

        file_count = self._count_distinct_files(prose)
        if file_count > self.max_files_per_task:
            reasons.append(
                f"task names {file_count} files (limit {self.max_files_per_task})"
            )

        if not reasons:
            return []

        message = f"{file.name} scope is too wide: " + "; ".join(reasons) + "."
        return [
            Finding(
                rule_id=self.id,
                category=self.category,
                severity="warning",
                file=file.as_posix(),
                line=1,
                message=message,
                suggestion=(
                    "Split this task into smaller task packets, or name a "
                    "bounded set of files (5 or fewer) instead of a broad "
                    "glob or repo-wide wording."
                ),
            )
        ]

    # ---- helpers ----

    def _find_broad_glob(self, prose: str) -> str | None:
        for pattern in self.BROAD_GLOB_PATTERNS:
            match = re.search(pattern, prose)
            if match:
                return match.group(0)
        return None

    def _find_repo_wide_phrase(self, prose: str) -> str | None:
        lowered = prose.lower()
        for phrase in self.REPO_WIDE_PHRASES:
            is_cjk = any(ord(ch) > 0x2FFF for ch in phrase)
            needle = phrase if is_cjk else phrase.lower()
            haystack = prose if is_cjk else lowered
            if needle in haystack:
                return phrase
        return None

    def _count_distinct_files(self, prose: str) -> int:
        without_urls = re.sub(r"https?://\S+", "", prose)

        path_token_re = re.compile(
            r"(`?)([A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)+"
            r"|[A-Za-z0-9_\-]+\.(?:"
            + "|".join(self.KNOWN_CODE_EXTENSIONS)
            + r")(?![A-Za-z0-9]))(`?)"
        )

        distinct: set[str] = set()
        for match in path_token_re.finditer(without_urls):
            backticked = bool(match.group(1) and match.group(3))
            token = match.group(2).strip("`").strip(".,;:()[]")
            if not token:
                continue

            if "/" in token:
                if not self._looks_like_file_path(token, backticked=backticked):
                    continue
            elif (
                not backticked
                and token[0].isupper()
                and token.lower() in _JS_TECH_PROPER_NOUNS
            ):
                continue

            distinct.add(token)

        return len(distinct)

    def _looks_like_file_path(self, token: str, *, backticked: bool) -> bool:
        if _NUMERIC_SLASH_RE.match(token):
            return False
        if backticked:
            return True
        if token.startswith(("./", "../")):
            return True
        segments = token.split("/")
        last = segments[-1]
        if "." in last and not last.endswith("."):
            return True
        if last.lower() in _EXTENSIONLESS_FILENAMES:
            return True
        return False
