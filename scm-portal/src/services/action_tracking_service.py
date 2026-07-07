import pandas as pd


CLOSED_STATUSES = {"Resolved", "Closed", "완료"}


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


def _series(df: pd.DataFrame, column: str, default) -> pd.Series:
    if column in df.columns:
        return df[column]
    return pd.Series(default, index=df.index)
