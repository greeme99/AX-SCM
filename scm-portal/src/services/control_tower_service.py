import pandas as pd



CLOSED_ACTION_STATUSES = {"Resolved", "Closed", "완료", "종료"}
CRITICAL_LEVELS = {"Critical", "High", "위험"}
WARNING_LEVELS = {"Warning", "Medium", "주의"}
BLOCKED_ACTION_STATUSES = {"Blocked", "지연", "보류"}


def build_eis_brief(control: dict, kpis: dict, risk_rows: list[dict], action_rows: list[dict]) -> dict:
    critical_count = sum(1 for row in risk_rows if str(row.get("level", "")) in CRITICAL_LEVELS)
    warning_count = sum(1 for row in risk_rows if str(row.get("level", "")) in WARNING_LEVELS)
    open_actions = [row for row in action_rows if str(row.get("status", "")) not in CLOSED_ACTION_STATUSES]
    blocked_actions = [row for row in open_actions if str(row.get("status", "")) in BLOCKED_ACTION_STATUSES]
    purchase_risk = int(control.get("purchase", {}).get("purchase_risk_count", 0))
    shortage_risk = float(control.get("inventory", {}).get("shortage_risk", 0))
    open_issues = int(control.get("issues", {}).get("open_issues", 0))
    decision_count = critical_count + len(blocked_actions) + int(purchase_risk > 0) + int(shortage_risk > 0)
    health_score = _clamp(
        100
        - critical_count * 10
        - warning_count * 4
        - len(open_actions) * 1.5
        - len(blocked_actions) * 6
        - min(purchase_risk, 10) * 2,
        0,
        100,
    )
    top_risk = risk_rows[0] if risk_rows else {}
    return {
        "health_score": round(health_score, 1),
        "health_label": _health_label(health_score),
        "critical_risks": critical_count,
        "warning_risks": warning_count,
        "open_actions": len(open_actions),
        "blocked_actions": len(blocked_actions),
        "decision_count": decision_count,
        "open_issues": open_issues,
        "top_focus": top_risk.get("issue", "특이 리스크 없음"),
        "top_owner": top_risk.get("owner", control.get("issues", {}).get("top_owner", "SCM 운영")),
        "top_target": top_risk.get("target", "전체"),
        "purchase_risk_count": purchase_risk,
        "shortage_risk": shortage_risk,
        "forecast_accuracy": kpis.get("forecast_accuracy", "-"),
        "mps_adherence": kpis.get("mps_adherence", "-"),
    }


def build_eis_decision_rows(risk_rows: list[dict], action_rows: list[dict], limit: int = 8) -> list[dict]:
    decisions = []
    for row in risk_rows:
        decisions.append(
            {
                "urgency": _urgency(row.get("level", ""), row.get("status", "")),
                "area": row.get("type", "SCM"),
                "owner": row.get("owner", "SCM 운영"),
                "target": row.get("target", "-"),
                "signal": row.get("issue", ""),
                "decision": row.get("action", "담당자 후속 조치 확인"),
                "status": row.get("status", "미확인"),
                "priority": float(pd.to_numeric(row.get("priority", 0), errors="coerce") or 0),
            }
        )
    for row in action_rows:
        if str(row.get("status", "")) in CLOSED_ACTION_STATUSES:
            continue
        decisions.append(
            {
                "urgency": _urgency("Warning", row.get("status", "")),
                "area": row.get("source", "조치"),
                "owner": row.get("owner", "SCM 운영"),
                "target": row.get("target", "-"),
                "signal": "오픈 조치 follow-up",
                "decision": row.get("task", "다음 조치 확인"),
                "status": row.get("status", "미확인"),
                "priority": float(pd.to_numeric(row.get("priority", 0), errors="coerce") or 0),
            }
        )
    return sorted(decisions, key=lambda item: (_urgency_rank(item["urgency"]), item["priority"]), reverse=True)[:limit]

