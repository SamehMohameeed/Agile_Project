from datetime import date

import pytest
from desktop_core.database import Database
from desktop_core.planner import PlannerError
from desktop_core.schedule_io import (
    build_default_sample_csv,
    export_schedule_csv,
    parse_shared_schedule_csv,
    parse_shared_schedule_json,
)
from desktop_core.study_plan import generate_study_plan


class FakeScheduleWriter:
    def __init__(self):
        self.written = {}

    def write(self, destination, text):
        self.written[str(destination)] = text


@pytest.fixture
def db():
    database = Database(":memory:")
    database.register("Alice Student", "alice@example.com", "secret")
    yield database
    database.close()


def test_schedule_export_uses_injected_writer_and_file_writer(tmp_path):
    items = [
        {
            "course_code": "SET312",
            "course_name": "Agile Software Engineering",
            "course": "SET312 — Agile Software Engineering",
            "title": "Sprint 1",
            "item_type": "Assignment",
            "due_date": "2026-12-10",
            "effort": "3h",
            "effort_hours": 3.0,
        }
    ]
    fake = FakeScheduleWriter()
    csv_text = export_schedule_csv(items, destination="mem.csv", writer=fake)
    assert "SET312,Agile Software Engineering,Sprint 1" in fake.written["mem.csv"]
    assert "SET312" in csv_text

    out_file = tmp_path / "exported.csv"
    export_schedule_csv(items, destination=out_file)
    assert out_file.exists()
    assert "Sprint 1" in out_file.read_text(encoding="utf-8")


def test_parse_shared_schedule_csv_json_and_errors():
    sample_csv = build_default_sample_csv(date(2026, 12, 8))
    parsed = parse_shared_schedule_csv(sample_csv + "\n,,,,,\n")
    assert len(parsed) == 7

    json_list = (
        '[{"code": "CS101", "course": "Intro", "title": "Exam 1", '
        '"type": "Exam", "due_date": "2026-12-12", "effort": "4h"}]'
    )
    json_dict = f'{{"items": {json_list}}}'
    assert len(parse_shared_schedule_json(json_list)) == 1
    assert len(parse_shared_schedule_json(json_dict)) == 1

    with pytest.raises(PlannerError, match="empty"):
        parse_shared_schedule_csv("")

    with pytest.raises(PlannerError, match="required"):
        parse_shared_schedule_csv("course,title,due_date\nCS101,,2026-12-10")

    with pytest.raises(PlannerError, match="Invalid date"):
        parse_shared_schedule_csv("course,title,due_date\nCS101,HW,12/10/2026")

    with pytest.raises(PlannerError, match="Unsupported JSON"):
        parse_shared_schedule_json("42")


def test_study_plan_generator_normal_deficit_and_edge_branches():
    assert generate_study_plan([], start_date=date(2026, 12, 8))["sessions"] == []

    edge_items = [
        {
            "id": 1,
            "course": "C1",
            "title": "Done",
            "due_date": "2026-12-09",
            "completed": 1,
        },
        {
            "id": 2,
            "course": "C1",
            "title": "Past",
            "due_date": "2026-12-01",
            "completed": 0,
        },
        {
            "id": 3,
            "course": "C1",
            "title": "Far",
            "due_date": "2026-12-30",
            "completed": 0,
        },
        {
            "id": 4,
            "course": "CS301",
            "title": "Heavy Exam",
            "due_date": "2026-12-09",
            "item_type": "Exam",
            "effort_hours": 7.0,
            "completed": 0,
        },
        {
            "id": 5,
            "course": "SET312",
            "title": "Quick Note",
            "due_date": "2026-12-12",
            "item_type": "Assignment",
            "effort": "",
            "effort_hours": 0,
            "completed": 0,
        },
    ]
    plan = generate_study_plan(
        edge_items,
        start_date=date(2026, 12, 8),
        daily_capacity=3.0,
        horizon_days=10,
    )
    assert plan["total_required"] == 8.0
    assert plan["total_scheduled"] == 7.0
    assert len(plan["deficits"]) == 1
    assert plan["deficits"][0]["unscheduled_hours"] == 1.0


def test_database_courses_import_study_sessions_and_reminders(db):
    user_id, _ = db.login("alice@example.com", "secret")
    cid = db.register_course(user_id, "SET312", "Agile Software Engineering")

    with pytest.raises(PlannerError, match="Course already exists"):
        db.register_course(user_id, "set312", "Duplicate")

    item_id = db.add_item(
        user_id,
        cid,
        "Sprint 1",
        "2026-12-09",
        "3h",
        "Assignment",
        3.0,
    )
    db.update_item(
        user_id,
        item_id,
        cid,
        "Sprint 1 Final",
        "2026-12-10",
        "4h",
        "Exam",
        4.0,
    )

    # Import & export via FakeScheduleWriter
    parsed = parse_shared_schedule_csv(build_default_sample_csv(date(2026, 12, 8)))
    summary = db.import_schedule_items(user_id, parsed)
    assert summary["added_items"] == 7
    fake = FakeScheduleWriter()
    db.export_schedule(user_id, destination="out.csv", writer=fake)
    assert "Sprint 1 Final" in fake.written["out.csv"]

    # Study sessions persistence
    plan = generate_study_plan(db.get_items(user_id), start_date=date(2026, 12, 8))
    db.save_study_plan(user_id, plan["sessions"])
    saved = db.get_saved_study_sessions(user_id)
    assert len(saved) > 0
    db.toggle_study_session(user_id, saved[0]["id"], True)
    db.save_study_plan(user_id, plan["sessions"])
    assert db.get_saved_study_sessions(user_id)[0]["completed"] == 1

    # Reminders & dismissals
    rid = db.add_custom_reminder(user_id, "Revise Ch 1", "2026-12-08", "Focus on SOLID")
    active = db.get_active_reminders(user_id, today=date(2026, 12, 8))
    assert len(active["custom"]) == 1
    db.dismiss_custom_reminder(user_id, rid)
    db.dismiss_auto_alert(user_id, item_id, "upcoming")
    db.toggle_item_completed(user_id, item_id, True)
    db.delete_item(user_id, item_id)
    db.delete_course(user_id, cid)
