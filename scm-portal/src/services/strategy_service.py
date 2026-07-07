import pandas as pd


def build_strategy_portfolio(v2_data) -> pd.DataFrame:
    issues = getattr(v2_data, "issues", pd.DataFrame())
    actions = getattr(v2_data, "actions", pd.DataFrame())
    inventory = getattr(v2_data, "inventory", pd.DataFrame())
    purchase_po = getattr(v2_data, "purchase_po", pd.DataFrame())

    rows = [
        _initiative(
            "ST-01",
            "예측정확도 개선",
            "수요급변 이슈 축소와 예측-주문 편차 안정화",
            "수요계획",
            "영업",
            issues,
            actions,
            issue_filter=lambda frame: _contains(frame, "이슈유형", "수요"),
            target_metric="수요급변 이슈 30% 감소",
        ),
        _initiative(
            "ST-02",
            "납기 안정화",
            "공급지연 및 미납기 PO의 선제 대응 체계화",
            "공급계획",
            "구매",
            issues,
            actions,
            issue_filter=lambda frame: _contains(frame, "이슈유형", "공급|납기|자재"),
            extra_risk=_count_overdue_po(purchase_po),
            target_metric="미납기 PO 50% 감소",
        ),
        _initiative(
            "ST-03",
            "재고 최적화",
            "과잉·부족·SLOB 재고를 동시에 줄이는 재고 구조 개선",
            "재고/출고",
            "SCM",
            issues,
            actions,
            issue_filter=lambda frame: _contains(frame, "이슈유형", "재고|자재"),
            extra_risk=_inventory_risk_count(inventory),
            target_metric="부족위험/SLOB 품목 25% 감소",
        ),
        _initiative(
            "ST-04",
            "공급사 리스크 저감",
            "Critical 공급사와 구매 리스크 알림 중심의 조달 안정화",
            "구매/조달",
            "구매",
            issues,
            actions,
            issue_filter=lambda frame: _contains(frame, "이슈유형", "공급|자재|단가"),
            extra_risk=_purchase_risk_count(purchase_po),
            target_metric="Critical 구매 리스크 0건",
        ),
        _initiative(
            "ST-05",
            "조치 SLA 개선",
            "오픈 이슈 Aging과 에스컬레이션을 줄이는 실행관리 고도화",
            "예외 관리",
            "SCM",
            issues,
            actions,
            issue_filter=lambda frame: _open_issues(frame),
            extra_risk=_escalation_count(actions),
            target_metric="SLA 미준수 조치 40% 감소",
        ),
        _initiative(
            "ST-06",
            "MES/QMS 연계 준비",
            "생산·품질 연계 대상 이슈를 표준 인터페이스 후보로 정리",
            "MES/QMS",
            "품질",
            issues,
            actions,
            issue_filter=lambda frame: _linked_issues(frame),
            target_metric="연계 후보 이슈 분류율 100%",
        ),
    ]
    portfolio = pd.DataFrame(rows)
    if portfolio.empty:
        return portfolio
    portfolio["효과실현률"] = portfolio["진척률"].clip(upper=100)
    portfolio["상태"] = portfolio.apply(_status, axis=1)
    portfolio["우선순위점수"] = (
        portfolio["Critical이슈"] * 3
        + portfolio["오픈조치"] * 1.5
        + portfolio["추가위험"] * 0.2
        + (100 - portfolio["진척률"]) * 0.1
    ).round(1)
    return portfolio.sort_values(["우선순위점수", "영향금액"], ascending=[False, False]).reset_index(drop=True)


def summarize_strategy_portfolio(portfolio: pd.DataFrame) -> dict:
    if portfolio.empty:
        return {"total": 0, "delayed": 0, "at_risk": 0, "avg_progress": 0.0, "impact_amount": 0.0, "open_actions": 0}
    return {
        "total": int(len(portfolio)),
        "delayed": int(portfolio["상태"].isin(["지연", "위험"]).sum()),
        "at_risk": int((portfolio["Critical이슈"] > 0).sum()),
        "avg_progress": float(portfolio["진척률"].mean()),
        "impact_amount": float(portfolio["영향금액"].sum()),
        "open_actions": int(portfolio["오픈조치"].sum()),
    }


def strategy_milestone_rows(portfolio: pd.DataFrame) -> pd.DataFrame:
    if portfolio.empty:
        return pd.DataFrame()
    rows = []
    for _, row in portfolio.iterrows():
        rows.extend(
            [
                {
                    "과제ID": row["과제ID"],
                    "전략과제": row["전략과제"],
                    "마일스톤": "문제 진단",
                    "완료기준": "원인/영향금액/담당부서 확정",
                    "상태": "완료" if row["진척률"] >= 25 else "진행",
                },
                {
                    "과제ID": row["과제ID"],
                    "전략과제": row["전략과제"],
                    "마일스톤": "개선안 실행",
                    "완료기준": row["목표지표"],
                    "상태": "완료" if row["진척률"] >= 70 else "진행",
                },
            ]
        )
    return pd.DataFrame(rows)


