---
name: edit-notebook-markdown
description: Use when changing notebook markdown by heading; do not use it for code-cell edits or hand-editing notebook JSON.
---

# Edit notebook markdown

1. Find the target cell by its heading before editing.
2. Use a short `nbformat` script that loads the notebook, edits only `source`, calls `nbformat.validate`, and writes the notebook.
3. Include the script as an inline code block in the change notes:

   ```python
   import nbformat

   path = "jaymeetpatel.ipynb"
   notebook = nbformat.read(path, as_version=4)
   notebook.cells[target_index].source = new_source
   nbformat.validate(notebook)
   nbformat.write(notebook, path)
   ```

4. Compare cells before and after to confirm that only the intended markdown cells changed and every code-cell output is identical.
