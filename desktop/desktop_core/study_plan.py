from datetime import date, timedelta

from desktop_core.planner import parse_effort_hours

DEFAULT_DAILY_CAPACITY = 3.0
MIN_DAILY_CAPACITY = 0.5
MAX_SPACED_BLOCK_HOURS = 2.0
FALLBACK_EFFORT_HOURS = 1.0


def generate_study_plan(
    items: list[dict],
    start_date: date | None = None,
    daily_capacity: float = DEFAULT_DAILY_CAPACITY,
    horizon_days: int | None = 14,
) -> dict:
    """Distribute upcoming deadline effort across days within daily capacity."""
    base_date = start_date or date.today()
    capacity = max(MIN_DAILY_CAPACITY, float(daily_capacity))

    upcoming = []
    for item in items:
        if item.get("completed", 0):
            continue
        due = date.fromisoformat(item["due_date"])
        if due < base_date:
            continue
        if horizon_days is not None and due > base_date + timedelta(days=horizon_days):
            continue
        raw_hours = item.get("effort_hours") or parse_effort_hours(
            item.get("effort", "")
        )
        hours = float(raw_hours) if float(raw_hours) > 0 else FALLBACK_EFFORT_HOURS
        upcoming.append({**item, "due_obj": due, "target_hours": round(hours, 2)})

    upcoming.sort(
        key=lambda x: (
            x["due_obj"],
            0 if x.get("item_type") == "Exam" else 1,
            -x["target_hours"],
        )
    )

    if not upcoming:
        return {
            "sessions": [],
            "by_date": {},
            "deficits": [],
            "total_required": 0.0,
            "total_scheduled": 0.0,
        }

    last_due = max(x["due_obj"] for x in upcoming)
    num_days = (last_due - base_date).days + 1
    remaining_cap = {
        base_date + timedelta(days=offset): capacity for offset in range(num_days)
    }
    allocated_map: dict[tuple[date, int], float] = {}
    deficits: list[dict] = []

    for item in upcoming:
        needed = item["target_hours"]
        due = item["due_obj"]
        is_exam = item.get("item_type") == "Exam"
        preferred_end = (
            max(base_date, due - timedelta(days=1))
            if is_exam and due > base_date
            else due
        )

        needed = _allocate_range(
            base_date,
            preferred_end,
            int(item["id"]),
            needed,
            MAX_SPACED_BLOCK_HOURS,
            remaining_cap,
            allocated_map,
        )
        if needed > 1e-6:
            needed = _allocate_range(
                base_date,
                preferred_end,
                int(item["id"]),
                needed,
                None,
                remaining_cap,
                allocated_map,
            )
        if needed > 1e-6 and preferred_end < due:
            needed = _allocate_range(
                base_date,
                due,
                int(item["id"]),
                needed,
                None,
                remaining_cap,
                allocated_map,
            )
        if needed > 1e-6:
            deficits.append({"item": item, "unscheduled_hours": round(needed, 2)})

    item_lookup = {int(i["id"]): i for i in upcoming}
    sessions: list[dict] = []
    by_date: dict[date, list[dict]] = {}

    sorted_keys = sorted(
        allocated_map.items(),
        key=lambda pair: (pair[0][0], item_lookup[pair[0][1]]["due_obj"]),
    )
    for (study_day, item_id), hrs in sorted_keys:
        src = item_lookup[item_id]
        session = {
            "assignment_id": item_id,
            "study_date": study_day.isoformat(),
            "hours": hrs,
            "title": src["title"],
            "course": src["course"],
            "item_type": src.get("item_type", "Assignment"),
            "due_date": src["due_date"],
        }
        sessions.append(session)
        by_date.setdefault(study_day, []).append(session)

    total_req = round(sum(i["target_hours"] for i in upcoming), 2)
    total_sched = round(sum(s["hours"] for s in sessions), 2)
    return {
        "sessions": sessions,
        "by_date": by_date,
        "deficits": deficits,
        "total_required": total_req,
        "total_scheduled": total_sched,
    }


def _allocate_range(
    base_date: date,
    range_end: date,
    item_id: int,
    needed: float,
    max_chunk: float | None,
    remaining_cap: dict[date, float],
    allocated_map: dict[tuple[date, int], float],
) -> float:
    span_days = (range_end - base_date).days + 1
    for offset in range(span_days):
        if needed <= 1e-6:
            break
        day = base_date + timedelta(days=offset)
        avail = remaining_cap.get(day, 0.0)
        if avail <= 1e-6:
            continue
        take = min(needed, avail)
        if max_chunk is not None:
            take = min(take, max_chunk)
        take = round(take, 2)
        key = (day, item_id)
        allocated_map[key] = round(allocated_map.get(key, 0.0) + take, 2)
        remaining_cap[day] = round(avail - take, 2)
        needed = round(needed - take, 2)
    return needed
