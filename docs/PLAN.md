# Delivery plan

The working notebook is already on `main` as the baseline. Each item below is **one small PR**.
Do them in order: each PR assumes the ones before it are merged.

Every PR must:
- start from the latest `main` on its own branch
- leave the five expected results in `AGENTS.md` unchanged
- keep all notebook tests passing and never lower the count (34 today; PR 6 and PR 7 raise it)
- use the PR template (from PR 1 onwards) and list how it was tested

## Order

1. PR 1, PR 2 and PR 3: done (merged).
2. PR 4: repo owner (real Groq LLM run). Superseded: PR 6–8 replaced its outputs, so close GitHub PR #7 unmerged; PR 9 is the final run.
3. PR 5, PR 6, PR 7 and PR 8: done (merged, GitHub PRs #4–#6 and #8). PR 5 touches no notebook code and is independent of PR 6–8.
4. PR 10: Codex (Colab form fix). It must merge before PR 9.
5. PR 9: repo owner (final real Groq LLM run, after every code change is merged).
6. Release.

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

## PR 5 — AI coding-agent setup (Claude Code and Codex)

**Branch:** `chore/ai-agent-config`
**Title:** `chore: add Claude Code and Codex project configuration`

**Depends on:** PR 2 (the skills call `scripts/check_notebook.py`). Can merge before or after PR 4.

**Goal:** show how this repo is built with AI coding agents. Each tool gets its own folder, and both
follow the same rules. `AGENTS.md` stays the single source of truth for rules. The tool folders only
add tool-specific config, skills and subagents. They must never repeat or contradict `AGENTS.md`.

This is developer tooling only. Nothing here is imported or run by the notebook.

### Target layout

```
CLAUDE.md                                  # Claude Code entry point: imports AGENTS.md
.claude/
├── settings.json                          # permissions (allow / deny) + one hook
├── rules/notebook.md                      # path-scoped rule for *.ipynb
├── skills/
│   ├── run-notebook-check/SKILL.md
│   ├── edit-notebook-markdown/SKILL.md
│   └── open-pr/SKILL.md
└── agents/
    ├── pr-reviewer.md                     # read-only reviewer subagent
    └── test-guardian.md                   # read-only test-integrity subagent
.codex/
├── config.toml                            # project overrides: sandbox + approvals
├── rules/default.rules                    # command rules (Starlark prefix_rule)
└── agents/
    ├── pr-reviewer.toml
    └── test-guardian.toml
.agents/skills/                            # where Codex reads repo skills
├── run-notebook-check/SKILL.md
├── edit-notebook-markdown/SKILL.md
└── open-pr/SKILL.md
docs/AI_ASSISTED_DEVELOPMENT.md            # short write-up of the setup
```

Codex reads repository skills from `.agents/skills/`, not from `.codex/`. Keep them there.

### 1. `CLAUDE.md` (root, at most 20 lines)

- First line: `@AGENTS.md`. This import loads the shared rules.
- Then a short **Claude Code notes** list:
  - The notebook cannot be edited with Edit/Write tools (blocked in `.claude/settings.json`). Use `/edit-notebook-markdown`.
  - Before opening a PR, run `/run-notebook-check` and ask the `pr-reviewer` subagent to review the diff.
  - Where the skills and subagents live.

### 2. `.claude/settings.json`

Valid JSON with `"$schema": "https://json.schemastore.org/claude-code-settings.json"` and:

- `permissions.allow`:
  `Bash(git status)`, `Bash(git diff *)`, `Bash(git log *)`, `Bash(git checkout -b *)`, `Bash(git add *)`,
  `Bash(git commit *)`, `Bash(python scripts/check_notebook.py *)`, `Bash(python3 scripts/check_notebook.py *)`,
  `Bash(AGENT_MODE=offline jupyter nbconvert *)`, `Bash(pip install -r requirements.txt)`
- `permissions.ask`: `Bash(git push *)`
- `permissions.deny`:
  - `Read(./.env)`, `Read(./.env.*)`: no secrets in context
  - `Edit(/jaymeetpatel.ipynb)`: blocks hand-editing the notebook JSON (an `Edit` rule also covers Write)
  - `Bash(git push origin main*)`, `Bash(git push --force*)`, `Bash(git push -f*)`
- `hooks.PostToolUse`: one entry, matcher `Bash`, command hook that runs
  `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/validate_notebook.py"`.
  Add that small script (standard library + `nbformat` only). It runs `nbformat.validate` on
  `jaymeetpatel.ipynb`. On failure it prints the error to stderr and exits with code 2, so Claude sees the
  error. On success it exits 0 and prints nothing.

(This adds one more file: `.claude/hooks/validate_notebook.py`.)

### 3. `.claude/rules/notebook.md`

Frontmatter `paths: ["**/*.ipynb"]`. The body has at most 8 bullets: nbformat only, keep outputs when you
change markdown only, never import repo files from the notebook, keep the 9-field final cell, and re-run
offline after any code-cell change. Point to `AGENTS.md`. Do not copy it.

### 4. Skills (the same three for both tools)

Each `SKILL.md` has YAML frontmatter with `name` and `description`. The description is one line,
at most 300 characters, and says when to use the skill and when not to. **The body under the
frontmatter must be byte-identical** between `.claude/skills/<name>/SKILL.md` and
`.agents/skills/<name>/SKILL.md`. Only the frontmatter may differ.

| Skill | Body (steps) | Claude-only frontmatter |
|---|---|---|
| `run-notebook-check` | Copy the notebook to a temp dir, run nbconvert with `AGENT_MODE=offline`, timeout 300 s, run `scripts/check_notebook.py` on the executed copy, report the summary table and the test count. Never write to the committed notebook. | `allowed-tools: Bash(AGENT_MODE=offline jupyter nbconvert *) Bash(python3 scripts/check_notebook.py *)` |
| `edit-notebook-markdown` | Find the cell by its heading, change it with a short `nbformat` script (load → edit `source` → `nbformat.validate` → write), confirm with a cell-by-cell compare that only the intended markdown cells changed and that every output is identical. Include the script as an inline code block. | none |
| `open-pr` | Branch from the latest `main`, use a Conventional Commits branch name and title, run `run-notebook-check`, fill `.github/pull_request_template.md`, write out-of-scope items under Follow-ups, never push to `main`. | `disable-model-invocation: true` (the user runs `/open-pr` explicitly) |

### 5. Subagents (same two for both tools, same instructions)

- **`pr-reviewer`**: read-only. It reviews `git diff main...HEAD` against the hard rules in `AGENTS.md`,
  the expected results table, no secrets, no new frameworks, and the scope of the PR in `docs/PLAN.md`.
  It outputs a verdict (`APPROVE` / `CHANGES_REQUESTED`) and a findings list with file:line references.
- **`test-guardian`**: read-only. In the diff it checks that the notebook test count is still ≥ 34, that no
  test was deleted or skipped, and that no assertion was weakened (for example `==` changed to `in`, or a
  tolerance widened). Same output format.

Claude: `.claude/agents/<name>.md` with frontmatter `name`, `description`, and
`tools: Read, Grep, Glob, Bash(git diff *), Bash(git log *)`. The system prompt goes in the body.

Codex: `.codex/agents/<name>.toml` with `name`, `description` and `developer_instructions` (multi-line
string). **Do not set `model`.** Models change often; agents inherit the session model. Do not put
`sandbox_mode` here: custom agents inherit the parent's sandbox, so the read-only rule goes in the
instructions.

The instruction text must be the same in both tools.

### 6. `.codex/config.toml`

Project overrides only (Codex loads them only after the user trusts the project):

```toml
approval_policy = "on-request"
sandbox_mode = "workspace-write"

[sandbox_workspace_write]
network_access = false
```

Add a comment at the top: why these values, and that model and provider stay in the user's `~/.codex/config.toml`.

### 7. `.codex/rules/default.rules`

Starlark `prefix_rule` entries, each with a `justification` and `match` / `not_match` examples:
- `forbidden`: `git push origin main`, `git push --force`, `git push -f`
- `prompt`: `git push`
- `forbidden`: `rm -rf`, with the justification "Use git to revert changes."

### 8. `docs/AI_ASSISTED_DEVELOPMENT.md` (at most 80 lines)

- **How this repo was built:** the plan lives in `docs/PLAN.md`; Codex does one PR per task; Claude
  Code and its `pr-reviewer` review each PR; a human merges.
- **One source of truth:** `AGENTS.md` (Codex reads it natively; Claude Code imports it via `CLAUDE.md`).
- A table mapping each concept to its location in each tool: instructions, settings, command guardrails,
  skills, subagents, hooks.
- **Guardrails, layered:** written rules (AGENTS.md) → enforced permissions and command rules → hook
  validation → CI (`scripts/check_notebook.py`) → human review.
- One line on the lightweight scope: this is config only, no runtime code.

### 9. Small edits to existing files

- `.gitignore`: add `.claude/settings.local.json` and `CLAUDE.local.md`.
- `AGENTS.md`: add only a short `## Agent tooling` section (at most 5 lines) that points to
  `docs/AI_ASSISTED_DEVELOPMENT.md` and says tool folders must not repeat rules from this file. Change nothing else.

**Do not touch:** `jaymeetpatel.ipynb`, `UI SS_1.png`, `requirements.txt`, `scripts/`, `.github/`, `README.md`.

**Acceptance criteria:**
- `python3 -c "import json; json.load(open('.claude/settings.json'))"` succeeds.
- `python3 -c "import tomllib; [tomllib.load(open(p,'rb')) for p in ['.codex/config.toml','.codex/agents/pr-reviewer.toml','.codex/agents/test-guardian.toml']]"` succeeds.
- Every `SKILL.md` and `.claude/agents/*.md` has `name` and `description` frontmatter, and each skill
  `name` matches its folder name.
- For each skill, the body below the frontmatter is identical in `.claude/skills/` and `.agents/skills/`
  (show the check command and its output in the PR).
- If the `codex` CLI is available, `codex execpolicy check --rules .codex/rules/default.rules -- git push origin main`
  returns `forbidden`. Otherwise say so in the PR.
- `python3 .claude/hooks/validate_notebook.py` exits 0 on the committed notebook.
- CI passes; `git diff --stat main` shows only the files listed in this PR.
- No model names, keys or personal paths in any new file.

---

## PR 6 — Make the LLM run every required check before submitting

**Branch:** `fix/llm-required-checks`
**Title:** `fix: make the LLM run every required check before submitting`

**Depends on:** PR 4 (its committed LLM outputs show the problem).

**Problem seen in the PR 4 LLM run:** for CLM-004 and CLM-005 the model found a reason for manual review
(business class, missing receipt) and tried to submit before running `check_per_diem_limits`,
`check_timeliness` and `check_approval_threshold`. The guardrail sent the decision back once
(`review_node` allows only `bounces < 1`). The model did not submit a valid decision after that, so the
notes say "no decision from the model; the rules decide" and the decision source is `rules`, not
"model and rules agree". The final decisions were still correct.

**Change (section 8, cell with `SYSTEM_PROMPT`, `MAX_TURNS`, `review_node`). Keep it small:**
1. In `SYSTEM_PROMPT`, step 2: state that for any claim with an eligible item the model must run all of
   `check_category_eligibility`, `check_receipts`, `check_per_diem_limits`, `check_timeliness` and
   `check_approval_threshold` before `submit_decision`, **even when an earlier check already forces
   MANUAL_REVIEW**. Name the tools explicitly.
2. Replace the magic number in `can_retry` with a constant `MAX_BOUNCES = 2` (allow two send-backs) next to `MAX_TURNS`.
3. Keep the send-back message naming the missing checks. Add "Call only these tools now; call
   submit_decision on its own in the next turn."
4. Nothing else in the graph, the rules, the tools or the validator changes. The model still can never relax a rule.

**Tests (section 13):** keep every existing test. Add at least one scripted-brain test:
"model submits CLM-004 early, is sent back, runs the missing checks, submits MANUAL_REVIEW again:
decision source is `model and rules agree` and the notes contain `sent back`". Test count goes up by at least 1.

**Run:** re-run the notebook offline and commit it with outputs (code cells changed, so `AGENTS.md`
requires this). **This replaces the LLM outputs committed in PR 4 with offline outputs. That is
expected: the final LLM run happens in PR 9.** Bump the `34` in `scripts/check_notebook.py` only in PR 7, not here.

**Do not touch:** any other code cell, `scripts/`, `.github/`, `AGENTS.md`, `README.md`.

**Acceptance criteria:**
- CI passes (the five expected results are unchanged and all tests pass).
- `git diff --stat main` shows only `jaymeetpatel.ipynb` and `UI SS_1.png`.
- The new test appears in the section 13 test table as PASS. The `N of M tests passed` line shows M ≥ 35.
- `grep -o 'MAX_BOUNCES = 2' jaymeetpatel.ipynb` finds the constant.
- The PR describes, in one paragraph, why the PR 4 run fell back to the rules for CLM-004/005, quoting the notes from the committed PR 4 outputs.

---

## PR 7 — Boundary eval set and calibration

**Branch:** `feat/boundary-evals`
**Title:** `feat: add boundary eval set and calibration to the notebook`

**Depends on:** PR 6.

**Goal:** prove the agent is reliable on the edges of the policy, not just on the five sample claims.

**Add to section 13 a new subsection `### Evals: policy boundary cases`** (new markdown cell + code cell(s)
placed after `### Evals: tool use and consistency`, before `## Design Notes & Reasoning`):

1. A list `BOUNDARY_CASES` of about 20 **synthetic test cases**, each built strictly from one Appendix A
   rule, with a hand-written expected decision and expected approved / deducted amounts. A markdown note
   must say: "Synthetic test cases built from Appendix A. They are not graded claims and never appear in
   the final results." Use claim ids `BND-01` … `BND-20`. Cover at least:
   - meals exactly $75/day (APPROVE) and $75.01/day (PARTIAL_APPROVE, $0.01 deducted)
   - a $25.00 item with no receipt (fine) and a $25.01 item with no receipt (MANUAL_REVIEW, POL-RCT-02)
   - airfare under $25 with no receipt and lodging with no receipt (MANUAL_REVIEW: always need a receipt)
   - lodging exactly $200/night and over $200/night
   - ground transport exactly $50/day and over $50/day
   - totals exactly $500 (APPROVE, POL-APR-01), exactly $2,000 (APPROVE, POL-APR-02) and $2,000.01 (MANUAL_REVIEW, POL-APR-03)
   - submitted on day 30 (on time) and day 31 (MANUAL_REVIEW, POL-TIME-01)
   - only ineligible items (REJECT), and ineligible items mixed with eligible ones (PARTIAL_APPROVE)
   - business-class airfare (MANUAL_REVIEW, POL-AIR-01)
2. Boundary cases go through the **same** intake → graph → rules → validator path as the real claims, but
   into a separate store, so they never touch `CLAIM_STORE` results, the audit log of the five claims, the
   dashboard, or the final JSON cell. If the code needs a parameter for a separate claim store, add the
   smallest one possible.
3. Mode: offline by default (CI). In LLM mode run them only if `RUN_BOUNDARY_EVAL_LLM=true` (new env var,
   default `false`; add it to `.env.example` and the README env-var table in the notebook).
4. Report:
   - a table: case id, rule under test, expected, actual, PASS/FAIL
   - accuracy per decision class and overall, printed as exactly one line
     `Boundary eval accuracy: X of N (P%)`
   - a 4×4 confusion table (expected vs actual decision)
   - the Brier score of `confidence` (outcome = decision correct), printed as `Brier score: 0.xxx`
5. Add each boundary case as a test via the existing `check()` helper (group `boundary`), so the test count
   rises to **≥ 50**. Never delete or weaken an existing test.

**Update every hard-coded `34` to the new count consistently:**
- the notebook `### Repository workflow` markdown ("all 34 tests")
- `AGENTS.md` (Section 13 line, and the test count in the PR rules)
- `.github/pull_request_template.md` (`[ ] N/N tests pass`)
- `scripts/check_notebook.py`: the minimum test count becomes the new number. Add a check that the line
  `Boundary eval accuracy: N of N (100%)` is present (offline must be 100%). The failure message must be clear.

**Final cell:** still the last code cell, unchanged, five objects, nine fields.

**Do not touch:** sections 1–12 logic (except the smallest store parameter from step 2), `README.md`, `.github/workflows/`.

**Acceptance criteria:**
- CI passes.
- `python scripts/check_notebook.py <executed>` passes and fails clearly if one boundary case's expected decision is changed in a local copy (describe this test in the PR; don't commit the change).
- `grep -c '"BND-' jaymeetpatel.ipynb` shows the cases exist, and the final JSON cell has no `BND-` id.
- `grep -rn '\b34\b' AGENTS.md .github/ scripts/` returns no test-count references.
- The five expected results are unchanged.

