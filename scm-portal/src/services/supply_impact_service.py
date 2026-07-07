from dataclasses import dataclass

import pandas as pd

from src.services.kpi_service import calculate_mps_adherence

MPS_ADJUSTMENT_DECISIONS = ["승인", "보류", "반려"]


@dataclass(frozen=True)
class SupplyImpactResult:
    demand_change_pct: float
    demand_adjust_rate_pct: float
    plan_reflect_rate_pct: float
    required_mps_total: float
    reflected_mps_total: float
    mps_plan_shortage: float
    reflected_shortage: float
    baseline_mps_adherence: float
    projected_mps_adherence: float
    adherence_delta: float
    shipment_shortage: float
    inventory_risk_count: int
    impact_df: pd.DataFrame


def build_supply_impact(
    df: pd.DataFrame,
    demand_change_pct: float,
    demand_adjust_rate_pct: float,
    plan_reflect_rate_pct: float,
) -> SupplyImpactResult:
    impact_df = _build_impact_frame(df, demand_change_pct, demand_adjust_rate_pct, plan_reflect_rate_pct)
    baseline_adherence = calculate_mps_adherence(df)
    projected_adherence = calculate_mps_adherence(_projected_mps_df(df, impact_df))

    if df.empty:
        return SupplyImpactResult(
            demand_change_pct=demand_change_pct,
            demand_adjust_rate_pct=demand_adjust_rate_pct,
            plan_reflect_rate_pct=plan_reflect_rate_pct,
            required_mps_total=0.0,
            reflected_mps_total=0.0,
            mps_plan_shortage=0.0,
            reflected_shortage=0.0,
            baseline_mps_adherence=baseline_adherence,
            projected_mps_adherence=projected_adherence,
            adherence_delta=0.0,
            shipment_shortage=0.0,
            inventory_risk_count=0,
            impact_df=impact_df,
        )

    mps_plan_shortage = (impact_df["required_mps"] - impact_df["mps_plan"]).clip(lower=0)
    reflected_shortage = (impact_df["required_mps"] - impact_df["reflected_mps"]).clip(lower=0)
    shipment_shortage = (impact_df["required_mps"] - impact_df["shipments"]).clip(lower=0)
    inventory_after_shortage = impact_df["inventory"] - shipment_shortage

    return SupplyImpactResult(
        demand_change_pct=demand_change_pct,
        demand_adjust_rate_pct=demand_adjust_rate_pct,
        plan_reflect_rate_pct=plan_reflect_rate_pct,
        required_mps_total=float(impact_df["required_mps"].sum()),
        reflected_mps_total=float(impact_df["reflected_mps"].sum()),
        mps_plan_shortage=float(mps_plan_shortage.sum()),
        reflected_shortage=float(reflected_shortage.sum()),
        baseline_mps_adherence=baseline_adherence,
        projected_mps_adherence=projected_adherence,
        adherence_delta=projected_adherence - baseline_adherence,
        shipment_shortage=float(shipment_shortage.sum()),
        inventory_risk_count=int((inventory_after_shortage < impact_df["safety_inventory"]).sum()),
        impact_df=impact_df,
    )


def build_mps_adjustment_recommendations(impact_df: pd.DataFrame, limit: int | None = None) -> list[dict]:
    if impact_df.empty:
        return []

    recommendations = []
    for _, row in impact_df.iterrows():
        current_mps = float(row["mps_plan"])
        required_mps = float(row["required_mps"])
        reflected_mps = float(row["reflected_mps"])
        recommended_adjustment = required_mps - current_mps
        reflected_shortage = max(0.0, required_mps - reflected_mps)
        shipment_shortage = max(0.0, required_mps - float(row["shipments"]))

        if recommended_adjustment <= 0 and reflected_shortage <= 0 and shipment_shortage <= 0:
            continue

        priority_score = _adjustment_priority(recommended_adjustment, reflected_shortage, shipment_shortage)
        recommendations.append(
            {
                "date": row["date"].strftime("%Y-%m-%d") if hasattr(row["date"], "strftime") else str(row["date"]),
                "customer": row.get("customer", "-"),
                "customer_name": row.get("customer_name", "-"),
                "product": row.get("product", "-"),
                "product_name": row.get("product_name", "-"),
                "current_mps": round(current_mps, 0),
                "required_mps": round(required_mps, 0),
                "reflected_mps": round(reflected_mps, 0),
                "recommended_adjustment": round(recommended_adjustment, 0),
                "reflected_shortage": round(reflected_shortage, 0),
                "shipment_shortage": round(shipment_shortage, 0),
                "priority_score": priority_score,
                "status": _adjustment_status(reflected_shortage, shipment_shortage),
            }
        )

    recommendations = sorted(recommendations, key=lambda item: item["priority_score"], reverse=True)
    if limit is not None:
        return recommendations[:limit]
    return recommendations


def build_mps_adjustment_decision_rows(recommendations: list[dict]) -> list[dict]:
    rows = []
    for index, item in enumerate(recommendations, start=1):
        recommended_adjustment = float(item.get("recommended_adjustment", 0))
        default_decision = "승인" if item.get("status") == "반영 가능" and recommended_adjustment > 0 else "보류"
        rows.append(
            {
                "id": _adjustment_id(item, index),
                "selected": default_decision == "승인",
                "decision": default_decision,
                "date": item.get("date", "-"),
                "customer": item.get("customer", "-"),
                "customer_name": item.get("customer_name", "-"),
                "product": item.get("product", "-"),
                "product_name": item.get("product_name", "-"),
                "status": item.get("status", "-"),
                "priority_score": float(item.get("priority_score", 0)),
                "current_mps": float(item.get("current_mps", 0)),
                "required_mps": float(item.get("required_mps", 0)),
                "reflected_mps": float(item.get("reflected_mps", 0)),
                "recommended_adjustment": recommended_adjustment,
                "approved_adjustment": recommended_adjustment if default_decision == "승인" else 0.0,
                "projected_mps": float(item.get("current_mps", 0))
                + (recommended_adjustment if default_decision == "승인" else 0.0),
                "reflected_shortage": float(item.get("reflected_shortage", 0)),
                "shipment_shortage": float(item.get("shipment_shortage", 0)),
                "memo": "",
            }
        )
    return rows


