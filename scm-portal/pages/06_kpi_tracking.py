import streamlit as st

from src.components.charts import kpi_trend_chart
from src.components.kpi_card import render_kpi_cards
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.services.kpi_service import get_kpi_summary


st.set_page_config(page_title="KPI 추적", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="KPI 추적")
kpis = get_kpi_summary(df)

render_page_shell("KPI 추적", "주요 SCM KPI의 현재 상태와 실행 추이를 봅니다.", active="KPI 추적")
render_schema_report(schema_report, len(df), filters)

render_kpi_cards(kpis)

st.subheader("주문 및 MPS 실적 추이")
st.plotly_chart(kpi_trend_chart(df), width="stretch")
