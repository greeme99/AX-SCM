import streamlit as st

from src.components.charts import mps_chart, mps_variance_chart, supply_impact_mps_chart
from src.components.layout import render_page_shell
from src.components.mps_adjustment import render_mps_adjustment_recommendations
from src.components.schema_report import render_schema_report
from src.components.supply_exceptions import render_supply_exception_summary, render_supply_exception_table
from src.components.supply_impact_panel import render_supply_impact_panel
from src.data.context import prepare_dashboard_context
from src.services.kpi_service import get_kpi_summary
from src.services.settings_service import get_settings, get_supply_exception_sla_policy
from src.services.supply_exception_service import analyze_supply_exceptions
from src.services.supply_exception_sla_service import apply_supply_exception_sla
from src.services.supply_exception_state_service import apply_supply_exception_statuses, get_supply_exception_history


st.set_page_config(page_title="MPS 계획 모니터링", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="MPS 계획 모니터링")
kpis = get_kpi_summary(df)

render_page_shell("MPS 계획 모니터링", "MPS 계획 대비 생산/출고 실적과 계획 변동율을 추적합니다.", active="공급계획")
render_schema_report(schema_report, len(df), filters)

c1, c2 = st.columns(2)
c1.metric("MPS 변동율", kpis["mps_variance"], kpis["mps_delta"])
c2.metric("출고 달성율", kpis["on_time_rate"], kpis["on_time_delta"])

impact_result = None
if schema_report.is_valid:
    impact_result = render_supply_impact_panel(df)
    render_mps_adjustment_recommendations(impact_result.impact_df)
    supply_exceptions = apply_supply_exception_statuses(analyze_supply_exceptions(impact_result.impact_df))
    supply_exceptions = apply_supply_exception_sla(
        supply_exceptions,
        history=get_supply_exception_history(),
        sla_policy=get_supply_exception_sla_policy(get_settings()),
    )[:12]

    st.subheader("공급계획 예외 원인 및 조치안")
    render_supply_exception_summary(supply_exceptions)
    render_supply_exception_table(supply_exceptions)

st.subheader("MPS 계획 vs 실적")
if impact_result:
    st.plotly_chart(supply_impact_mps_chart(impact_result.impact_df), width="stretch")
else:
    st.plotly_chart(mps_chart(df), width="stretch")

st.subheader("MPS 변동율 추이")
st.plotly_chart(mps_variance_chart(df), width="stretch")
