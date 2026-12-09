from datetime import date

from behave import given, then, when
from desktop_core.clash_policies import detect_clashes
from desktop_core.database import Database
from desktop_core.planner import PlannerError, calculate_total_effort, evaluate_workload
from desktop_core.schedule_io import parse_shared_schedule_csv
from desktop_core.study_plan import generate_study_plan


@given("a logged-in student")
def step_logged_in_student(context):
    context.db = Database(":memory:")
    context.db.register("Alice Student", "alice@student.edu", "pass123")
    user = context.db.login("alice@student.edu", "pass123")
    context.user_id = user[0]
    context.error = None
    context.course_map = {}
    context.auto_counter = 1


@given('the student already has the course "{code}" named "{name}"')
def step_existing_course(context, code, name):
    cid = context.db.register_course(context.user_id, code=code, name=name)
    context.course_map[code.upper()] = cid


@when('the student adds the course "{code}" named "{name}"')
def step_add_course(context, code, name):
    context.error = None
    try:
        cid = context.db.register_course(context.user_id, code=code, name=name)
        context.course_map[code.upper()] = cid
    except PlannerError as err:
        context.error = str(err)


@then('"{code}" appears in the student\'s registered courses')
def step_course_appears(context, code):
    summaries = context.db.get_course_summaries(context.user_id)
    codes = {c["code"].upper() for c in summaries}
    assert code.upper() in codes


@then("the student has {count:d} registered course")
@then("the student has {count:d} registered courses")
def step_course_count(context, count):
    assert len(context.db.get_courses(context.user_id)) == count


@then('the action is refused with "{text}"')
def step_action_refused(context, text):
    assert context.error is not None
    assert text in context.error


@then('the result is "{result}"')
def step_check_result(context, result):
    if result == "accepted":
        assert context.error is None
    else:
        assert context.error is not None


@given('courses "{c1}", "{c2}", "{c3}", and "{c4}" exist')
def step_seed_four_courses(context, c1, c2, c3, c4):
    for code in (c1, c2, c3, c4):
        cid = context.db.register_course(context.user_id, code=code, name=code)
        context.course_map[code.upper()] = cid


@given(
    'an "{item_type}" titled "{title}" for "{code}" '
    'due on "{due}" taking "{effort}"'
)
@when(
    'the student schedules an "{item_type}" titled "{title}" for "{code}" '
    'due on "{due}" taking "{effort}"'
)
def step_schedule_item(context, item_type, title, code, due, effort):
    cid = context.course_map[code.upper()]
    context.db.add_item(
        context.user_id,
        cid,
        title,
        due,
        effort,
        item_type=item_type,
    )


@given('{count:d} assignments exist on "{due}"')
@when('{count:d} more assignments are scheduled on "{due}"')
def step_bulk_assignments(context, count, due):
    codes = list(context.course_map.values())
    for _ in range(count):
        cid = codes[(context.auto_counter - 1) % len(codes)]
        title = f"Task {context.auto_counter}"
        context.auto_counter += 1
        context.db.add_item(
            context.user_id,
            cid,
            title,
            due,
            "2h",
            item_type="Assignment",
        )


@then('{count:d} clash warning of kind "{kind}" is raised')
def step_clash_kind_count(context, count, kind):
    clashes = detect_clashes(context.db.get_items(context.user_id))
    matching = [c for c in clashes if c.kind == kind]
    assert len(matching) == count


@then("no clash warnings are raised")
def step_no_clashes(context):
    clashes = detect_clashes(context.db.get_items(context.user_id))
    assert len(clashes) == 0


@then('the clash state is "{state}"')
def step_clash_state(context, state):
    clashes = detect_clashes(context.db.get_items(context.user_id))
    if state == "no_clash":
        assert len(clashes) == 0
    else:
        assert len(clashes) > 0


@when('the student checks weekly effort from "{start}" to "{end}"')
def step_check_weekly_effort(context, start, end):
    week_items = context.db.get_items(context.user_id, start, end)
    context.weekly_hours = calculate_total_effort(week_items)
    context.workload_label, _ = evaluate_workload(context.weekly_hours)


