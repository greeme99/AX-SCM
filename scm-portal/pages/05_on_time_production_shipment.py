import pandas as pd
import streamlit as st

from src.components.charts import production_adherence_chart, shipment_on_time_chart
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.services.kpi_service import get_kpi_summary
from src.services.settings_service import get_settings


st.set_page_config(page_title="적기 생산/출고", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="적기 생산/출고")
kpis = get_kpi_summary(df)
settings = get_settings()

render_page_shell("적기 생산/출고", "MPS 계획 대비 생산 실적과 출고 달성율을 확인합니다.", active="공급계획")
render_schema_report(schema_report, len(df), filters)

daily = (
    df.groupby("date", as_index=False)
    .agg({"mps_plan": "sum", "mps_actual": "sum", "shipments": "sum", "actual_order": "sum", "on_time": "mean"})
    .sort_values("date")
)
daily["production_gap"] = daily["mps_actual"] - daily["mps_plan"]
daily["production_adherence"] = (daily["mps_actual"] / daily["mps_plan"].replace(0, pd.NA) * 100).fillna(0)
daily["shipment_gap"] = daily["shipments"] - daily["actual_order"]
daily["on_time_rate"] = daily["on_time"] * 100 if daily["on_time"].max() <= 1 else daily["on_time"]

late_weeks = int((daily["on_time_rate"] < settings["on_time_target"]).sum())
production_short_weeks = int((daily["production_gap"] < 0).sum())

c1, c2, c3 = st.columns(3)
c1.metric("MPS 준수율", kpis["mps_adherence"], kpis["mps_adherence_delta"])
c2.metric("출고 달성율", kpis["on_time_rate"], kpis["on_time_delta"])
c3.metric("주의 주차", f"{late_weeks + production_short_weeks}건", f"생산 부족 또는 출고 {settings['on_time_target']:.0f}% 미만")

left, right = st.columns(2)
with left:
    st.subheader("생산 계획 준수율")
    st.plotly_chart(production_adherence_chart(df), width="stretch")
with right:
    st.subheader("출고 달성율")
    st.plotly_chart(shipment_on_time_chart(df), width="stretch")

st.subheader("주차별 생산/출고 상세")
detail = daily.assign(
    기준주=daily["date"].dt.strftime("%Y-%m-%d"),
    MPS계획수량=daily["mps_plan"].round(0).astype(int),
    MPS실적수량=daily["mps_actual"].round(0).astype(int),
    생산차이=daily["production_gap"].round(0).astype(int),
    실제주문수량=daily["actual_order"].round(0).astype(int),
    출고수량=daily["shipments"].round(0).astype(int),
    출고차이=daily["shipment_gap"].round(0).astype(int),
    출고달성율=daily["on_time_rate"].map(lambda value: f"{value:.1f}%"),
)
st.dataframe(
    detail[["기준주", "MPS계획수량", "MPS실적수량", "생산차이", "실제주문수량", "출고수량", "출고차이", "출고달성율"]],
    width="stretch",
    hide_index=True,
)

with st.expander("현재 필터 상태"):
    st.json(filters)
