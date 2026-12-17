# AI-assisted development

## How this repo was built

The plan lives in `docs/PLAN.md`; Codex does one PR per task. Claude Code and its `pr-reviewer` review each PR, and a human merges it.

## One source of truth

`AGENTS.md` is the source of truth. Codex reads it natively; Claude Code imports it through `CLAUDE.md`.

| Concept | Claude Code | Codex |
| --- | --- | --- |
| Instructions | `AGENTS.md`, imported by `CLAUDE.md` | `AGENTS.md` |
| Settings | `.claude/settings.json` | `.codex/config.toml` |
| Command guardrails | permissions in `.claude/settings.json` | `.codex/rules/default.rules` |
| Skills | `.claude/skills/` | `.agents/skills/` |
| Subagents | `.claude/agents/` | `.codex/agents/` |
| Hooks | `.claude/hooks/validate_notebook.py` | CI and skills |

## Guardrails, layered

Written rules (`AGENTS.md`) lead to enforced permissions and command rules, hook validation, CI (`scripts/check_notebook.py`), and human review.

This is config only: no runtime code is added, and nothing here is imported or run by the notebook.
