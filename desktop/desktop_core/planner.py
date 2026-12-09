import re
from dataclasses import dataclass
from datetime import datetime

ITEM_TYPES = ("Assignment", "Exam")
REALISTIC_WEEKLY_HOURS = 20.0
HEAVY_WEEKLY_HOURS = 30.0
MINUTES_PER_HOUR = 60.0


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_NAME_LENGTH = 2
DEFAULT_MIN_PASSWORD_LENGTH = 6


class PlannerError(Exception):
    """Raised when a domain rule in the academic planner is violated."""


class AuthValidationError(PlannerError):
    """Raised when login or registration form input fails validation."""

    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


@dataclass(frozen=True)
class Course:
    code: str
    name: str

    @property
    def display_name(self) -> str:
        if self.code and self.name and self.code.lower() != self.name.lower():
            return f"{self.code} — {self.name}"
        return self.name or self.code


def format_hours(hours: float) -> str:
    rounded = round(float(hours), 2)
    if rounded == int(rounded):
        return f"{int(rounded)}h"
    return f"{rounded:g}h"


def parse_effort_hours(text: str | int | float | None) -> float:
    if text is None:
        return 0.0
    if isinstance(text, (int, float)):
        return max(0.0, round(float(text), 2))
    cleaned = str(text).strip().lower()
    if not cleaned:
        return 0.0
    min_pattern = r"(\d+(?:\.\d+)?)\s*(?:m|min|mins|minute|minutes)"
    min_match = re.fullmatch(min_pattern, cleaned)
    if min_match:
        return round(float(min_match.group(1)) / MINUTES_PER_HOUR, 2)
    hr_match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hour|hours)?",
        cleaned,
    )
    if hr_match:
        return round(float(hr_match.group(1)), 2)
    any_num = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if any_num:
        return round(float(any_num.group(1)), 2)
    return 0.0


def validate_effort_input(text: str) -> tuple[float, str]:
    raw = (text or "").strip()
    if not raw:
        raise PlannerError("Enter estimated effort in hours (e.g. 3 or 2.5).")
    cleaned = raw.lower()
    min_pattern = r"(\d+(?:\.\d+)?)\s*(?:m|min|mins|minute|minutes)"
    min_match = re.fullmatch(min_pattern, cleaned)
    if min_match:
        hours = round(float(min_match.group(1)) / MINUTES_PER_HOUR, 2)
    else:
        hr_match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hour|hours)?",
            cleaned,
        )
        if not hr_match:
            raise PlannerError(
                "Effort must be a positive number of hours (e.g. 4 or 2.5h)."
            )
        hours = round(float(hr_match.group(1)), 2)
    if hours <= 0:
        raise PlannerError("Estimated effort must be greater than 0 hours.")
    return hours, format_hours(hours)


def calculate_total_effort(
    items: list[dict],
    include_completed: bool = True,
) -> float:
    total = 0.0
    for item in items:
        if not include_completed and item.get("completed", 0):
            continue
        hours = item.get("effort_hours")
        if not hours:
            hours = parse_effort_hours(item.get("effort", ""))
        total += float(hours)
    return round(total, 2)


def evaluate_workload(hours: float) -> tuple[str, str]:
    if hours <= 0:
        return "No deadlines this week", "gray"
    if hours <= REALISTIC_WEEKLY_HOURS:
        return "Realistic plan", "#79c89d"
    if hours <= HEAVY_WEEKLY_HOURS:
        return "Heavy week — pace yourself", "#f0b45b"
    return "Overloaded week — start early!", "#ff8b8b"


