import pytest
from desktop_core.database import Database


def test_customtkinter_gui_all_pages_render():
    tkinter = pytest.importorskip("tkinter")
    ctk = pytest.importorskip("customtkinter")
    from sprint_1 import AuthFrame, PlannerFrame

    try:
        root = ctk.CTk()
    except tkinter.TclError as exc:
        pytest.skip(f"Headless environment without display: {exc}")

    root.withdraw()
    db = Database(":memory:")
    db.register("Alice Student", "alice@example.com", "secret12")
    user_id, _ = db.login("alice@example.com", "secret12")
    c1 = db.register_course(user_id, "CS301", "Algorithms")
    c2 = db.register_course(user_id, "CS305", "Database Systems")
    db.add_item(user_id, c1, "Exam 1", "2026-12-10", "5h", "Exam", 5.0)
    db.add_item(user_id, c2, "Exam 2", "2026-12-10", "4h", "Exam", 4.0)

    try:
        root.db = db
        root.show_auth = lambda: None

        logged_in: list[tuple[int, str]] = []
        auth = AuthFrame(root, logged_in.append)
        auth.handle_submit()
        assert "email" in auth.message.cget("text").lower()

        auth.email_entry.insert(0, "alice@example.com")
        auth.password_entry.insert(0, "wrongpass")
        auth.handle_submit()
        assert "incorrect" in auth.message.cget("text").lower()

        auth._toggle_password()
        assert auth.password_entry.cget("show") == ""
        auth._toggle_password()
        assert auth.password_entry.cget("show") == "*"

        auth.change_mode("Register")
        auth.mode.set("Register")
        auth.name_entry.insert(0, "Alice Duplicate")
        auth.email_entry.delete(0, "end")
        auth.email_entry.insert(0, "alice@example.com")
        auth.password_entry.delete(0, "end")
        auth.password_entry.insert(0, "secret12")
        auth.confirm_entry.insert(0, "mismatch")
        auth.handle_submit()
        assert "do not match" in auth.message.cget("text").lower()

        auth.confirm_entry.delete(0, "end")
        auth.confirm_entry.insert(0, "secret12")
        auth.handle_submit()
        assert "already exists" in auth.message.cget("text").lower()

        auth.email_entry.delete(0, "end")
        auth.email_entry.insert(0, "newstudent@example.com")
        auth.handle_submit()
        assert len(logged_in) == 1
        auth.change_mode("Login")
        auth.destroy()

        planner = PlannerFrame(root, (user_id, "Alice Student"))
        planner.pack(fill="both", expand=True)
        pages = (
            "Dashboard",
            "Calendar",
            "Courses",
            "Deadlines",
            "StudyPlan",
            "Reminders",
        )
        for page in pages:
            planner.show_page(page)
            root.update_idletasks()

        planner.login_banner_dismissed = True
        planner.render_top_alert_strip()
        root.update_idletasks()
        assert not planner.alert_strip.winfo_ismapped()
        planner.destroy()
    finally:
        root.destroy()
        db.close()
