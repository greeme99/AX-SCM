from src.services.kpi_service import calculate_bullwhip, calculate_forecast_accuracy, calculate_mps_variance, calculate_on_time_rate
from src.services.settings_service import get_settings


def get_alerts(df) -> list[dict]:
    settings = get_settings()
    forecast_accuracy = calculate_forecast_accuracy(df)
    mps_variance = calculate_mps_variance(df)
    on_time_rate = calculate_on_time_rate(df)
    bullwhip = calculate_bullwhip(df)

    alerts = []
    if bullwhip > settings["bullwhip_danger"]:
        alerts.append(
            _build_alert(
                level="Critical",
                category="수요",
                product="전체",
                message=f"Bullwhip 계수 {bullwhip:.2f}",
                action="수요 변동 원인과 MPS 재계획 필요 여부 확인",
                impact_value=bullwhip,
                owner="수요계획",
                recommended_page="수요예측 분석",
            )
        )
    if forecast_accuracy < settings["forecast_accuracy_danger"]:
        alerts.append(
            _build_alert(
                level="Warning",
                category="수요",
                product="전체",
                message=f"예측 정확도 {forecast_accuracy:.1f}%",
                action="고객예측/영업예측 편차 검토",
                impact_value=settings["forecast_accuracy_danger"] - forecast_accuracy,
                owner="영업/수요계획",
                recommended_page="예측오차/편향",
            )
        )
    if mps_variance > settings["mps_variance_danger"]:
        alerts.append(
            _build_alert(
                level="Warning",
                category="공급",
                product="전체",
                message=f"MPS 변동율 {mps_variance:.1f}%",
                action="최근 계획 변경 사유 확인",
                impact_value=mps_variance - settings["mps_variance_danger"],
                owner="생산계획",
                recommended_page="MPS 변동 이력",
            )
        )
    if on_time_rate < settings["on_time_target"]:
        alerts.append(
            _build_alert(
                level="Warning",
                category="납기",
                product="전체",
                message=f"출고 달성율 {on_time_rate:.1f}%",
                action="주문 대비 출고 부족과 생산/물류 병목 확인",
                impact_value=settings["on_time_target"] - on_time_rate,
                owner="SCM 운영",
                recommended_page="납기 준수율",
            )
        )

    if not alerts:
        alerts.append(
            _build_alert(
                level="Info",
                category="운영",
                product="전체",
                message="핵심 KPI가 임계값 안에 있습니다.",
                action="정상 모니터링 유지",
                impact_value=0,
                owner="SCM 운영",
                recommended_page="운영 개요",
                status="완료",
            )
        )
    return sorted(alerts, key=lambda alert: alert["priority_score"], reverse=True)


def filter_alerts(alerts: list[dict], severity: str = "전체", category: str = "전체", status: str = "전체") -> list[dict]:
    filtered = alerts
    if severity != "전체":
        filtered = [alert for alert in filtered if alert["level"] == severity]
    if category != "전체":
        filtered = [alert for alert in filtered if alert["category"] == category]
    if status != "전체":
        filtered = [alert for alert in filtered if alert["status"] == status]
    return filtered


def summarize_alerts(alerts: list[dict]) -> dict[str, int]:
    return {
        "total": len(alerts),
        "critical": sum(1 for alert in alerts if alert["level"] == "Critical"),
        "warning": sum(1 for alert in alerts if alert["level"] == "Warning"),
        "open": sum(1 for alert in alerts if alert["status"] != "완료"),
    }


def _build_alert(
    level: str,
    category: str,
    product: str,
    message: str,
    action: str,
    impact_value: float,
    owner: str,
    recommended_page: str,
    status: str = "미확인",
) -> dict:
    level_weight = {"Critical": 100, "Warning": 60, "Info": 10}.get(level, 0)
    category_weight = {"수요": 15, "공급": 12, "재고": 10, "납기": 14, "운영": 1}.get(category, 0)
    priority_score = round(level_weight + category_weight + max(0, min(float(impact_value), 50)), 1)
    return {
        "level": level,
        "category": category,
        "product": product,
        "message": message,
        "action": action,
        "impact_value": round(float(impact_value), 2),
        "priority_score": priority_score,
        "status": status,
        "owner": owner,
        "recommended_page": recommended_page,
    }
