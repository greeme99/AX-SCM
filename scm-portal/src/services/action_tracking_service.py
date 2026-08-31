import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd


CLOSED_STATUSES = {"Resolved", "Closed", "완료"}
ACTION_STATUS_OPTIONS = ["Open", "In Progress", "Blocked", "Resolved", "Closed", "완료"]
ACTION_UPDATE_FIELDS = ["조치상태", "진척률", "다음조치"]
DEFAULT_ACTOR = "SCM 운영"
STATE_PATH = Path(__file__).resolve().parents[2] / ".streamlit" / "action_tracking_state.json"
HISTORY_PATH = Path(__file__).resolve().parents[2] / ".streamlit" / "action_tracking_history.json"


def get_action_tracking_updates() -> dict[str, dict]:
    if not STATE_PATH.exists():
        return {}

    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}

    updates = {}
    for action_id, fields in data.items():
        if not isinstance(fields, dict):
            continue
        normalized = _normalize_action_update_fields(fields)
        if normalized:
            updates[str(action_id)] = normalized
    return updates


def apply_action_tracking_updates(actions: pd.DataFrame) -> pd.DataFrame:
    if actions.empty or "조치ID" not in actions.columns:
        return actions.copy()

    updates = get_action_tracking_updates()
    if not updates:
        return actions.copy()

    data = actions.copy()
    for index, row in data.iterrows():
        action_id = str(row.get("조치ID", ""))
        fields = updates.get(action_id)
        if not fields:
            continue
        for field, value in fields.items():
            if field not in ACTION_UPDATE_FIELDS:
                continue
            if field not in data.columns:
                data[field] = ""
            data.at[index, field] = value
        if fields.get("조치상태") in CLOSED_STATUSES and "완료일" in data.columns:
            completed_at = str(row.get("완료일", "") or "").strip()
            if not completed_at or completed_at == "nan":
                data.at[index, "완료일"] = date.today().isoformat()
    return data


def update_action_tracking_records(
    rows: list[dict],
    actor: str = DEFAULT_ACTOR,
    memo: str = "",
    action_lookup: dict[str, dict] | None = None,
) -> list[dict]:
    current = get_action_tracking_updates()
    history_entries = []
    lookup = action_lookup or {}

    for row in rows:
        action_id = str(row.get("조치ID", "")).strip()
        if not action_id:
            continue

        context = lookup.get(action_id, {})
        previous_fields = _current_action_fields(action_id, context, current)
        next_fields = _normalize_action_update_fields(row)
        if not next_fields:
            continue

        changed_fields = {
            field: {"previous": previous_fields.get(field, ""), "next": next_fields.get(field, "")}
            for field in ACTION_UPDATE_FIELDS
            if str(previous_fields.get(field, "")) != str(next_fields.get(field, ""))
        }
        if not changed_fields:
            continue

        current[action_id] = next_fields
        history_entries.append(
            _build_action_history_entry(
                action_id=action_id,
                previous_fields=previous_fields,
                next_fields=next_fields,
                changed_fields=changed_fields,
                actor=actor,
                memo=memo,
                context=context,
            )
        )

    if history_entries:
        _save_action_updates(current)
        _append_action_history(history_entries)
    return history_entries


def get_action_tracking_history(action_id: str | None = None) -> list[dict]:
    if not HISTORY_PATH.exists():
        return []

    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    history = [item for item in data if isinstance(item, dict)]
    if action_id is not None:
        history = [item for item in history if item.get("action_id") == action_id]
    return sorted(history, key=lambda item: item.get("changed_at", ""), reverse=True)


def summarize_action_tracking_history(history: list[dict]) -> dict[str, int]:
    return {
        "changes": len(history),
        "completed": sum(1 for item in history if item.get("next_status") in CLOSED_STATUSES),
        "blocked": sum(1 for item in history if item.get("next_status") == "Blocked"),
        "progress_updates": sum(1 for item in history if "진척률" in item.get("changed_fields", {})),
    }


def action_update_view(actions: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "조치ID",
        "이슈ID",
        "담당부서",
        "담당자",
        "조치유형",
        "조치상태",
        "SLA상태",
        "진척률",
        "목표일",
        "다음조치",
        "우선순위점수",
    ]
    data = actions[[column for column in columns if column in actions.columns]].copy()
    if "진척률" in data.columns:
        data["진척률"] = pd.to_numeric(data["진척률"], errors="coerce").fillna(0).clip(0, 100).round(0).astype(int)
    return data


