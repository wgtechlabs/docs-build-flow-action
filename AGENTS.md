# Agent Instructions

Follow WG Technology Labs Clean Commit and Clean Flow conventions. Use a
descriptive branch from `dev`, open feature pull requests against `dev`, and
do not edit `CHANGELOG.md`; the release workflow owns changelog generation.

## Clean Commit

Use one of the following forms with a lowercase type, present tense, no final
period, and a concise description under 72 characters when possible:

```text
<emoji> <type>: <description>
<emoji> <type> (<scope>): <description>
```

| Emoji | Type | Use |
| --- | --- | --- |
| 📦 | `new` | New features or capabilities |
| 🔧 | `update` | Changes, fixes, and refactoring |
| 🗑️ | `remove` | Removals |
| 🔒 | `security` | Security fixes |
| ⚙️ | `setup` | CI and project configuration |
| ☕ | `chore` | Maintenance |
| 🧪 | `test` | Test changes |
| 📖 | `docs` | Documentation |
| 🚀 | `release` | Release preparation |

## Code and workflow

- Keep the action composite and scripts portable on Linux runners.
- Bash scripts use `set -euo pipefail`, quote variables, and use the shared
  logging helpers for user-facing diagnostics.
- Keep build and validation before deployment. The build job needs only
  `contents: read`, `pages: read`, and `actions: write`; the trusted deploy job
  gets `pages: write` and `id-token: write`.
- Never silently replace an existing Pages site when its same-run artifact is
  missing. Preserve unrelated site files and reject unsafe archive entries.
- Keep README, MDD docs, examples, and tests aligned with action behavior.
- Run `bash run-tests.sh`, including the real MDD image build, before proposing
  a change.