@then("the weekly total estimated effort is {hours:g} hours")
def step_verify_weekly_hours(context, hours):
    assert context.weekly_hours == float(hours)


@then('the workload evaluation is "{status}"')
def step_verify_workload_status(context, status):
    assert context.workload_label == status


@when("the student imports a shared CSV schedule with {count:d} items")
def step_import_csv(context, count):
    rows = ["code,course,title,type,due_date,effort"]
    for idx in range(1, count + 1):
        rows.append(
            f"AI30{idx},Artificial Intelligence {idx},"
            f"Milestone {idx},Assignment,2026-12-1{idx},3h"
        )
    context.shared_csv = "\n".join(rows)
    parsed = parse_shared_schedule_csv(context.shared_csv)
    context.import_summary = context.db.import_schedule_items(
        context.user_id,
        parsed,
    )


@when("the student imports the same shared CSV schedule again")
def step_reimport_csv(context):
    parsed = parse_shared_schedule_csv(context.shared_csv)
    context.import_summary = context.db.import_schedule_items(
        context.user_id,
        parsed,
    )


@then("{added:d} items are added and {skipped:d} items are skipped")
def step_verify_import_counts(context, added, skipped):
    assert context.import_summary["added_items"] == added
    assert context.import_summary["skipped_items"] == skipped


@when(
    'the student generates a study plan from "{start}" '
    "with daily capacity {cap:g} hours"
)
def step_generate_plan(context, start, cap):
    items = context.db.get_items(context.user_id)
    context.study_plan = generate_study_plan(
        items,
        start_date=date.fromisoformat(start),
        daily_capacity=float(cap),
        horizon_days=14,
    )


@then(
    "all {hours:g} hours are scheduled within the daily limit of {cap:g} hours"
)
def step_verify_study_plan(context, hours, cap):
    assert context.study_plan["total_scheduled"] == float(hours)
    assert len(context.study_plan["deficits"]) == 0
    for day_sessions in context.study_plan["by_date"].values():
        assert sum(s["hours"] for s in day_sessions) <= float(cap)


@when(
    'the student checks reminders on "{today}" with a {lead:d}-day lead time'
)
def step_check_reminders(context, today, lead):
    context.db.update_user_preferences(context.user_id, reminder_days=lead)
    context.reminders = context.db.get_active_reminders(
        context.user_id,
        today=date.fromisoformat(today),
    )


@then(
    "there are {overdue:d} overdue, {due_today:d} due today, "
    "and {upcoming:d} upcoming alerts"
)
def step_verify_reminders(context, overdue, due_today, upcoming):
    assert len(context.reminders["overdue"]) == overdue
    assert len(context.reminders["due_today"]) == due_today
    assert len(context.reminders["upcoming"]) == upcoming


@when(
    'the student marks "{title}" as completed and opens '
    'the Academic Dashboard on "{today}"'
)
def step_complete_and_open_dashboard(context, title, today):
    item = next(
        i
        for i in context.db.get_items(context.user_id)
        if i["title"] == title
    )
    context.db.toggle_item_completed(context.user_id, item["id"], True)
    context.dashboard = context.db.get_dashboard_summary(
        context.user_id,
        today=date.fromisoformat(today),
    )


@then(
    "the dashboard shows {courses:d} courses, {weekly:g} hours weekly "
    "workload, and {remaining:g} hours remaining workload"
)
def step_verify_dashboard(context, courses, weekly, remaining):
    assert context.dashboard["courses_count"] == courses
    assert context.dashboard["weekly_workload"] == float(weekly)
    assert context.dashboard["remaining_workload"] == float(remaining)


@when(
    'the student edits course "{old_code}" to code "{new_code}" '
    'named "{new_name}"'
)
def step_edit_course(context, old_code, new_code, new_name):
    cid = context.course_map.pop(old_code.upper())
    context.db.update_course(
        context.user_id,
        cid,
        code=new_code,
        name=new_name,
    )
    context.course_map[new_code.upper()] = cid


@when('the student drops course "{code}"')
def step_drop_course(context, code):
    cid = context.course_map.pop(code.upper())
    context.db.delete_course(context.user_id, cid)
