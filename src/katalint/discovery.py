from dataclasses import dataclass
from pathlib import Path
import re
from typing import Literal, Sequence


TargetKind = Literal["config", "skill", "task", "handoff", "unknown"]

CONFIG_FILES = {"AGENTS.md", "AGENTS.override.md", "CLAUDE.md"}
DEFAULT_TARGET_PATTERNS = (
    "AGENTS.md",
    "AGENTS.override.md",
    "CLAUDE.md",
    ".claude/agents/*.md",
    ".claude/skills/*/SKILL.md",
    ".agent/tasks/**/*.md",
    "docs/agent/tasks/**/*.md",
    ".agent/handoffs/**/*.md",
    "docs/agent/handoffs/**/*.md",
)
IGNORE_DIR_NAMES = {"vendor", "node_modules", ".git", "dist", "build"}
FRONTMATTER_TYPE_RE = re.compile(r"^type\s*:\s*[\"']?([A-Za-z_-]+)[\"']?\s*$")


@dataclass(frozen=True)
class Target:
    path: Path
    kind: TargetKind


def discover_targets(
    paths: Sequence[Path] | None = None,
    root: Path | None = None,
) -> list[Target]:
    base = (root or Path.cwd()).resolve()
    candidates = _explicit_candidates(paths, base) if paths is not None else _default_candidates(base)
    targets: dict[str, Target] = {}

    for candidate in candidates:
        absolute_path = candidate.resolve()
        try:
            relative_path = absolute_path.relative_to(base)
        except ValueError:
            continue

        if _is_ignored(relative_path):
            continue

        target = Target(path=relative_path, kind=classify_target(absolute_path, relative_path))
        targets[target.path.as_posix()] = target

    return [targets[key] for key in sorted(targets)]


# Directory prefixes that hold workflow documents (task packets / handoffs).
# A file under one of these keeps PR-1's frontmatter-driven classification and
# is never reclassified as config purely because of its basename.
TASK_PATH_PREFIXES = (
    ".agent/tasks/",
    "docs/agent/tasks/",
)
HANDOFF_PATH_PREFIXES = (
    ".agent/handoffs/",
    "docs/agent/handoffs/",
)
WORKFLOW_PATH_PREFIXES = TASK_PATH_PREFIXES + HANDOFF_PATH_PREFIXES


def _workflow_kind_from_path(relative_path: Path) -> TargetKind | None:
    posix = relative_path.as_posix()
    if any(posix.startswith(prefix) for prefix in TASK_PATH_PREFIXES):
        return "task"
    if any(posix.startswith(prefix) for prefix in HANDOFF_PATH_PREFIXES):
        return "handoff"
    return None


def classify_target(absolute_path: Path, relative_path: Path) -> TargetKind:
    # Classification is location-first, which resolves the tension between a
    # config basename and a `type:` frontmatter cleanly:
    #   1. Under a workflow directory -> honour explicit `type: task|handoff`
    #      frontmatter first; keep unterminated frontmatter, non-workflow
    #      frontmatter types, README.md, and config-named basenames as unknown;
    #      otherwise infer task/handoff from the workflow directory.
    #   2. A skill or config file by path/basename anywhere else -> skill/config.
    #   3. Otherwise -> honour an explicit task/handoff frontmatter, else unknown.
    workflow_dir_kind = _workflow_kind_from_path(relative_path)
    if workflow_dir_kind is not None:
        status, frontmatter_type = _read_frontmatter_status(absolute_path)
        if status == "unterminated":
            return "unknown"
        if frontmatter_type in {"task", "handoff"}:
            return frontmatter_type
        if frontmatter_type is not None:
            return "unknown"
        if (
            relative_path.name in CONFIG_FILES
            or relative_path.name.lower() == "readme.md"
        ):
            return "unknown"
        return workflow_dir_kind

    if _is_skill_path(relative_path):
        return "skill"

    if _is_config_path(relative_path):
        return "config"

    _, frontmatter_type = _read_frontmatter_status(absolute_path)
    return frontmatter_type if frontmatter_type in {"task", "handoff"} else "unknown"


def _default_candidates(root: Path) -> list[Path]:
    candidates: list[Path] = []
    for pattern in DEFAULT_TARGET_PATTERNS:
        candidates.extend(path for path in root.glob(pattern) if path.is_file())
    return candidates


def _explicit_candidates(paths: Sequence[Path], root: Path) -> list[Path]:
    candidates: list[Path] = []
    for path in paths:
        absolute_path = path if path.is_absolute() else root / path
        if absolute_path.is_dir():
            candidates.extend(item for item in absolute_path.rglob("*.md") if item.is_file())
        elif absolute_path.is_file():
            candidates.append(absolute_path)
    return candidates


def _is_config_path(relative_path: Path) -> bool:
    # Config files are identified by basename at any depth, so an explicitly
    # passed path (e.g. `katalint check pkg/AGENTS.md`) or a nested config file
    # surfaced by a directory scan is classified as config, not unknown. Default
    # discovery only ever surfaces root-level config + .claude/agents via its
    # glob patterns, so this basename rule does not widen the default scan.
    if relative_path.name in CONFIG_FILES:
        return True

    # Subagent definitions: a `.md` that is a DIRECT child of a `.claude/agents`
    # directory (matches the documented `.claude/agents/*.md` glob). The
    # `.claude/agents` pair may sit under a nested-repo prefix, but files in
    # deeper subdirectories are not subagent definitions.
    parent = relative_path.parent
    return (
        relative_path.suffix == ".md"
        and parent.name == "agents"
        and parent.parent.name == ".claude"
    )


def _is_skill_path(relative_path: Path) -> bool:
    # Claude Code skills: `.claude/skills/<skill-name>/SKILL.md`. The pair may
    # sit under a nested-repo prefix (Claude Code loads nested skills too).
    skill_dir = relative_path.parent
    skills_dir = skill_dir.parent
    return (
        relative_path.name == "SKILL.md"
        and skills_dir.name == "skills"
        and skills_dir.parent.name == ".claude"
    )


def _read_frontmatter_status(
    path: Path,
) -> tuple[Literal["missing", "closed", "unterminated"], str | None]:
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return "missing", None

    if not lines or lines[0].strip() != "---":
        return "missing", None

    found_type: str | None = None
    for line in lines[1:]:
        stripped = line.strip()
        if stripped == "---":
            return "closed", found_type

        if found_type is None:
            match = FRONTMATTER_TYPE_RE.match(stripped)
            if match:
                found_type = match.group(1).lower()

    return "unterminated", None


def _read_frontmatter_type(path: Path) -> str | None:
    _, found_type = _read_frontmatter_status(path)
    return found_type


def _is_ignored(relative_path: Path) -> bool:
    return any(part in IGNORE_DIR_NAMES for part in relative_path.parts)
