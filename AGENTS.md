# AGENTS.md

Instructions for coding agents (Codex and others) working in this repository. Read this file fully before any task.

## What this project is

A **Travel Reimbursement Approval Agent**, built as a candidate assignment for a GenAI Developer role.
The agent reads a travel claim, checks it against a fixed policy (rule ids `POL-*`), and returns
`APPROVE`, `PARTIAL_APPROVE`, `REJECT` or `MANUAL_REVIEW` with a structured explanation.

**Everything lives in one notebook: `jaymeetpatel.ipynb`.** That notebook is the only thing the reviewers grade.

## Hard rules from the assignment brief (do not break these)

1. **One self-contained notebook.** It must run top to bottom with no manual steps. It must never import code
   from other files in this repo. Do not split the notebook into a `src/` package.
2. **The README lives inside the notebook** (the `## README` cell). A root `README.md` may exist only as a short
   pointer to the notebook.
3. **The final code cell** prints a JSON array with one object per claim (CLM-001 to CLM-005), with exactly these
   fields in this order: `claim_id, decision, approved_amount, deducted_amount, missing_docs, policy_refs,
   confidence, explanation, tools_used`.
4. Required sections must stay: `## README`, `## Dashboard`, `## Design Notes & Reasoning`,
   `## Assumptions and limitations`, sample outputs, and the final results cell.
5. Running the notebook writes `UI SS_1.png` (the dashboard image) next to it. Keep that behaviour.
6. **Keep it lightweight.** The brief scores "avoidable over-engineering removed". Do not add FastAPI, Docker,
   databases, queues, new frameworks or new layers.

## How the notebook works (short map)

- Sections 1–3: policy and claims as data, claim intake, policy grounding (BM25 + category links).
- Section 4: six deterministic tools served by an in-process **FastMCP** server. Tools take a `claim_id`, never amounts.
- Sections 5–6: rules guardrail and output validator. **The model may escalate to manual review but can never relax a rule.**
- Section 7: security (injection flag, employee-name masking).
- Section 8: the **LangGraph** agent. Same graph in two modes:
  - LLM mode (`GROQ_API_KEY` set; default model `openai/gpt-oss-120b` on Groq)
  - offline mode (a rules planner, no key needed)
- Section 9: hash-chained audit log (`audit_log.jsonl`), metrics, optional LangSmith tracing.
- Section 12: human review with LangGraph `interrupt` + checkpointer.
- `## Dashboard`: tables, charts and a small review form (ipywidgets).
- Section 13: 55 tests plus evals (tool-use recall, repeat-run consistency, policy boundary cases).

## Expected results (offline mode). These must never change unless a task says so.

| Claim | Decision | Approved | Deducted | Why |
|---|---|---|---|---|
| CLM-001 | APPROVE | 1110.00 | 0.00 | all compliant, manager tier |
| CLM-002 | REJECT | 0.00 | 380.00 | spa + minibar are ineligible |
| CLM-003 | PARTIAL_APPROVE | 840.00 | 100.00 | lodging $250/night over the $200 cap |
| CLM-004 | MANUAL_REVIEW | 0.00 | 0.00 | business class, missing hotel receipt, over $2,000; 3 nights claimed for 2 actual nights |
| CLM-005 | MANUAL_REVIEW | 0.00 | 0.00 | missing receipt on a $220 dinner; dinner for 4 is a policy gap |

## Commands

```bash
pip install -r requirements.txt          # once requirements.txt exists (PR 1)
AGENT_MODE=offline jupyter nbconvert --to notebook --execute --output /tmp/executed.ipynb jaymeetpatel.ipynb
python scripts/check_notebook.py /tmp/executed.ipynb   # once it exists (PR 2)
```

Always run in **offline mode** (`AGENT_MODE=offline`). You do not have a Groq key, and you do not need one.

## How to edit the notebook safely

- **Never hand-edit the `.ipynb` JSON.** Use a short Python script with `nbformat`: load, change the cell's
  `source`, then `nbformat.validate(nb)` and write it back.
- When you change only markdown cells, **keep all existing code-cell outputs**. The committed notebook must show outputs.
- Do not change code cells unless the task says so. If you do, re-run the notebook offline and confirm the
  expected results table above still holds and all tests still pass.
- Do not commit `audit_log.jsonl`, `.env`, `executed` copies or `.ipynb_checkpoints/`.

## Pull request rules

- One task = one branch = one PR. Never push to `main`.
- Branch and PR title use Conventional Commits, for example `chore: add requirements and env example`.
- Fill in `.github/pull_request_template.md` (once it exists): what changed, why, how you tested it, and the checklist.
- Keep PRs small. Do only what the task in `docs/PLAN.md` asks. If you notice something else, write it under
  "Follow-ups" in the PR description instead of fixing it.
- Never lower the test count, delete a test, or weaken an assertion.
- No secrets anywhere: no keys in code, docs, examples or outputs.

## Agent tooling

See `docs/AI_ASSISTED_DEVELOPMENT.md` for the Claude Code and Codex setup. Tool folders add tool-specific config only; they must not repeat or contradict this file.

## Where the plan is

`docs/PLAN.md` lists every PR with its scope and acceptance criteria. Do the PR you are asked to do, nothing more.