def normalize_mps_adjustment_decisions(rows: list[dict]) -> list[dict]:
    normalized = []
    for row in rows:
        selected = bool(row.get("selected"))
        decision = row.get("decision") if row.get("decision") in MPS_ADJUSTMENT_DECISIONS else "보류"
        current_mps = _safe_float(row.get("current_mps"))
        recommended_adjustment = _safe_float(row.get("recommended_adjustment"))
        approved_adjustment = recommended_adjustment if selected and decision == "승인" else 0.0
        next_row = dict(row)
        next_row["selected"] = selected
        next_row["decision"] = decision
        next_row["current_mps"] = current_mps
        next_row["required_mps"] = _safe_float(row.get("required_mps"))
        next_row["reflected_mps"] = _safe_float(row.get("reflected_mps"))
        next_row["recommended_adjustment"] = recommended_adjustment
        next_row["approved_adjustment"] = approved_adjustment
        next_row["projected_mps"] = current_mps + approved_adjustment
        next_row["reflected_shortage"] = _safe_float(row.get("reflected_shortage"))
        next_row["shipment_shortage"] = _safe_float(row.get("shipment_shortage"))
        normalized.append(next_row)
    return normalized


def summarize_mps_adjustment_decisions(rows: list[dict]) -> dict:
    normalized = normalize_mps_adjustment_decisions(rows)
    approved = [row for row in normalized if row["selected"] and row["decision"] == "승인"]
    selected = [row for row in normalized if row["selected"]]
    return {
        "selected_count": len(selected),
        "approved_count": len(approved),
        "hold_count": sum(1 for row in selected if row["decision"] == "보류"),
        "rejected_count": sum(1 for row in selected if row["decision"] == "반려"),
        "approved_adjustment": sum(row["approved_adjustment"] for row in approved),
        "projected_mps_total": sum(row["projected_mps"] for row in normalized),
        "remaining_reflected_shortage": sum(row["reflected_shortage"] for row in normalized if row["decision"] != "승인"),
        "shipment_shortage": sum(row["shipment_shortage"] for row in normalized),
    }


def build_mps_adjustment_decision_export(rows: list[dict]) -> bytes:
    normalized = normalize_mps_adjustment_decisions(rows)
    export_rows = [
        {
            "조정안ID": row.get("id", ""),
            "선택": "Y" if row.get("selected") else "N",
            "의사결정": row.get("decision", ""),
            "기준주": row.get("date", ""),
            "고객사": row.get("customer_name", ""),
            "제품": row.get("product_name", ""),
            "추천상태": row.get("status", ""),
            "우선순위": row.get("priority_score", 0),
            "현재MPS": row.get("current_mps", 0),
            "조정필요MPS": row.get("required_mps", 0),
            "생산반영MPS": row.get("reflected_mps", 0),
            "권장조정": row.get("recommended_adjustment", 0),
            "승인조정": row.get("approved_adjustment", 0),
            "확정후MPS": row.get("projected_mps", 0),
            "반영후부족": row.get("reflected_shortage", 0),
            "출고부족": row.get("shipment_shortage", 0),
            "메모": row.get("memo", ""),
        }
        for row in normalized
    ]
    return pd.DataFrame(export_rows).to_csv(index=False).encode("utf-8-sig")


def _build_impact_frame(
    df: pd.DataFrame,
    demand_change_pct: float,
    demand_adjust_rate_pct: float,
    plan_reflect_rate_pct: float,
) -> pd.DataFrame:
    impact_df = df.copy()
    if impact_df.empty:
        return impact_df

    demand_factor = max(0.0, 1 + demand_change_pct / 100)
    adjust_rate = min(100.0, max(0.0, demand_adjust_rate_pct)) / 100
    reflect_rate = min(100.0, max(0.0, plan_reflect_rate_pct)) / 100

    baseline_demand = impact_df["sales_forecast"].astype(float)
    scenario_demand = (baseline_demand * demand_factor).round()
    required_mps = (baseline_demand + (scenario_demand - baseline_demand) * adjust_rate).round()
    baseline_mps = impact_df["mps_plan"].astype(float)
    reflected_mps = (baseline_mps + (required_mps - baseline_mps) * reflect_rate).round()

    impact_df["required_mps"] = required_mps
    impact_df["reflected_mps"] = reflected_mps
    return impact_df


def _projected_mps_df(df: pd.DataFrame, impact_df: pd.DataFrame) -> pd.DataFrame:
    projected = df.copy()
    if projected.empty:
        return projected
    projected["mps_plan"] = impact_df["reflected_mps"]
    return projected


def _adjustment_priority(recommended_adjustment: float, reflected_shortage: float, shipment_shortage: float) -> float:
    return round(max(0, recommended_adjustment) / 100 + reflected_shortage / 80 + shipment_shortage / 120, 1)


def _adjustment_status(reflected_shortage: float, shipment_shortage: float) -> str:
    if reflected_shortage > 0:
        return "추가 검토"
    if shipment_shortage > 0:
        return "출고 확인"
    return "반영 가능"


def _adjustment_id(item: dict, index: int) -> str:
    return f"MPS-{index:03d}-{item.get('date', '-')}-{item.get('customer', '-')}-{item.get('product', '-')}"


def _safe_float(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
