"""Shared dependency-free Markdown helpers for deterministic rule checks."""

from __future__ import annotations

from collections.abc import Iterator
import re

_FENCE_OPEN_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$")
_SETEXT_UNDERLINE_RE = re.compile(r"^[ \t]{0,3}(={2,}|-{2,})[ \t]*$")
_HEADING_PREFIX_NUMBER_RE = re.compile(
    r"^(?:step\s+\d+\s*[:.)\-]\s*|\(?\d+\)?\s*[.:)\-]\s*|[①-⑳]\s*)",
    re.IGNORECASE,
)


def strip_frontmatter_lines(lines: list[str]) -> tuple[list[str], int]:
    """Return ``(remaining_lines, start_line_1_based)`` after closed YAML frontmatter."""
    if not lines or lines[0].strip() != "---":
        return lines, 1

    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[index + 1 :], index + 2

    return lines, 1


def iter_markdown_lines_with_fence(
    text: str,
) -> Iterator[tuple[int, str, bool, str | None]]:
    """Yield ``(line_no, raw_line, is_fenced, fence_lang)`` handling 3+ fences.

    ``fence_lang`` is ``None`` outside fenced blocks and on opening/closing fence
    delimiter lines themselves; inside a fenced block it is the lowercased first
    token of the opening fence's info string (or ``""`` when untagged).
    """
    open_char: str | None = None
    open_len = 0
    fence_lang = ""

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        match = _FENCE_OPEN_RE.match(raw_line)
        if open_char is None:
            if match is not None:
                marker, rest = match.group(1), match.group(2)
                if marker[0] == "`" and "`" in rest:
                    yield line_no, raw_line, False, None
                    continue
                open_char = marker[0]
                open_len = len(marker)
                info_tokens = rest.strip().split()
                fence_lang = info_tokens[0].lower() if info_tokens else ""
                yield line_no, raw_line, True, None
                continue
            yield line_no, raw_line, False, None
            continue

        if (
            match is not None
            and match.group(1)[0] == open_char
            and len(match.group(1)) >= open_len
            and match.group(2).strip() == ""
        ):
            open_char = None
            open_len = 0
            fence_lang = ""
            yield line_no, raw_line, True, None
            continue

        yield line_no, raw_line, True, fence_lang


def iter_markdown_lines(text: str) -> Iterator[tuple[int, str, bool]]:
    """Yield ``(line_no, raw_line, is_fenced)`` handling 3+ backtick/tilde fences."""
    for line_no, raw_line, is_fenced, _ in iter_markdown_lines_with_fence(text):
        yield line_no, raw_line, is_fenced


def strip_fenced_code_blocks(
    text: str,
    *,
    strip_frontmatter: bool = False,
    keep_blank_lines: bool = False,
) -> str:
    """Remove fenced code blocks (and optionally YAML frontmatter) from Markdown."""
    raw_lines = text.splitlines()
    start_offset = 1
    if strip_frontmatter:
        raw_lines, start_offset = strip_frontmatter_lines(raw_lines)
        working_text = "\n".join(raw_lines)
    else:
        working_text = text

    out: list[str] = []
    if strip_frontmatter and keep_blank_lines and start_offset > 1:
        out.extend("" for _ in range(start_offset - 1))

    for _, raw_line, is_fenced in iter_markdown_lines(working_text):
        if is_fenced:
            if keep_blank_lines:
                out.append("")
        else:
            out.append(raw_line)
    return "\n".join(out)


def normalize_heading_text(raw_heading: str) -> str:
    """Normalize a Markdown heading title for deterministic section matching.

    Strips surrounding whitespace, optional closing ATX ``#`` runs, optional
    leading numbering (``1. ``, ``2) ``, ``① ``), and trailing colons (``:``/``：``).
    """
    heading = raw_heading.strip().rstrip("#").strip()
    heading = _HEADING_PREFIX_NUMBER_RE.sub("", heading).strip()
    heading = heading.rstrip(":：").strip()
    return heading


def collect_headings(text: str, *, normalize: bool = True) -> list[str]:
    """Return Markdown ATX and Setext heading titles outside code fences."""
    raw_lines = text.splitlines()
    body_lines, _ = strip_frontmatter_lines(raw_lines)
    prose_entries = list(iter_markdown_lines("\n".join(body_lines)))

    headings: list[str] = []
    prev_prose_line: str | None = None

    for _, raw_line, is_fenced in prose_entries:
        if is_fenced:
            prev_prose_line = None
            continue

        stripped = raw_line.strip()
        if not stripped:
            prev_prose_line = None
            continue

        if stripped.startswith("#"):
            idx = 0
            while idx < len(stripped) and stripped[idx] == "#":
                idx += 1
            rest = stripped[idx:]
            if idx <= 6 and (not rest or rest[0].isspace()):
                title = normalize_heading_text(rest) if normalize else rest.strip().rstrip("#").strip()
                if title:
                    headings.append(title)
                prev_prose_line = None
                continue

        if (
            prev_prose_line is not None
            and _SETEXT_UNDERLINE_RE.match(raw_line) is not None
        ):
            title = (
                normalize_heading_text(prev_prose_line)
                if normalize
                else prev_prose_line.strip()
            )
            if title:
                headings.append(title)
            prev_prose_line = None
            continue

        # Candidate first line of a 2-line Setext heading (exclude list items / blockquotes / tables).
        if not stripped.startswith(("-", "*", "+", ">", "|")):
            prev_prose_line = stripped
        else:
            prev_prose_line = None

    return headings