def enrich_action_tracking(actions: pd.DataFrame, issues: pd.DataFrame) -> pd.DataFrame:
    if actions.empty:
        return pd.DataFrame()
    data = actions.copy()
    data["진척률"] = pd.to_numeric(_series(data, "진척률", 0), errors="coerce").fillna(0)
    data["오픈여부"] = ~_series(data, "조치상태", "").astype(str).isin(CLOSED_STATUSES)
    data["SLA상태"] = data.apply(_sla_status, axis=1)
    data["실행상태"] = data.apply(_execution_status, axis=1)
    data["회의필요"] = _series(data, "회의필요여부", "").astype(str).eq("Y")
    data["에스컬레이션"] = _series(data, "Escalation여부", "").astype(str).eq("Y")
    if not issues.empty and "이슈ID" in issues.columns:
        issue_columns = [
            column
            for column in ["이슈ID", "이슈유형", "리스크레벨", "영향수량", "영향금액", "원인요약", "권장조치", "고객사", "제품명", "공급사명"]
            if column in issues.columns
        ]
        data = data.merge(issues[issue_columns], on="이슈ID", how="left", suffixes=("", "_이슈"))
    data["영향금액"] = pd.to_numeric(_series(data, "영향금액", 0), errors="coerce").fillna(0)
    data["우선순위점수"] = (
        data["오픈여부"].astype(int) * 60
        + data["SLA상태"].map({"SLA 미준수": 35, "확인 필요": 15, "SLA 준수": 0}).fillna(0)
        + data["에스컬레이션"].astype(int) * 25
        + data["회의필요"].astype(int) * 12
        + (100 - data["진척률"]).clip(lower=0) * 0.3
        + (data["영향금액"] / 10000).clip(upper=60)
    ).round(1)
    return data.sort_values(["우선순위점수", "영향금액"], ascending=[False, False]).reset_index(drop=True)


def summarize_action_tracking(actions: pd.DataFrame) -> dict:
    if actions.empty:
        return {
            "total": 0,
            "open": 0,
            "sla_miss": 0,
            "escalation": 0,
            "meeting": 0,
            "avg_progress": 0.0,
            "impact_amount": 0.0,
        }
    return {
        "total": int(len(actions)),
        "open": int(_series(actions, "오픈여부", False).sum()),
        "sla_miss": int(_series(actions, "SLA상태", "").astype(str).eq("SLA 미준수").sum()),
        "escalation": int(_series(actions, "에스컬레이션", False).sum()),
        "meeting": int(_series(actions, "회의필요", False).sum()),
        "avg_progress": float(pd.to_numeric(_series(actions, "진척률", 0), errors="coerce").fillna(0).mean()),
        "impact_amount": float(pd.to_numeric(_series(actions, "영향금액", 0), errors="coerce").fillna(0).sum()),
    }


def filter_action_tracking(
    actions: pd.DataFrame,
    owner_dept: str = "전체",
    owner: str = "전체",
    action_type: str = "전체",
    action_status: str = "전체",
    sla_status: str = "전체",
    escalation: str = "전체",
    meeting: str = "전체",
) -> pd.DataFrame:
    data = actions.copy()
    for column, selected in [
        ("담당부서", owner_dept),
        ("담당자", owner),
        ("조치유형", action_type),
        ("조치상태", action_status),
        ("SLA상태", sla_status),
    ]:
        if selected != "전체" and column in data.columns:
            data = data[data[column].astype(str) == selected]
    if escalation != "전체":
        data = data[data["에스컬레이션"] == (escalation == "Y")]
    if meeting != "전체":
        data = data[data["회의필요"] == (meeting == "Y")]
    return data.reset_index(drop=True)


def action_filter_options(actions: pd.DataFrame, column: str) -> list[str]:
    if actions.empty or column not in actions.columns:
        return ["전체"]
    values = sorted(value for value in actions[column].dropna().astype(str).unique() if value and value != "nan")
    return ["전체", *values]