def summarize_control_tower(df: pd.DataFrame, alerts: list[dict], v2_data=None) -> dict:
    inventory = summarize_inventory_kpis(df, getattr(v2_data, "inventory", None))
    issue_summary = summarize_issue_board(alerts, inventory)
    purchase_summary = summarize_purchase_proxy(df, inventory, getattr(v2_data, "purchase_po", None))
    if v2_data is not None and not getattr(v2_data, "issues", pd.DataFrame()).empty:
        issue_summary = summarize_v2_issues(v2_data.issues)
    return {
        "inventory": inventory,
        "issues": issue_summary,
        "purchase": purchase_summary,
    }


def summarize_inventory_kpis(df: pd.DataFrame, inventory_ext: pd.DataFrame | None = None) -> dict:
    if inventory_ext is not None and not inventory_ext.empty:
        return summarize_v2_inventory(inventory_ext)

    if df.empty:
        return {
            "total_inventory": 0.0,
            "available_inventory": 0.0,
            "safety_fulfillment_rate": 0.0,
            "dos": 0.0,
            "turnover": 0.0,
            "excess_inventory": 0.0,
            "shortage_risk": 0.0,
            "inbound_outbound_gap": 0.0,
            "risk_item_count": 0,
        }

    inventory = df["inventory"].astype(float)
    safety = df["safety_inventory"].astype(float)
    shipments = df["shipments"].astype(float)
    actual_order = df["actual_order"].astype(float)

    total_inventory = float(inventory.sum())
    available_inventory = float((inventory - safety).clip(lower=0).sum())
    safety_fulfillment_rate = float((inventory >= safety).mean() * 100)
    avg_daily_shipments = float(shipments.sum() / max(1, df["date"].nunique()))
    dos = float(total_inventory / avg_daily_shipments) if avg_daily_shipments > 0 else 0.0
    avg_inventory = float(inventory.mean())
    turnover = float(shipments.sum() / avg_inventory) if avg_inventory > 0 else 0.0
    excess_inventory = float((inventory - actual_order).clip(lower=0).sum())
    shortage_risk = float((safety - inventory).clip(lower=0).sum())
    inbound_outbound_gap = float((df["mps_actual"].astype(float) - shipments).sum())

    return {
        "total_inventory": total_inventory,
        "available_inventory": available_inventory,
        "safety_fulfillment_rate": safety_fulfillment_rate,
        "dos": dos,
        "turnover": turnover,
        "excess_inventory": excess_inventory,
        "shortage_risk": shortage_risk,
        "inbound_outbound_gap": inbound_outbound_gap,
        "risk_item_count": int((inventory < safety).sum()),
    }


def summarize_v2_inventory(inventory_df: pd.DataFrame) -> dict:
    total_inventory = _sum_numeric(inventory_df, "기말재고")
    available_inventory = _sum_numeric(inventory_df, "가용재고")
    shortage_risk = _sum_numeric(inventory_df, "부족위험수량")
    excess_inventory = _sum_numeric(inventory_df, "과잉재고수량")
    inbound_outbound_gap = _sum_numeric(inventory_df, "입출고차이")
    total_value = _sum_numeric(inventory_df, "총재고금액")
    avg_dos = _mean_numeric(inventory_df, "재고일수_DOS")
    safety_rate = _mean_numeric(inventory_df, "안전재고충족률")
    risk_item_count = int((inventory_df.get("리스크레벨", pd.Series(dtype=str)).astype(str).isin(["High", "Critical", "위험"])).sum())
    slob_count = int((inventory_df.get("SLOB구분", pd.Series(dtype=str)).astype(str) != "정상").sum()) if "SLOB구분" in inventory_df else 0
    return {
        "total_inventory": total_inventory,
        "available_inventory": available_inventory,
        "safety_fulfillment_rate": safety_rate,
        "dos": avg_dos,
        "turnover": _safe_div(_sum_numeric(inventory_df, "출고수량"), max(_mean_numeric(inventory_df, "기말재고"), 1)),
        "excess_inventory": excess_inventory,
        "shortage_risk": shortage_risk,
        "inbound_outbound_gap": inbound_outbound_gap,
        "risk_item_count": risk_item_count,
        "total_inventory_value": total_value,
        "slob_count": slob_count,
        "location_count": int(inventory_df["로케이션"].nunique()) if "로케이션" in inventory_df else 0,
    }