---

## PR 8 — Showcase capabilities in the README and publish CI artifacts

**Branch:** `docs/readme-showcase`
**Title:** `docs: showcase capabilities in README and publish CI artifacts`

**Depends on:** PR 7 (the README quotes the new test count and eval results).

**Change:**
1. `README.md`, at most 40 lines:
   - the CI badge (keep it) and an "Open in Colab" badge linking to
     `https://colab.research.google.com/github/lightningmrj/travel-claim-approval-agent/blob/main/jaymeetpatel.ipynb`
   - the name and a one-line description; "Open `jaymeetpatel.ipynb`. The full README is inside the notebook." stays
   - a **Capabilities** table with columns *Capability* and *Where in the notebook*. Rows: MCP tool
     server (section 4), LangGraph agent with LLM and offline modes (section 8), rules-over-model
     guardrail (section 5), output validator (section 6), injection flag and name masking (section 7),
     human review with interrupt (section 12), hash-chained audit log and metrics (section 9), dashboard
     (`## Dashboard`), tests + tool-use / consistency / boundary evals (section 13), CI
     (`.github/workflows/notebook.yml`), AI coding-agent setup (`docs/AI_ASSISTED_DEVELOPMENT.md`)
   - quick start (install, run headless offline), and a line on Groq LLM mode with `GROQ_API_KEY`
   - a 5-row results table (claim, decision, approved, deducted), copied from `AGENTS.md`
