#!/usr/bin/env bash
# Materialise the arms of the A/B experiment.
#
#   ./demo/ab/setup.sh          # 3 replicates per arm (default)
#   REPLICATES=1 ./demo/ab/setup.sh
#
# Every replicate starts from an identical copy of demo/app. The only
# difference between the arms is which instruction set is dropped on top:
#
#   demo/dist/run-a1 .. run-aN   demo/app + demo/before/  (unlinted)
#   demo/dist/run-b1 .. run-bN   demo/app + demo/after/   (katalint-clean)
#
# Each replicate is its own git repository so the agent's changes can be
# diffed against a known starting point.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO="$(cd "${HERE}/.." && pwd)"
DIST="${DEMO}/dist"
REPLICATES="${REPLICATES:-3}"

mkdir -p "${DIST}"

materialise() {
  local arm="$1" instructions="$2"
  local dest="${DIST}/${arm}"

  rm -rf "${dest}"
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

echo "materialising ${REPLICATES} replicate(s) per arm:"
for i in $(seq 1 "${REPLICATES}"); do
  materialise "run-a${i}" before
  materialise "run-b${i}" after
done

echo
echo "checking every replicate is byte-identical to demo/app:"
fail=0
for i in $(seq 1 "${REPLICATES}"); do
  for arm in "run-a${i}" "run-b${i}"; do
    for tree in src tests; do
      if ! diff -r -q -x __pycache__ -x .pytest_cache \
           "${DEMO}/app/${tree}" "${DIST}/${arm}/${tree}" >/dev/null; then
        echo "  ${arm}/${tree}  DIFFERS from demo/app -- the experiment is invalid" >&2
        fail=1
      fi
    done
  done
done
[ "${fail}" -eq 0 ] || exit 1
echo "  all src/ and tests/ trees identical"

echo
echo "instruction sets differ as intended:"
for arm in "run-a1" "run-b1"; do
  printf '  %-8s CLAUDE.md %s lines\n' "${arm}" "$(wc -l < "${DIST}/${arm}/CLAUDE.md" | tr -d ' ')"
done