def summarize_issue_board(alerts: list[dict], inventory: dict) -> dict:
    open_alerts = [item for item in alerts if item.get("status") != "완료"]
    critical = [item for item in open_alerts if item.get("level") == "Critical"]
    warning = [item for item in open_alerts if item.get("level") == "Warning"]
    inventory_risk = 1 if inventory.get("shortage_risk", 0) > 0 or inventory.get("excess_inventory", 0) > 0 else 0
    return {
        "open_issues": len(open_alerts) + inventory_risk,
        "critical": len(critical),
        "warning": len(warning),
        "inventory_risk": inventory_risk,
        "top_owner": _top_owner(open_alerts),
    }


def summarize_v2_issues(issues_df: pd.DataFrame) -> dict:
    open_issues = issues_df[~issues_df.get("조치상태", "").astype(str).isin(["완료", "종료"])]
    return {
        "open_issues": int(len(open_issues)),
        "critical": int((open_issues.get("리스크레벨", "").astype(str).isin(["Critical", "High", "위험"])).sum()),
        "warning": int((open_issues.get("리스크레벨", "").astype(str).isin(["Warning", "Medium", "주의"])).sum()),
        "inventory_risk": int((open_issues.get("이슈유형", "").astype(str).str.contains("재고", na=False)).sum()),
        "top_owner": _top_value(open_issues, "담당부서", "SCM 운영"),
    }


def summarize_purchase_proxy(df: pd.DataFrame, inventory: dict, purchase_po: pd.DataFrame | None = None) -> dict:
    if purchase_po is not None and not purchase_po.empty:
        return summarize_v2_purchase(purchase_po)

    if df.empty:
        return {
            "purchase_risk_count": 0,
            "material_shortage_qty": 0.0,
            "late_supply_qty": 0.0,
            "urgent_purchase_qty": 0.0,
        }

    required_supply = df["sales_forecast"].astype(float).clip(lower=0)
    available_supply = (df["inventory"].astype(float) + df["mps_actual"].astype(float) - df["shipments"].astype(float)).clip(lower=0)
    material_shortage = (required_supply - available_supply).clip(lower=0)
    late_supply = (df["mps_plan"].astype(float) - df["mps_actual"].astype(float)).clip(lower=0)
    urgent_purchase = (df["safety_inventory"].astype(float) - df["inventory"].astype(float)).clip(lower=0)

    return {
        "purchase_risk_count": int((material_shortage > 0).sum() + (late_supply > 0).sum()),
        "material_shortage_qty": float(material_shortage.sum()),
        "late_supply_qty": float(late_supply.sum()),
        "urgent_purchase_qty": float(urgent_purchase.sum()),
    }


def summarize_v2_purchase(purchase_po: pd.DataFrame) -> dict:
    unconfirmed = int(_truthy_count(purchase_po, "미확정여부"))
    overdue = int((pd.to_numeric(purchase_po.get("미납기일수", 0), errors="coerce").fillna(0) > 0).sum())
    risk_count = int((purchase_po.get("구매리스크레벨", "").astype(str).isin(["High", "Critical", "위험"])).sum())
    return {
        "purchase_risk_count": risk_count + unconfirmed + overdue,
        "material_shortage_qty": float((pd.to_numeric(purchase_po.get("구매계획수량", 0), errors="coerce").fillna(0) - pd.to_numeric(purchase_po.get("입고실적수량", 0), errors="coerce").fillna(0)).clip(lower=0).sum()),
        "late_supply_qty": float(pd.to_numeric(purchase_po.get("미납기일수", 0), errors="coerce").fillna(0).sum()),
        "urgent_purchase_qty": float((pd.to_numeric(purchase_po.get("구매계획수량", 0), errors="coerce").fillna(0) - pd.to_numeric(purchase_po.get("발주수량", 0), errors="coerce").fillna(0)).clip(lower=0).sum()),
        "unconfirmed_po": unconfirmed,
        "overdue_po": overdue,
        "po_amount": _sum_numeric(purchase_po, "발주금액"),
    }


