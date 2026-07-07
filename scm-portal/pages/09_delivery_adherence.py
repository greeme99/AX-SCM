import pandas as pd
import streamlit as st

from src.components.charts import delivery_adherence_chart, delivery_gap_by_product_chart
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.services.kpi_service import get_kpi_summary
from src.services.settings_service import get_settings


st.set_page_config(page_title="납기 준수율", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="납기 준수율")
kpis = get_kpi_summary(df)
settings = get_settings()

render_page_shell("납기 준수율", "주문 대비 출고 달성율과 제품별 납기 미달 수량을 확인합니다.", active="재고/출고")
render_schema_report(schema_report, len(df), filters)

daily = (
    df.groupby("date", as_index=False)
    .agg({"actual_order": "sum", "shipments": "sum", "on_time": "mean"})
    .sort_values("date")
)
daily["on_time_rate"] = daily["on_time"] * 100 if daily["on_time"].max() <= 1 else daily["on_time"]
daily["delivery_gap"] = (daily["actual_order"] - daily["shipments"]).clip(lower=0)
below_target_count = int((daily["on_time_rate"] < settings["on_time_target"]).sum())
total_gap = float(daily["delivery_gap"].sum())

c1, c2, c3 = st.columns(3)
c1.metric("납기 준수율", kpis["on_time_rate"], kpis["on_time_delta"])
c2.metric("목표 미달 주차", f"{below_target_count}건", f"목표 {settings['on_time_target']:.0f}% 기준")
c3.metric("누적 미출고 수량", f"{total_gap:,.0f}", "주문 - 출고")

left, right = st.columns(2)
with left:
    st.subheader("납기 준수율 추이")
    st.plotly_chart(delivery_adherence_chart(df), width="stretch")
with right:
    st.subheader("제품별 납기 미달 Top 10")
    st.plotly_chart(delivery_gap_by_product_chart(df), width="stretch")

st.subheader("주차별 납기 상세")
detail = daily.assign(
    기준주=daily["date"].dt.strftime("%Y-%m-%d"),
    실제주문수량=daily["actual_order"].round(0).astype(int),
    출고수량=daily["shipments"].round(0).astype(int),
    미출고수량=daily["delivery_gap"].round(0).astype(int),
    납기준수율=daily["on_time_rate"].map(lambda value: f"{value:.1f}%"),
    상태=daily["on_time_rate"].map(lambda value: "목표 미달" if value < settings["on_time_target"] else "정상"),
)
st.dataframe(
    detail[["기준주", "실제주문수량", "출고수량", "미출고수량", "납기준수율", "상태"]],
    width="stretch",
    hide_index=True,
)

with st.expander("현재 필터 상태"):
    st.json(filters)
