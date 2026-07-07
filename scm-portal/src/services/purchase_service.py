import pandas as pd


def summarize_purchase_control(purchase_po: pd.DataFrame, supplier_kpi: pd.DataFrame, purchase_alerts: pd.DataFrame) -> dict:
    if purchase_po.empty:
        return {
            "total_po": 0,
            "confirmed_po": 0,
            "unconfirmed_po": 0,
            "overdue_po": 0,
            "plan_qty": 0.0,
            "order_qty": 0.0,
            "receipt_qty": 0.0,
            "plan_amount": 0.0,
            "order_amount": 0.0,
            "plan_vs_order_rate": 0.0,
            "receipt_rate": 0.0,
            "on_time_rate": 0.0,
            "ppv_amount": 0.0,
            "risk_count": 0,
            "critical_risk": 0,
            "open_alerts": 0,
            "top_supplier": "-",
            "top_owner": "-",
        }

    po = purchase_po.copy()
    plan_qty = _sum(po, "구매계획수량")
    order_qty = _sum(po, "발주수량")
    receipt_qty = _sum(po, "입고실적수량")
    plan_amount = _sum(po, "구매계획금액")
    order_amount = _sum(po, "발주금액")
    confirmed_po = int(po.get("PO상태", pd.Series(dtype=str)).astype(str).isin(["Confirmed", "Received", "Partial Received"]).sum())
    unconfirmed_po = int((po.get("미확정여부", pd.Series(dtype=str)).astype(str) == "Y").sum())
    overdue_po = int((pd.to_numeric(po.get("미납기일수", 0), errors="coerce").fillna(0) > 0).sum())
    risk_levels = po.get("구매리스크레벨", pd.Series(dtype=str)).astype(str)
    risk_count = int(risk_levels.isin(["Warning", "Critical", "위험"]).sum())
    critical_risk = int(risk_levels.isin(["Critical", "위험"]).sum())
    on_time = po.get("납기준수여부", pd.Series(dtype=str)).astype(str)
    on_time_count = int((on_time == "Y").sum())
    late_count = int((on_time == "N").sum())

    return {
        "total_po": int(len(po)),
        "confirmed_po": confirmed_po,
        "unconfirmed_po": unconfirmed_po,
        "overdue_po": overdue_po,
        "plan_qty": plan_qty,
        "order_qty": order_qty,
        "receipt_qty": receipt_qty,
        "plan_amount": plan_amount,
        "order_amount": order_amount,
        "plan_vs_order_rate": _rate(order_qty, plan_qty),
        "receipt_rate": _rate(receipt_qty, order_qty),
        "on_time_rate": _rate(on_time_count, on_time_count + late_count),
        "ppv_amount": order_amount - plan_amount,
        "risk_count": risk_count,
        "critical_risk": critical_risk,
        "open_alerts": _open_alert_count(purchase_alerts),
        "top_supplier": _top_supplier(supplier_kpi, po),
        "top_owner": _top_value(po, "담당자"),
    }


def build_purchase_risk_rows(purchase_alerts: pd.DataFrame, purchase_po: pd.DataFrame, limit: int = 15) -> list[dict]:
    if not purchase_alerts.empty:
        alerts = purchase_alerts.copy()
        alerts["_priority"] = alerts.get("리스크레벨", "").astype(str).map({"Critical": 3, "Warning": 2, "Normal": 1}).fillna(0)
        alerts = alerts.sort_values(["_priority", "기준일"], ascending=[False, False]).head(limit)
        return [
            {
                "level": row.get("리스크레벨", "-"),
                "week": row.get("주차", "-"),
                "supplier": row.get("공급사명", "-"),
                "material": row.get("자재명", "-"),
                "condition": row.get("감지조건", "-"),
                "impact_qty": row.get("영향수량", 0),
                "impact_amount": row.get("영향금액", 0),
                "owner": row.get("담당자", "-"),
                "status": row.get("조치상태", "-"),
                "action": row.get("권장조치", "-"),
            }
            for _, row in alerts.iterrows()
        ]

    if purchase_po.empty:
        return []
    risk_po = purchase_po[purchase_po.get("구매리스크레벨", "").astype(str).isin(["Warning", "Critical", "위험"])].head(limit)
    return [
        {
            "level": row.get("구매리스크레벨", "-"),
            "week": row.get("주차", "-"),
            "supplier": row.get("공급사명", "-"),
            "material": row.get("자재명", "-"),
            "condition": row.get("리스크사유", "-"),
            "impact_qty": max(float(row.get("구매계획수량", 0) or 0) - float(row.get("입고실적수량", 0) or 0), 0),
            "impact_amount": row.get("발주금액", 0),
            "owner": row.get("담당자", "-"),
            "status": row.get("PO상태", "-"),
            "action": "공급사 납기 확약 및 대체 조달 검토",
        }
        for _, row in risk_po.iterrows()
    ]


def purchase_po_detail(purchase_po: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "주차",
        "PO번호",
        "공급사명",
        "자재명",
        "구매계획수량",
        "발주수량",
        "입고실적수량",
        "PO상태",
        "요청납기일",
        "확정납기일",
        "미납기일수",
        "미확정여부",
        "구매리스크레벨",
        "리스크사유",
        "담당자",
    ]
    return purchase_po[[column for column in columns if column in purchase_po.columns]].copy()


def supplier_scoreboard(supplier_kpi: pd.DataFrame) -> pd.DataFrame:
    if supplier_kpi.empty:
        return pd.DataFrame()
    columns = [
        "공급사명",
        "공급국가",
        "담당자",
        "총PO건수",
        "미확정PO건수",
        "미납기PO건수",
        "납기준수율",
        "구매계획금액",
        "발주금액",
        "리스크레벨",
        "주요리스크",
        "권장조치",
    ]
    return supplier_kpi[[column for column in columns if column in supplier_kpi.columns]].copy()


def _sum(df: pd.DataFrame, column: str) -> float:
    return float(pd.to_numeric(df.get(column, 0), errors="coerce").fillna(0).sum())


def _rate(numerator: float, denominator: float) -> float:
    return float(numerator / denominator * 100) if denominator else 0.0


def _open_alert_count(purchase_alerts: pd.DataFrame) -> int:
    if purchase_alerts.empty:
        return 0
    return int(purchase_alerts.get("조치상태", "").astype(str).isin(["Open", "In Progress"]).sum())


def _top_supplier(supplier_kpi: pd.DataFrame, purchase_po: pd.DataFrame) -> str:
    if not supplier_kpi.empty and "발주금액" in supplier_kpi.columns:
        ranked = supplier_kpi.sort_values("발주금액", ascending=False)
        return str(ranked.iloc[0].get("공급사명", "-")) if not ranked.empty else "-"
    return _top_value(purchase_po, "공급사명")


def _top_value(df: pd.DataFrame, column: str) -> str:
    if df.empty or column not in df.columns:
        return "-"
    counts = df[column].dropna().astype(str).value_counts()
    return str(counts.index[0]) if not counts.empty else "-"
