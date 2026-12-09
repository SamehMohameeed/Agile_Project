from datetime import date

import pytest
from desktop_core.clash_policies import ClashPolicy, ClashWarning, detect_clashes
from desktop_core.planner import (
    AuthValidationError,
    Course,
    PlannerError,
    StudentPlanner,
    calculate_total_effort,
    evaluate_workload,
    format_hours,
    parse_effort_hours,
    validate_effort_input,
    validate_login_inputs,
    validate_registration_inputs,
)


def test_course_display_name_variants():
    titled = Course(code="SET312", name="Agile Software Engineering")
    same = Course(code="SET312", name="SET312")
    assert titled.display_name == "SET312 — Agile Software Engineering"
    assert same.display_name == "SET312"


def test_add_course_and_refuse_duplicate_case_insensitive():
    planner = StudentPlanner("2023001")
    planner.add_course("SET312", "Agile Software Engineering")
    assert "SET312" in planner.courses

    with pytest.raises(PlannerError, match="Course already exists"):
        planner.add_course("set312", "Software Engineering")


def test_add_course_rejects_blank_code():
    planner = StudentPlanner("2023001")
    with pytest.raises(PlannerError):
        planner.add_course("   ")


def test_edit_and_drop_registered_and_unregistered_course():
    planner = StudentPlanner("2023001")
    planner.add_course("SET312", "Agile Software Engineering")
    planner.add_course("CS301", "Algorithms")
    planner.add_deadline("SET312", "Sprint 1", "2026-12-10", "3h")

    updated = planner.edit_course("SET312", "SET313", "Advanced Agile")
    assert updated.code == "SET313"
    assert planner.items[0]["course_code"] == "SET313"

    with pytest.raises(PlannerError, match="Course already exists"):
        planner.edit_course("SET313", "cs301", "Collision")
    with pytest.raises(PlannerError, match="is not registered"):
        planner.edit_course("MISSING", "NEW1", "Missing")
    with pytest.raises(PlannerError):
        planner.edit_course("SET313", "   ")

    assert planner.remaining_effort() == 3.0
    planner.drop_course("SET313")
    assert "SET313" not in planner.courses
    assert len(planner.items) == 0

    with pytest.raises(PlannerError, match="is not registered"):
        planner.drop_course("SET999")


def test_add_deadline_validation_and_weekly_effort():
    planner = StudentPlanner("2023001")
    planner.add_course("CS301", "Algorithms")

    with pytest.raises(PlannerError, match="is not registered"):
        planner.add_deadline("UNKNOWN", "HW1", "2026-12-10", "2h")
    with pytest.raises(PlannerError, match="Enter a title"):
        planner.add_deadline("CS301", "   ", "2026-12-10", "2h")
    with pytest.raises(PlannerError, match="YYYY-MM-DD"):
        planner.add_deadline("CS301", "HW1", "10-12-2026", "2h")

    planner.add_deadline("CS301", "Midterm", "2026-12-08", "6.5h", "Exam")
    planner.add_deadline("CS301", "Graph Lab", "2026-12-11", "4", "Assignment")
    planner.add_deadline("CS301", "Next Week", "2026-12-18", "5h", "Assignment")

    assert planner.weekly_effort("2026-12-07", "2026-12-13") == 10.5


@pytest.mark.parametrize(
    "raw, expected",
    [
        (None, 0.0),
        (4.5, 4.5),
        ("   ", 0.0),
        ("90 min", 1.5),
        ("3.5 hrs", 3.5),
        ("about 4 hours total", 4.0),
        ("no digits", 0.0),
    ],
)
def test_parse_effort_hours(raw, expected):
    assert parse_effort_hours(raw) == expected


def test_validate_effort_input_and_format_hours():
    assert format_hours(4.0) == "4h"
    assert format_hours(2.5) == "2.5h"
    assert validate_effort_input("90m") == (1.5, "1.5h")
    assert validate_effort_input("4") == (4.0, "4h")

    for bad in ("", "abc", "0", "0m"):
        with pytest.raises(PlannerError):
            validate_effort_input(bad)


def test_calculate_total_effort_and_workload_bands():
    items = [
        {"effort": "3h", "completed": 0},
        {"effort_hours": 5.5, "completed": 1},
    ]
    assert calculate_total_effort(items, include_completed=True) == 8.5
    assert calculate_total_effort(items, include_completed=False) == 3.0

    assert evaluate_workload(0)[0] == "No deadlines this week"
    assert evaluate_workload(12)[0] == "Realistic plan"
    assert evaluate_workload(25)[0] == "Heavy week — pace yourself"
    assert evaluate_workload(35)[0] == "Overloaded week — start early!"


def _item(
    item_id: int,
    course: str,
    title: str,
    due_date: str,
    item_type: str = "Assignment",
    effort_hours: float = 3.0,
    completed: int = 0,
) -> dict:
    return {
        "id": item_id,
        "course": course,
        "title": title,
        "due_date": due_date,
        "item_type": item_type,
        "effort": f"{effort_hours:g}h",
        "effort_hours": effort_hours,
        "completed": completed,
    }


def test_two_exams_same_day_raises_exam_clash():
    items = [
        _item(1, "CS301", "Algorithms Midterm", "2026-12-10", "Exam"),
        _item(2, "CS305", "Databases Midterm", "2026-12-10", "Exam"),
    ]
    clashes = detect_clashes(items)
    assert len(clashes) == 1
    assert clashes[0].kind == "exam_same_day"
    assert clashes[0].item_ids == {1, 2}
    assert clashes[0].affected_dates == {date(2026, 12, 10)}


