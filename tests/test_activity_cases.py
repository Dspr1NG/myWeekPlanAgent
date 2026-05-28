from __future__ import annotations

from scripts.validate_cases import EXPECTED_COUNT, validate_cases_file


def test_activity_planning_cases_are_valid() -> None:
    cases = validate_cases_file()

    assert len(cases) == EXPECTED_COUNT
