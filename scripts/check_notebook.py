"""Validate the executed travel-reimbursement notebook outputs."""

from __future__ import annotations

import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import NoReturn, Sequence


EXPECTED_FIELDS = [
    "claim_id",
    "decision",
    "approved_amount",
    "deducted_amount",
    "missing_docs",
    "policy_refs",
    "confidence",
    "explanation",
    "tools_used",
]

EXPECTED_RESULTS = {
    "CLM-001": ("APPROVE", Decimal("1110.00"), Decimal("0.00")),
    "CLM-002": ("REJECT", Decimal("0.00"), Decimal("380.00")),
    "CLM-003": ("PARTIAL_APPROVE", Decimal("840.00"), Decimal("100.00")),
    "CLM-004": ("MANUAL_REVIEW", Decimal("0.00"), Decimal("0.00")),
    "CLM-005": ("MANUAL_REVIEW", Decimal("0.00"), Decimal("0.00")),
}

MIN_TEST_COUNT = 55
BOUNDARY_CASE_COUNT = 20
TEST_COUNT_PATTERN = re.compile(r"(?<!\d)(\d+)\s+of\s+(\d+)\s+tests\s+passed\b")
BOUNDARY_ACCURACY_PATTERN = re.compile(r"Boundary eval accuracy:\s*(\d+)\s+of\s+(\d+)\s+\((\d+)%\)")
TWO_DECIMAL_PLACES = Decimal("0.01")


