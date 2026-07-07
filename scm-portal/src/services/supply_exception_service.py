import pandas as pd


def analyze_supply_exceptions(impact_df: pd.DataFrame, limit: int | None = None) -> list[dict]:
    if impact_df.empty:
        return []

    exceptions = []
    for _, row in impact_df.iterrows():
        item = _analyze_row(row)
        if item:
            exceptions.append(item)

    exceptions = sorted(exceptions, key=lambda item: item["priority_score"], reverse=True)
    if limit is not None:
        return exceptions[:limit]
    return exceptions


def filter_supply_exceptions(exceptions: list[dict], severity: str = "전체") -> list[dict]:
    if severity == "전체":
        return exceptions
    return [item for item in exceptions if item["level"] == severity]


def get_supply_exception_owners(exceptions: list[dict]) -> list[str]:
    return sorted({item.get("owner", "SCM 운영") for item in exceptions})


def filter_supply_exceptions_by_owner(exceptions: list[dict], owner: str = "전체") -> list[dict]:
    if owner == "전체":
        return exceptions
    return [item for item in exceptions if item.get("owner", "SCM 운영") == owner]


def summarize_supply_exception_owner_queue(exceptions: list[dict]) -> dict[str, int]:
    return {
        "total": len(exceptions),
        "open": sum(1 for item in exceptions if item.get("status", "미확인") != "완료"),
        "sla_breached": sum(1 for item in exceptions if item.get("status", "미확인") != "완료" and item.get("sla_status") == "SLA 초과"),
        "sla_near_due": sum(1 for item in exceptions if item.get("status", "미확인") != "완료" and item.get("sla_status") == "SLA 임박"),
    }


def summarize_supply_exceptions(exceptions: list[dict]) -> dict[str, int]:
    return {
        "total": len(exceptions),
        "critical": sum(1 for item in exceptions if item["level"] == "Critical"),
        "warning": sum(1 for item in exceptions if item["level"] == "Warning"),
        "inventory_risk": sum(1 for item in exceptions if item["inventory_risk"]),
        "open": sum(1 for item in exceptions if item.get("status", "미확인") != "완료"),
        "done": sum(1 for item in exceptions if item.get("status") == "완료"),
    }


def _analyze_row(row: pd.Series) -> dict | None:
    required_mps = float(row["required_mps"])
    reflected_mps = float(row["reflected_mps"])
    mps_plan = float(row["mps_plan"])
    mps_actual = float(row["mps_actual"])
    shipments = float(row["shipments"])
    inventory = float(row["inventory"])
    safety_inventory = float(row["safety_inventory"])

    plan_shortage = max(0.0, required_mps - mps_plan)
    reflected_shortage = max(0.0, required_mps - reflected_mps)
    production_gap = max(0.0, reflected_mps - mps_actual)
    shipment_gap = max(0.0, required_mps - shipments)
    inventory_after_gap = inventory - shipment_gap
    inventory_risk = inventory_after_gap < safety_inventory

    if max(plan_shortage, reflected_shortage, production_gap, shipment_gap) <= 0 and not inventory_risk:
        return None

    cause = _cause(plan_shortage, reflected_shortage, production_gap, shipment_gap, inventory_risk)
    impact_qty = max(plan_shortage, reflected_shortage, production_gap, shipment_gap, safety_inventory - inventory_after_gap)
    level = "Critical" if inventory_risk or reflected_shortage > max(required_mps * 0.15, 500) else "Warning"
    priority_score = _priority_score(level, impact_qty, inventory_risk, shipment_gap)

    return {
        "id": _exception_id(row, cause),
        "level": level,
        "date": row["date"].strftime("%Y-%m-%d") if hasattr(row["date"], "strftime") else str(row["date"]),
        "customer": row.get("customer", "-"),
        "customer_name": row.get("customer_name", "-"),
        "product": row.get("product", "-"),
        "product_name": row.get("product_name", "-"),
        "cause": cause,
        "impact_qty": round(float(impact_qty), 0),
        "plan_shortage": round(float(plan_shortage), 0),
        "reflected_shortage": round(float(reflected_shortage), 0),
        "production_gap": round(float(production_gap), 0),
        "shipment_gap": round(float(shipment_gap), 0),
        "inventory_risk": bool(inventory_risk),
        "action": _action(cause),
        "owner": _owner(cause),
        "priority_score": priority_score,
    }


def _exception_id(row: pd.Series, cause: str) -> str:
    date = row["date"].strftime("%Y-%m-%d") if hasattr(row["date"], "strftime") else str(row["date"])
    return "|".join(
        [
            date,
            str(row.get("customer", "-")),
            str(row.get("product", "-")),
            cause,
        ]
    )


def _cause(
    plan_shortage: float,
    reflected_shortage: float,
    production_gap: float,
    shipment_gap: float,
    inventory_risk: bool,
) -> str:
    if inventory_risk:
        return "재고 안전선 미달"
    if reflected_shortage > 0:
        return "MPS 계획 미반영"
    if production_gap > 0:
        return "생산 실적 부족"
    if shipment_gap > 0:
        return "출고 부족"
    if plan_shortage > 0:
        return "수요 증가"
    return "공급 계획 확인"


def _action(cause: str) -> str:
    actions = {
        "재고 안전선 미달": "안전재고 보충 또는 대체 공급 계획 수립",
        "MPS 계획 미반영": "MPS 계획 상향 및 생산 가능량 재검토",
        "생산 실적 부족": "생산 반영률 조정 또는 병목 공정 확인",
        "출고 부족": "출고 우선순위 재배정 및 물류 처리 계획 확인",
        "수요 증가": "수요계획 재협의 후 MPS 반영 여부 결정",
    }
    return actions.get(cause, "공급계획 담당자 확인")


def _owner(cause: str) -> str:
    owners = {
        "재고 안전선 미달": "재고/구매",
        "MPS 계획 미반영": "생산계획",
        "생산 실적 부족": "생산관리",
        "출고 부족": "물류/출고",
        "수요 증가": "수요계획",
    }
    return owners.get(cause, "SCM 운영")


def _priority_score(level: str, impact_qty: float, inventory_risk: bool, shipment_gap: float) -> float:
    level_weight = 100 if level == "Critical" else 60
    inventory_weight = 25 if inventory_risk else 0
    shipment_weight = 15 if shipment_gap > 0 else 0
    impact_weight = min(50, max(0, impact_qty / 100))
    return round(level_weight + inventory_weight + shipment_weight + impact_weight, 1)
