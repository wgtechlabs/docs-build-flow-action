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
mkdir -p "${temp}/workspace"
cp -a "${root}/mdd" "${temp}/workspace/mdd"
cat > "${temp}/workspace/mdd/contents/mermaid-check.md" <<'EOF'
# Mermaid action check

```mermaid
flowchart LR
  source[Markdown] --> bundle[Local Mermaid bundle]
```
EOF

GITHUB_WORKSPACE="${temp}/workspace" \
GITHUB_SHA=0123456789abcdef0123456789abcdef01234567 \
RUNNER_TEMP="${temp}/runner" \
GITHUB_OUTPUT="${temp}/output" \
PAGES_MODE=workflow \
BASE_PATH=/docs-build-flow-action/docs/ \
DOCS_PATH=docs \
SOURCE_DIR=mdd \
MDD_VERSION=0.4.0 \
SITE_DIR="${temp}/site" \
bash "${root}/scripts/build-docs.sh"

test -f "${temp}/site/index.html"
test "$(cat "${temp}/site/index.html")" = "Existing site home"
test "$(cat "${temp}/site/manual-sibling/keep.txt")" = "Keep sibling path"
test -f "${temp}/site/docs/index.html"
test -f "${temp}/site/docs/llms.txt"
test -f "${temp}/site/docs/_mdd/reader.js"
test -f "${temp}/site/docs/_mdd/mermaid-runtime.js"
test -f "${temp}/site/docs/_mdd/search-index.json"
test -f "${temp}/site/docs/get-started/standalone/index.html"
test -f "${temp}/site/docs/markdown/get-started/index.md"
test -f "${temp}/site/docs/mermaid-check/index.html"
test -f "${temp}/site/docs/markdown/mermaid-check/index.md"
grep -q 'href="/docs-build-flow-action/docs/_mdd/reader.css' "${temp}/site/docs/index.html"
grep -q 'href="/docs-build-flow-action/docs/get-started/standalone/' "${temp}/site/docs/index.html"
grep -q 'data-mermaid-src="/docs-build-flow-action/docs/_mdd/mermaid-runtime.js"' "${temp}/site/docs/mermaid-check/index.html"
grep -q 'language-mermaid' "${temp}/site/docs/mermaid-check/index.html"
grep -q 'Local Mermaid bundle' "${temp}/site/docs/markdown/mermaid-check/index.md"
if find "${temp}/site/docs" -type l -print -quit | grep -q .; then
  echo "MDD output unexpectedly contains a symlink." >&2
  exit 1
fi
echo "MDD 0.4.0 built Mermaid docs through scripts/build-docs.sh."
