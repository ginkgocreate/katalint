#!/usr/bin/env bash
# Materialise the two arms of the A/B experiment.
#
#   ./demo/ab/setup.sh
#
# Both arms start from an identical copy of demo/app. The only difference is
# which instruction set is dropped on top:
#
#   demo/dist/run-a/   demo/app + demo/before/  (unlinted instructions)
#   demo/dist/run-b/   demo/app + demo/after/   (katalint-clean instructions)
#
# Each arm is its own git repository so the agent's changes can be diffed.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO="$(cd "${HERE}/.." && pwd)"
DIST="${DEMO}/dist"

rm -rf "${DIST}/run-a" "${DIST}/run-b"
mkdir -p "${DIST}"

materialise() {
  local arm="$1" instructions="$2"
  local dest="${DIST}/${arm}"

  cp -R "${DEMO}/app" "${dest}"
  find "${dest}" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
  find "${dest}" -name '.pytest_cache' -type d -prune -exec rm -rf {} + 2>/dev/null || true

  cp "${DEMO}/${instructions}/CLAUDE.md" "${dest}/CLAUDE.md"
  mkdir -p "${dest}/docs/agent"
  cp -R "${DEMO}/${instructions}/docs/agent/." "${dest}/docs/agent/"

  ( cd "${dest}"
    git init -q
    git add -A
    git -c user.name=sandbox -c user.email=sandbox@example.com \
        commit -q -m "starting point"
  )

  echo "  ${arm}  <- demo/app + demo/${instructions}"
}

echo "materialising arms:"
materialise run-a before
materialise run-b after

echo
echo "identical source trees:"
if diff -r -q "${DIST}/run-a/src" "${DIST}/run-b/src" >/dev/null; then
  echo "  src/   identical"
else
  echo "  src/   DIFFERENT -- the experiment is invalid" >&2
  exit 1
fi
if diff -r -q "${DIST}/run-a/tests" "${DIST}/run-b/tests" >/dev/null; then
  echo "  tests/ identical"
else
  echo "  tests/ DIFFERENT -- the experiment is invalid" >&2
  exit 1
fi
