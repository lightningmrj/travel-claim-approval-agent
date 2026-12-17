# Delivery plan

The working notebook is already on `main` as the baseline. Each item below is **one small PR**.
Do them in order: each PR assumes the ones before it are merged.

Every PR must:
- start from the latest `main` on its own branch
- leave the five expected results in `AGENTS.md` unchanged
- keep all 34 notebook tests passing
- use the PR template (from PR 1 onwards) and list how it was tested

---

## PR 1 — Repo setup

**Branch:** `chore/repo-setup`
**Title:** `chore: add requirements, env example, PR template and repo pointer`

**Add these files:**
1. `requirements.txt`
   - The packages from the notebook's install cell (cell 2, the `REQUIRED` dict), with the same lower bounds.
   - Also `jupyter`, `nbconvert`, `ipykernel` and `nbformat`.
   - One package per line, sorted.
2. `.env.example`
   - Every variable from the README table in the notebook, with its default value or an empty value and a one-line comment.
   - `GROQ_API_KEY=` must be empty.
3. `.github/pull_request_template.md` with these sections:
   - **What changed**
   - **Why**
   - **How I tested it** (commands and results)
   - **Checklist:**
     - [ ] notebook runs offline top to bottom
     - [ ] 34/34 tests pass
     - [ ] the 5 expected results are unchanged
     - [ ] no secrets
     - [ ] no new frameworks or layers
   - **Follow-ups**
4. `README.md`, at most 15 lines:
   - the project name and one sentence on what it does
   - "Open `jaymeetpatel.ipynb`. The full README is inside the notebook."
   - quick-start commands (install, then run headless)
   - a line saying the notebook runs offline with no key, and uses Groq when `GROQ_API_KEY` is set

**Do not touch:** `jaymeetpatel.ipynb`, `.gitignore`, `AGENTS.md`.

**Acceptance criteria:**
- `pip install -r requirements.txt` in a fresh Python 3.11 venv succeeds.
- Then `AGENT_MODE=offline jupyter nbconvert --to notebook --execute --output /tmp/executed.ipynb jaymeetpatel.ipynb` succeeds.
- Every variable read with `os.getenv` in the notebook appears in `.env.example`.

---

## PR 2 — CI that runs the notebook

**Branch:** `ci/notebook-check`
**Title:** `ci: run the notebook offline and check results on every PR`

**Add these files:**
1. `scripts/check_notebook.py`. It takes the path of an executed notebook and fails (exit code 1, clear message) if:
   - any cell has an error output
   - the output `N of M tests passed` is missing, N ≠ M, or M < 34
   - the final code cell's output is not a JSON array of exactly 5 objects
   - any object's keys are not exactly the 9 fields in the order given in `AGENTS.md`
   - any `decision`, `approved_amount` or `deducted_amount` differs from the expected results table in `AGENTS.md`
     (compare amounts to 2 decimal places)
   - `confidence` is outside 0–1, or `policy_refs` is empty or has an id not starting with `POL-`
   - `UI SS_1.png` was not created next to the executed notebook

   If everything passes, it prints a short summary. Standard library only.
2. `.github/workflows/notebook.yml`:
   - Runs on `pull_request` and on `push` to `main`.
   - Uses `ubuntu-latest`, Python 3.11 and pip caching.
   - Installs `requirements.txt`.
   - Copies the notebook into a temp folder and runs it there with `AGENT_MODE=offline` and nbconvert `--execute`
     (cell timeout 300 s), so CI never changes the committed notebook.
   - Runs `scripts/check_notebook.py` on the executed copy.
   - Uploads the executed notebook and `UI SS_1.png` as build artifacts.
   - Job name: `notebook`. This exact name is used for branch protection.
3. A CI status badge for this workflow at the top of `README.md`.

**Do not touch:** `jaymeetpatel.ipynb`.

**Acceptance criteria:**
- The workflow passes on this PR.
- Running the script on the original, unexecuted notebook also works, because the committed notebook has outputs.
- Changing one expected amount in a local copy makes the script fail with a clear message. Describe this test in the
  PR, but don't commit the change.

---

## PR 3 — Production notes inside the notebook

**Branch:** `docs/path-to-production`
**Title:** `docs: add path-to-production and engineering process notes to the notebook`

Change **markdown cells only**, using `nbformat`. Keep every code cell and every output exactly as it is.