def fail(message: str) -> NoReturn:
    """Print a clear validation failure and exit with status one."""

    print(f"check_notebook: FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def as_text(value: object) -> str:
    """Return notebook text fields in a consistent string form."""

    if isinstance(value, list):
        return "".join(str(part) for part in value)
    return str(value)


def output_text(output: dict[str, object]) -> str:
    """Collect human-readable text from a notebook output."""

    parts: list[str] = []
    if "text" in output:
        parts.append(as_text(output["text"]))
    data = output.get("data")
    if isinstance(data, dict):
        for mime_type in ("text/plain", "text/markdown"):
            if mime_type in data:
                parts.append(as_text(data[mime_type]))
    return "".join(parts)


def load_notebook(path: Path) -> dict[str, object]:
    """Load and minimally validate a notebook JSON document."""

    if not path.is_file():
        fail(f"notebook does not exist: {path}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"could not read notebook {path}: {exc}")
    if not isinstance(document, dict) or not isinstance(document.get("cells"), list):
        fail("notebook JSON does not contain a cells array")
    return document


def notebook_outputs(document: dict[str, object]) -> list[tuple[int, dict[str, object]]]:
    """Return all output records with their cell indexes."""

    outputs: list[tuple[int, dict[str, object]]] = []
    cells = document["cells"]
    assert isinstance(cells, list)
    for cell_index, cell in enumerate(cells):
        if not isinstance(cell, dict):
            fail(f"cell {cell_index} is not an object")
        cell_outputs = cell.get("outputs", [])
        if not isinstance(cell_outputs, list):
            fail(f"cell {cell_index} outputs is not an array")
        for output_index, output in enumerate(cell_outputs):
            if not isinstance(output, dict):
                fail(f"cell {cell_index} output {output_index} is not an object")
            outputs.append((cell_index, output))
    return outputs


def check_for_errors(outputs: list[tuple[int, dict[str, object]]]) -> None:
    """Reject any notebook cell containing an error output."""

    for cell_index, output in outputs:
        if output.get("output_type") == "error":
            error_name = output.get("ename", "error")
            error_value = output.get("evalue", "")
            fail(f"cell {cell_index} has an error output: {error_name}: {error_value}")


def check_test_count(outputs: list[tuple[int, dict[str, object]]]) -> tuple[int, int]:
    """Require a passing test-count line with at least the committed test count."""

    matches: list[tuple[int, int, int]] = []
    for cell_index, output in outputs:
        for match in TEST_COUNT_PATTERN.finditer(output_text(output)):
            matches.append((cell_index, int(match.group(1)), int(match.group(2))))
    if not matches:
        fail("output matching '<N> of <M> tests passed' was not found")
    for cell_index, passed, total in matches:
        if passed != total:
            fail(f"cell {cell_index} reports {passed} of {total} tests passed")
        if total < MIN_TEST_COUNT:
            fail(f"cell {cell_index} reports only {total} tests; at least {MIN_TEST_COUNT} are required")
    _, passed, total = matches[-1]
    return passed, total


def check_boundary_accuracy(outputs: list[tuple[int, dict[str, object]]]) -> None:
    """Require the offline boundary eval to report every case as correct."""

    matches: list[tuple[int, int, int, int]] = []
    for cell_index, output in outputs:
        for match in BOUNDARY_ACCURACY_PATTERN.finditer(output_text(output)):
            matches.append((cell_index, int(match.group(1)), int(match.group(2)), int(match.group(3))))
    if not matches:
        fail("boundary eval accuracy line was not found; expected 'Boundary eval accuracy: 20 of 20 (100%)'")
    cell_index, correct, total, percent = matches[-1]
    if total != BOUNDARY_CASE_COUNT or correct != total or percent != 100:
        fail(f"cell {cell_index} reports boundary eval accuracy {correct} of {total} ({percent}%); expected {BOUNDARY_CASE_COUNT} of {BOUNDARY_CASE_COUNT} (100%)")


def parse_final_results(document: dict[str, object]) -> list[object]:
    """Parse the JSON array printed by the final code cell."""

    cells = document["cells"]
    assert isinstance(cells, list)
    code_cells = [cell for cell in cells if isinstance(cell, dict) and cell.get("cell_type") == "code"]
    if not code_cells:
        fail("notebook has no code cells")
    final_cell = code_cells[-1]
    outputs = final_cell.get("outputs", [])
    if not isinstance(outputs, list):
        fail("final code cell outputs is not an array")
    printed = "".join(
        output_text(output)
        for output in outputs
        if isinstance(output, dict)
    ).strip()
    if not printed:
        fail("final code cell has no output")
    try:
        results = json.loads(printed)
    except json.JSONDecodeError as exc:
        fail(f"final code cell output is not JSON: {exc}")
    if not isinstance(results, list):
        fail("final code cell output is not a JSON array")
    return results


def amount_at_two_decimals(value: object, field: str, claim_id: str) -> Decimal:
    """Convert a JSON number to a two-decimal Decimal or fail."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(f"{claim_id} {field} is not a number")
    try:
        return Decimal(str(value)).quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        fail(f"{claim_id} {field} is not a finite amount: {exc}")


def check_results(results: list[object]) -> None:
    """Validate the final result schema, values, and policy references."""

    if len(results) != 5:
        fail(f"final JSON array has {len(results)} objects; expected exactly 5")

    seen: set[str] = set()
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            fail(f"final result {index + 1} is not an object")
        if list(result) != EXPECTED_FIELDS:
            fail(
                f"final result {index + 1} keys must be exactly {EXPECTED_FIELDS} in that order; "
                f"got {list(result)}"
            )

        claim_id = result["claim_id"]
        if not isinstance(claim_id, str) or claim_id not in EXPECTED_RESULTS:
            fail(f"final result {index + 1} has unexpected claim_id: {claim_id!r}")
        if claim_id in seen:
            fail(f"claim {claim_id} appears more than once")
        seen.add(claim_id)

        expected_decision, expected_approved, expected_deducted = EXPECTED_RESULTS[claim_id]
        if result["decision"] != expected_decision:
            fail(f"{claim_id} decision is {result['decision']!r}; expected {expected_decision!r}")
        approved = amount_at_two_decimals(result["approved_amount"], "approved_amount", claim_id)
        deducted = amount_at_two_decimals(result["deducted_amount"], "deducted_amount", claim_id)
        if approved != expected_approved:
            fail(f"{claim_id} approved_amount is {approved}; expected {expected_approved}")
        if deducted != expected_deducted:
            fail(f"{claim_id} deducted_amount is {deducted}; expected {expected_deducted}")

        confidence = result["confidence"]
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            fail(f"{claim_id} confidence must be between 0 and 1")

        policy_refs = result["policy_refs"]
        if not isinstance(policy_refs, list) or not policy_refs:
            fail(f"{claim_id} policy_refs must be a non-empty list")
        if any(not isinstance(ref, str) or not ref.startswith("POL-") for ref in policy_refs):
            fail(f"{claim_id} policy_refs must contain only ids beginning with POL-")

    missing = sorted(set(EXPECTED_RESULTS) - seen)
    if missing:
        fail(f"final results are missing claims: {', '.join(missing)}")


def check_dashboard_image(notebook_path: Path) -> None:
    """Require the dashboard image beside the executed notebook."""

    image_path = notebook_path.with_name("UI SS_1.png")
    if not image_path.is_file():
        fail(f"dashboard image was not created next to the notebook: {image_path}")


def write_results(results: list[object], output_path: Path) -> None:
    """Write validated final results as a portable JSON artifact."""

    try:
        output_path.write_text(
            json.dumps(results, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        fail(f"could not write results artifact {output_path}: {exc}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run all notebook acceptance checks."""

    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) not in (1, 3) or (len(arguments) == 3 and arguments[1] != "--write-results"):
        print(
            "Usage: python scripts/check_notebook.py EXECUTED_NOTEBOOK "
            "[--write-results RESULTS_JSON]",
            file=sys.stderr,
        )
        return 2

    notebook_path = Path(arguments[0])
    results_path = Path(arguments[2]) if len(arguments) == 3 else None
    document = load_notebook(notebook_path)
    outputs = notebook_outputs(document)
    check_for_errors(outputs)
    check_boundary_accuracy(outputs)
    passed, total = check_test_count(outputs)
    results = parse_final_results(document)
    check_results(results)
    check_dashboard_image(notebook_path)
    if results_path is not None:
        write_results(results, results_path)
    print(f"check_notebook: PASS: {passed} of {total} tests passed; 5 results validated; dashboard image present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
