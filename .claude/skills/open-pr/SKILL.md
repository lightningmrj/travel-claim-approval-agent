---
name: open-pr
description: Use only when the user explicitly asks to open a PR; do not invoke it for local changes without a requested PR.
disable-model-invocation: true
---

# Open a pull request

1. Fetch the latest `main` and create a dedicated Conventional Commits branch from it.
2. Make only the requested changes and fill `.github/pull_request_template.md` with exact commands and results.
3. Run `/run-notebook-check` before opening the PR.
4. Put intentionally out-of-scope work under `Follow-ups`.
5. Never push to `main`; open the PR and wait for human review.
