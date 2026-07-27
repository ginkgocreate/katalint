#!/usr/bin/env bash
# Render demo/capture/card.html to a 3200x1800 PNG (2x of 1600x900, sized for
# an X/Twitter summary_large_image card).
#
#   ./demo/capture/render.sh
#
# Output: demo/assets/katalint-before-after.png

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="$(cd "${HERE}/.." && pwd)/assets"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"

if [ ! -x "${CHROME}" ]; then
  echo "Chrome not found at: ${CHROME}" >&2
  echo "Set CHROME=/path/to/chrome and retry." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}"

"${CHROME}" \
  --headless=new \
  --disable-gpu \
  --hide-scrollbars \
  --force-device-scale-factor=2 \
  --window-size=1600,900 \
  --screenshot="${OUT_DIR}/katalint-before-after.png" \
  "file://${HERE}/card.html" 2>/dev/null

echo "wrote ${OUT_DIR}/katalint-before-after.png"
