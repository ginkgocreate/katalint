#!/usr/bin/env bash
# Side-by-side katalint demo.
#
# Runs `katalint check` against two copies of the same fictional repository:
#   before/  the agent instruction set as it usually grows
#   after/   the same instruction set after acting on katalint findings
#
# Usage:
#   ./demo/run-demo.sh            # uses the katalint on PATH
#   KATALINT="uvx katalint" ./demo/run-demo.sh

set -uo pipefail

DEMO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KATALINT="${KATALINT:-katalint}"

bold=$'\033[1m'; dim=$'\033[2m'; red=$'\033[31m'; green=$'\033[32m'; reset=$'\033[0m'

run_side() {
  local label="$1" dir="$2" colour="$3"
  printf '%s\n' "${bold}${colour}=== ${label} ===${reset}"
  printf '%s\n' "${dim}\$ cd demo/${dir} && ${KATALINT} check${reset}"
  echo
  ( cd "${DEMO_DIR}/${dir}" && ${KATALINT} check )
  local status=$?
  echo
  printf '%s\n' "${dim}exit code: ${status}${reset}"
  echo
  return $status
}

run_side "BEFORE — instructions as written by hand" before "$red"
before_status=$?

run_side "AFTER — instructions after acting on katalint" after "$green"
after_status=$?

printf '%s\n' "${bold}summary${reset}"
printf '  before: exit %s\n' "$before_status"
printf '  after:  exit %s\n' "$after_status"
