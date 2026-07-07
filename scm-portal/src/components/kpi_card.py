import streamlit as st

from src.services.settings_service import get_settings


def render_kpi_cards(kpis: dict[str, str]) -> None:
    cards = [
        {
            "label": "예측 정확도",
            "value": _strip_unit(kpis["forecast_accuracy"]),
            "unit": "%",
            "delta": kpis["forecast_delta"],
            "status": _status_for_forecast(kpis["forecast_accuracy_value"]),
            "tone": _tone_for_forecast(kpis["forecast_accuracy_value"]),
            "icon": "FA",
        },
        {
            "label": "주문 편차율",
            "value": _strip_unit(kpis["order_gap_rate"]),
            "unit": "%",
            "delta": kpis["order_gap_delta"],
            "status": _status_for_gap(kpis["order_gap_rate_value"]),
            "tone": _tone_for_gap(kpis["order_gap_rate_value"]),
            "icon": "OG",
        },
        {
            "label": "MPS 준수율",
            "value": _strip_unit(kpis["mps_adherence"]),
            "unit": "%",
            "delta": kpis["mps_adherence_delta"],
            "status": _status_for_adherence(kpis["mps_adherence_value"]),
            "tone": _tone_for_adherence(kpis["mps_adherence_value"]),
            "icon": "MP",
        },
        {
            "label": "출고 달성율",
            "value": _strip_unit(kpis["on_time_rate"]),
            "unit": "%",
            "delta": kpis["on_time_delta"],
            "status": _status_for_on_time(kpis["on_time_rate_value"]),
            "tone": _tone_for_on_time(kpis["on_time_rate_value"]),
            "icon": "OT",
        },
        {
            "label": "재고 회전율",
            "value": _strip_unit(kpis["inventory_turnover"]),
            "unit": "회",
            "delta": kpis["inventory_delta"],
            "status": "정상",
            "tone": "normal",
            "icon": "IT",
        },
        {
            "label": "Bullwhip 계수",
            "value": kpis["bullwhip"],
            "unit": "",
            "delta": kpis["bullwhip_delta"],
            "status": _status_for_bullwhip(kpis["bullwhip_value"]),
            "tone": _tone_for_bullwhip(kpis["bullwhip_value"]),
            "icon": "BW",
        },
    ]

    html = ['<div class="portal-kpi-grid">']
    for card in cards:
        status_class = "danger" if card["tone"] == "danger" else "warning" if card["tone"] == "warning" else ""
        delta_class = "bad" if card["tone"] == "danger" else "warn" if card["tone"] == "warning" else "good"
        html.append(
            f'<div class="portal-kpi-card {status_class}">'
            f'<span class="portal-kpi-icon">{card["icon"]}</span>'
            f'<div class="portal-kpi-label">{card["label"]}</div>'
            f'<div><span class="portal-kpi-value">{card["value"]}</span>'
            f'<span class="portal-kpi-unit">{card["unit"]}</span></div>'
            f'<div class="portal-kpi-foot">'
            f'<span class="portal-kpi-delta {delta_class}">{card["delta"]}</span>'
            f'<span class="portal-status {status_class}">{card["status"]}</span>'
            f"</div></div>"
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def _tone_for_forecast(value: float) -> str:
    settings = get_settings()
    if value < settings["forecast_accuracy_danger"]:
        return "danger"
    if value < settings["forecast_accuracy_warning"]:
        return "warning"
    return "normal"


def _strip_unit(value: str) -> str:
    return value.replace("%", "").replace("회", "")


def _status_for_forecast(value: float) -> str:
    settings = get_settings()
    if value < settings["forecast_accuracy_danger"]:
        return "위험"
    if value < settings["forecast_accuracy_warning"]:
        return "주의"
    return "정상"


def _tone_for_gap(value: float) -> str:
    settings = get_settings()
    if value > settings["order_gap_danger"]:
        return "danger"
    if value > settings["order_gap_warning"]:
        return "warning"
    return "normal"


def _status_for_gap(value: float) -> str:
    settings = get_settings()
    if value > settings["order_gap_danger"]:
        return "위험"
    if value > settings["order_gap_warning"]:
        return "주의"
    return "정상"


def _tone_for_adherence(value: float) -> str:
    settings = get_settings()
    if value < settings["mps_adherence_danger"]:
        return "danger"
    if value < settings["mps_adherence_warning"]:
        return "warning"
    return "normal"


def _status_for_adherence(value: float) -> str:
    settings = get_settings()
    if value < settings["mps_adherence_danger"]:
        return "위험"
    if value < settings["mps_adherence_warning"]:
        return "주의"
    return "정상"


def _tone_for_mps(value: float) -> str:
    settings = get_settings()
    if value > settings["mps_variance_danger"]:
        return "danger"
    if value > settings["mps_variance_warning"]:
        return "warning"
    return "normal"


def _status_for_mps(value: float) -> str:
    settings = get_settings()
    if value > settings["mps_variance_danger"]:
        return "위험"
    if value > settings["mps_variance_warning"]:
        return "주의"
    return "정상"


def _tone_for_on_time(value: float) -> str:
    settings = get_settings()
    if value < settings["on_time_danger"]:
        return "danger"
    if value < settings["on_time_target"]:
        return "warning"
    return "normal"


def _status_for_on_time(value: float) -> str:
    settings = get_settings()
    if value < settings["on_time_danger"]:
        return "위험"
    if value < settings["on_time_target"]:
        return "주의"
    return "정상"


def _tone_for_bullwhip(value: float) -> str:
    settings = get_settings()
    if value > settings["bullwhip_danger"]:
        return "danger"
    if value > settings["bullwhip_warning"]:
        return "warning"
    return "normal"


def _status_for_bullwhip(value: float) -> str:
    settings = get_settings()
    if value > settings["bullwhip_danger"]:
        return "위험"
    if value > settings["bullwhip_warning"]:
        return "주의"
    return "정상"