def _initiative(
    task_id: str,
    name: str,
    description: str,
    domain: str,
    owner: str,
    issues: pd.DataFrame,
    actions: pd.DataFrame,
    issue_filter,
    target_metric: str,
    extra_risk: int = 0,
) -> dict:
    scoped_issues = issues[issue_filter(issues)].copy() if not issues.empty else pd.DataFrame()
    linked_actions = _linked_actions(actions, scoped_issues)
    progress = _mean_numeric(linked_actions, "진척률")
    critical = int(scoped_issues.get("리스크레벨", pd.Series(dtype=str)).astype(str).isin(["Critical", "위험"]).sum())
    if linked_actions.empty:
        open_actions = 0
    else:
        open_mask = ~linked_actions.get("조치상태", pd.Series(dtype=str)).astype(str).isin(["Resolved", "Closed", "완료"])
        open_actions = int(open_mask.sum())
    return {
        "과제ID": task_id,
        "전략과제": name,
        "설명": description,
        "영역": domain,
        "담당부서": owner,
        "목표지표": target_metric,
        "관련이슈": int(len(scoped_issues)),
        "Critical이슈": critical,
        "추가위험": int(extra_risk),
        "오픈조치": open_actions,
        "진척률": round(progress, 1),
        "영향금액": _sum_numeric(scoped_issues, "영향금액"),
        "기대효과": _expected_effect(scoped_issues, extra_risk),
    }


def _contains(df: pd.DataFrame, column: str, pattern: str) -> pd.Series:
    if df.empty or column not in df.columns:
        return pd.Series(False, index=df.index)
    return df[column].astype(str).str.contains(pattern, na=False, regex=True)


def _open_issues(df: pd.DataFrame) -> pd.Series:
    if df.empty or "조치상태" not in df.columns:
        return pd.Series(False, index=df.index)
    return ~df["조치상태"].astype(str).isin(["Resolved", "Closed", "완료"])


def _linked_issues(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series(False, index=df.index)
    qms = df.get("QMS연계여부", pd.Series("", index=df.index)).astype(str) == "Y"
    mes = df.get("MES연계여부", pd.Series("", index=df.index)).astype(str) == "Y"
    return qms | mes


def _linked_actions(actions: pd.DataFrame, scoped_issues: pd.DataFrame) -> pd.DataFrame:
    if actions.empty or scoped_issues.empty or "이슈ID" not in actions.columns or "이슈ID" not in scoped_issues.columns:
        return pd.DataFrame()
    return actions[actions["이슈ID"].isin(scoped_issues["이슈ID"])]


def _mean_numeric(df: pd.DataFrame, column: str) -> float:
    if df.empty or column not in df.columns:
        return 0.0
    values = pd.to_numeric(df[column], errors="coerce").dropna()
    return float(values.mean()) if not values.empty else 0.0


def _sum_numeric(df: pd.DataFrame, column: str) -> float:
    if df.empty or column not in df.columns:
        return 0.0
    return float(pd.to_numeric(df[column], errors="coerce").fillna(0).sum())


def _count_overdue_po(purchase_po: pd.DataFrame) -> int:
    if purchase_po.empty:
        return 0
    return int((pd.to_numeric(purchase_po.get("미납기일수", 0), errors="coerce").fillna(0) > 0).sum())


def _purchase_risk_count(purchase_po: pd.DataFrame) -> int:
    if purchase_po.empty:
        return 0
    return int(purchase_po.get("구매리스크레벨", "").astype(str).isin(["Warning", "Critical", "위험"]).sum())


def _inventory_risk_count(inventory: pd.DataFrame) -> int:
    if inventory.empty:
        return 0
    shortage = pd.to_numeric(inventory.get("부족위험수량", 0), errors="coerce").fillna(0) > 0
    excess = pd.to_numeric(inventory.get("과잉재고수량", 0), errors="coerce").fillna(0) > 0
    slob = inventory.get("SLOB구분", pd.Series("", index=inventory.index)).astype(str).isin(["Slow", "Obsolete"])
    return int((shortage | excess | slob).sum())


def _escalation_count(actions: pd.DataFrame) -> int:
    if actions.empty:
        return 0
    return int(actions.get("Escalation여부", pd.Series("", index=actions.index)).astype(str).eq("Y").sum())


def _expected_effect(scoped_issues: pd.DataFrame, extra_risk: int) -> str:
    amount = _sum_numeric(scoped_issues, "영향금액")
    if amount >= 1_000_000 or extra_risk >= 50:
        return "매우 큼"
    if amount >= 300_000 or extra_risk >= 20:
        return "큼"
    if amount > 0 or extra_risk > 0:
        return "보통"
    return "낮음"


def _status(row: pd.Series) -> str:
    if row["Critical이슈"] >= 10 or row["진척률"] < 20:
        return "위험"
    if row["오픈조치"] >= 10 or row["진척률"] < 50:
        return "지연"
    if row["진척률"] >= 90:
        return "완료"
    return "진행"
