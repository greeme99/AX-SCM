import streamlit as st

from src.components.layout import render_page_shell
from src.services.settings_service import DEFAULT_SETTINGS, SETTINGS_PATH, get_settings, reset_settings, update_settings


st.set_page_config(page_title="관리자 설정", page_icon="SCM", layout="wide")

settings = get_settings()

render_page_shell("관리자 설정", "SCM Portal의 KPI 판정 기준과 경고 임계값을 조정합니다.", active="관리자 설정")
st.info(f"설정은 `{SETTINGS_PATH}`에 저장되며 앱 재시작 후에도 유지됩니다.")

st.subheader("KPI 기준값")
with st.form("admin_settings_form"):
    c1, c2 = st.columns(2)
    with c1:
        forecast_warning = st.number_input("예측 정확도 주의 기준(%)", 0.0, 100.0, settings["forecast_accuracy_warning"], 1.0)
        forecast_danger = st.number_input("예측 정확도 위험 기준(%)", 0.0, 100.0, settings["forecast_accuracy_danger"], 1.0)
        mps_adherence_warning = st.number_input("MPS 준수율 주의 기준(%)", 0.0, 100.0, settings["mps_adherence_warning"], 1.0)
        mps_adherence_danger = st.number_input("MPS 준수율 위험 기준(%)", 0.0, 100.0, settings["mps_adherence_danger"], 1.0)
        on_time_target = st.number_input("납기/출고 목표 기준(%)", 0.0, 120.0, settings["on_time_target"], 1.0)
        on_time_danger = st.number_input("납기/출고 위험 기준(%)", 0.0, 120.0, settings["on_time_danger"], 1.0)
    with c2:
        order_gap_warning = st.number_input("주문 편차율 주의 기준(%)", 0.0, 100.0, settings["order_gap_warning"], 1.0)
        order_gap_danger = st.number_input("주문 편차율 위험 기준(%)", 0.0, 100.0, settings["order_gap_danger"], 1.0)
        mps_variance_warning = st.number_input("MPS 변동율 주의 기준(%)", 0.0, 100.0, settings["mps_variance_warning"], 1.0)
        mps_variance_danger = st.number_input("MPS 변동율 위험 기준(%)", 0.0, 100.0, settings["mps_variance_danger"], 1.0)
        bullwhip_warning = st.number_input("Bullwhip 주의 기준", 0.0, 10.0, settings["bullwhip_warning"], 0.1)
        bullwhip_danger = st.number_input("Bullwhip 위험 기준", 0.0, 10.0, settings["bullwhip_danger"], 0.1)

    submitted = st.form_submit_button("설정 저장", type="primary")

if submitted:
    update_settings(
        {
            "forecast_accuracy_warning": forecast_warning,
            "forecast_accuracy_danger": forecast_danger,
            "order_gap_warning": order_gap_warning,
            "order_gap_danger": order_gap_danger,
            "mps_adherence_warning": mps_adherence_warning,
            "mps_adherence_danger": mps_adherence_danger,
            "mps_variance_warning": mps_variance_warning,
            "mps_variance_danger": mps_variance_danger,
            "on_time_target": on_time_target,
            "on_time_danger": on_time_danger,
            "bullwhip_warning": bullwhip_warning,
            "bullwhip_danger": bullwhip_danger,
        }
    )
    st.success("관리자 설정을 저장했습니다. KPI 카드, 예외 관리, 기준선 차트에 즉시 반영됩니다.")

if st.button("기본값으로 초기화"):
    reset_settings()
    st.rerun()

st.subheader("현재 적용 기준")
st.dataframe(
    [
        {"설정": key, "현재값": value, "기본값": DEFAULT_SETTINGS[key]}
        for key, value in get_settings().items()
    ],
    width="stretch",
    hide_index=True,
)