def build_control_risk_rows(df: pd.DataFrame, alerts: list[dict], limit: int = 12, v2_data=None) -> list[dict]:
    if v2_data is not None and not getattr(v2_data, "issues", pd.DataFrame()).empty:
        return build_v2_risk_rows(v2_data.issues, getattr(v2_data, "purchase_alerts", pd.DataFrame()), limit)

    rows = []
    for alert in alerts:
        rows.append(
            {
                "type": alert.get("category", "운영"),
                "level": alert.get("level", "Info"),
                "owner": alert.get("owner", "SCM 운영"),
                "target": alert.get("product", "전체"),
                "issue": alert.get("message", ""),
                "action": alert.get("action", ""),
                "priority": alert.get("priority_score", 0),
                "status": alert.get("status", "미확인"),
            }
        )

    if not df.empty:
        risk_df = df.copy()
        risk_df["inventory_gap"] = risk_df["safety_inventory"].astype(float) - risk_df["inventory"].astype(float)
        risk_df = risk_df[risk_df["inventory_gap"] > 0].sort_values("inventory_gap", ascending=False)
        for _, row in risk_df.head(limit).iterrows():
            rows.append(
                {
                    "type": "재고",
                    "level": "Critical",
                    "owner": "SCM 운영",
                    "target": row.get("product_name", row.get("product", "-")),
                    "issue": "안전재고 미달",
                    "action": "구매/생산 보충 계획 확인",
                    "priority": round(110 + float(row["inventory_gap"]) / 100, 1),
                    "status": "미확인",
                }
            )

    return sorted(rows, key=lambda item: item["priority"], reverse=True)[:limit]


def build_v2_risk_rows(issues_df: pd.DataFrame, purchase_alerts: pd.DataFrame | None = None, limit: int = 12) -> list[dict]:
    rows = []
    for _, row in issues_df.iterrows():
        rows.append(
            {
                "type": row.get("이슈유형", "SCM"),
                "level": row.get("리스크레벨", "Info"),
                "owner": row.get("담당부서", row.get("담당자", "SCM 운영")),
                "target": row.get("제품명", row.get("제품코드", "-")),
                "issue": row.get("원인요약", row.get("이슈ID", "")),
                "action": row.get("권장조치", ""),
                "priority": float(pd.to_numeric(row.get("우선순위", 0), errors="coerce") or 0),
                "status": row.get("조치상태", "미확인"),
            }
        )
    if purchase_alerts is not None and not purchase_alerts.empty:
        for _, row in purchase_alerts.iterrows():
            rows.append(
                {
                    "type": row.get("리스크유형", "구매"),
                    "level": row.get("리스크레벨", "Warning"),
                    "owner": row.get("담당자", "구매"),
                    "target": row.get("자재명", row.get("자재코드", "-")),
                    "issue": row.get("알림메시지", row.get("감지조건", "")),
                    "action": row.get("권장조치", ""),
                    "priority": _risk_priority(row.get("리스크레벨", "Warning"), row.get("영향수량", 0)),
                    "status": row.get("조치상태", "미확인"),
                }
            )
    return sorted(rows, key=lambda item: item["priority"], reverse=True)[:limit]



def build_supply_exception_risk_rows(exceptions: list[dict], limit: int = 12) -> list[dict]:
    rows = []
    for item in exceptions:
        sla_status = item.get("sla_status", "-")
        level = item.get("level", "Info")
        if sla_status == "SLA 초과":
            level = "Critical"
        elif sla_status == "SLA 임박" and str(level) not in CRITICAL_LEVELS:
            level = "Warning"
        rows.append(
            {
                "type": "공급계획",
                "level": level,
                "owner": item.get("owner", "생산계획"),
                "target": item.get("product_name", item.get("product", "-")),
                "issue": f"{item.get('cause', '공급계획 예외')} / {sla_status}",
                "action": item.get("action", "MPS/출고 영향 확인"),
                "priority": float(pd.to_numeric(item.get("priority_score", 0), errors="coerce") or 0),
                "status": item.get("status", "미확인"),
                "sla_status": sla_status,
                "age_hours": item.get("age_hours", 0),
                "sla_hours": item.get("sla_hours", 0),
            }
        )
    return sorted(rows, key=lambda row: row["priority"], reverse=True)[:limit]


