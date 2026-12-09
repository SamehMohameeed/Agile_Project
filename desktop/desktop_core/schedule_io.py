import csv
import io
import json
from datetime import date, datetime, timedelta
from pathlib import Path

from desktop_core.planner import PlannerError, format_hours, validate_effort_input


class FileScheduleWriter:
    """Default persistence writer for exporting shared schedules safely."""

    def write(self, destination: str | Path, text: str) -> None:
        with open(destination, "w", encoding="utf-8") as handle:
            handle.write(text)


def export_schedule_csv(
    items: list[dict],
    destination: str | Path | None = None,
    writer: FileScheduleWriter | None = None,
) -> str:
    output = io.StringIO()
    csv_writer = csv.writer(output, lineterminator="\n")
    csv_writer.writerow(["code", "course", "title", "type", "due_date", "effort"])
    for item in items:
        effort_val = item.get("effort") or format_hours(item.get("effort_hours", 0))
        code_val = item.get("course_code") or item["course"]
        name_val = item.get("course_name") or item["course"]
        csv_writer.writerow(
            [
                code_val,
                name_val,
                item["title"],
                item["item_type"],
                item["due_date"],
                effort_val,
            ]
        )
    csv_text = output.getvalue()
    if destination is not None or writer is not None:
        target = destination if destination is not None else "shared_schedule.csv"
        (writer or FileScheduleWriter()).write(target, csv_text)
    return csv_text


def parse_shared_schedule_csv(csv_text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames:
        raise PlannerError("CSV file is empty or missing headers.")

    parsed: list[dict] = []
    for line_no, row in enumerate(reader, start=2):
        if not any((v or "").strip() for v in row.values()):
            continue
        code = _pick(row, ("code", "course_code"))
        course = _pick(row, ("course", "course_name", "subject", "class"))
        title = _pick(row, ("title", "name", "task", "item", "assessment"))
        raw_type = _pick(row, ("type", "item_type", "category", "kind"), "Assignment")
        due_raw = _pick(row, ("due_date", "date", "deadline", "due"))
        effort_raw = _pick(
            row,
            ("effort", "effort_hours", "hours", "estimated_effort"),
            "2",
        )

        effective_course = course or code
        effective_code = code or course
        if not effective_course or not title or not due_raw:
            raise PlannerError(
                f"Row {line_no}: 'course', 'title', and 'due_date' are required."
            )
        try:
            due_iso = datetime.strptime(due_raw, "%Y-%m-%d").date().isoformat()
        except ValueError as exc:
            raise PlannerError(
                f"Row {line_no}: Invalid date '{due_raw}' (expected YYYY-MM-DD)."
            ) from exc

        is_exam = raw_type.strip().lower().startswith("exam")
        item_type = "Exam" if is_exam else "Assignment"
        hours, effort_label = validate_effort_input(effort_raw)
        parsed.append(
            {
                "code": effective_code,
                "course": effective_course,
                "title": title,
                "item_type": item_type,
                "due_date": due_iso,
                "effort": effort_label,
                "effort_hours": hours,
            }
        )
    return parsed


def parse_shared_schedule_json(json_text: str) -> list[dict]:
    payload = json.loads(json_text)
    if isinstance(payload, dict):
        raw_items = (
            payload.get("items")
            or payload.get("schedule")
            or payload.get("deadlines")
            or []
        )
    elif isinstance(payload, list):
        raw_items = payload
    else:
        raise PlannerError("Unsupported JSON schedule format.")

    output = io.StringIO()
    fieldnames = ["code", "course", "title", "type", "due_date", "effort"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for entry in raw_items:
        writer.writerow(
            {
                "code": entry.get("code") or entry.get("course_code") or "",
                "course": entry.get("course") or entry.get("course_name") or "",
                "title": entry.get("title") or entry.get("name") or "",
                "type": entry.get("type") or entry.get("item_type") or "Assignment",
                "due_date": entry.get("due_date") or entry.get("date") or "",
                "effort": str(
                    entry.get("effort") or entry.get("effort_hours") or "2"
                ),
            }
        )
    return parse_shared_schedule_csv(output.getvalue())


def build_default_sample_csv(reference_date: date | None = None) -> str:
    base = reference_date or date.today()
    week_monday = base - timedelta(days=base.weekday())
    wed = (week_monday + timedelta(days=2)).isoformat()
    thu = (week_monday + timedelta(days=3)).isoformat()
    fri = (week_monday + timedelta(days=4)).isoformat()
    next_tue = (week_monday + timedelta(days=8)).isoformat()
    next_thu = (week_monday + timedelta(days=10)).isoformat()

    rows = [
        ["code", "course", "title", "type", "due_date", "effort"],
        [
            "SET312",
            "Agile Software Engineering",
            "Sprint Backlog & User Stories",
            "Assignment",
            wed,
            "3h",
        ],
        ["CS305", "Database Systems", "Midterm Exam", "Exam", thu, "6h"],
        ["CS301", "Algorithms", "Midterm Exam", "Exam", thu, "7h"],
        [
            "CS310",
            "Operating Systems",
            "Process Scheduling Lab",
            "Assignment",
            thu,
            "4h",
        ],
        [
            "CS320",
            "Computer Networks",
            "Packet Analysis Quiz",
            "Assignment",
            fri,
            "2.5h",
        ],
        [
            "SET312",
            "Agile Software Engineering",
            "Final Architecture Report",
            "Assignment",
            next_tue,
            "5h",
        ],
        ["CS301", "Algorithms", "Final Comprehensive Exam", "Exam", next_thu, "8h"],
    ]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerows(rows)
    return buf.getvalue()


def _pick(row: dict, keys: tuple[str, ...], default: str = "") -> str:
    lowered = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
    for key in keys:
        if key in lowered and lowered[key]:
            return lowered[key]
    return default
