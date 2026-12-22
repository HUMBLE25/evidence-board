"""Deterministic, capacity-constrained work estimates. Python 3.10+."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING
from graphlib import TopologicalSorter, CycleError

ZERO = Decimal(0)


def _hours(value, field, maximum):
    if type(value) not in (int, float) or not (0 < value <= maximum):
        raise ValueError(f"{field} must be positive and at most {maximum}")
    return Decimal(str(value))


def _date(value, name):
    if value is None or value == "":
        return None
    if isinstance(value, str):
        try:
            day = date.fromisoformat(value)
            if day.isoformat() == value:
                return day
        except ValueError:
            pass
    raise ValueError(f"{name} must use YYYY-MM-DD")


def _calendar(plan):
    start = _date(plan.get("start"), "start")
    days = plan.get("weekdays", [1, 2, 3, 4, 5])
    if not isinstance(days, list) or not days or any(
        type(i) is not int or not 1 <= i <= 7 for i in days
    ) or len(set(days)) != len(days):
        raise ValueError("weekdays must list distinct ISO weekdays")
    offsets = [] if not start else [
        i for i in range(7) if (start.isoweekday() - 1 + i) % 7 + 1 in days
    ]

    def workday(index):
        if not start:
            return ""
        week, idx = divmod(index, len(offsets))
        try:
            return (start + timedelta(days=week * 7 + offsets[idx])).isoformat()
        except OverflowError as exc:
            raise ValueError("Project extends outside the supported calendar") from exc

    return workday


def _allocate(order, tasks, lengths, blocked, workers, assign=False):
    # Topological priority by longest remaining dependency path. Choose the
    # earliest available owner, breaking ties by input order for repeatability.
    tail = dict(lengths)
    for k in reversed(order):
        for parent in tasks[k].get("deps", []):
            tail[parent] = max(tail[parent], lengths[parent] + tail[k])
    graph = TopologicalSorter({k: t.get("deps", []) for k, t in tasks.items()})
    graph.prepare()
    waiting = set()
    available, end, prev = {}, {}, {}
    rank = {k: i for i, k in enumerate(order)}
    while graph.is_active():
        waiting.update(graph.get_ready())

        def slot(k):
            t = tasks[k]
            options = workers if assign and t["owner"] == "자동" and workers else [t["owner"]]
            earliest = max((end[p] for p in t.get("deps", [])), default=ZERO)
            owner = min(options, key=lambda o: available.get(o, (ZERO, None))[0])
            return max(earliest, available.get(owner, (ZERO, None))[0]), owner

        def priority(k):
            return k in blocked, slot(k)[0], -tail[k], rank[k]

        key = min(waiting, key=priority)
        start, owner = slot(key)
        t = tasks[key]
        t["owner"] = owner
        if lengths[key]:
            pred = list(t.get("deps", []))
            if owner in available:
                pred.append(available[owner][1])
            prev[key] = max(pred, key=end.get, default=None) if start else None
            end[key] = start + lengths[key]
            available[owner] = (end[key], key)
        else:
            start = end[key] = ZERO
        if not assign:
            t.update(start_h=float(start), end_h=float(end[key]),
                     critical=False, blocked=key in blocked)
        waiting.remove(key)
        graph.done(key)
    return end, prev


def schedule(tasks, plan):
    """Mutate a list of task dictionaries and return JSON-safe metrics."""
    items = {t["id"]: t for t in tasks}
    if len(tasks) != len(items):
        raise ValueError("Duplicate task ID")
    workers = plan.get("workers", [])
    if (not isinstance(workers, list) or any(
            not isinstance(w, str) or not w.strip() or w.strip() != w or w == "자동"
            for w in workers) or len(workers) != len(set(workers))):
        raise ValueError("workers must be distinct names")
    day = _hours(plan.get("hours_per_day", 8), "hours_per_day", 24)
    workday = _calendar(plan)
    deadline = _date(plan.get("deadline"), "deadline")
    warnings = []
    raw = {t["id"]: t for t in plan.get("tasks", [])}
    lengths = {}
    assumed = []
    for k, t in items.items():
        if not isinstance(t.get("owner"), str) or not t["owner"].strip():
            raise ValueError(f"Missing owner for {k}")
        if not isinstance(t.get("deps", []), list) or any(
            not isinstance(p, str) or p not in items for p in t.get("deps", [])
        ):
            raise ValueError(f"Invalid dependency for {k}")
        value = t.get("hours", raw.get(k, {}).get("hours"))
        if value is None:
            assumed.append(k)
            value = 1
        lengths[k] = _hours(value, k, 1000000)
        t["hours"] = float(lengths[k])
    if assumed:
        warnings.append(f"예상 시간 미입력 {len(assumed)}건에 각 1시간을 가정했습니다.")
    try:
        order = list(TopologicalSorter({k: t.get("deps", []) for k, t in items.items()}).static_order())
    except CycleError as exc:
        raise ValueError("Circular dependencies") from exc
    if any(t["owner"] == "자동" for t in tasks):
        if workers:
            # Fixed baseline prevents reassignment when an earlier report changes.
            _allocate(order, items, lengths, set(), workers, assign=True)
        else:
            warnings.append("자동 배정 후보가 없어 미배정 작업을 한 줄로 계산했습니다.")
    remaining = {}
    blocked = set()
    for k in order:
        t = items[k]
        remaining[k] = ZERO if t.get("status") == "완료" else lengths[k]
        if t.get("status") == "차단" or any(p in blocked for p in t.get("deps", [])):
            blocked.add(k)
    if blocked:
        warnings.append("차단 해제까지의 대기 시간은 일정에 포함하지 않았습니다.")
    end, prev = _allocate(order, items, remaining, blocked, workers)
    last = max(end, key=end.get, default=None)
    duration = end.get(last, ZERO)
    path = []
    while last in prev:
        path.append(last)
        items[last]["critical"] = True
        last = prev[last]
    for k, t in items.items():
        if remaining[k]:
            t["start_day"] = workday(int((end[k] - remaining[k]) // day))
            t["end_day"] = workday(int((end[k] / day).to_integral_value(ROUND_CEILING)) - 1)
        else:
            t["start_day"] = t["end_day"] = ""
    days = int((duration / day).to_integral_value(ROUND_CEILING))
    finish = workday(days - 1) if days else ""
    due = deadline.isoformat() if deadline else ""
    late = bool(finish and due and finish > due)
    if late:
        warnings.append("현재 계획의 예상 종료일이 최종 기한을 초과합니다.")
    if due and not plan.get("start") and days:
        warnings.append("기준일이 없어 기한 내 완료 가능성을 판정할 수 없습니다.")
    return dict(total_hours=float(sum(lengths.values())), remaining_hours=float(sum(remaining.values())),
                duration_hours=float(duration), duration_days=days, hours_per_day=float(day),
                start=workday(0) if days else "", end=finish, deadline=due, overdue=late,
                critical_path=path[::-1], blocked=[k for k in order if k in blocked], warnings=warnings)