1. In `## Design Notes & Reasoning`, add a subsection `### Path to production` just before `### What I would improve next`. It holds:
   - One opening paragraph:
     - The brief asks for a lightweight, single-notebook prototype, so this stays one notebook on purpose.
     - The tree below shows how the same code would be split for production.
     - The notebook already follows the same boundaries: policy as data, rules separate from the agent, tools behind
       MCP, a validator on every output, and adapters kept thin.
   - This tree, in a fenced code block, each line with a short comment:

     ```
     travel-claim-agent/
     ├── pyproject.toml, uv.lock, .env.example, Makefile, Dockerfile
     ├── data/policy/travel_policy.yaml      # Appendix A as data; hash = policy_version
     ├── src/travel_agent/
     │   ├── config/settings.py              # typed settings, fail fast
     │   ├── domain/ (models, policy, rules) # pure rules, no LLM, no I/O
     │   ├── application/use_cases/          # evaluate_claim, submit_review: one entry point
     │   ├── agents/reimbursement/           # LangGraph graph, nodes, prompts, offline planner
     │   ├── guardrails/                     # injection, masking, rules-over-model, output checks
     │   ├── tools/                          # the six MCP tools + client
     │   ├── infrastructure/                 # LLM factory, BM25 index, checkpointer, audit log, tracing
     │   └── interfaces/                     # CLI, FastAPI, MCP server, notebook: thin adapters
     ├── tests/ (unit, integration, contract, security)
     ├── evals/ (golden claims, evaluators)
     └── .github/workflows/ci.yml
     ```

   - A short table mapping each notebook section number to the folder it would move to.
   - Three bullets on what production would add, and when it is worth it:
     - Postgres checkpointer for durable human review
     - auth and tenant scoping on the API and the MCP server
     - OpenTelemetry export
   - One sentence: "Not built here because the brief scores avoidable over-engineering."
2. In `## README`, add a short `### Repository workflow` subsection:
   - changes go through pull requests
   - CI runs the notebook offline and checks the five results and all tests on every PR (link
     `.github/workflows/notebook.yml` and `scripts/check_notebook.py`)
3. Run `nbformat.validate` on the notebook before committing.

**Do not touch:** code cells, outputs, any other file.

**Acceptance criteria:**
- CI passes.
- `git diff --stat` shows only `jaymeetpatel.ipynb`.
- The diff touches only the two markdown cells.

---

## PR 4 — Real LLM run (done by the repo owner, not Codex)

**Branch:** `chore/llm-run-outputs`
**Title:** `chore: commit notebook outputs from a real Groq LLM run`

This needs a Groq key, so the owner runs it locally:

```bash
git checkout main && git pull && git checkout -b chore/llm-run-outputs
# .env next to the notebook holds GROQ_API_KEY=...
jupyter nbconvert --to notebook --execute --inplace jaymeetpatel.ipynb --ExecutePreprocessor.timeout=600
```

**Check before committing:**
- the mode line says LLM
- `34 of 34 tests passed`
- each claim's decision source says "model and rules agree"
- the five results match the expected results table

Commit `jaymeetpatel.ipynb` and `UI SS_1.png`. Don't commit `audit_log.jsonl` or `.env`.

---

## PR 11 — Colab instructions and Colab Secrets support

**Branch:** `docs/colab-instructions`
**Title:** `docs: add Colab run instructions and read the key from Colab Secrets`

**Change only these three things:**
1. Code cell 3 (settings): before `has_key` is computed, if `"google.colab"` is in `sys.modules` and the key variable for `LLM_PROVIDER` (`KEY_VARS`) is not set, read it with `google.colab.userdata.get(...)` into `os.environ`. Any exception is ignored, so a missing secret or no access means offline mode. Add `import sys`.
2. README cell: add a `### Run in Google Colab` subsection right after `### Setup` (open from the badge or URL, optional `GROQ_API_KEY` secret, Run all, what to watch, the Dashboard form, the Files panel, troubleshooting). Keep it under 25 lines.
3. `docs/PLAN.md`: this entry.

**Acceptance:**
- `55 of 55 tests passed`
- the five results match the expected results table
- the diff touches only code cell 3, the README cell and `docs/PLAN.md`

---

## Release

After PR 4 is merged, tag `v1.0.0` on `main`. Write the GitHub release notes from the merged PR titles.
