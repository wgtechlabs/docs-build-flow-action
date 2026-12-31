#!/usr/bin/env bash
# Read the Pages site and choose standalone or workflow mode.
# Workflow mode needs a Pages artifact from an earlier step in this run.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

require_cmd jq

repository="${GITHUB_REPOSITORY:?Set GITHUB_REPOSITORY to owner/repo.}"
owner="${repository%%/*}"
repo_name="${repository#*/}"
docs_path="$(trim "${INPUT_DOCS_PATH:-docs}")"
source_dir="$(trim "${INPUT_SOURCE_DIR:-mdd}")"
mode_request="$(trim "${INPUT_MODE:-auto}")"
mdd_version="$(trim "${INPUT_MDD_VERSION:-0.3.3}")"
base_override="$(trim "${INPUT_BASE_PATH:-}")"

validate_relative_path "$docs_path" "docs-path"
validate_relative_path "$source_dir" "source-dir"
validate_image_tag "$mdd_version"
if [[ "$mode_request" != "auto" && "$mode_request" != "standalone" && "$mode_request" != "merge" ]]; then
  log_error "mode must be auto, standalone, or merge."
  exit 1
fi

body_file=""
http_code=""
if [[ "$mode_request" == "standalone" ]]; then
  http_code="404"
  body_file="$(mktemp)"
  printf '%s\n' '{"message":"Standalone mode selected"}' > "$body_file"
elif [[ -n "${PAGES_HTTP_STATUS:-}" && -n "${PAGES_BODY_FILE:-}" ]]; then
  http_code="$PAGES_HTTP_STATUS"
  body_file="$PAGES_BODY_FILE"
else
  if [[ -z "${GITHUB_TOKEN:-}" ]]; then
    log_error "github-token is required to read GitHub Pages."
    exit 1
  fi
  require_cmd curl
  body_file="$(mktemp)"
  api="${GITHUB_API_URL:-https://api.github.com}"
  http_code="$(
    curl -sS -o "$body_file" -w '%{http_code}' \
      -H "Authorization: Bearer ${GITHUB_TOKEN}" \
      -H "Accept: application/vnd.github+json" \
      -H "X-GitHub-Api-Version: 2022-11-28" \
      "${api}/repos/${repository}/pages"
  )"
fi

pages_from_response "$http_code" "$body_file" "$repository"
pages_exists="true"
if [[ "$http_code" == "404" ]]; then
  pages_exists="false"
fi

case "$mode_request" in
  standalone)
    PAGES_MODE="standalone"
    ;;
  merge)
    if [[ "$pages_exists" != "true" || "$PAGES_MODE" != "workflow" ]]; then
      log_error "mode=merge requires an existing GitHub Actions Pages site."
      exit 1
    fi
    if [[ "$(run_has_pages_artifact)" != "true" ]]; then
      log_error "mode=merge requires a github-pages artifact from an earlier step in this run."
      exit 1
    fi
    ;;
  auto)
    if [[ "$pages_exists" == "true" ]]; then
      if [[ "$PAGES_MODE" != "workflow" ]]; then
        log_error "mode=auto can only merge into a GitHub Actions Pages site."
        exit 1
      fi
      if [[ "$(run_has_pages_artifact)" != "true" ]]; then
        log_error "A Pages site exists but this run has no github-pages artifact. Set mode=standalone to replace the whole site, or upload the existing site artifact before this action."
        exit 1
      fi
    else
      PAGES_MODE="standalone"
    fi
    ;;
esac
base_path="$(compute_base_path "$PAGES_MODE" "$base_override" "$docs_path" "$owner" "$repo_name" "$PAGES_CNAME")"
placement="$docs_path"
if [[ "$PAGES_MODE" == "standalone" ]]; then
  placement=""
fi

log_success "Pages mode is ${PAGES_MODE}. Base path is ${base_path}."
set_output "mode" "$PAGES_MODE"
set_output "base-path" "$base_path"
set_output "docs-path" "$placement"
set_output "source-dir" "$source_dir"
set_output "mdd-version" "$mdd_version"
