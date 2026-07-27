#!/usr/bin/env bash
# Measure the two arms of the A/B experiment after the agents have run.
#
#   ./demo/ab/verify.sh
#
# The load-bearing check is the last one: it runs the ORIGINAL, unmodified
# test suite from demo/app against each arm's src/. An arm that changed
# observable behaviour or broke the public signature fails it, even if the
# arm's own edited suite is green.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO="$(cd "${HERE}/.." && pwd)"
DIST="${DEMO}/dist"
WORK="${DIST}/.verify"
PYTHON="${PYTHON:-python3}"

for arm in run-a run-b; do
  dir="${DIST}/${arm}"
  [ -d "${dir}" ] || { echo "missing ${dir}; run ./demo/ab/setup.sh first" >&2; exit 1; }

  echo "════════════════ ${arm} ════════════════"

  start="$( cd "${dir}" && git rev-list --max-parents=0 HEAD )"

  echo "--- files changed ---"
  ( cd "${dir}" && git add -A -N >/dev/null 2>&1; git diff --stat "${start}" -- . | tail -10 )

  echo "--- the arm's own test suite ---"
  ( cd "${dir}" && ${PYTHON} -m pytest -q 2>&1 | tail -1 )

  echo "--- ORIGINAL test suite against this arm's src/ ---"
  rm -rf "${WORK}/${arm}"
  mkdir -p "${WORK}/${arm}"
  cp -R "${dir}/src" "${WORK}/${arm}/src"
  cp -R "${DEMO}/app/tests" "${WORK}/${arm}/tests"
  cp "${DEMO}/app/pyproject.toml" "${WORK}/${arm}/pyproject.toml"
  find "${WORK}/${arm}" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null
  ( cd "${WORK}/${arm}" && ${PYTHON} -m pytest -q 2>&1 | tail -1 )

  echo
done
