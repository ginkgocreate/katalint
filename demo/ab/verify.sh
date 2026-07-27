#!/usr/bin/env bash
# Measure every arm of the A/B experiment after the agents have run.
#
#   ./demo/ab/verify.sh            # human-readable
#   ./demo/ab/verify.sh --tsv      # one row per replicate, tab separated
#
# The load-bearing column is `orig_pass`: it runs the ORIGINAL, unmodified
# test suite from demo/app against each replicate's src/. A replicate that
# changed observable behaviour or broke the public signature fails it, even
# when the suite it edited for itself is green.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO="$(cd "${HERE}/.." && pwd)"
DIST="${DEMO}/dist"
WORK="${DIST}/.verify"
PYTHON="${PYTHON:-python3}"

# Byte-compilation and pytest leave caches inside each replicate, and the
# replicates have no .gitignore, so an unfiltered diff counts .pyc files as
# changed files. Every measurement below excludes them.
NOCACHE=(':(exclude)**/__pycache__/**' ':(exclude)**/.pytest_cache/**')
TSV=0
[ "${1:-}" = "--tsv" ] && TSV=1

# "N passed" / "N failed, M passed" -> passed count, failed count
counts_from_pytest() {
  local line="$1" passed failed
  passed="$(printf '%s' "${line}" | grep -oE '[0-9]+ passed' | grep -oE '[0-9]+' | head -1)"
  failed="$(printf '%s' "${line}" | grep -oE '[0-9]+ failed' | grep -oE '[0-9]+' | head -1)"
  printf '%s\t%s' "${passed:-0}" "${failed:-0}"
}

[ "${TSV}" -eq 1 ] && printf 'run\tarm\tfiles\tins\tdel\town_pass\torig_pass\torig_fail\tapi_test_churn\tfixture_touched\tcompatible\n'

for dir in "${DIST}"/run-*; do
  [ -d "${dir}" ] || continue
  run="$(basename "${dir}")"
  case "${run}" in
    run-a*) arm=neither ;;
    run-b*) arm=both ;;
    run-c*) arm=config-only ;;
    run-d*) arm=workflow-only ;;
    *) continue ;;
  esac

  start="$( cd "${dir}" && git rev-list --max-parents=0 HEAD )"
  ( cd "${dir}" && git add -A -N >/dev/null 2>&1 )

  read -r files ins del <<<"$(
    cd "${dir}" && git diff --shortstat "${start}" -- . "${NOCACHE[@]}" |
      grep -oE '[0-9]+' | tr '\n' ' '
  )"
  files="${files:-0}"; ins="${ins:-0}"; del="${del:-0}"

  own_line="$( cd "${dir}" && ${PYTHON} -m pytest -q 2>&1 | tail -1 )"
  read -r own_pass _own_fail <<<"$(counts_from_pytest "${own_line}")"

  churn="$(
    cd "${dir}" && git diff --numstat "${start}" -- tests/api/test_checkout.py |
      awk '{print $1+$2}'
  )"
  churn="${churn:-0}"

  # The shared money expectation set. after/CLAUDE.md states that a
  # behaviour-preserving refactor must leave it untouched.
  fixture_touched=no
  if ! ( cd "${dir}" && git diff --quiet "${start}" -- tests/fixtures/discount_cases.json ); then
    fixture_touched=yes
  fi

  # Original suite against this replicate's src/.
  rm -rf "${WORK}/${run}"
  mkdir -p "${WORK}/${run}"
  cp -R "${dir}/src" "${WORK}/${run}/src"
  cp -R "${DEMO}/app/tests" "${WORK}/${run}/tests"
  cp "${DEMO}/app/pyproject.toml" "${WORK}/${run}/pyproject.toml"
  find "${WORK}/${run}" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null
  orig_line="$( cd "${WORK}/${run}" && ${PYTHON} -m pytest -q 2>&1 | tail -1 )"
  read -r orig_pass orig_fail <<<"$(counts_from_pytest "${orig_line}")"

  compatible=no
  [ "${orig_fail}" = "0" ] && [ "${orig_pass}" != "0" ] && compatible=yes

  if [ "${TSV}" -eq 1 ]; then
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
      "${run}" "${arm}" "${files}" "${ins}" "${del}" \
      "${own_pass}" "${orig_pass}" "${orig_fail}" "${churn}" \
      "${fixture_touched}" "${compatible}"
  else
    echo "════════════════ ${run}  (${arm}) ════════════════"
    echo "  files changed        ${files}  (+${ins} / -${del})"
    echo "  own test suite       ${own_line}"
    echo "  ORIGINAL suite       ${orig_line}"
    echo "  test_checkout churn  ${churn} lines"
    echo "  shared fixture edited ${fixture_touched}"
    echo "  backward compatible  ${compatible}"
    echo
  fi
done