2. `.github/workflows/notebook.yml`: add a step after the check that extracts the final JSON array from
   the executed notebook into `results.json` (small inline `python -c` or a function in
   `scripts/check_notebook.py` behind a `--write-results PATH` flag, standard library only), and add
   `results.json` to the uploaded artifact. The job name stays `notebook`.

**Do not touch:** `jaymeetpatel.ipynb`, `AGENTS.md`, `.claude/`, `.codex/`, `.agents/`.

**Acceptance criteria:**
- CI passes and the artifact contains `executed.ipynb`, `UI SS_1.png` and `results.json`.
- `wc -l README.md` ≤ 40, and every section number in the table matches a real notebook heading.
- Both badges render on the GitHub repo page.

---

## PR 10 — Make the interactive form work in Colab and show review feedback

**Branch:** `fix/colab-form`
**Title:** `fix: make the interactive claim form work in Colab and show review feedback`

**Depends on:** PR 8. **Must merge before PR 9** (it changes a code cell, so it must be in the final LLM run).

**Why:** the README now has an "Open in Colab" badge. In Colab, clicking **Evaluate claim** does nothing.
The click handler uses `asyncio.ensure_future(...)`. Colab does not run the scheduled task, or cannot show
`Output` widget content from callbacks until its custom widget manager is enabled. Any error inside the task is
also swallowed silently.

