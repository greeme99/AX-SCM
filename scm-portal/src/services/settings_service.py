import json
from pathlib import Path

import streamlit as st


DEFAULT_SETTINGS = {
    "forecast_accuracy_warning": 90.0,
    "forecast_accuracy_danger": 80.0,
    "order_gap_warning": 10.0,
    "order_gap_danger": 20.0,
    "mps_adherence_warning": 95.0,
    "mps_adherence_danger": 90.0,
    "mps_variance_warning": 10.0,
    "mps_variance_danger": 15.0,
    "on_time_target": 95.0,
    "on_time_danger": 90.0,
    "bullwhip_warning": 1.5,
    "bullwhip_danger": 2.0,
    "supply_sla_critical_hours": 24.0,
    "supply_sla_warning_hours": 72.0,
    "supply_sla_info_hours": 120.0,
    "supply_sla_near_due_pct": 80.0,
}


SETTINGS_PATH = Path(__file__).resolve().parents[2] / ".streamlit" / "admin_settings.json"


def ensure_settings() -> dict[str, float]:
    if "admin_settings" not in st.session_state:
        st.session_state["admin_settings"] = _load_settings()
    else:
        for key, value in DEFAULT_SETTINGS.items():
            st.session_state["admin_settings"].setdefault(key, value)
    return st.session_state["admin_settings"]


def get_settings() -> dict[str, float]:
    return ensure_settings()


def update_settings(values: dict[str, float]) -> None:
    settings = ensure_settings()
    settings.update(values)
    _save_settings(settings)


def reset_settings() -> None:
    st.session_state["admin_settings"] = DEFAULT_SETTINGS.copy()
    _save_settings(st.session_state["admin_settings"])


def get_supply_exception_sla_policy(settings: dict[str, float] | None = None) -> dict[str, float]:
    values = DEFAULT_SETTINGS.copy()
    if settings:
        values.update(settings)
    return {
        "Critical": max(1.0, float(values["supply_sla_critical_hours"])),
        "Warning": max(1.0, float(values["supply_sla_warning_hours"])),
        "Info": max(1.0, float(values["supply_sla_info_hours"])),
        "near_due_ratio": max(0.1, min(1.0, float(values["supply_sla_near_due_pct"]) / 100)),
    }


def _load_settings() -> dict[str, float]:
    if not SETTINGS_PATH.exists():
        return DEFAULT_SETTINGS.copy()

    try:
        saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return DEFAULT_SETTINGS.copy()

    settings = DEFAULT_SETTINGS.copy()
    for key, default_value in DEFAULT_SETTINGS.items():
        try:
            settings[key] = float(saved.get(key, default_value))
        except (TypeError, ValueError):
            settings[key] = default_value
    return settings


def _save_settings(settings: dict[str, float]) -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(
        json.dumps(settings, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
