import pandas as pd
import streamlit as st

from src.components.charts import mps_change_history_chart, mps_variance_chart
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.services.kpi_service import get_kpi_summary
from src.services.settings_service import get_settings


st.set_page_config(page_title="MPS 변동 이력", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="MPS 변동 이력")
kpis = get_kpi_summary(df)
settings = get_settings()

render_page_shell("MPS 변동 이력", "MPS 계획 변경 규모와 변동율을 추적해 계획 안정성을 확인합니다.", active="공급계획")
render_schema_report(schema_report, len(df), filters)

daily = (
    df.groupby("date", as_index=False)
    .agg({"mps_plan": "sum", "mps_actual": "sum", "actual_order": "sum"})
    .sort_values("date")
)
daily["previous_mps_plan"] = daily["mps_plan"].shift(1)
daily["change_qty"] = (daily["mps_plan"] - daily["previous_mps_plan"]).fillna(0)
daily["change_rate"] = (daily["mps_plan"].pct_change().fillna(0) * 100).round(1)
daily["impact"] = daily["change_qty"].abs()

change_count = int((daily["change_qty"].abs() > 0).sum())
high_change_count = int((daily["change_rate"].abs() >= settings["mps_variance_danger"]).sum())
max_change_rate = float(daily["change_rate"].abs().max()) if not daily.empty else 0.0

c1, c2, c3 = st.columns(3)
c1.metric("MPS 평균 변동율", kpis["mps_variance"], kpis["mps_delta"])
c2.metric("변동 발생 주차", f"{change_count}건", "계획 증감 발생")
c3.metric("고변동 주차", f"{high_change_count}건", f"최대 {max_change_rate:.1f}%")

st.subheader("MPS 계획 변동 이력")
st.plotly_chart(mps_change_history_chart(df), width="stretch")

st.subheader("MPS 변동율 추이")
st.plotly_chart(mps_variance_chart(df), width="stretch")

st.subheader("주차별 MPS 변경 상세")
detail = daily.assign(
    기준주=daily["date"].dt.strftime("%Y-%m-%d"),
    MPS계획수량=daily["mps_plan"].round(0).astype(int),
    직전계획수량=daily["previous_mps_plan"].fillna(0).round(0).astype(int),
    계획증감=daily["change_qty"].round(0).astype(int),
    변동율=daily["change_rate"].map(lambda value: f"{value:+.1f}%"),
    실제주문수량=daily["actual_order"].round(0).astype(int),
)
st.dataframe(
    detail[["기준주", "MPS계획수량", "직전계획수량", "계획증감", "변동율", "실제주문수량"]],
    width="stretch",
    hide_index=True,
)

with st.expander("현재 필터 상태"):
    st.json(filters)