def test_one_exam_and_one_assignment_same_day_has_no_clash():
    items = [
        _item(1, "CS301", "Algorithms Midterm", "2026-12-10", "Exam"),
        _item(2, "SET312", "Sprint Backlog", "2026-12-10", "Assignment"),
    ]
    assert detect_clashes(items) == []


@pytest.mark.parametrize(
    "day1_count, day2_count, expected_clashes",
    [(2, 1, 0), (3, 0, 0), (2, 2, 1), (4, 0, 1)],
)
def test_two_day_window_deadline_rule_boundaries(
    day1_count,
    day2_count,
    expected_clashes,
):
    items = []
    next_id = 1
    for _ in range(day1_count):
        items.append(_item(next_id, "CS301", f"T{next_id}", "2026-12-10"))
        next_id += 1
    for _ in range(day2_count):
        items.append(_item(next_id, "CS305", f"T{next_id}", "2026-12-11"))
        next_id += 1

    assert len(detect_clashes(items)) == expected_clashes


def test_subset_window_deduplication_and_sliding_distinct_windows():
    subset_items = [
        _item(1, "C1", "A1", "2026-12-09"),
        _item(2, "C1", "A2", "2026-12-10"),
        _item(3, "C2", "A3", "2026-12-10"),
        _item(4, "C3", "A4", "2026-12-10"),
        _item(5, "C4", "A5", "2026-12-10"),
    ]
    clashes = detect_clashes(subset_items)
    assert len(clashes) == 1
    assert len(clashes[0].items) == 5

    sliding_items = [
        _item(1, "C1", "A1", "2026-12-10"),
        _item(2, "C2", "A2", "2026-12-10"),
        _item(3, "C3", "A3", "2026-12-11"),
        _item(4, "C4", "A4", "2026-12-11"),
        _item(5, "C1", "A5", "2026-12-12"),
        _item(6, "C2", "A6", "2026-12-12"),
    ]
    assert len(detect_clashes(sliding_items)) == 2


def test_completed_items_ignored_by_default():
    items = [
        _item(1, "CS301", "Exam 1", "2026-12-10", "Exam", completed=1),
        _item(2, "CS305", "Exam 2", "2026-12-10", "Exam", completed=0),
    ]
    assert detect_clashes(items) == []
    assert len(detect_clashes(items, include_completed=True)) == 1


class DailyEffortCapPolicy(ClashPolicy):
    """OCP test policy: flags days > 10h effort without editing detect_clashes."""

    MAX_DAILY_HOURS = 10.0

    def evaluate(self, active_items: list[dict]) -> list[ClashWarning]:
        by_day: dict[date, list[dict]] = {}
        for item in active_items:
            by_day.setdefault(date.fromisoformat(item["due_date"]), []).append(item)
        warnings = []
        for day, day_items in sorted(by_day.items()):
            if sum(i["effort_hours"] for i in day_items) > self.MAX_DAILY_HOURS:
                warnings.append(
                    ClashWarning(
                        kind="daily_effort_cap",
                        start_date=day,
                        end_date=day,
                        items=day_items,
                        message="Daily effort exceeds 10h",
                    )
                )
        return warnings


def test_open_closed_principle_custom_clash_policy():
    items = [
        _item(1, "CS301", "Big Project", "2026-12-10", effort_hours=7.0),
        _item(2, "SET312", "Case Study", "2026-12-10", effort_hours=5.0),
    ]
    clashes = detect_clashes(items, policies=[DailyEffortCapPolicy()])
    assert len(clashes) == 1
    assert clashes[0].kind == "daily_effort_cap"


@pytest.mark.parametrize(
    "email, password, expected_field, expected_msg",
    [
        ("", "secret1", "email", "enter your email"),
        ("not-an-email", "secret1", "email", "valid email"),
        ("student@edu.eg", "", "password", "enter your password"),
    ],
)
def test_login_validation_error_cases(email, password, expected_field, expected_msg):
    with pytest.raises(AuthValidationError) as exc_info:
        validate_login_inputs(email, password)
    assert exc_info.value.field == expected_field
    assert expected_msg in str(exc_info.value)


@pytest.mark.parametrize(
    "name, email, password, confirm, expected_field, expected_msg",
    [
        ("   ", "a@b.eg", "secret1", "secret1", "name", "full name"),
        ("A", "a@b.eg", "secret1", "secret1", "name", "at least 2"),
        ("Sameh", "", "secret1", "secret1", "email", "enter your email"),
        ("Sameh", "bad@", "secret1", "secret1", "email", "valid email"),
        ("Sameh", "a@b.eg", "", "", "password", "enter a password"),
        ("Sameh", "a@b.eg", "12345", "12345", "password", "at least 6"),
        ("Sameh", "a@b.eg", "secret1", "other12", "confirm_password", "do not match"),
    ],
)
def test_registration_validation_error_cases(
    name,
    email,
    password,
    confirm,
    expected_field,
    expected_msg,
):
    with pytest.raises(AuthValidationError) as exc_info:
        validate_registration_inputs(name, email, password, confirm_password=confirm)
    assert exc_info.value.field == expected_field
    assert expected_msg in str(exc_info.value)


def test_valid_auth_inputs_normalization():
    email, pw = validate_login_inputs("  SAMEH@EDU.EG ", "secret1")
    assert email == "sameh@edu.eg"
    assert pw == "secret1"

    name, reg_email, reg_pw = validate_registration_inputs(
        "  Sameh   Mohamed ",
        " SAMEH@EDU.EG ",
        "secret1",
        confirm_password="secret1",
    )
    assert name == "Sameh Mohamed"
    assert reg_email == "sameh@edu.eg"
    assert reg_pw == "secret1"