def merge_control_risk_rows(*groups: list[dict], limit: int = 12) -> list[dict]:
    rows = []
    for group in groups:
        rows.extend(group)
    return sorted(rows, key=lambda row: float(pd.to_numeric(row.get("priority", 0), errors="coerce") or 0), reverse=True)[:limit]

def build_control_action_rows(risk_rows: list[dict], v2_data=None) -> list[dict]:
    if v2_data is not None and not getattr(v2_data, "actions", pd.DataFrame()).empty:
        return build_v2_action_rows(v2_data.actions)
    return [
        {
            "owner": row["owner"],
            "task": row["action"],
            "source": row["type"],
            "target": row["target"],
            "status": row["status"],
            "priority": row["priority"],
        }
        for row in risk_rows
    ]


def build_v2_action_rows(actions_df: pd.DataFrame) -> list[dict]:
    rows = []
    for _, row in actions_df.iterrows():
        rows.append(
            {
                "owner": row.get("담당자", row.get("담당부서", "SCM 운영")),
                "task": row.get("다음조치", row.get("조치유형", "")),
                "source": row.get("조치유형", "조치"),
                "target": row.get("이슈ID", row.get("조치ID", "-")),
                "status": row.get("조치상태", "미확인"),
                "priority": float(pd.to_numeric(row.get("진척률", 0), errors="coerce") or 0),
            }
        )
    return rows


def _top_owner(alerts: list[dict]) -> str:
    if not alerts:
        return "SCM 운영"
    counts = {}
    for alert in alerts:
        owner = alert.get("owner", "SCM 운영")
        counts[owner] = counts.get(owner, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]


def _sum_numeric(df: pd.DataFrame, column: str) -> float:
    if column not in df:
        return 0.0
    return float(pd.to_numeric(df[column], errors="coerce").fillna(0).sum())


def _mean_numeric(df: pd.DataFrame, column: str) -> float:
    if column not in df:
        return 0.0
    return float(pd.to_numeric(df[column], errors="coerce").fillna(0).mean())


def _truthy_count(df: pd.DataFrame, column: str) -> int:
    if column not in df:
        return 0
    return int(df[column].astype(str).isin(["Y", "Yes", "True", "1", "미확정", "예"]).sum())


def _safe_div(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def _top_value(df: pd.DataFrame, column: str, default: str) -> str:
    if df.empty or column not in df:
        return default
    values = df[column].dropna().astype(str)
    if values.empty:
        return default
    return values.value_counts().index[0]


def _risk_priority(level: str, impact_qty) -> float:
    base = {"Critical": 100, "High": 90, "Warning": 70, "Medium": 60, "Low": 30}.get(str(level), 50)
    impact = float(pd.to_numeric(impact_qty, errors="coerce") or 0)
    return round(base + min(max(impact, 0) / 100, 20), 1)


def _health_label(score: float) -> str:
    if score >= 85:
        return "정상"
    if score >= 70:
        return "주의"
    return "집중관리"


def _urgency(level: str, status: str) -> str:
    if str(status) in BLOCKED_ACTION_STATUSES:
        return "즉시 판단"
    if str(level) in CRITICAL_LEVELS:
        return "즉시 판단"
    if str(level) in WARNING_LEVELS:
        return "오늘 확인"
    return "모니터링"


def _urgency_rank(urgency: str) -> int:
    return {"즉시 판단": 3, "오늘 확인": 2, "모니터링": 1}.get(str(urgency), 0)


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, float(value)))