def action_owner_queue(actions: pd.DataFrame) -> pd.DataFrame:
    if actions.empty:
        return pd.DataFrame()
    open_actions = actions[actions["오픈여부"]].copy()
    if open_actions.empty:
        return pd.DataFrame()
    return (
        open_actions.groupby(["담당부서", "담당자"], as_index=False)
        .agg(
            오픈조치=("조치ID", "count"),
            SLA미준수=("SLA상태", lambda values: int(values.astype(str).eq("SLA 미준수").sum())),
            에스컬레이션=("에스컬레이션", "sum"),
            회의필요=("회의필요", "sum"),
            평균진척률=("진척률", "mean"),
            영향금액=("영향금액", "sum"),
        )
        .sort_values(["SLA미준수", "에스컬레이션", "오픈조치", "영향금액"], ascending=[False, False, False, False])
        .reset_index(drop=True)
    )


def action_detail_view(actions: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "우선순위점수",
        "조치ID",
        "이슈ID",
        "이슈유형",
        "리스크레벨",
        "담당부서",
        "담당자",
        "조치유형",
        "조치상태",
        "SLA상태",
        "진척률",
        "시작일",
        "목표일",
        "완료일",
        "다음조치",
        "에스컬레이션",
        "회의필요",
        "영향금액",
        "원인요약",
        "권장조치",
    ]
    return actions[[column for column in columns if column in actions.columns]].copy()


def _sla_status(row: pd.Series) -> str:
    status = str(row.get("조치상태", ""))
    sla = str(row.get("SLA준수여부", ""))
    if status in CLOSED_STATUSES:
        return "SLA 준수" if sla != "N" else "확인 필요"
    if sla == "N":
        return "SLA 미준수"
    if sla == "Y":
        return "SLA 준수"
    return "확인 필요"


def _execution_status(row: pd.Series) -> str:
    if not bool(row.get("오픈여부", False)):
        return "완료"
    progress = float(row.get("진척률", 0) or 0)
    if progress >= 70:
        return "마무리"
    if progress >= 30:
        return "진행"
    return "착수 필요"


def _normalize_action_update_fields(fields: dict) -> dict:
    normalized = {}
    status = str(fields.get("조치상태", "")).strip()
    if status:
        normalized["조치상태"] = status

    progress = fields.get("진척률", "")
    if progress != "":
        normalized["진척률"] = int(max(0, min(100, float(progress or 0))))

    next_action = str(fields.get("다음조치", "")).strip()
    if next_action:
        normalized["다음조치"] = next_action
    return normalized


def _current_action_fields(action_id: str, context: dict, current: dict[str, dict]) -> dict:
    fields = {}
    fields.update({field: context.get(field, "") for field in ACTION_UPDATE_FIELDS})
    fields.update(current.get(action_id, {}))
    return _normalize_action_update_fields(fields)


def _save_action_updates(updates: dict[str, dict]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(updates, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _append_action_history(entries: list[dict]) -> None:
    history = get_action_tracking_history()
    history.extend(entries)
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _build_action_history_entry(
    action_id: str,
    previous_fields: dict,
    next_fields: dict,
    changed_fields: dict,
    actor: str,
    memo: str,
    context: dict,
) -> dict:
    return {
        "action_id": action_id,
        "issue_id": context.get("이슈ID", ""),
        "changed_at": datetime.now().isoformat(timespec="seconds"),
        "actor": actor.strip() or DEFAULT_ACTOR,
        "memo": memo.strip(),
        "previous_status": previous_fields.get("조치상태", ""),
        "next_status": next_fields.get("조치상태", ""),
        "previous_progress": previous_fields.get("진척률", ""),
        "next_progress": next_fields.get("진척률", ""),
        "previous_next_action": previous_fields.get("다음조치", ""),
        "next_next_action": next_fields.get("다음조치", ""),
        "changed_fields": changed_fields,
        "owner_dept": _json_text(context.get("담당부서", "")),
        "owner": _json_text(context.get("담당자", "")),
        "action_type": _json_text(context.get("조치유형", "")),
        "target_date": _json_text(context.get("목표일", "")),
    }


def _json_text(value) -> str:
    if value is None:
        return ""
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        return str(isoformat())
    return str(value)


def _series(df: pd.DataFrame, column: str, default) -> pd.Series:
    if column in df.columns:
        return df[column]
    return pd.Series(default, index=df.index)
