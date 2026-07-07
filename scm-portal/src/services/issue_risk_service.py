import pandas as pd


CLOSED_STATUSES = {"Resolved", "Closed", "완료"}
LEVEL_ORDER = {"Critical": 3, "Warning": 2, "Normal": 1, "위험": 3, "주의": 2, "정상": 1}


def enrich_issue_risk_board(issues: pd.DataFrame) -> pd.DataFrame:
    if issues.empty:
        return pd.DataFrame()
    data = issues.copy()
    data["SLA시간"] = _series(data, "SLA기한", "").map(_parse_sla_hours)
    data["Aging일수"] = pd.to_numeric(_series(data, "Aging일수", 0), errors="coerce").fillna(0)
    data["영향수량"] = pd.to_numeric(_series(data, "영향수량", 0), errors="coerce").fillna(0)
    data["영향금액"] = pd.to_numeric(_series(data, "영향금액", 0), errors="coerce").fillna(0)
    data["오픈여부"] = ~_series(data, "조치상태", "").astype(str).isin(CLOSED_STATUSES)
    data["SLA상태"] = data.apply(_sla_status, axis=1)
    data["연계구분"] = data.apply(_link_type, axis=1)
    data["리스크점수"] = (
        _series(data, "리스크레벨", "").astype(str).map(LEVEL_ORDER).fillna(0) * 100
        + data["오픈여부"].astype(int) * 40
        + data["SLA상태"].map({"SLA 초과": 35, "SLA 임박": 18, "정상": 0}).fillna(0)
        + data["Aging일수"].clip(upper=60)
        + (data["영향금액"] / 10000).clip(upper=80)
    ).round(1)
    return data.sort_values(["리스크점수", "영향금액"], ascending=[False, False]).reset_index(drop=True)


def summarize_issue_risk_board(issues: pd.DataFrame) -> dict:
    if issues.empty:
        return {
            "total": 0,
            "critical": 0,
            "sla_breached": 0,
            "avg_aging": 0.0,
            "claim_linked": 0,
            "system_linked": 0,
            "open": 0,
            "impact_amount": 0.0,
        }
    return {
        "total": int(len(issues)),
        "critical": int(_series(issues, "리스크레벨", "").astype(str).isin(["Critical", "위험"]).sum()),
        "sla_breached": int(_series(issues, "SLA상태", "").astype(str).eq("SLA 초과").sum()),
        "avg_aging": float(pd.to_numeric(_series(issues, "Aging일수", 0), errors="coerce").fillna(0).mean()),
        "claim_linked": int(_series(issues, "고객클레임연계", "").astype(str).eq("Y").sum()),
        "system_linked": int((_series(issues, "QMS연계여부", "").astype(str).eq("Y") | _series(issues, "MES연계여부", "").astype(str).eq("Y")).sum()),
        "open": int(_series(issues, "오픈여부", False).sum()),
        "impact_amount": float(pd.to_numeric(_series(issues, "영향금액", 0), errors="coerce").fillna(0).sum()),
    }


def filter_issue_risk_board(
    issues: pd.DataFrame,
    issue_type: str = "전체",
    risk_level: str = "전체",
    action_status: str = "전체",
    owner_dept: str = "전체",
    owner: str = "전체",
    sla_status: str = "전체",
) -> pd.DataFrame:
    data = issues.copy()
    filters = [
        ("이슈유형", issue_type),
        ("리스크레벨", risk_level),
        ("조치상태", action_status),
        ("담당부서", owner_dept),
        ("담당자", owner),
        ("SLA상태", sla_status),
    ]
    for column, selected in filters:
        if selected != "전체" and column in data.columns:
            data = data[data[column].astype(str) == selected]
    return data.reset_index(drop=True)


def issue_filter_options(issues: pd.DataFrame, column: str) -> list[str]:
    if issues.empty or column not in issues.columns:
        return ["전체"]
    values = sorted(value for value in issues[column].dropna().astype(str).unique() if value and value != "nan")
    return ["전체", *values]


def issue_detail_view(issues: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "리스크점수",
        "이슈ID",
        "발생일",
        "기준주",
        "이슈유형",
        "리스크레벨",
        "SLA상태",
        "Aging일수",
        "담당부서",
        "담당자",
        "조치상태",
        "고객사",
        "제품명",
        "공급사명",
        "영향수량",
        "영향금액",
        "원인요약",
        "권장조치",
        "조치내용",
        "연계구분",
    ]
    return issues[[column for column in columns if column in issues.columns]].copy()


def issue_owner_queue(issues: pd.DataFrame) -> pd.DataFrame:
    if issues.empty:
        return pd.DataFrame()
    open_issues = issues[issues["오픈여부"]].copy()
    if open_issues.empty:
        return pd.DataFrame()
    return (
        open_issues.groupby(["담당부서", "담당자"], as_index=False)
        .agg(
            전체=("이슈ID", "count"),
            Critical=("리스크레벨", lambda values: int(values.astype(str).isin(["Critical", "위험"]).sum())),
            SLA초과=("SLA상태", lambda values: int(values.astype(str).eq("SLA 초과").sum())),
            평균Aging=("Aging일수", "mean"),
            영향금액=("영향금액", "sum"),
        )
        .sort_values(["Critical", "SLA초과", "전체", "영향금액"], ascending=[False, False, False, False])
        .reset_index(drop=True)
    )


def _parse_sla_hours(value) -> float:
    text = str(value).strip().lower()
    if text.endswith("h"):
        text = text[:-1]
    try:
        return float(text)
    except ValueError:
        return 0.0


def _series(df: pd.DataFrame, column: str, default) -> pd.Series:
    if column in df.columns:
        return df[column]
    return pd.Series(default, index=df.index)


def _sla_status(row: pd.Series) -> str:
    if not row.get("오픈여부", False):
        return "정상"
    sla_hours = float(row.get("SLA시간", 0) or 0)
    if sla_hours <= 0:
        return "정상"
    aging_hours = float(row.get("Aging일수", 0) or 0) * 24
    if aging_hours > sla_hours:
        return "SLA 초과"
    if aging_hours >= sla_hours * 0.8:
        return "SLA 임박"
    return "정상"


def _link_type(row: pd.Series) -> str:
    links = []
    if str(row.get("고객클레임연계", "")) == "Y":
        links.append("고객클레임")
    if str(row.get("QMS연계여부", "")) == "Y":
        links.append("QMS")
    if str(row.get("MES연계여부", "")) == "Y":
        links.append("MES")
    return "/".join(links) if links else "-"
