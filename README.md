[![notebook](https://github.com/lightningmrj/travel-claim-approval-agent/actions/workflows/notebook.yml/badge.svg)](https://github.com/lightningmrj/travel-claim-approval-agent/actions/workflows/notebook.yml)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/lightningmrj/travel-claim-approval-agent/blob/main/jaymeetpatel.ipynb)

# Travel Reimbursement Approval Agent
This notebook evaluates travel claims against policy and returns a structured approval decision.
Open `jaymeetpatel.ipynb`. The full README is inside the notebook.
## Capabilities

| Capability | Where in the notebook |
|---|---|
| MCP tool server | Section 4 |
| LangGraph agent with LLM and offline modes | Section 8 |
| Rules-over-model guardrail | Section 5 |
| Output validator | Section 6 |
| Injection flag and name masking | Section 7 |
| Human review with interrupt | Section 12 |
| Hash-chained audit log and metrics | Section 9 |
| Dashboard | `## Dashboard` |
| Tests + tool-use / consistency / boundary evals | Section 13 (50+ tests) |
| CI | `.github/workflows/notebook.yml` |
| AI coding-agent setup | `.claude/`, `.codex/`, `.agents/skills/` |
| Architecture walkthrough | `docs/AGENT_ARCHITECTURE.md` |

## Quick start

```bash
pip install -r requirements.txt
AGENT_MODE=offline jupyter nbconvert --to notebook --execute --output /tmp/executed.ipynb jaymeetpatel.ipynb
```

Offline mode needs no key; set `GROQ_API_KEY` to use the Groq LLM mode.

## Offline results

| Claim | Decision | Approved | Deducted |
|---|---|---:|---:|
| CLM-001 | APPROVE | 1110.00 | 0.00 |
| CLM-002 | REJECT | 0.00 | 380.00 |
| CLM-003 | PARTIAL_APPROVE | 840.00 | 100.00 |
| CLM-004 | MANUAL_REVIEW | 0.00 | 0.00 |
| CLM-005 | MANUAL_REVIEW | 0.00 | 0.00 |
