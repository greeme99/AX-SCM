import streamlit as st

from src.components.alerts import render_alert_list
from src.components.charts import forecast_chart, mps_chart
from src.components.kpi_card import render_kpi_cards
from src.components.layout import render_page_shell
from src.components.menu_groups import render_scm_menu_groups
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.services.alert_service import get_alerts
from src.services.kpi_service import get_kpi_summary
from src.utils.constants import APP_TITLE, MES_PORTAL_URL, QMS_PORTAL_URL


st.set_page_config(page_title="운영 개요", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="운영 개요")
kpis = get_kpi_summary(df)
alerts = get_alerts(df)

render_page_shell("운영 개요", f"{APP_TITLE} | 5초 안에 핵심 상태를 파악하는 홈 화면", active="운영 개요")
render_schema_report(schema_report, len(df), filters)

render_kpi_cards(kpis)

st.subheader("SCM 메뉴 그룹")
render_scm_menu_groups()

left, right = st.columns([2, 1])
with left:
    st.subheader("수요예측 vs 실제 주문")
    st.plotly_chart(forecast_chart(df), width="stretch")
with right:
    st.subheader("주요 예외")
    render_alert_list(alerts[:3])
    st.link_button("MES 생산 실행 현황", MES_PORTAL_URL, width="stretch")
    st.link_button("QMS 품질 이슈 현황", QMS_PORTAL_URL, width="stretch")

st.subheader("MPS 계획 vs 실적")
st.plotly_chart(mps_chart(df), width="stretch")
