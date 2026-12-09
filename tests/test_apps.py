from datetime import date, timedelta

from desktop_core.clash_policies import detect_clashes
from desktop_core.database import Database


def test_desktop_end_to_end_database_and_clash_flow(tmp_path):
    db = Database(tmp_path / "desktop_test.db")
    try:
        db.register("Sameh", "sameh@edu.eg", "secret12")
        user = db.login("sameh@edu.eg", "secret12")
        assert user is not None
        user_id, _ = user

        c1 = db.register_course(user_id, "SET312", "Agile Software Engineering")
        c2 = db.register_course(user_id, "CS301", "Algorithms")
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        db.add_item(user_id, c1, "Agile Midterm", tomorrow, "5h", "Exam", 5.0)
        db.add_item(user_id, c2, "Algorithms Midterm", tomorrow, "6h", "Exam", 6.0)

        clashes = detect_clashes(db.get_items(user_id))
        assert len(clashes) == 1
        assert clashes[0].kind == "exam_same_day"

        summary = db.get_dashboard_summary(user_id)
        assert summary["courses_count"] == 2
        assert len(summary["clashes"]) == 1
    finally:
        db.close()