class StudentPlanner:
    """In-memory student aggregate enforcing course and deadline rules."""

    def __init__(self, student_name: str):
        self.student_name = student_name
        self._courses: dict[str, Course] = {}
        self._items: list[dict] = []
        self._next_id = 1

    @property
    def courses(self) -> dict[str, Course]:
        return dict(self._courses)

    @property
    def items(self) -> list[dict]:
        return list(self._items)

    def add_course(self, code: str, name: str = "") -> Course:
        clean_code = (code or "").strip()
        clean_name = (name or "").strip() or clean_code
        if not clean_code:
            raise PlannerError("Enter a course code or name.")
        key = clean_code.upper()
        if key in self._courses:
            raise PlannerError("Course already exists")
        course = Course(code=clean_code, name=clean_name)
        self._courses[key] = course
        return course

    def edit_course(
        self,
        old_code: str,
        new_code: str,
        new_name: str = "",
    ) -> Course:
        old_key = (old_code or "").strip().upper()
        if old_key not in self._courses:
            raise PlannerError(f"{old_code} is not registered")
        clean_code = (new_code or "").strip()
        clean_name = (new_name or "").strip() or clean_code
        if not clean_code:
            raise PlannerError("Enter a course code or name.")
        new_key = clean_code.upper()
        if new_key != old_key and new_key in self._courses:
            raise PlannerError("Course already exists")
        updated = Course(code=clean_code, name=clean_name)
        del self._courses[old_key]
        self._courses[new_key] = updated
        for item in self._items:
            if item["course_code"].upper() == old_key:
                item["course_code"] = updated.code
                item["course"] = updated.display_name
        return updated

    def drop_course(self, code: str) -> None:
        key = (code or "").strip().upper()
        if key not in self._courses:
            raise PlannerError(f"{code} is not registered")
        removed = self._courses.pop(key)
        self._items = [
            item for item in self._items if item["course_code"].upper() != key
        ]
        _ = removed

    def add_deadline(
        self,
        course_code: str,
        title: str,
        due_date: str,
        effort: str,
        item_type: str = "Assignment",
    ) -> dict:
        key = (course_code or "").strip().upper()
        if key not in self._courses:
            raise PlannerError(f"Course {course_code} is not registered")
        clean_title = (title or "").strip()
        if not clean_title:
            raise PlannerError("Enter a title for the assignment or exam.")
        try:
            due_iso = datetime.strptime(due_date.strip(), "%Y-%m-%d").date().isoformat()
        except ValueError as exc:
            raise PlannerError("Use a valid date in YYYY-MM-DD format.") from exc
        hours, effort_label = validate_effort_input(str(effort))
        normalized_type = "Exam" if item_type == "Exam" else "Assignment"
        course = self._courses[key]
        record = {
            "id": self._next_id,
            "course_code": course.code,
            "course": course.display_name,
            "title": clean_title,
            "due_date": due_iso,
            "effort": effort_label,
            "item_type": normalized_type,
            "effort_hours": hours,
            "completed": 0,
        }
        self._next_id += 1
        self._items.append(record)
        return record

    def items_in_range(self, start_iso: str, end_iso: str) -> list[dict]:
        return [
            item
            for item in self._items
            if start_iso <= item["due_date"] <= end_iso
        ]

    def weekly_effort(self, start_iso: str, end_iso: str) -> float:
        return calculate_total_effort(self.items_in_range(start_iso, end_iso))

    def remaining_effort(self) -> float:
        return calculate_total_effort(self._items, include_completed=False)


def validate_email_format(email: str) -> str:
    clean = (email or "").strip().lower()
    if not clean:
        raise AuthValidationError("email", "Please enter your email address.")
    if not EMAIL_PATTERN.fullmatch(clean):
        raise AuthValidationError(
            "email",
            "Enter a valid email address (e.g. name@edu.eg).",
        )
    return clean


def validate_login_inputs(email: str, password: str) -> tuple[str, str]:
    clean_email = validate_email_format(email)
    if not password:
        raise AuthValidationError("password", "Please enter your password.")
    return clean_email, password


def validate_registration_inputs(
    name: str,
    email: str,
    password: str,
    confirm_password: str | None = None,
    min_password_len: int = DEFAULT_MIN_PASSWORD_LENGTH,
) -> tuple[str, str, str]:
    clean_name = " ".join((name or "").strip().split())
    if not clean_name:
        raise AuthValidationError("name", "Please enter your full name.")
    if len(clean_name) < MIN_NAME_LENGTH:
        raise AuthValidationError(
            "name",
            "Full name must be at least 2 characters.",
        )
    clean_email = validate_email_format(email)
    if not password:
        raise AuthValidationError("password", "Please enter a password.")
    if len(password) < min_password_len:
        raise AuthValidationError(
            "password",
            f"Password must be at least {min_password_len} characters.",
        )
    if confirm_password is not None and password != confirm_password:
        raise AuthValidationError(
            "confirm_password",
            "Passwords do not match.",
        )
    return clean_name, clean_email, password
