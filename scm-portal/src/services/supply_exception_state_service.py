import json
from datetime import datetime
from pathlib import Path


STATUS_OPTIONS = ["미확인", "확인", "조치중", "완료"]
DEFAULT_STATUS = "미확인"
STATE_PATH = Path(__file__).resolve().parents[2] / ".streamlit" / "supply_exception_status.json"
HISTORY_PATH = Path(__file__).resolve().parents[2] / ".streamlit" / "supply_exception_history.json"


def get_supply_exception_statuses() -> dict[str, str]:
    if not STATE_PATH.exists():
        return {}

    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}

    return {str(key): value for key, value in data.items() if value in STATUS_OPTIONS}


def update_supply_exception_statuses(
    updates: dict[str, str],
    actor: str = "SCM 운영",
    memo: str = "",
    exception_lookup: dict[str, dict] | None = None,
) -> list[dict]:
    current = get_supply_exception_statuses()
    history_entries = []
    for exception_id, status in updates.items():
        if status in STATUS_OPTIONS:
            previous_status = current.get(str(exception_id), DEFAULT_STATUS)
            current[str(exception_id)] = status
            if previous_status != status:
                history_entries.append(
                    _build_history_entry(
                        exception_id=str(exception_id),
                        previous_status=previous_status,
                        next_status=status,
                        actor=actor,
                        memo=memo,
                        context=(exception_lookup or {}).get(str(exception_id), {}),
                    )
                )
    _save_statuses(current)
    if history_entries:
        _append_history(history_entries)
    return history_entries


def apply_supply_exception_statuses(exceptions: list[dict]) -> list[dict]:
    statuses = get_supply_exception_statuses()
    enriched = []
    for item in exceptions:
        next_item = item.copy()
        status = statuses.get(next_item["id"], DEFAULT_STATUS)
        next_item["status"] = status
        if status == "완료":
            next_item["priority_score"] = max(0.0, float(next_item["priority_score"]) - 100)
        enriched.append(next_item)
    return sorted(enriched, key=lambda item: item["priority_score"], reverse=True)


def filter_supply_exception_status(exceptions: list[dict], status: str = "전체") -> list[dict]:
    if status == "전체":
        return exceptions
    return [item for item in exceptions if item.get("status", DEFAULT_STATUS) == status]


def get_supply_exception_history(exception_id: str | None = None) -> list[dict]:
    if not HISTORY_PATH.exists():
        return []

    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    history = [item for item in data if isinstance(item, dict)]
    if exception_id is not None:
        history = [item for item in history if item.get("exception_id") == exception_id]
    return sorted(history, key=lambda item: item.get("changed_at", ""), reverse=True)


def summarize_supply_exception_history(history: list[dict]) -> dict[str, float | int | None]:
    completion_lead_times = []
    by_exception = {}
    for item in sorted(history, key=lambda entry: entry.get("changed_at", "")):
        exception_id = item.get("exception_id")
        by_exception.setdefault(exception_id, []).append(item)

    for entries in by_exception.values():
        first_at = _parse_datetime(entries[0].get("changed_at"))
        completed = next((entry for entry in entries if entry.get("next_status") == "완료"), None)
        completed_at = _parse_datetime(completed.get("changed_at")) if completed else None
        if first_at and completed_at:
            completion_lead_times.append((completed_at - first_at).total_seconds() / 3600)

    avg_lead_time = None
    if completion_lead_times:
        avg_lead_time = sum(completion_lead_times) / len(completion_lead_times)

    return {
        "changes": len(history),
        "completed": len(completion_lead_times),
        "avg_completion_lead_time_hours": avg_lead_time,
    }


def _save_statuses(statuses: dict[str, str]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(
        json.dumps(statuses, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _build_history_entry(
    exception_id: str,
    previous_status: str,
    next_status: str,
    actor: str,
    memo: str,
    context: dict,
) -> dict:
    return {
        "exception_id": exception_id,
        "previous_status": previous_status,
        "next_status": next_status,
        "changed_at": datetime.now().isoformat(timespec="seconds"),
        "actor": actor.strip() or "SCM 운영",
        "memo": memo.strip(),
        "product_name": context.get("product_name", ""),
        "customer_name": context.get("customer_name", ""),
        "date": context.get("date", ""),
        "cause": context.get("cause", ""),
        "action": context.get("action", ""),
    }


def _append_history(entries: list[dict]) -> None:
    history = get_supply_exception_history()
    history.extend(entries)
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
