import sqlite3
from datetime import date, timedelta
from pathlib import Path

from desktop_core.clash_policies import detect_clashes
from desktop_core.planner import (
    Course,
    PlannerError,
    calculate_total_effort,
    evaluate_workload,
    format_hours,
    parse_effort_hours,
)
from desktop_core.schedule_io import FileScheduleWriter, export_schedule_csv

DB_FILE = Path(__file__).resolve().parent.parent / "academic_planner.db"


class Database:
    def __init__(self, db_path: Path | str = DB_FILE):
        self.connection = sqlite3.connect(db_path)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self._migrate()

    def close(self) -> None:
        self.connection.close()

    def create_tables(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                daily_capacity REAL NOT NULL DEFAULT 3.0,
                reminder_days INTEGER NOT NULL DEFAULT 3
            );

            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                code TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                effort TEXT NOT NULL DEFAULT '',
                item_type TEXT NOT NULL DEFAULT 'Assignment',
                effort_hours REAL NOT NULL DEFAULT 0,
                completed INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                remind_date TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                dismissed INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS dismissed_alerts (
                user_id INTEGER NOT NULL,
                assignment_id INTEGER NOT NULL,
                alert_kind TEXT NOT NULL,
                PRIMARY KEY (user_id, assignment_id, alert_kind),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                assignment_id INTEGER NOT NULL,
                study_date TEXT NOT NULL,
                hours REAL NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
            );
            """
        )
        self.connection.commit()

    def _migrate(self) -> None:
        user_cols = self._column_names("users")
        if "daily_capacity" not in user_cols:
            self.connection.execute(
                "ALTER TABLE users "
                "ADD COLUMN daily_capacity REAL NOT NULL DEFAULT 3.0"
            )
        if "reminder_days" not in user_cols:
            self.connection.execute(
                "ALTER TABLE users "
                "ADD COLUMN reminder_days INTEGER NOT NULL DEFAULT 3"
            )

        course_cols = self._column_names("courses")
        if "code" not in course_cols:
            self.connection.execute(
                "ALTER TABLE courses ADD COLUMN code TEXT NOT NULL DEFAULT ''"
            )
        self.connection.execute(
            "UPDATE courses SET code = name WHERE code = ''"
        )

        assign_cols = self._column_names("assignments")
        if "item_type" not in assign_cols:
            self.connection.execute(
                "ALTER TABLE assignments "
                "ADD COLUMN item_type TEXT NOT NULL DEFAULT 'Assignment'"
            )
        if "effort_hours" not in assign_cols:
            self.connection.execute(
                "ALTER TABLE assignments "
                "ADD COLUMN effort_hours REAL NOT NULL DEFAULT 0"
            )
        if "completed" not in assign_cols:
            self.connection.execute(
                "ALTER TABLE assignments "
                "ADD COLUMN completed INTEGER NOT NULL DEFAULT 0"
            )

        legacy_rows = self.connection.execute(
            "SELECT id, effort FROM assignments "
            "WHERE effort_hours = 0 AND effort != ''"
        ).fetchall()
        for row_id, effort_str in legacy_rows:
            parsed = parse_effort_hours(effort_str)
            if parsed > 0:
                self.connection.execute(
                    "UPDATE assignments SET effort_hours = ? WHERE id = ?",
                    (parsed, row_id),
                )
        self.connection.commit()

    def _column_names(self, table: str) -> set[str]:
        rows = self.connection.execute(f"PRAGMA table_info({table})").fetchall()
        return {row[1] for row in rows}

    def register(self, name: str, email: str, password: str) -> None:
        self.connection.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name.strip(), email.strip().lower(), password),
        )
        self.connection.commit()

    def login(self, email: str, password: str) -> tuple[int, str] | None:
        return self.connection.execute(
            "SELECT id, name FROM users WHERE email = ? AND password = ?",
            (email.strip().lower(), password),
        ).fetchone()

    def get_user_preferences(self, user_id: int) -> tuple[float, int]:
        row = self.connection.execute(
            "SELECT daily_capacity, reminder_days FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return 3.0, 3
        return float(row[0]), int(row[1])

    def update_user_preferences(
        self,
        user_id: int,
        daily_capacity: float | None = None,
        reminder_days: int | None = None,
    ) -> None:
        if daily_capacity is not None:
            self.connection.execute(
                "UPDATE users SET daily_capacity = ? WHERE id = ?",
                (float(daily_capacity), user_id),
            )
        if reminder_days is not None:
            self.connection.execute(
                "UPDATE users SET reminder_days = ? WHERE id = ?",
                (int(reminder_days), user_id),
            )
        self.connection.commit()

    def register_course(self, user_id: int, code: str, name: str = "") -> int:
        clean_code = (code or "").strip()
        clean_name = (name or "").strip()
        if not clean_code and not clean_name:
            raise PlannerError("Enter a course code or name.")
        effective_code = clean_code or clean_name
        effective_name = clean_name or clean_code

        existing = self.connection.execute(
            """
            SELECT id FROM courses
            WHERE user_id = ?
              AND (LOWER(code) = LOWER(?) OR LOWER(name) = LOWER(?))
            """,
            (user_id, effective_code, effective_code),
        ).fetchone()
        if existing:
            raise PlannerError("Course already exists")

        cur = self.connection.execute(
            "INSERT INTO courses (user_id, code, name) VALUES (?, ?, ?)",
            (user_id, effective_code, effective_name),
        )
        self.connection.commit()
        return int(cur.lastrowid)

    def add_course(self, user_id: int, name: str, code: str = "") -> int:
        clean_name = (name or "").strip()
        clean_code = (code or "").strip() or clean_name
        effective_name = clean_name or clean_code
        existing = self.connection.execute(
            """
            SELECT id FROM courses
            WHERE user_id = ?
              AND (LOWER(code) = LOWER(?) OR LOWER(name) = LOWER(?))
            """,
            (user_id, clean_code, effective_name),
        ).fetchone()
        if existing:
            return int(existing[0])
        cur = self.connection.execute(
            "INSERT INTO courses (user_id, code, name) VALUES (?, ?, ?)",
            (user_id, clean_code, effective_name),
        )
        self.connection.commit()
        return int(cur.lastrowid)

    def update_course(
        self,
        user_id: int,
        course_id: int,
        code: str,
        name: str = "",
    ) -> None:
        clean_code = (code or "").strip()
        clean_name = (name or "").strip()
        if not clean_code and not clean_name:
            raise PlannerError("Enter a course code or name.")
        effective_code = clean_code or clean_name
        effective_name = clean_name or clean_code

        clash = self.connection.execute(
            """
            SELECT id FROM courses
            WHERE user_id = ?
              AND id != ?
              AND (LOWER(code) = LOWER(?) OR LOWER(name) = LOWER(?))
            """,
            (user_id, course_id, effective_code, effective_code),
        ).fetchone()
        if clash:
            raise PlannerError("Course already exists")

        self.connection.execute(
            "UPDATE courses SET code = ?, name = ? WHERE id = ? AND user_id = ?",
            (effective_code, effective_name, course_id, user_id),
        )
        self.connection.commit()

    def delete_course(self, user_id: int, course_id: int) -> None:
        self.connection.execute(
            "DELETE FROM courses WHERE id = ? AND user_id = ?",
            (course_id, user_id),
        )
        self.connection.commit()

    def get_courses(self, user_id: int) -> list[tuple[int, str]]:
        rows = self.connection.execute(
            "SELECT id, code, name FROM courses WHERE user_id = ? ORDER BY code, name",
            (user_id,),
        ).fetchall()
        return [
            (r[0], Course(code=r[1], name=r[2]).display_name) for r in rows
        ]

    def get_course_summaries(self, user_id: int) -> list[dict]:
        rows = self.connection.execute(
            """
            SELECT
                c.id,
                c.code,
                c.name,
                SUM(CASE WHEN a.item_type = 'Assignment' THEN 1 ELSE 0 END),
                SUM(CASE WHEN a.item_type = 'Exam' THEN 1 ELSE 0 END),
                COALESCE(SUM(a.effort_hours), 0)
            FROM courses c
            LEFT JOIN assignments a ON a.course_id = c.id
            WHERE c.user_id = ?
            GROUP BY c.id, c.code, c.name
            ORDER BY c.code, c.name
            """,
            (user_id,),
        ).fetchall()
        return [
            {
                "id": r[0],
                "code": r[1],
                "name": r[2],
                "display_name": Course(code=r[1], name=r[2]).display_name,
                "assignments_count": int(r[3] or 0),
                "exams_count": int(r[4] or 0),
                "total_hours": round(float(r[5] or 0.0), 2),
            }
            for r in rows
        ]

    def add_item(
        self,
        user_id: int,
        course_id: int,
        title: str,
        due_date: str,
        effort: str,
        item_type: str = "Assignment",
        effort_hours: float | None = None,
    ) -> int:
        normalized_type = "Exam" if item_type == "Exam" else "Assignment"
        hrs = (
            float(effort_hours)
            if effort_hours is not None
            else parse_effort_hours(effort)
        )
        label = effort.strip() or (format_hours(hrs) if hrs > 0 else "")
        cur = self.connection.execute(
            """
            INSERT INTO assignments
                (user_id, course_id, title, due_date, effort,
                 item_type, effort_hours, completed)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                user_id,
                course_id,
                title.strip(),
                due_date,
                label,
                normalized_type,
                hrs,
            ),
        )
        self.connection.commit()
        return int(cur.lastrowid)

    def add_assignment(
        self,
        user_id: int,
        course_id: int,
        title: str,
        due_date: str,
        effort: str,
    ) -> int:
        return self.add_item(
            user_id,
            course_id,
            title,
            due_date,
            effort,
            item_type="Assignment",
        )

    def update_item(
        self,
        user_id: int,
        item_id: int,
        course_id: int,
        title: str,
        due_date: str,
        effort: str,
        item_type: str,
        effort_hours: float,
    ) -> None:
        normalized_type = "Exam" if item_type == "Exam" else "Assignment"
        self.connection.execute(
            """
            UPDATE assignments
            SET course_id = ?, title = ?, due_date = ?, effort = ?,
                item_type = ?, effort_hours = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                course_id,
                title.strip(),
                due_date,
                effort.strip(),
                normalized_type,
                float(effort_hours),
                item_id,
                user_id,
            ),
        )
        self.connection.commit()

    def toggle_item_completed(
        self,
        user_id: int,
        item_id: int,
        completed: bool,
    ) -> None:
        self.connection.execute(
            "UPDATE assignments SET completed = ? WHERE id = ? AND user_id = ?",
            (1 if completed else 0, item_id, user_id),
        )
        self.connection.commit()

    def delete_item(self, user_id: int, item_id: int) -> None:
        self.connection.execute(
            "DELETE FROM assignments WHERE id = ? AND user_id = ?",
            (item_id, user_id),
        )
        self.connection.commit()

    def get_items(
        self,
        user_id: int,
        start: str | None = None,
        end: str | None = None,
    ) -> list[dict]:
        query = """
            SELECT
                a.id,
                c.id,
                c.code,
                c.name,
                a.title,
                a.due_date,
                a.effort,
                a.item_type,
                a.effort_hours,
                a.completed
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            WHERE a.user_id = ?
        """
        params: list = [user_id]
        if start and end:
            query += " AND a.due_date >= ? AND a.due_date <= ?"
            params.extend([start, end])
        query += (
            " ORDER BY a.due_date, "
            "CASE WHEN a.item_type = 'Exam' THEN 0 ELSE 1 END, a.title"
        )
        rows = self.connection.execute(query, params).fetchall()
        items = []
        for row in rows:
            hrs = float(row[8] or 0.0)
            if hrs == 0 and row[6]:
                hrs = parse_effort_hours(row[6])
            course_obj = Course(code=row[2], name=row[3])
            items.append(
                {
                    "id": row[0],
                    "course_id": row[1],
                    "course_code": row[2],
                    "course_name": row[3],
                    "course": course_obj.display_name,
                    "title": row[4],
                    "due_date": row[5],
                    "effort": row[6] or (format_hours(hrs) if hrs > 0 else ""),
                    "item_type": row[7] or "Assignment",
                    "effort_hours": hrs,
                    "completed": int(row[9] or 0),
                }
            )
        return items

    def import_schedule_items(self, user_id: int, parsed_items: list[dict]) -> dict:
        existing_items = self.get_items(user_id)
        existing_keys = {
            (
                i["course_code"].strip().lower(),
                i["title"].strip().lower(),
                i["item_type"].strip().lower(),
                i["due_date"],
            )
            for i in existing_items
        }
        existing_courses = {
            s["code"].strip().lower() for s in self.get_course_summaries(user_id)
        }

        added_items = 0
        skipped_items = 0
        added_courses = 0

        for entry in parsed_items:
            code_val = entry.get("code") or entry["course"]
            c_lower = code_val.strip().lower()
            if c_lower not in existing_courses:
                added_courses += 1
                existing_courses.add(c_lower)
            course_id = self.add_course(
                user_id,
                name=entry["course"],
                code=code_val,
            )

            key = (
                c_lower,
                entry["title"].strip().lower(),
                entry["item_type"].strip().lower(),
                entry["due_date"],
            )
            if key in existing_keys:
                skipped_items += 1
                continue
            self.add_item(
                user_id=user_id,
                course_id=course_id,
                title=entry["title"],
                due_date=entry["due_date"],
                effort=entry["effort"],
                item_type=entry["item_type"],
                effort_hours=entry["effort_hours"],
            )
            existing_keys.add(key)
            added_items += 1

        clashes = detect_clashes(self.get_items(user_id))
        return {
            "added_items": added_items,
            "skipped_items": skipped_items,
            "added_courses": added_courses,
            "clash_count": len(clashes),
        }

    def export_schedule(
        self,
        user_id: int,
        destination: str | Path | None = None,
        writer: FileScheduleWriter | None = None,
    ) -> str:
        return export_schedule_csv(
            self.get_items(user_id),
            destination=destination,
            writer=writer,
        )

    def save_study_plan(self, user_id: int, sessions: list[dict]) -> None:
        done_rows = self.connection.execute(
            "SELECT assignment_id, study_date FROM study_sessions "
            "WHERE user_id = ? AND completed = 1",
            (user_id,),
        ).fetchall()
        done_pairs = {(r[0], r[1]) for r in done_rows}

        self.connection.execute(
            "DELETE FROM study_sessions WHERE user_id = ?",
            (user_id,),
        )
        for s in sessions:
            pair = (s["assignment_id"], s["study_date"])
            is_done = 1 if pair in done_pairs else 0
            self.connection.execute(
                """
                INSERT INTO study_sessions
                    (user_id, assignment_id, study_date, hours, completed)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    s["assignment_id"],
                    s["study_date"],
                    s["hours"],
                    is_done,
                ),
            )
        self.connection.commit()

    def get_saved_study_sessions(self, user_id: int) -> list[dict]:
        rows = self.connection.execute(
            """
            SELECT
                s.id,
                s.assignment_id,
                s.study_date,
                s.hours,
                s.completed,
                a.title,
                c.code,
                c.name,
                a.item_type,
                a.due_date
            FROM study_sessions s
            JOIN assignments a ON a.id = s.assignment_id
            JOIN courses c ON c.id = a.course_id
            WHERE s.user_id = ? AND a.completed = 0
            ORDER BY s.study_date, a.due_date
            """,
            (user_id,),
        ).fetchall()
        return [
            {
                "id": r[0],
                "assignment_id": r[1],
                "study_date": r[2],
                "hours": float(r[3]),
                "completed": int(r[4]),
                "title": r[5],
                "course": Course(code=r[6], name=r[7]).display_name,
                "item_type": r[8],
                "due_date": r[9],
            }
            for r in rows
        ]

    def toggle_study_session(
        self,
        user_id: int,
        session_id: int,
        completed: bool,
    ) -> None:
        self.connection.execute(
            "UPDATE study_sessions SET completed = ? "
            "WHERE id = ? AND user_id = ?",
            (1 if completed else 0, session_id, user_id),
        )
        self.connection.commit()

    def add_custom_reminder(
        self,
        user_id: int,
        title: str,
        remind_date: str,
        note: str = "",
    ) -> int:
        cur = self.connection.execute(
            "INSERT INTO reminders (user_id, title, remind_date, note, dismissed) "
            "VALUES (?, ?, ?, ?, 0)",
            (user_id, title.strip(), remind_date, note.strip()),
        )
        self.connection.commit()
        return int(cur.lastrowid)

    def dismiss_custom_reminder(self, user_id: int, reminder_id: int) -> None:
        self.connection.execute(
            "UPDATE reminders SET dismissed = 1 WHERE id = ? AND user_id = ?",
            (reminder_id, user_id),
        )
        self.connection.commit()

    def get_custom_reminders(
        self,
        user_id: int,
        include_dismissed: bool = False,
    ) -> list[dict]:
        query = (
            "SELECT id, title, remind_date, note, dismissed "
            "FROM reminders WHERE user_id = ?"
        )
        if not include_dismissed:
            query += " AND dismissed = 0"
        query += " ORDER BY remind_date, title"
        rows = self.connection.execute(query, (user_id,)).fetchall()
        return [
            {
                "id": r[0],
                "title": r[1],
                "remind_date": r[2],
                "note": r[3],
                "dismissed": int(r[4]),
            }
            for r in rows
        ]

    def dismiss_auto_alert(
        self,
        user_id: int,
        assignment_id: int,
        alert_kind: str,
    ) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO dismissed_alerts "
            "(user_id, assignment_id, alert_kind) VALUES (?, ?, ?)",
            (user_id, assignment_id, alert_kind),
        )
        self.connection.commit()

    def get_active_reminders(
        self,
        user_id: int,
        today: date | None = None,
    ) -> dict:
        ref = today or date.today()
        _, reminder_days = self.get_user_preferences(user_id)
        dismissed_rows = self.connection.execute(
            "SELECT assignment_id, alert_kind FROM dismissed_alerts WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        dismissed = {(r[0], r[1]) for r in dismissed_rows}

        overdue = []
        due_today = []
        upcoming = []

        for item in self.get_items(user_id):
            if item["completed"]:
                continue
            due = date.fromisoformat(item["due_date"])
            days_left = (due - ref).days
            enriched = {**item, "days_left": days_left}

            if days_left < 0 and (item["id"], "overdue") not in dismissed:
                overdue.append(enriched)
            elif days_left == 0 and (item["id"], "today") not in dismissed:
                due_today.append(enriched)
            elif (
                0 < days_left <= reminder_days
                and (item["id"], "upcoming") not in dismissed
            ):
                upcoming.append(enriched)

        custom = self.get_custom_reminders(user_id, include_dismissed=False)
        horizon_limit = ref + timedelta(days=reminder_days)
        due_custom = [
            r for r in custom if date.fromisoformat(r["remind_date"]) <= horizon_limit
        ]
        total_count = (
            len(overdue) + len(due_today) + len(upcoming) + len(due_custom)
        )
        return {
            "overdue": overdue,
            "due_today": due_today,
            "upcoming": upcoming,
            "custom": custom,
            "due_custom": due_custom,
            "reminder_days": reminder_days,
            "total_count": total_count,
        }

    def get_dashboard_summary(
        self,
        user_id: int,
        today: date | None = None,
    ) -> dict:
        ref = today or date.today()
        week_start = ref - timedelta(days=ref.weekday())
        week_end = week_start + timedelta(days=6)

        courses = self.get_course_summaries(user_id)
        all_items = self.get_items(user_id)
        start_iso = week_start.isoformat()
        end_iso = week_end.isoformat()
        week_items = [
            i for i in all_items if start_iso <= i["due_date"] <= end_iso
        ]

        weekly_workload = calculate_total_effort(
            week_items,
            include_completed=True,
        )
        remaining_workload = calculate_total_effort(
            all_items,
            include_completed=False,
        )
        completed_workload = round(
            calculate_total_effort(all_items, include_completed=True)
            - remaining_workload,
            2,
        )
        status_label, status_color = evaluate_workload(
            calculate_total_effort(week_items, include_completed=False)
        )
        clashes = detect_clashes(all_items)
        upcoming_items = [
            i
            for i in all_items
            if not i["completed"] and i["due_date"] >= ref.isoformat()
        ][:6]

        return {
            "courses_count": len(courses),
            "pending_exams": sum(
                1
                for i in all_items
                if not i["completed"] and i["item_type"] == "Exam"
            ),
            "pending_assignments": sum(
                1
                for i in all_items
                if not i["completed"] and i["item_type"] != "Exam"
            ),
            "completed_items": sum(1 for i in all_items if i["completed"]),
            "weekly_workload": weekly_workload,
            "remaining_workload": remaining_workload,
            "completed_workload": completed_workload,
            "workload_status": status_label,
            "workload_color": status_color,
            "clashes": clashes,
            "upcoming_items": upcoming_items,
        }
