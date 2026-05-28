from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES_PATH = ROOT / "cases" / "activity_planning_cases.jsonl"
EXPECTED_COUNT = 100

ALLOWED_TAGS = {
    "family",
    "couple",
    "friends",
    "elderly",
    "solo",
    "business",
    "colleagues",
    "time_window",
    "budget",
    "weather",
    "distance",
    "mobility",
    "diet",
    "transport",
    "missing_info",
    "ambiguous_preference",
    "multi_party_conflict",
    "change_request",
    "fallback_needed",
    "poi_search",
    "weather_check",
    "route_plan",
    "booking_or_reservation",
    "message_generation",
}

REQUIRED_TAG_COVERAGE = {
    "family",
    "couple",
    "friends",
    "elderly",
    "solo",
    "business",
    "colleagues",
    "weather",
    "budget",
    "transport",
    "missing_info",
    "ambiguous_preference",
    "change_request",
    "fallback_needed",
    "mobility",
    "diet",
}

REQUIRED_CAPABILITY_COVERAGE = {
    "weather_check",
    "poi_search",
    "route_plan",
    "booking_or_reservation",
    "message_generation",
    "clarification_or_defaults",
    "tool_failure_fallback",
    "accessibility_filter",
    "diet_filter",
}

ID_PATTERN = re.compile(r"^CASE-(\d{3})$")


class CaseValidationError(AssertionError):
    pass


def load_cases(path: Path = DEFAULT_CASES_PATH) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                item = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise CaseValidationError(f"line {line_number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(item, dict):
                raise CaseValidationError(f"line {line_number}: case must be a JSON object")
            cases.append(item)
    return cases


def validate_cases(cases: list[dict[str, Any]]) -> None:
    if len(cases) != EXPECTED_COUNT:
        raise CaseValidationError(f"expected {EXPECTED_COUNT} cases, got {len(cases)}")

    seen_ids: set[str] = set()
    covered_tags: set[str] = set()
    covered_capabilities: set[str] = set()

    for index, item in enumerate(cases, start=1):
        case_id = _require_string(item, "id", index)
        expected_id = f"CASE-{index:03d}"
        if case_id != expected_id:
            raise CaseValidationError(f"{case_id}: expected sequential id {expected_id}")
        if case_id in seen_ids:
            raise CaseValidationError(f"{case_id}: duplicated id")
        seen_ids.add(case_id)

        if not ID_PATTERN.match(case_id):
            raise CaseValidationError(f"{case_id}: id must match CASE-001 format")

        _require_string(item, "query", index)
        _require_string(item, "notes", index)
        tags = _require_string_list(item, "tags", case_id)
        capabilities = _require_string_list(item, "expected_capabilities", case_id)

        unknown_tags = sorted(set(tags) - ALLOWED_TAGS)
        if unknown_tags:
            raise CaseValidationError(f"{case_id}: unknown tags: {', '.join(unknown_tags)}")

        covered_tags.update(tags)
        covered_capabilities.update(capabilities)

    missing_tags = sorted(REQUIRED_TAG_COVERAGE - covered_tags)
    if missing_tags:
        raise CaseValidationError(f"missing required tag coverage: {', '.join(missing_tags)}")

    missing_capabilities = sorted(REQUIRED_CAPABILITY_COVERAGE - covered_capabilities)
    if missing_capabilities:
        raise CaseValidationError(
            f"missing required capability coverage: {', '.join(missing_capabilities)}"
        )


def validate_cases_file(path: Path = DEFAULT_CASES_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        raise CaseValidationError(f"cases file does not exist: {path}")
    cases = load_cases(path)
    validate_cases(cases)
    return cases


def _require_string(item: dict[str, Any], field: str, index: int) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not value.strip():
        case_id = item.get("id") if isinstance(item.get("id"), str) else f"line {index}"
        raise CaseValidationError(f"{case_id}: field {field} must be a non-empty string")
    return value


def _require_string_list(item: dict[str, Any], field: str, case_id: str) -> list[str]:
    value = item.get(field)
    if not isinstance(value, list) or not value:
        raise CaseValidationError(f"{case_id}: field {field} must be a non-empty list")
    if not all(isinstance(entry, str) and entry.strip() for entry in value):
        raise CaseValidationError(f"{case_id}: field {field} must contain only non-empty strings")
    return value


def main() -> int:
    try:
        cases = validate_cases_file()
    except CaseValidationError as exc:
        print(f"Activity cases validation FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"Activity cases validation PASS: {len(cases)} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