**Change only the `## Dashboard` form cell (the one that defines `evaluate_from_form`):**
1. At the top of the `try:` block, if running in Colab (`"google.colab" in sys.modules`), call
   `google.colab.output.enable_custom_widget_manager()`. Import it under an alias, because the cell already uses the name `output`.
2. Replace `button.on_click(lambda _: asyncio.ensure_future(evaluate_from_form()))` with a small `run_async(coro)` helper:
   - If an event loop is already running (normal Jupyter), schedule the coroutine as a task. Add a done-callback that,
     if the task raised, prints `Evaluation failed: <ErrorType>: <message>` inside `output`.
   - Otherwise, run it to completion with `asyncio.run(...)`. If that raises "cannot be called from a running event
     loop", fall back to `nest_asyncio.apply()` and `loop.run_until_complete(...)`. Install `nest_asyncio` only if it
     is missing, using the same install pattern as cell 2.
3. Disable the **Evaluate claim** button while a claim is running, and re-enable it in a `finally`.
4. Review form (`review_form` / `on_submit`):
   - On `needs_changes`, show the problems **and** "attempt N of 3".
   - On `gave_up`, disable the Submit button and say the claim stays in manual review.
   - Add a hint under the checkbox: "Tick this if the missing receipt has arrived (POL-RCT-02); writing it in the note is not enough."
