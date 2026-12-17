@AGENTS.md

## Claude Code notes

- The notebook cannot be edited with Edit or Write tools; use `/edit-notebook-markdown`.
- Before opening a PR, run `/run-notebook-check` and ask the `pr-reviewer` subagent to review the diff.
- Claude-specific skills live in `.claude/skills/`; the matching Codex skills live in `.agents/skills/`.
- Claude subagents live in `.claude/agents/`; the shared project rules remain in `AGENTS.md`.
