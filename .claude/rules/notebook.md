---
paths: ["**/*.ipynb"]
---

- Follow `AGENTS.md`; it is the source of truth for notebook and repository rules.
- Use `nbformat` to edit notebook cells; never hand-edit notebook JSON.
- Keep existing code-cell outputs when changing markdown only.
- Never import repository files from the notebook.
- Keep the final cell's nine-field JSON result contract unchanged.
- Re-run the notebook offline after any code-cell change.