5. Add `nest_asyncio` to `requirements.txt` only if step 2 needs it at import time. Otherwise leave it out.

**Do not change:** the agent, the rules, the review desk logic (`apply_review`), tests, or the final cell.

**Acceptance criteria:**
- CI passes; `55 of 55 tests passed`, and the five results are unchanged.
- `git diff --stat main` shows only `jaymeetpatel.ipynb` (plus `requirements.txt` if step 5 applies).
- The cell diff touches only the form cell. All other code cells and outputs are identical; the notebook was re-run offline.
- The PR describes a manual Colab test (Open in Colab → Run all → pick CLM-004 → **Evaluate claim** → result card
  appears → submit an invalid review → problems and "attempt 1 of 3" appear → tick the receipt box with PARTIAL_APPROVE
  $2,800 → decided). Mark it "to be verified by the repo owner" if Codex cannot run Colab.

---

## PR 9 — Final real LLM run (done by the repo owner, not Codex)

**Branch:** `chore/final-llm-run`
**Title:** `chore: final notebook outputs from a real Groq LLM run`

PR 6 and PR 7 re-ran the notebook offline, so the committed outputs are offline again. This PR puts the
real LLM run back, on the final code. Same steps as PR 4:

```bash
git checkout main && git pull && git checkout -b chore/final-llm-run
# .env next to the notebook holds GROQ_API_KEY=...  (AGENT_MODE=auto; unset AGENT_MODE in the shell)
jupyter nbconvert --to notebook --execute --inplace jaymeetpatel.ipynb --ExecutePreprocessor.timeout=900
```

**Check before committing:**
- the mode line says `LLM (groq: openai/gpt-oss-120b)`
- `N of N tests passed` with the new count, and `python scripts/check_notebook.py jaymeetpatel.ipynb` passes
- the five results match the expected results table
- decision source is "model and rules agree" for every claim (if one falls back to `rules`, note why in the PR)
- `grep -c 'gsk_' jaymeetpatel.ipynb` prints `0`
- `git status --short` shows only `jaymeetpatel.ipynb` and `UI SS_1.png` (don't commit `audit_log.jsonl`, `.env`, `.idea/`)

Commit only those two files with `git add jaymeetpatel.ipynb "UI SS_1.png"`.

---

## Release

After PR 9 is merged, tag `v1.0.0` on `main`. Write the GitHub release notes from the merged PR titles.
