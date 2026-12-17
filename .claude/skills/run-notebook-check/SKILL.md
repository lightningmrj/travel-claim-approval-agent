---
name: run-notebook-check
description: Use before reviewing or opening a PR to execute and validate the notebook offline; do not use it to write to the committed notebook.
allowed-tools: Bash(AGENT_MODE=offline jupyter nbconvert *) Bash(python3 scripts/check_notebook.py *)
---

# Run the notebook check

1. Create a temporary directory and copy `jaymeetpatel.ipynb` into it.
2. From that directory, run `AGENT_MODE=offline jupyter nbconvert --to notebook --execute --output executed.ipynb --ExecutePreprocessor.timeout=300 jaymeetpatel.ipynb`.
3. Run `python3 scripts/check_notebook.py <temporary-directory>/executed.ipynb`.
4. Report the checker summary table and the `N of M tests passed` count.
5. Never write to the committed notebook or commit generated `audit_log.jsonl` files.
