from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

MAX_EXAMS_PER_DAY = 1
MAX_DEADLINES_IN_TWO_DAYS = 3
WINDOW_OFFSET_DAYS = 1


@dataclass
class ClashWarning:
    kind: str
    start_date: date
    end_date: date
    items: list[dict]
    message: str

    @property
    def item_ids(self) -> set[int]:
        return {
            int(item["id"])
            for item in self.items
            if item.get("id") is not None
        }

    @property
    def affected_dates(self) -> set[date]:
        return {date.fromisoformat(item["due_date"]) for item in self.items}


class ClashPolicy(ABC):
    """Strategy interface: every clash policy inspects active items for warnings."""

    @abstractmethod
    def evaluate(self, active_items: list[dict]) -> list[ClashWarning]:
        ...  # pragma: no cover


class SameDayExamPolicy(ClashPolicy):
    """Warns when two or more exams fall on the exact same calendar day."""

    def evaluate(self, active_items: list[dict]) -> list[ClashWarning]:
        exams_by_day: dict[date, list[dict]] = {}
        for item in active_items:
            if item.get("item_type") == "Exam":
                due = date.fromisoformat(item["due_date"])
                exams_by_day.setdefault(due, []).append(item)

        warnings: list[ClashWarning] = []
        for day in sorted(exams_by_day):
            day_exams = exams_by_day[day]
            if len(day_exams) > MAX_EXAMS_PER_DAY:
                labels = ", ".join(
                    f"{exam['course']} – {exam['title']}" for exam in day_exams
                )
                day_str = day.strftime("%b %d, %Y")
                msg = (
                    f"Exam Clash on {day_str}: {len(day_exams)} exams on the "
                    f"same day ({labels}) — plan revision early!"
                )
                warnings.append(
                    ClashWarning(
                        kind="exam_same_day",
                        start_date=day,
                        end_date=day,
                        items=day_exams,
                        message=msg,
                    )
                )
        return warnings


class TwoDayWindowPolicy(ClashPolicy):
    """Warns when more than three deadlines fall within any 2-day window."""

    def evaluate(self, active_items: list[dict]) -> list[ClashWarning]:
        all_by_day: dict[date, list[dict]] = {}
        for item in active_items:
            due = date.fromisoformat(item["due_date"])
            all_by_day.setdefault(due, []).append(item)

        candidates: list[tuple[date, date, list[dict], set[int]]] = []
        for start_day in sorted(all_by_day):
            end_day = start_day + timedelta(days=WINDOW_OFFSET_DAYS)
            window_items = all_by_day.get(start_day, []) + all_by_day.get(end_day, [])
            if len(window_items) > MAX_DEADLINES_IN_TWO_DAYS:
                dates = [date.fromisoformat(i["due_date"]) for i in window_items]
                ids = {
                    int(i["id"]) for i in window_items if i.get("id") is not None
                }
                candidates.append((min(dates), max(dates), window_items, ids))

        warnings: list[ClashWarning] = []
        for idx, (span_start, span_end, window_items, ids) in enumerate(candidates):
            if self._is_redundant_subset(idx, ids, candidates):
                continue
            if span_start == span_end:
                span_label = span_start.strftime("%b %d, %Y")
            else:
                start_fmt = span_start.strftime("%b %d")
                end_fmt = span_end.strftime("%b %d, %Y")
                span_label = f"{start_fmt} – {end_fmt}"
            labels = ", ".join(
                f"{item['course']}: {item['title']}" for item in window_items
            )
            msg = (
                f"2-Day Deadline Overload ({span_label}): "
                f"{len(window_items)} deadlines within 2 days ({labels})."
            )
            warnings.append(
                ClashWarning(
                    kind="two_day_overload",
                    start_date=span_start,
                    end_date=span_end,
                    items=window_items,
                    message=msg,
                )
            )
        return warnings

    @staticmethod
    def _is_redundant_subset(
        idx: int,
        ids: set[int],
        candidates: list[tuple[date, date, list[dict], set[int]]],
    ) -> bool:
        for other_idx, (_, _, _, other_ids) in enumerate(candidates):
            if idx == other_idx:
                continue
            if ids and other_ids and ids.issubset(other_ids):
                if len(ids) < len(other_ids) or other_idx < idx:
                    return True
        return False


CLASH_POLICIES: dict[str, ClashPolicy] = {
    "exam_same_day": SameDayExamPolicy(),
    "two_day_overload": TwoDayWindowPolicy(),
}


def detect_clashes(
    items: list[dict],
    include_completed: bool = False,
    policies: Iterable[ClashPolicy] | None = None,
) -> list[ClashWarning]:
    active = [
        item for item in items if include_completed or not item.get("completed", 0)
    ]
    selected_policies = (
        list(policies) if policies is not None else list(CLASH_POLICIES.values())
    )
    warnings: list[ClashWarning] = []
    for policy in selected_policies:
        warnings.extend(policy.evaluate(active))
    warnings.sort(
        key=lambda w: (w.start_date, 0 if w.kind == "exam_same_day" else 1)
    )
    return warnings
