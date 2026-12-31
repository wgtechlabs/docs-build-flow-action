---
navTitle: Introduction
order: 0
---
# Docs Build Flow

Docs Build Flow Action builds an [MDD](https://github.com/wgtechlabs/mdd) folder into static files and uploads a `github-pages` artifact.

This action's last step is `actions/upload-artifact@v7.0.2`. The example workflows publish that artifact with `actions/deploy-pages` in a later step.

The examples use `wgtechlabs/docs-build-flow-action@v0`, which tracks the latest v0 release.

## Modes

The `mode` input selects `auto`, `standalone`, or `merge`. `auto` reads
`GET /repos/{owner}/{repo}/pages`: it uses standalone when no Pages site
exists, merges an existing site when this run has a `github-pages` artifact,
and fails if that artifact is missing.

| Pages API result | Mode | What the action does |
| --- | --- | --- |
| HTTP 404 | `standalone` | The built docs become the whole site. |
| HTTP 200, `build_type` is `workflow`, and no `github-pages` artifact in this run | `auto` fails | Choose `standalone` only to intentionally replace the whole site. |
| HTTP 200, `build_type` is `workflow`, and a `github-pages` artifact in this run | `workflow` | The action merges the docs into the `github-pages` artifact from the same run. |
| HTTP 200 and `build_type` is `legacy` | The action stops | The log tells you to set the Pages source to GitHub Actions. |
| Another HTTP status, or another `build_type` | The action stops | The log includes the status or the build type. |

## What it writes

- MDD receives one public base path. Page links use that prefix.
- Workflow mode replaces the docs directory inside the existing site. The other site files stay.
- The upload uses artifact name `github-pages`, `overwrite: true`, and `retention-days: 1`.

## Where to start

1. [Check the requirements](./get-started/index.md).
2. [Publish the docs as the whole site](./get-started/standalone.md).
3. [Add the docs to an existing site](./get-started/existing-site.md).
4. [Follow the build steps](./usage/index.md).
5. [Set inputs and read outputs](./usage/inputs-outputs.md).
