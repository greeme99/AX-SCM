from datetime import datetime, timedelta

import pandas as pd


CLOSED_STATUSES = {"Resolved", "Closed", "완료", "종료"}
BLOCKED_STATUSES = {"Blocked", "지연", "보류"}
AUDIT_COLUMNS = [
    "변경시각",
    "구분",
    "대상ID",
    "이슈ID",
    "대상",
    "담당",
    "변경자",
    "이전상태",
    "변경상태",
    "이전진척률",
    "변경진척률",
    "변경내용",
    "메모",
    "권장/다음조치",
]


def build_audit_log(action_history: list[dict], supply_history: list[dict]) -> pd.DataFrame:
    rows = []
    for item in action_history:
        rows.append(_action_history_row(item))
    for item in supply_history:
        rows.append(_supply_history_row(item))
    if not rows:
        return pd.DataFrame(columns=["changed_at_dt", *AUDIT_COLUMNS])
    data = pd.DataFrame(rows)
    data["changed_at_dt"] = pd.to_datetime(data["변경시각"], errors="coerce")
    return data.sort_values("changed_at_dt", ascending=False, na_position="last").reset_index(drop=True)


def summarize_audit_log(audit_log: pd.DataFrame, now: datetime | None = None) -> dict[str, int]:
    if audit_log.empty:
        return {
            "total": 0,
            "last_24h": 0,
            "completed": 0,
            "blocked": 0,
            "actors": 0,
            "action_changes": 0,
            "exception_changes": 0,
        }
    now = now or datetime.now()
    changed_at = pd.to_datetime(audit_log.get("changed_at_dt"), errors="coerce")
    next_status = audit_log.get("변경상태", pd.Series(dtype=str)).astype(str)
    source = audit_log.get("구분", pd.Series(dtype=str)).astype(str)
    return {
        "total": int(len(audit_log)),
        "last_24h": int((changed_at >= now - timedelta(hours=24)).fillna(False).sum()),
        "completed": int(next_status.isin(CLOSED_STATUSES).sum()),
        "blocked": int(next_status.isin(BLOCKED_STATUSES).sum()),
        "actors": int(audit_log.get("변경자", pd.Series(dtype=str)).dropna().astype(str).nunique()),
        "action_changes": int((source == "조치").sum()),
        "exception_changes": int((source == "공급계획 예외").sum()),
    }


def filter_audit_log(
    audit_log: pd.DataFrame,
    source_type: str = "전체",
    actor: str = "전체",
    next_status: str = "전체",
    keyword: str = "",
) -> pd.DataFrame:
    if audit_log.empty:
        return audit_log.copy()
    data = audit_log.copy()
    if source_type != "전체":
        data = data[data["구분"].astype(str) == source_type]
    if actor != "전체":
        data = data[data["변경자"].astype(str) == actor]
    if next_status != "전체":
        data = data[data["변경상태"].astype(str) == next_status]
    keyword = keyword.strip().lower()
    if keyword:
        searchable = data[AUDIT_COLUMNS].fillna("").astype(str).agg(" ".join, axis=1).str.lower()
        data = data[searchable.str.contains(keyword, regex=False)]
    return data.reset_index(drop=True)


def audit_filter_options(audit_log: pd.DataFrame, column: str) -> list[str]:
    if audit_log.empty or column not in audit_log.columns:
        return ["전체"]
    values = sorted(value for value in audit_log[column].dropna().astype(str).unique() if value and value != "nan")
    return ["전체", *values]


def audit_log_download_frame(audit_log: pd.DataFrame) -> pd.DataFrame:
    if audit_log.empty:
        return pd.DataFrame(columns=AUDIT_COLUMNS)
    return audit_log[[column for column in AUDIT_COLUMNS if column in audit_log.columns]].copy()


def _action_history_row(item: dict) -> dict:
    previous_progress = item.get("previous_progress", "")
    next_progress = item.get("next_progress", "")
    progress_text = ""
    if previous_progress != "" or next_progress != "":
        progress_text = f" / 진척률 {previous_progress} → {next_progress}"
    return {
        "변경시각": item.get("changed_at", ""),
        "구분": "조치",
        "대상ID": item.get("action_id", ""),
        "이슈ID": item.get("issue_id", ""),
        "대상": item.get("target_date", ""),
        "담당": item.get("owner", item.get("owner_dept", "")),
        "변경자": item.get("actor", ""),
        "이전상태": item.get("previous_status", ""),
        "변경상태": item.get("next_status", ""),
        "이전진척률": previous_progress,
        "변경진척률": next_progress,
        "변경내용": f"상태 {item.get('previous_status', '')} → {item.get('next_status', '')}{progress_text}",
        "메모": item.get("memo", ""),
        "권장/다음조치": item.get("next_next_action", item.get("action_type", "")),
    }


def _supply_history_row(item: dict) -> dict:
    return {
        "변경시각": item.get("changed_at", ""),
        "구분": "공급계획 예외",
        "대상ID": item.get("exception_id", ""),
        "이슈ID": "",
        "대상": item.get("product_name", ""),
        "담당": item.get("customer_name", ""),
        "변경자": item.get("actor", ""),
        "이전상태": item.get("previous_status", ""),
        "변경상태": item.get("next_status", ""),
        "이전진척률": "",
        "변경진척률": "",
        "변경내용": f"상태 {item.get('previous_status', '')} → {item.get('next_status', '')}",
        "메모": item.get("memo", ""),
        "권장/다음조치": item.get("action", item.get("cause", "")),
    }
