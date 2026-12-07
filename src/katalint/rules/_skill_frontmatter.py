"""Minimal, dependency-free reader for SKILL.md YAML frontmatter.

Only the subset skills use in practice is supported: top-level ``key: value``
pairs, quoted scalars, block scalars (``|``/``>`` with optional chomping), and
plain scalars continued on indented lines. Nested mappings are skipped.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:(.*)$")


@dataclass(frozen=True)
class Frontmatter:
    fields: dict[str, str]
    lines: dict[str, int]
    end_line: int  # 1-based line of the closing `---`


def parse_frontmatter(text: str) -> Frontmatter | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None

    fields: dict[str, str] = {}
    key_lines: dict[str, int] = {}
    current: str | None = None
    block: str | None = None  # "|" or ">" when collecting a block scalar
    parts: list[str] = []

    def flush() -> None:
        if current is None:
            return
        joiner = "\n" if block == "|" else " "
        fields[current] = joiner.join(part for part in parts if part).strip()

    for index, raw in enumerate(lines[1:], start=2):
        if raw.strip() == "---":
            flush()
            return Frontmatter(fields=fields, lines=key_lines, end_line=index)

        indented = raw[:1] in {" ", "\t"}
        if indented or not raw.strip():
            if current is not None:
                parts.append(raw.strip())
            continue

        match = _KEY_RE.match(raw)
        if match is None:
            continue

        flush()
        current = match.group(1)
        key_lines[current] = index
        value = match.group(2).strip()
        block = None
        parts = []
        if value[:1] in {"|", ">"} and value.rstrip("+-0123456789") in {"|", ">"}:
            block = value[0]
        else:
            parts.append(_unquote(value))

    return None  # unterminated frontmatter


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value
