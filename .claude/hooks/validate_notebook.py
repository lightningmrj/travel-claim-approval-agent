"""Validate the committed notebook after Claude Code shell commands."""

import sys
from pathlib import Path

import nbformat


def main() -> int:
    notebook_path = Path(__file__).resolve().parents[2] / "jaymeetpatel.ipynb"
    try:
        notebook = nbformat.read(notebook_path, as_version=4)
        nbformat.validate(notebook)
    except Exception as exc:  # noqa: BLE001 - the hook must report any validation failure
        print(f"Notebook validation failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
