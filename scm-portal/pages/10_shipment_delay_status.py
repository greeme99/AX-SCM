import pandas as pd
import streamlit as st

from src.components.charts import delivery_gap_by_product_chart, shipment_delay_status_chart
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context


st.set_page_config(page_title="출고 지연 현황", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="출고 지연 현황")

render_page_shell("출고 지연 현황", "주문 대비 출고 부족 수량과 지연 위험 제품을 확인합니다.", active="재고/출고")
render_schema_report(schema_report, len(df), filters)

daily = (
    df.groupby("date", as_index=False)
    .agg({"actual_order": "sum", "shipments": "sum", "on_time": "mean"})
    .sort_values("date")
)
daily["delay_qty"] = (daily["actual_order"] - daily["shipments"]).clip(lower=0)
daily["delay_rate"] = (daily["delay_qty"] / daily["actual_order"].replace(0, pd.NA) * 100).fillna(0)

delay_weeks = int((daily["delay_qty"] > 0).sum())
total_delay = float(daily["delay_qty"].sum())
max_delay_rate = float(daily["delay_rate"].max()) if not daily.empty else 0.0

c1, c2, c3 = st.columns(3)
c1.metric("출고 지연 주차", f"{delay_weeks}건", "미출고 수량 발생")
c2.metric("누적 지연 수량", f"{total_delay:,.0f}", "주문 - 출고")
c3.metric("최대 지연율", f"{max_delay_rate:.1f}%", "주차 기준")

left, right = st.columns(2)
with left:
    st.subheader("출고 지연 수량 추이")
    st.plotly_chart(shipment_delay_status_chart(df), width="stretch")
with right:
    st.subheader("제품별 출고 지연 Top 10")
    st.plotly_chart(delivery_gap_by_product_chart(df), width="stretch")

st.subheader("출고 지연 상세")
detail = daily.assign(
    기준주=daily["date"].dt.strftime("%Y-%m-%d"),
    실제주문수량=daily["actual_order"].round(0).astype(int),
    출고수량=daily["shipments"].round(0).astype(int),
    지연수량=daily["delay_qty"].round(0).astype(int),
    지연율=daily["delay_rate"].map(lambda value: f"{value:.1f}%"),
    상태=daily["delay_qty"].map(lambda value: "지연" if value > 0 else "정상"),
)
st.dataframe(
    detail[["기준주", "실제주문수량", "출고수량", "지연수량", "지연율", "상태"]],
    width="stretch",
    hide_index=True,
)

with st.expander("현재 필터 상태"):
    st.json(filters)
