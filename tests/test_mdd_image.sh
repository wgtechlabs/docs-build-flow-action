#!/usr/bin/env bash
# Run the real MDD image through the same entry point used by the action.

set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
mkdir -p "${temp}/site" "${temp}/bin"
printf 'Existing site home\n' > "${temp}/site/index.html"
mkdir -p "${temp}/site/manual-sibling"
printf 'Keep sibling path\n' > "${temp}/site/manual-sibling/keep.txt"

GITHUB_WORKSPACE="$root" \
GITHUB_SHA=0123456789abcdef0123456789abcdef01234567 \
RUNNER_TEMP="${temp}/runner" \
GITHUB_OUTPUT="${temp}/output" \
PAGES_MODE=workflow \
BASE_PATH=/docs-build-flow-action/docs/ \
DOCS_PATH=docs \
SOURCE_DIR=mdd \
MDD_VERSION=0.3.3 \
SITE_DIR="${temp}/site" \
bash "${root}/scripts/build-docs.sh"

test -f "${temp}/site/index.html"
test "$(cat "${temp}/site/index.html")" = "Existing site home"
test "$(cat "${temp}/site/manual-sibling/keep.txt")" = "Keep sibling path"
test -f "${temp}/site/docs/index.html"
test -f "${temp}/site/docs/llms.txt"
test -f "${temp}/site/docs/_mdd/reader.js"
test -f "${temp}/site/docs/_mdd/search-index.json"
test -f "${temp}/site/docs/get-started/standalone/index.html"
test -f "${temp}/site/docs/markdown/get-started/index.md"
grep -q 'href="/docs-build-flow-action/docs/_mdd/reader.css' "${temp}/site/docs/index.html"
grep -q 'href="/docs-build-flow-action/docs/get-started/standalone/' "${temp}/site/docs/index.html"
if find "${temp}/site/docs" -type l -print -quit | grep -q .; then
  echo "MDD output unexpectedly contains a symlink." >&2
  exit 1
fi
echo "MDD 0.3.3 built and merged docs through scripts/build-docs.sh."
