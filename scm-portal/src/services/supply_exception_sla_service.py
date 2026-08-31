from datetime import datetime


DEFAULT_SLA_POLICY = {
    "Critical": 24.0,
    "Warning": 72.0,
    "Info": 120.0,
    "near_due_ratio": 0.8,
}
SLA_STATUS_OPTIONS = ["전체", "정상", "SLA 임박", "SLA 초과", "완료"]


def apply_supply_exception_sla(
    exceptions: list[dict],
    history: list[dict] | None = None,
    now: datetime | None = None,
    sla_policy: dict[str, float] | None = None,
) -> list[dict]:
    now = now or datetime.now()
    policy = _normalize_sla_policy(sla_policy)
    first_seen = _first_seen_by_exception(history or [])
    enriched = []

    for item in exceptions:
        next_item = item.copy()
        status = next_item.get("status", "미확인")
        sla_hours = policy.get(next_item.get("level", "Info"), policy["Info"])
        started_at = first_seen.get(next_item["id"]) or _parse_datetime(next_item.get("date"))
        age_hours = _elapsed_hours(started_at, now)

        if status == "완료":
            sla_status = "완료"
        elif age_hours >= sla_hours:
            sla_status = "SLA 초과"
            next_item["priority_score"] = float(next_item["priority_score"]) + 30
        elif age_hours >= sla_hours * policy["near_due_ratio"]:
            sla_status = "SLA 임박"
            next_item["priority_score"] = float(next_item["priority_score"]) + 15
        else:
            sla_status = "정상"

        next_item["sla_hours"] = sla_hours
        next_item["age_hours"] = age_hours
        next_item["sla_status"] = sla_status
        enriched.append(next_item)

    return sorted(enriched, key=lambda item: item["priority_score"], reverse=True)


def filter_supply_exception_sla(exceptions: list[dict], sla_status: str = "전체") -> list[dict]:
    if sla_status == "전체":
        return exceptions
    return [item for item in exceptions if item.get("sla_status") == sla_status]


def summarize_supply_exception_sla(exceptions: list[dict]) -> dict[str, float | int | None]:
    open_items = [item for item in exceptions if item.get("status") != "완료"]
    open_ages = [float(item.get("age_hours", 0)) for item in open_items]
    avg_open_age = sum(open_ages) / len(open_ages) if open_ages else None
    return {
        "breached": sum(1 for item in open_items if item.get("sla_status") == "SLA 초과"),
        "near_due": sum(1 for item in open_items if item.get("sla_status") == "SLA 임박"),
        "normal": sum(1 for item in open_items if item.get("sla_status") == "정상"),
        "avg_open_age_hours": avg_open_age,
    }


def _normalize_sla_policy(sla_policy: dict[str, float] | None) -> dict[str, float]:
    policy = DEFAULT_SLA_POLICY.copy()
    if sla_policy:
        for key in ["Critical", "Warning", "Info", "near_due_ratio"]:
            if key not in sla_policy:
                continue
            try:
                value = float(sla_policy[key])
            except (TypeError, ValueError):
                continue
            if key == "near_due_ratio":
                policy[key] = max(0.1, min(1.0, value))
            else:
                policy[key] = max(1.0, value)
    return policy


def _first_seen_by_exception(history: list[dict]) -> dict[str, datetime]:
    first_seen = {}
    for item in history:
        exception_id = item.get("exception_id")
        changed_at = _parse_datetime(item.get("changed_at"))
        if not exception_id or not changed_at:
            continue
        if exception_id not in first_seen or changed_at < first_seen[exception_id]:
            first_seen[exception_id] = changed_at
    return first_seen


def _elapsed_hours(started_at: datetime | None, now: datetime) -> float:
    if not started_at:
        return 0.0
    return max(0.0, (now - started_at).total_seconds() / 3600)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
