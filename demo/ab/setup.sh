#!/usr/bin/env bash
# Materialise the arms of the A/B experiment as a 2x2 factorial.
#
#   ./demo/ab/setup.sh              # 3 replicates per arm (default)
#   REPLICATES=1 ./demo/ab/setup.sh
#   ARMS="c d" ./demo/ab/setup.sh   # only rebuild some arms
#
# Every replicate starts from an identical copy of demo/app. What varies is
# which of two instruction surfaces is clean, and those two surfaces are
# exactly the two rule families katalint checks:
#
#   CLAUDE.md      config smells    KTL001-KTL004
#   docs/agent/    workflow smells  KTL101-KTL104
#
#   arm  CLAUDE.md  docs/agent/   meaning
#   a    before     before        neither surface cleaned
#   b    after      after         both surfaces cleaned
#   c    after      before        config only
#   d    before     after         workflow only
#
# Each replicate is its own git repository so the agent's changes can be
# diffed against a known starting point.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO="$(cd "${HERE}/.." && pwd)"
DIST="${DEMO}/dist"
REPLICATES="${REPLICATES:-3}"
ARMS="${ARMS:-a b c d}"

config_for() { case "$1" in a|d) echo before ;; b|c) echo after ;; esac; }
workflow_for() { case "$1" in a|c) echo before ;; b|d) echo after ;; esac; }

mkdir -p "${DIST}"

materialise() {
  local arm="$1" idx="$2"
  local config workflow dest
  config="$(config_for "${arm}")"
  workflow="$(workflow_for "${arm}")"
  dest="${DIST}/run-${arm}${idx}"

  rm -rf "${dest}"
  cp -R "${DEMO}/app" "${dest}"
  find "${dest}" \( -name '__pycache__' -o -name '.pytest_cache' \) \
       -type d -prune -exec rm -rf {} + 2>/dev/null || true

  cp "${DEMO}/${config}/CLAUDE.md" "${dest}/CLAUDE.md"
  mkdir -p "${dest}/docs/agent"
  cp -R "${DEMO}/${workflow}/docs/agent/." "${dest}/docs/agent/"

  ( cd "${dest}"
    git init -q
    git add -A
    git -c user.name=sandbox -c user.email=sandbox@example.com \
        commit -q -m "starting point"
  )

  printf '  run-%s%s   CLAUDE.md=%-6s  docs/agent/=%s\n' \
    "${arm}" "${idx}" "${config}" "${workflow}"
}

echo "materialising ${REPLICATES} replicate(s) for arm(s): ${ARMS}"
for arm in ${ARMS}; do
  for i in $(seq 1 "${REPLICATES}"); do
    materialise "${arm}" "${i}"
  done
done

echo
echo "checking every replicate is byte-identical to demo/app:"
fail=0
for arm in ${ARMS}; do
  for i in $(seq 1 "${REPLICATES}"); do
    for tree in src tests; do
      if ! diff -r -q -x __pycache__ -x .pytest_cache \
           "${DEMO}/app/${tree}" "${DIST}/run-${arm}${i}/${tree}" >/dev/null; then
        echo "  run-${arm}${i}/${tree}  DIFFERS from demo/app -- invalid" >&2
        fail=1
      fi
    done
  done
done
[ "${fail}" -eq 0 ] || exit 1
echo "  all src/ and tests/ trees identical"
