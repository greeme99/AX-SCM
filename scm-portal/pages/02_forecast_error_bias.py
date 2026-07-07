import streamlit as st

from src.components.charts import forecast_accuracy_by_product_chart, forecast_bias_area_chart, forecast_error_chart
from src.components.demand_upload import render_demand_schema_report, render_demand_uploaders
from src.components.filters import render_sidebar_filters
from src.components.layout import render_page_shell
from src.data.demand_source import load_demand_data
from src.data.filters import apply_filters
from src.services.kpi_service import get_kpi_summary


st.set_page_config(page_title="예측오차/편향", page_icon="SCM", layout="wide")

render_page_shell("예측오차/편향", "영업예측과 실제주문의 오차, 편향, 제품별 정확도를 검증합니다.", active="수요계획")

customer_file, sales_file, order_file = render_demand_uploaders()
source_df, demand_report = load_demand_data(customer_file, sales_file, order_file)

product_options = sorted(source_df["product"].dropna().astype(str).unique().tolist()) if not source_df.empty else []
customer_options = sorted(source_df["customer"].dropna().astype(str).unique().tolist()) if not source_df.empty else []
filters = render_sidebar_filters(
    product_options=product_options,
    customer_options=customer_options,
    active_menu="예측오차/편향",
)
df = apply_filters(source_df, filters) if demand_report.is_valid else source_df
kpis = get_kpi_summary(df)
render_demand_schema_report(demand_report, len(df))

c1, c2, c3 = st.columns(3)
c1.metric("예측 정확도", kpis["forecast_accuracy"], kpis["forecast_delta"])
c2.metric("예측 편향", kpis["forecast_bias"], kpis["forecast_bias_delta"])
c3.metric("주문 편차율", kpis["order_gap_rate"], kpis["order_gap_delta"])

left, right = st.columns(2)
with left:
    st.subheader("일별 예측 오차")
    st.plotly_chart(forecast_error_chart(df), width="stretch")
with right:
    st.subheader("예측 편향 추이")
    st.plotly_chart(forecast_bias_area_chart(df), width="stretch")

st.subheader("제품별 예측 정확도")
st.plotly_chart(forecast_accuracy_by_product_chart(df), width="stretch")
